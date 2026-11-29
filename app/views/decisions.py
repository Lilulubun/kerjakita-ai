"""Decision log (output 8): catat keputusan HR + tinjau usulan keputusan dari agen (lewat staging)."""
from __future__ import annotations

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from .. import csrf
from ..db import execute_returning
from ..services import repository
from ..templating import flash, templates
from .auth import hr_required

router = APIRouter()


def _int_or_none(value: str) -> int | None:
    return int(value) if (value or "").strip().isdigit() else None


@router.get("/decisions", response_class=HTMLResponse)
def decisions(request: Request):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    csrf.token(request)
    return templates.TemplateResponse(request, "decisions.html", {**repository.decisions_list(), "error": None})


@router.post("/decisions")
def create_decision(
    request: Request,
    title: str = Form(""),
    rationale: str = Form(""),
    person_id: str = Form(""),
    theme_id: str = Form(""),
    csrf_token: str = Form(""),
):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    csrf.check(request, csrf_token)
    title = title.strip()
    if not title:
        return templates.TemplateResponse(
            request, "decisions.html", {**repository.decisions_list(), "error": "Judul keputusan wajib diisi."}, status_code=400
        )
    actor = request.session.get("hr", "hr")
    row = execute_returning(
        "insert into decisions (person_id, theme_id, title, rationale, decided_by) values (%s,%s,%s,%s,%s) returning id",
        (_int_or_none(person_id), _int_or_none(theme_id), title, rationale.strip() or None, actor),
    )
    repository.log_audit(actor, "keputusan_dicatat", "decision", row["id"], {"title": title})
    flash(request, "Keputusan dicatat.")
    return RedirectResponse("/decisions", status_code=303)
