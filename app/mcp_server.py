"""MCP surface for customer agents: 13 tools, Bearer token (hashed), scopes, rate limit."""
from __future__ import annotations

import hashlib
import secrets
import time
from collections import defaultdict, deque
from contextvars import ContextVar
from typing import Any

from mcp.server.mcpserver import MCPServer
from psycopg.types.json import Jsonb
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from starlette.routing import Mount

from .db import execute, execute_returning, one, query

RATE_LIMIT = 60  # calls per minute per token
BATCH_LIMIT = 500

_current = ContextVar("mcp_token", default=None)
ALERT_STATUSES = ("open", "ack", "dismissed")
_hits: dict[str, deque[float]] = defaultdict(deque)


def _err(code: str, **extra: Any) -> dict[str, Any]:
    return {"error": code, **extra}


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def issue_token(customer: str, scopes: list[str] | None = None, expires_at: str | None = None) -> str:
    """Create a token; only its sha256 hash is stored. Returns plaintext once."""
    token = "kk_" + secrets.token_urlsafe(32)
    execute(
        "insert into mcp_tokens (customer, token_hash, scopes, expires_at) values (%s,%s,%s,%s)",
        (customer, _hash(token), scopes or ["read"], expires_at),
    )
    return token


def revoke_token(token: str) -> None:
    execute("update mcp_tokens set revoked_at=now() where token_hash=%s", (_hash(token),))


def _token_row(token: str) -> dict[str, Any] | None:
    return one(
        """select * from mcp_tokens where token_hash=%s and revoked_at is null
           and (expires_at is null or expires_at > now())""",
        (_hash(token),),
    )


def _rate_ok(token_hash: str) -> bool:
    now = time.monotonic()
    q = _hits[token_hash]
    while q and now - q[0] > 60:
        q.popleft()
    if len(q) >= RATE_LIMIT:
        return False
    q.append(now)
    return True


def _scopes() -> list[str]:
    ctx = _current.get()
    return list(ctx["scopes"]) if ctx else ["read"]


def _need(scope: str) -> None:
    if scope not in _scopes():
        raise PermissionError(f"token tidak punya scope '{scope}'")


