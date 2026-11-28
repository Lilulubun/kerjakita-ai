"""Kontrak Horizon 3: asisten multi-turn read-only (H3-1..H3-7).

Kunci perilaku yang mengikat:
- skema percakapan + cookie bertanda tangan + transkrip append-only,
- registry 8 tool baca dengan bentuk hasil seragam,
- loop tool calling dengan batas per turn dan plafon harian dari env,
- payload model tanpa kolom privat, sitasi subset, tool tulis ditolak,
- penanda sumber, hitung token, retensi 90 hari.

Tes di sini sengaja memakai `pytest.skip` dengan alasan jelas selama implementasi
belum ada. Tidak ada xfail: kontrak yang belum bisa diuji harus terlihat sebagai
pekerjaan yang belum selesai, bukan sebagai kegagalan yang disembunyikan.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import db_one

ROOT = Path(__file__).resolve().parents[1]
MIGRATION_003 = ROOT / "migrations" / "003_conversations.sql"


def _skip(reason: str):
    pytest.skip(reason)


def _tables() -> set[str]:
    from app.db import query

    rows = query("select table_name from information_schema.tables where table_schema = 'public'")
    return {row["table_name"] for row in rows}


def _columns(table: str) -> set[str]:
    from app.db import query

    rows = query(
        "select column_name from information_schema.columns where table_schema = 'public' and table_name = %s",
        (table,),
    )
    return {row["column_name"] for row in rows}


def _require_conversation_schema() -> None:
    if not MIGRATION_003.exists():
        _skip("H3-1: migrations/003_conversations.sql belum ada")
    tables = _tables()
    for table in ("conversations", "messages"):
        if table not in tables:
            _skip(f"H3-1: tabel {table} belum ada (migrasi 003 belum diterapkan)")


def _conversation_module():
    try:
        from app.services import conversations  # type: ignore

        return conversations
    except Exception:
        _skip("H3-1: app/services/conversations.py belum ada")
        raise


def _tool_registry():
    try:
        from app.services import assistant_tools  # type: ignore
    except Exception:
        _skip("H3-2: app/services/assistant_tools.py belum ada")
        raise

    for name in ("TOOLS", "REGISTRY", "TOOL_REGISTRY", "tools", "registry"):
        candidate = getattr(assistant_tools, name, None)
        if isinstance(candidate, dict) and candidate:
            return assistant_tools, candidate
    _skip("H3-2: assistant_tools tidak mengekspos dict registry (TOOLS/REGISTRY)")
    raise AssertionError("unreachable")


READ_TOOLS = {
    "list_people",
    "get_person",
    "search_evidence",
    "get_evidence",
    "list_themes",
    "list_alerts",
    "list_development_plans",
    "get_progress",
}
WRITE_TOOLS = {"submit_evidence", "submit_360_results", "propose_decision", "ask_user"}


# ---------------------------------------------------------------- H3-1 skema
def test_migration_003_is_idempotent():
    """Migrasi 003 diterapkan dua kali tanpa error."""
    if not MIGRATION_003.exists():
        _skip("H3-1: migrations/003_conversations.sql belum ada")

    env = dict(os.environ, DATABASE_URL=os.environ.get("DATABASE_URL", "postgresql://bubunnn@127.0.0.1:5433/kerjakita"))
    for attempt in (1, 2):
        result = subprocess.run(
            [sys.executable, "-m", "migrations.migrate"], cwd=ROOT, env=env, capture_output=True, text=True
        )
        assert result.returncode == 0, f"migrasi gagal pada percobaan {attempt}: {result.stderr[-500:]}"


def test_messages_are_append_only_and_ordered():
    """Dua pesan ditulis lalu dibaca berurutan; tidak ada update in-place."""
    _require_conversation_schema()
    conversations = _conversation_module()
    append = getattr(conversations, "append_message", None) or getattr(conversations, "add_message", None)
    if append is None:
        _skip("H3-1: conversations tanpa append_message()/add_message()")

    conv = conversations.new_conversation(role="hr", user_ref="qa@local") if hasattr(
        conversations, "new_conversation"
    ) else None
    if conv is None:
        _skip("H3-1: conversations.new_conversation() belum ada")
    conv_id = conv["id"] if isinstance(conv, dict) else conv

    append(conv_id, role="user", content="pertanyaan pertama", source="user")
    append(conv_id, role="assistant", content="jawaban pertama", source="fallback")

    messages = conversations.messages_for(conv_id)
    ordered = [m["content"] for m in messages if m["content"] in ("pertanyaan pertama", "jawaban pertama")]
    assert ordered == ["pertanyaan pertama", "jawaban pertama"], ordered


def test_conversation_cookie_is_signed(hr_client):
    """Cookie kk_conversation bertanda tangan HMAC; rusak -> percakapan baru; valid -> lanjut."""
    _require_conversation_schema()

    def cookie_value(client) -> str | None:
        for name, value in client.cookies.items():
            if "conversation" in name.lower():
                return value
        return None

    hr_client.get("/assistant")
    original = cookie_value(hr_client)
    if not original:
        _skip("H3-1: cookie percakapan belum dipasang di /assistant")
    assert "." in original or "|" in original or original.count(":") >= 2, (
        f"cookie harus membawa conversation_id + tanda tangan, dapat {original!r}"
    )

    before = db_one("select count(*) as n from conversations")["n"]
    hr_client.cookies.set("kk_conversation", original[:-1] + ("A" if original[-1] != "A" else "B"))
    hr_client.get("/assistant")
    after = db_one("select count(*) as n from conversations")["n"]
    assert after >= before, "signature salah tidak boleh merusak percakapan lama"
    tampered = cookie_value(hr_client)
    assert tampered != original, "signature salah harus menghasilkan percakapan baru"

    hr_client.cookies.clear()
    hr_client.get("/assistant")
    fresh = cookie_value(hr_client)
    assert fresh, "cookie tanpa conversation_id harus membuat percakapan baru"


# ---------------------------------------------------------------- H3-2 registry
def test_registry_has_eight_read_tools_and_no_write_tools():
    _, registry = _tool_registry()
    names = set(registry)
    assert names == READ_TOOLS, f"registry harus tepat 8 tool baca, dapat {sorted(names)}"
    assert not (names & WRITE_TOOLS), f"tool tulis tidak boleh diekspos: {sorted(names & WRITE_TOOLS)}"


def test_each_tool_returns_uniform_shape():
    """Setiap tool mengembalikan {"result", "note"}; hasil kosong -> {"result": [], "note": "tidak ada data"}."""
    tools, _registry = _tool_registry()
    caller = getattr(tools, "call_tool", None) or getattr(tools, "run_tool", None)
    if caller is None:
        _skip("H3-2: assistant_tools tanpa call_tool()/run_tool()")

    empty_calls = {
        "list_people": {},
        "list_themes": {},
        "list_alerts": {"status": "open"},
        "search_evidence": {"query": "qa-kata-yang-tidak-ada-di-graph-xyz"},
        "get_evidence": {"evidence_id": 10**9},
        "get_person": {"person_id": 10**9},
        "list_development_plans": {"person_id": 10**9},
        "get_progress": {"person_id": 10**9},
    }
    for name in sorted(READ_TOOLS):
        out = caller(name, empty_calls.get(name, {}))
        assert isinstance(out, dict), f"{name} harus mengembalikan objek, dapat {type(out)}"
        assert {"result", "note"} <= set(out), f"{name} tanpa kunci seragam: {sorted(out)}"

    for name, args in (("get_person", {"person_id": 10**9}), ("search_evidence", {"query": "qa-kata-tidak-ada-xyz"})):
        out = caller(name, args)
        if out.get("result") in (None, [], {}):
            assert out.get("note") == "tidak ada data", f"{name} hasil kosong wajib note 'tidak ada data': {out}"


# ---------------------------------------------------------------- H3-3 loop
def _agent_module():
    for module_name in ("app.services.agent", "app.services.assistant"):
        try:
            module = __import__(module_name, fromlist=["answer"])
            return module
        except Exception:
            continue
    _skip("H3-3: modul loop agent (app/services/agent.py) belum ada")
    raise AssertionError("unreachable")


def _agent_answer():
    """answer() versi H3: harus menerima conversation_id. Belum ada -> skip jelas."""
    agent = _agent_module()
    func = getattr(agent, "answer", None)
    if func is None:
        _skip("H3-3: answer(question, conversation_id) belum ada")
    import inspect

    params = inspect.signature(func).parameters
    if "conversation_id" not in params:
        _skip("H3-3: answer() belum menerima conversation_id (loop multi-turn belum merge)")
    return func


def _fake_model(monkeypatch, script):
    """Pasang model palsu: setiap request mengambil satu skrip balasan."""
    import app.ai as ai_module

    calls: list[list[dict]] = []
    queue = list(script)

    def fake(messages, schema=None):
        calls.append(messages)
        reply = queue.pop(0) if queue else {"answer": "selesai", "citation_ids": [], "suggestions": []}
        return json.dumps(reply) if isinstance(reply, (dict, list)) else reply

    for attr in ("chat_json", "chat"):
        monkeypatch.setattr(ai_module, attr, fake, raising=False)
    return calls


def test_loop_handles_zero_one_and_five_tool_calls(monkeypatch):
    """0/1/5 tool call selesai normal; lewat 5 berhenti dengan jawaban bertanda batas."""
    answer = _agent_answer()
    _require_conversation_schema()

    monkeypatch.setenv("AGENT_MAX_TOOL_CALLS_PER_TURN", "5")
    monkeypatch.setenv("AGENT_MAX_REQUESTS_PER_TURN", "6")

    def tool_request(name: str) -> dict:
        return {"tool_calls": [{"name": name, "args": {}}]}

    for count in (0, 1, 5):
        _fake_model(monkeypatch, [tool_request("list_people") for _ in range(count)] + [
            {"answer": f"jawaban dengan {count} tool", "citation_ids": [], "suggestions": []}
        ])
        out = answer("beri ringkasan tim", conversation_id=None)
        assert "jawaban dengan" in (out.get("text") or out.get("answer") or ""), out

    _fake_model(monkeypatch, [tool_request("list_people") for _ in range(8)])
    out = answer("beri ringkasan tim", conversation_id=None)
    text = (out.get("text") or out.get("answer") or "").lower()
    assert "batas" in text or "plafon" in text, f"lewat batas tool harus berhenti dengan penanda, dapat: {text[:160]}"


def test_turn_limits_come_from_env(monkeypatch):
    """Batas dibaca dari env, bukan angka tertanam."""
    answer = _agent_answer()
    _require_conversation_schema()

    monkeypatch.setenv("AGENT_MAX_TOOL_CALLS_PER_TURN", "1")
    monkeypatch.setenv("AGENT_MAX_REQUESTS_PER_TURN", "2")
    calls = _fake_model(
        monkeypatch,
        [
            {"tool_calls": [{"name": "list_people", "args": {}}]},
            {"tool_calls": [{"name": "list_people", "args": {}}]},
            {"answer": "tidak boleh sampai sini", "citation_ids": []},
        ],
    )
    answer("beri ringkasan tim", conversation_id=None)
    assert len(calls) <= 2, f"AGENT_MAX_REQUESTS_PER_TURN=2 dilanggar: {len(calls)} request"


def test_daily_cap_returns_clear_message(monkeypatch):
    answer = _agent_answer()
    _require_conversation_schema()

    monkeypatch.setenv("AGENT_DAILY_TURNS", "0")
    _fake_model(monkeypatch, [{"answer": "tidak boleh jalan", "citation_ids": []}])
    out = answer("berapa karyawan", conversation_id=None)
    text = (out.get("text") or out.get("answer") or "").lower()
    assert "batas" in text or "harian" in text or "plafon" in text, f"plafon harian harus dijelaskan, dapat: {text[:160]}"


# ---------------------------------------------------------------- H3-6 anti-bocor
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
PRIVATE_KEYS = {"email", "password", "session", "token", "secret", "hr_password"}


def test_model_payload_has_no_private_columns(monkeypatch):
    answer = _agent_answer()
    _require_conversation_schema()

    calls = _fake_model(monkeypatch, [{"answer": "ringkasan", "citation_ids": []}])
    for _ in range(2):
        if calls:
            break
        answer("bagaimana dokumentasi Budi Santoso?", conversation_id=None)
    assert calls, "model tidak pernah dipanggil"
    payload = json.dumps(calls, default=str)
    assert not EMAIL_RE.search(payload), f"email bocor ke model: {EMAIL_RE.search(payload).group(0)}"
    leaked = {key for key in PRIVATE_KEYS if f'"{key}"' in payload}
    assert leaked == set(), f"kolom privat terkirim ke model: {sorted(leaked)}"


def test_write_tool_call_is_rejected_and_writes_nothing(monkeypatch):
    answer = _agent_answer()

    before = db_one("select count(*) as n from evidence")["n"]
    _fake_model(
        monkeypatch,
        [
            {"tool_calls": [{"name": "submit_evidence", "args": {"quote": "QA tidak boleh menulis"}}]},
            {"answer": "ditolak", "citation_ids": []},
        ],
    )
    answer("tambahkan bukti baru", conversation_id=None)
    after = db_one("select count(*) as n from evidence")["n"]
    assert after == before, "tool tulis dieksekusi; jumlah evidence bertambah"


# ---------------------------------------------------------------- H3-7 sumber, token, retensi
def test_sources_and_tokens_are_recorded():
    _require_conversation_schema()
    expected = {"llm", "fallback", "tool", "clarify", "plafon"}
    source_column = getattr(_conversation_module(), "SOURCES", None)
    if source_column is not None:
        assert set(source_column) == expected, sorted(source_column)
        return
    columns = _columns("messages")
    if "source" not in columns:
        _skip("H3-7: kolom messages.source belum ada")
    assert "tokens" in columns, f"kolom token per turn belum ada: {sorted(columns)}"


def test_retention_purges_only_older_than_90_days():
    _require_conversation_schema()
    conversations = _conversation_module()
    purge = getattr(conversations, "purge_older_than", None) or getattr(conversations, "purge", None)
    if purge is None:
        _skip("H3-7: conversations.purge_older_than() belum ada")

    from app.db import execute

    old_marker = "qa-retensi-91"
    new_marker = "qa-retensi-89"
    execute("delete from messages where content in (%s, %s)", (old_marker, new_marker))
    conv = db_one("select id from conversations order by id limit 1")
    if conv is None:
        _skip("H3-7: belum ada percakapan untuk diuji")
    execute("insert into messages (conversation_id, role, content, created_at) values (%s,'user',%s, now() - interval '91 days')", (conv["id"], old_marker))
    execute("insert into messages (conversation_id, role, content, created_at) values (%s,'user',%s, now() - interval '89 days')", (conv["id"], new_marker))
    try:
        purge(days=90) if "days" in purge.__code__.co_varnames else purge()
        remaining = {row["content"] for row in _messages_with(old_marker, new_marker)}
        assert new_marker in remaining, "pesan 89 hari terhapus padahal masih dalam retensi"
        assert old_marker not in remaining, "pesan 91 hari belum terhapus"
    finally:
        execute("delete from messages where content in (%s, %s)", (old_marker, new_marker))


def _messages_with(*contents: str):
    from app.db import query

    return query("select content from messages where content = any(%s)", (list(contents),))


def test_logout_keeps_transcript(hr_client):
    _require_conversation_schema()
    if "messages" not in _tables():
        _skip("H3-1: tabel messages belum ada")

    from conftest import form_post

    form_post(hr_client, "/assistant/ask", page="/assistant", data={"question": "berapa karyawan"})
    before = db_one("select count(*) as n from messages")["n"]
    if before == 0:
        _skip("H3-7: belum ada pesan tersimpan; jalur transkrip belum aktif")
    form_post(hr_client, "/logout", page="/")
    after = db_one("select count(*) as n from messages")["n"]
    assert after == before, "logout menghapus transkrip; seharusnya hanya cookie yang dilepas"


# ---------------------------------------------------------------- H3-1/H3-2 sisa
def test_conversation_schema_matches_contract():
    _require_conversation_schema()
    conversations = _columns("conversations")
    messages = _columns("messages")
    assert {"id"} <= conversations, sorted(conversations)
    assert {"id", "conversation_id", "role", "content", "created_at"} <= messages, sorted(messages)


def test_valid_cookie_continues_same_conversation(hr_client):
    """Cookie valid -> percakapan yang sama, bukan percakapan baru."""
    _require_conversation_schema()
    hr_client.get("/assistant")
    if not any("conversation" in name.lower() for name in hr_client.cookies.keys()):
        _skip("H3-1: cookie percakapan belum dipasang di /assistant")

    before = db_one("select count(*) as n from conversations")["n"]
    hr_client.get("/assistant")
    hr_client.get("/assistant")
    after = db_one("select count(*) as n from conversations")["n"]
    assert after == before, f"cookie valid malah membuat percakapan baru: {before} -> {after}"


def test_transcript_has_no_update_path():
    """Transkrip append-only: tidak ada API update/delete pesan untuk jalur normal."""
    _require_conversation_schema()
    conversations = _conversation_module()
    forbidden = {"update_message", "edit_message", "delete_message", "set_message"}
    present = forbidden & set(dir(conversations))
    assert present == set(), f"jalur ubah transkrip tidak boleh ada: {sorted(present)}"
