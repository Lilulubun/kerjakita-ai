"""Setup jabatan + standar (target) + skala indikator. Dipakai HR untuk melengkapi/mengoreksi hasil impor."""
from __future__ import annotations

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from .. import csrf
from ..db import connect, query
from ..services import repository
from ..templating import flash, templates
from .auth import hr_required

router = APIRouter()


def _page(request: Request, error: str | None = None, status_code: int = 200):
    csrf.token(request)
    roles = query("select id, name from roles order by name")
    indicators = query(
        "select id, role_id, name, target, scale_min, scale_max, direction from indicators order by role_id, id"
    )
    counts = {r["role_id"]: r["n"] for r in query("select role_id, count(*) as n from people group by role_id")}
    for role in roles:
        role["indicators"] = [i for i in indicators if i["role_id"] == role["id"]]
        role["people"] = counts.get(role["id"], 0)
    return templates.TemplateResponse(request, "setup.html", {"roles": roles, "error": error}, status_code=status_code)



def _num(value: str) -> float | None:

    import math

    value = (value or "").strip().replace(",", ".")

    if not value:
        return None

    number = float(value)

    if not math.isfinite(number):
        raise ValueError("Angka harus terbatas.")

    return number


@router.get("/setup", response_class=HTMLResponse)
def setup(request: Request):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    return _page(request)


@router.post("/setup/roles")
def create_role(request: Request, name: str = Form(...), csrf_token: str = Form("")):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    csrf.check(request, csrf_token)
    name = name.strip()
    if not name:
        return _page(request, "Nama jabatan wajib diisi.", 400)
    with connect() as conn:
        if conn.execute("select 1 from roles where lower(name) = lower(%s)", (name,)).fetchone():
            return _page(request, f"Jabatan {name!r} sudah ada.", 400)
        conn.execute("insert into roles (name) values (%s)", (name,))
        conn.commit()
    repository.log_audit(request.session.get("hr", "hr"), "jabatan_dibuat", "role", None, {"name": name})
    flash(request, f"Jabatan {name} ditambahkan.")
    return RedirectResponse("/setup", status_code=303)


@router.post("/setup/indicators")
def save_indicator(
    request: Request,
    indicator_id: str = Form(""),
    role_id: str = Form(""),
    name: str = Form(""),
    target: str = Form(""),
    scale_min: str = Form("1"),
    scale_max: str = Form("5"),
    direction: str = Form("up"),
    csrf_token: str = Form(""),
):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    csrf.check(request, csrf_token)
    try:
        lo, hi, tgt = _num(scale_min), _num(scale_max), _num(target)
    except ValueError:
        return _page(request, "Angka tidak valid pada target/skala.", 400)
    if lo is None or hi is None or lo >= hi:
        return _page(request, "Skala tidak valid: minimum harus lebih kecil dari maksimum.", 400)
    if tgt is not None and not (lo <= tgt <= hi):
        return _page(request, f"Target {tgt:g} di luar skala {lo:g}-{hi:g}.", 400)
    if direction not in ("up", "down"):
        return _page(request, "Arah indikator tidak valid.", 400)
    actor = request.session.get("hr", "hr")
    with connect() as conn:
        if indicator_id:
            row = conn.execute(
                "update indicators set target=%s, scale_min=%s, scale_max=%s, direction=%s where id=%s returning id",
                (tgt, lo, hi, direction, int(indicator_id)),
            ).fetchone()
            if row is None:
                return _page(request, "Indikator tidak ditemukan.", 404)
            entity = int(indicator_id)
        else:
            name = name.strip()
            if not name or not role_id:
                return _page(request, "Nama indikator dan jabatan wajib diisi.", 400)
            if conn.execute("select 1 from indicators where role_id=%s and lower(name)=lower(%s)", (int(role_id), name)).fetchone():
                return _page(request, f"Indikator {name!r} sudah ada di jabatan itu.", 400)
            entity = conn.execute(
                "insert into indicators (role_id, name, target, scale_min, scale_max, direction) values (%s,%s,%s,%s,%s,%s) returning id",
                (int(role_id), name, tgt, lo, hi, direction),
            ).fetchone()[0]
        conn.commit()
    repository.log_audit(actor, "indikator_disimpan", "indicator", entity, {"target": tgt, "skala": [lo, hi], "arah": direction})
    flash(request, "Standar dan skala disimpan.")
    return RedirectResponse("/setup", status_code=303)