class _Auth(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        header = request.headers.get("authorization", "")
        if not header.lower().startswith("bearer "):
            return JSONResponse({"error": "missing_bearer_token"}, status_code=401)
        token = header[7:].strip()
        row = _token_row(token)
        if row is None:
            return JSONResponse({"error": "invalid_token"}, status_code=401)
        if not _rate_ok(row["token_hash"]):
            return JSONResponse({"error": "rate_limited", "limit": RATE_LIMIT}, status_code=429)
        _current.set({"customer": row["customer"], "scopes": list(row["scopes"] or [])})
        return await call_next(request)


server = MCPServer(name="kerjakita", version="1.0.0", instructions="Baca skema lewat resource kerjakita://schema sebelum menulis.")

SCHEMA_DOC = {
    "version": "1",
    "entities": {
        "people": {"id": "int", "name": "str", "role_id": "int", "manager_id": "int?"},
        "roles": {"id": "int", "name": "str", "bars": "jsonb[]"},
        "indicators": {"id": "int", "role_id": "int", "name": "str", "target": "num", "unit": "str", "direction": "up|down"},
        "cycles": {"id": "int", "label": "str", "starts_on": "date", "ends_on": "date"},
        "assessments": {"person_id": "int", "cycle_id": "int", "assessor_role": "self|peer|manager|report", "ratings": "jsonb", "feedback_text": "str?"},
        "evidence": {"id": "int", "person_id": "int?", "cycle_id": "int?", "theme_id": "int?", "quote": "str", "source": "str", "assessor_role": "str?"},
        "themes": {"id": "int", "label": "str", "kind": "strength|risk|pattern", "summary": "str?", "confidence": "num?"},
        "alerts": {"id": "int", "theme_id": "int", "cycle_id": "int", "kind": "new|spike", "severity": "high|medium|low", "action": "str", "status": "open|ack|dismissed"},
        "plans": {"id": "int", "person_id": "int", "cycle_id": "int", "item": "str", "indicator_id": "int?", "status": "closed|open|no_evidence", "value_prev": "num?", "value_now": "num?", "due_on": "date?"},
        "decisions": {"id": "int", "person_id": "int?", "theme_id": "int?", "title": "str", "rationale": "str?"},
        "imports": {"id": "int", "filename": "str", "status": "staging|approved|rejected", "row_count": "int"},
    },
    "rules": [
        "write lewat MCP masuk staging; HR menyetujui sebelum masuk graph",
        "identitas penilai tidak pernah diekspos; hanya peran",
        "batch maks 500 item; 60 panggilan/menit per token",
        "idempotency_key wajib untuk tool tulis",
    ],
}


@server.resource("kerjakita://schema", name="schema", mime_type="application/json")
def schema_resource() -> str:
    import json

    return json.dumps(SCHEMA_DOC, ensure_ascii=False, indent=1)


@server.resource("kerjakita://bars/{role_id}", name="bars", mime_type="application/json")
def bars_resource(role_id: str) -> str:
    import json

    try:
        role_id_int = int(role_id)
    except (TypeError, ValueError):
        return json.dumps(_err("invalid_role_id"), ensure_ascii=False)
    row = one("select name, bars from roles where id=%s", (role_id_int,))
    return json.dumps(row or _err("role_not_found"), ensure_ascii=False, default=str)


@server.tool()
def describe_schema() -> dict:
    """Model data machine-readable: entitas, field, enum, aturan validasi, versi skema."""
    _need("read")
    return SCHEMA_DOC


@server.tool()
def list_imports() -> list[dict]:
    """Riwayat batch impor: status, jumlah baris."""
    _need("read")
    return query("select id, filename, status, row_count, created_at from imports order by created_at desc limit 50")


@server.tool()
def list_people() -> list[dict]:
    """Daftar orang + jabatan + rata-rata rating."""
    _need("read")
    return query(
        """select p.id, p.name, r.name as role_name,
                  (select round(avg(v.value::numeric),2) from assessments a, jsonb_each_text(a.ratings) v
                    where a.person_id=p.id) as avg_rating
           from people p join roles r on r.id=p.role_id order by p.name limit 200"""
    )


@server.tool()
def get_person(person_id: int) -> dict:
    """Satu node orang: jabatan, indikator, rating, bukti (peran saja), rencana."""
    _need("read")
    person = one("select p.id, p.name, r.name as role_name from people p join roles r on r.id=p.role_id where p.id=%s", (person_id,))
    if not person:
        return _err("not_found")
    return {
        "person": person,
        "indicators": query("select id, name, target, unit, direction from indicators where role_id=(select role_id from people where id=%s)", (person_id,)),
        "evidence": query("select id, quote, assessor_role, cycle_id from evidence where person_id=%s order by id desc limit 50", (person_id,)),
        "plans": query("select id, item, status, value_prev, value_now, due_on from plans where person_id=%s order by due_on nulls last", (person_id,)),
    }


@server.tool()
def search_evidence(term: str, person_id: int | None = None) -> list[dict]:
    """Cari bukti/kutipan; hasil verbatim dengan peran penilai."""
    _need("read")
    like = f"%{term}%"
    if person_id is None:
        return query("select id, quote, assessor_role, person_id, cycle_id from evidence where quote ilike %s order by id desc limit 50", (like,))
    return query("select id, quote, assessor_role, person_id, cycle_id from evidence where quote ilike %s and person_id=%s order by id desc limit 50", (like, person_id))


@server.tool()
def get_evidence(evidence_id: int) -> dict:
    """Satu record bukti per id, untuk verifikasi kutipan."""
    _need("read")
    row = one("select id, quote, assessor_role, person_id, cycle_id, theme_id, source from evidence where id=%s", (evidence_id,))
    return row or {"error": "not_found"}


@server.tool()
def list_themes() -> list[dict]:
    """Tema + jumlah bukti + periode pertama."""
    _need("read")
    return query(
        """select t.id, t.label, t.kind, t.summary, t.confidence, c.label as first_cycle,
                  (select count(*) from theme_evidence te where te.theme_id=t.id) as evidence_count
           from themes t left join cycles c on c.id=t.first_cycle_id
           order by evidence_count desc, t.label limit 100"""
    )


@server.tool()
def list_alerts(status: str = "open"):
    """Alert digest: tema baru/lonjakan."""
    _need("read")
    if status not in ALERT_STATUSES:
        return _err("invalid_status", allowed=list(ALERT_STATUSES))
    return query(
        """select a.id, a.kind, a.severity, a.action, a.status, t.label as theme, c.label as cycle
           from alerts a join themes t on t.id=a.theme_id join cycles c on c.id=a.cycle_id
           where a.status=%s order by a.created_at desc limit 100""",
        (status,),
    )


@server.tool()
def list_development_plans(status: str | None = None) -> list[dict]:
    """Rencana pengembangan: pemilik, indikator, deadline, status."""
    _need("read")
    sql = """select p.id, p.item, p.status, p.value_prev, p.value_now, p.due_on,
                    pe.name as person_name, i.name as indicator_name
             from plans p join people pe on pe.id=p.person_id
             left join indicators i on i.id=p.indicator_id"""
    if status:
        return query(sql + " where p.status=%s order by p.due_on nulls last limit 200", (status,))
    return query(sql + " order by p.due_on nulls last limit 200")


@server.tool()
def get_progress(person_id: int) -> dict:
    """Progres pengembangan satu orang: item rencana, nilai kini vs lalu, status gap."""
    _need("read")
    plans = query(
        """select p.id, p.item, p.status, p.value_prev, p.value_now, p.due_on, i.name as indicator_name, i.unit, i.direction
           from plans p left join indicators i on i.id=p.indicator_id
           where p.person_id=%s order by p.due_on nulls last""",
        (person_id,),
    )
    if not plans:
        return {"person_id": person_id, "plans": [], "summary": {"total": 0, "on_track": 0, "behind": 0}, "note": "tidak ada rencana"}
    behind = 0
    for plan in plans:
        prev, now = plan.get("value_prev"), plan.get("value_now")
        plan["gap"] = round(float(now) - float(prev), 2) if prev is not None and now is not None else None
        if plan["gap"] is not None:
            # 'down' berarti makin kecil makin baik (mis. waktu proses).
            worse = plan["gap"] > 0 if plan.get("direction") == "down" else plan["gap"] < 0
            plan["on_track"] = not worse
            if worse:
                behind += 1
    total = len(plans)
    return {"person_id": person_id, "plans": plans, "summary": {"total": total, "on_track": total - behind, "behind": behind}}


@server.tool()
def submit_360_results(payload: dict) -> dict:
    """Impor batch hasil 360 (maks 500 baris) ke staging; HR menyetujui."""
    _need("ingest")
    rows = payload.get("rows") or []
    if len(rows) > BATCH_LIMIT:
        return _err("batch_too_large", limit=BATCH_LIMIT)
    for i, row in enumerate(rows):
        if not row.get("nama") or not row.get("periode") or not row.get("peran_penilai") or not row.get("ratings"):
            return _err("invalid_row", index=i, required=["nama", "periode", "peran_penilai", "ratings"])
    key = payload.get("idempotency_key")
    if not key:
        return _err("idempotency_key_required")
    existing = one("select id from imports where mapping->>'idempotency_key'=%s", (key,))
    if existing:
        return {"import_id": existing["id"], "status": "staging", "idempotent": True}
    head = execute_returning(
        "insert into imports (filename, status, mapping, row_count) values (%s,'staging',%s,%s) returning id",
        (payload.get("filename", "mcp-360"), Jsonb({"idempotency_key": key, "customer": (_current.get() or {}).get("customer")}), len(rows)),
    )
    for row in rows:
        execute("insert into import_rows (import_id, payload) values (%s,%s)", (head["id"], Jsonb(row)))
    return {"import_id": head["id"], "status": "staging", "rows": len(rows)}


@server.tool()
def submit_evidence(payload: dict) -> dict:
    """Impor satu batch bukti ke staging (maks 500 item)."""
    _need("ingest")
    items = payload.get("items") or []
    if len(items) > BATCH_LIMIT:
        return _err("batch_too_large", limit=BATCH_LIMIT)
    for i, item in enumerate(items):
        if not item.get("quote") or not (item.get("person_id") or item.get("theme_id")):
            return _err("invalid_item", index=i, required=["quote", "person_id|theme_id"])
    key = payload.get("idempotency_key")
    if not key:
        return _err("idempotency_key_required")
    existing = one("select id from imports where mapping->>'idempotency_key'=%s", (key,))
    if existing:
        return {"import_id": existing["id"], "status": "staging", "idempotent": True}
    head = execute_returning(
        "insert into imports (filename, status, mapping, row_count) values (%s,'staging',%s,%s) returning id",
        (payload.get("filename", "mcp-evidence"), Jsonb({"idempotency_key": key, "kind": "evidence"}), len(items)),
    )
    for item in items:
        execute("insert into import_rows (import_id, payload) values (%s,%s)", (head["id"], Jsonb(item)))
    return {"import_id": head["id"], "status": "staging", "items": len(items)}


@server.tool()
def propose_decision(payload: dict) -> dict:
    """Antrekan usulan keputusan; manusia (HR) menyetujui sebelum berlaku."""
    _need("propose")
    key = payload.get("idempotency_key")
    if not key:
        return _err("idempotency_key_required")
    existing = one(
        "select import_id from import_rows where payload->>'idempotency_key'=%s limit 1",
        (key,),
    )
    if existing:
        return {"approval_id": existing["import_id"], "status": "pending_hr", "idempotent": True}
    row = execute_returning(
        """insert into imports (filename, status, mapping, row_count)
           values ('decision-proposal','staging',%s,1) returning id""",
        (Jsonb({"kind": "decision_proposal", "idempotency_key": key, "payload": payload}),),
    )
    execute(
        "insert into import_rows (import_id, payload) values (%s,%s)",
        (row["id"], Jsonb({**payload, "idempotency_key": key})),
    )
    return {"approval_id": row["id"], "status": "pending_hr"}


class _SessionManagerGate:
    """Mounted sub-apps get no lifespan events, so the MCP session manager's task
    group is started on first request and stopped when the last one finishes."""

    def __init__(self):
        import asyncio

        self._lock = asyncio.Lock()
        self._task = None
        self._ready = None
        self._count = 0

    async def _run(self):
        import asyncio

        async with server.session_manager.run():
            self._ready.set()
            await asyncio.Event().wait()

    async def __call__(self, app, scope, receive, send):
        import asyncio

        async with self._lock:
            if self._task is None or self._task.done():
                self._ready = asyncio.Event()
                self._task = asyncio.create_task(self._run())
                await self._ready.wait()
            self._count += 1
        try:
            await app(scope, receive, send)
        finally:
            async with self._lock:
                self._count -= 1
                if self._count == 0 and self._task is not None:
                    self._task.cancel()
                    try:
                        await self._task
                    except (asyncio.CancelledError, Exception):
                        pass
                    self._task = None


_inner = Starlette(
    routes=[Mount("/", app=server.streamable_http_app(streamable_http_path="/", stateless_http=True))],
    middleware=[Middleware(_Auth)],
)
_gate = _SessionManagerGate()


def _early_401(scope, receive, send):
    headers = {k.decode().lower(): v.decode() for k, v in (scope.get("headers") or [])}
    auth = headers.get("authorization", "")
    if not auth.lower().startswith("bearer "):
        return JSONResponse({"error": "missing_bearer_token"}, status_code=401)
    if _token_row(auth[7:].strip()) is None:
        return JSONResponse({"error": "invalid_token"}, status_code=401)
    return None


async def _asgi(scope, receive, send):
    # Tolak tanpa Bearer sebelum session manager MCP dijalankan: 401 tidak perlu
    # menyalakan task group transport, dan TestClient tidak menggantung.
    if scope["type"] == "http":
        denied = _early_401(scope, receive, send)
        if denied is not None:
            await denied(scope, receive, send)
            return
    await _gate(_inner, scope, receive, send)


def mcp_app():
    return _asgi
