"""Route 9 layar baru mockup (tiket 14-24, PRD V4 §7-§9).

Dicapai lewat seksi dashboard, tampilan per orang, dan Daftar Karyawan — bukan
nav utama (tiket 12/20). Semua route butuh sesi HR. POST memakai CSRF seperti
imports.py. Template memakai token Astryx + SVG gambar-tangan.
"""
from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from .. import csrf
from ..services import programs, repository
from ..templating import flash, templates
from .auth import hr_required

router = APIRouter()

REPORT_KINDS = ("individual", "priority", "idp", "progress", "org")


def _parse_date(value: str | None) -> date | None:
    if not value or not value.strip():
        return None
    try:
        return date.fromisoformat(value.strip())
    except ValueError:
        return None


def _safe_next(value: str | None, default: str = "/plans") -> str:
    """Tujuan redirect hanya path internal ('/x'), bukan URL lain ('//evil', 'http://...', '/\\evil')."""
    value = (value or "").strip()
    if value.startswith("/") and not value.startswith(("//", "/\\")) and "\n" not in value and "\r" not in value:
        return value
    return default


def _int_or_none(value: str | None) -> int | None:
    try:
        return int(value) if value else None
    except ValueError:
        return None


# --- Layar 1: Detail Rencana Pengembangan ------------------------------------

@router.get("/employees/{person_id}/plan", response_class=HTMLResponse)
def person_plan(request: Request, person_id: int):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    csrf.token(request)
    data = repository.person_plan_detail(person_id)
    if data is None:
        return templates.TemplateResponse(request, "not_found.html", {"what": "karyawan"}, status_code=404)

    # kk_development_context
    from ..services.development import (
        build_recommendations,
        enrich_recommendations,
    )

    from ..services.development_review import load_reviews

    detail = repository.person_detail(person_id)

    profile = detail.get("profile") if detail else None

    recommendations = enrich_recommendations(
        profile,
        build_recommendations(
            profile,
            detail.get("evidence", []) if detail else []
        )
    )

    data["development_profile"] = profile
    data["development_recommendations"] = recommendations

    data["development_reviews"] = load_reviews(
        person_id,
        profile,
        recommendations
    )

    from ..services.idp_context import load_confirmations

    data["development_confirmations"] = load_confirmations(
        person_id,
        data.get("development_profile"),
        data.get("development_reviews", {})
    )

    return templates.TemplateResponse(request, "plan_detail.html", data)


@router.get("/programs/{program_id}", response_class=HTMLResponse)
def program_page(request: Request, program_id: int):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    data = repository.program_detail(program_id)
    if data is None:
        return templates.TemplateResponse(request, "not_found.html", {"what": "program"}, status_code=404)

    from ..services.idp_activities import (
        get_idp_context,
        suggest_activities
    )

    csrf.token(request)

    data["idp_context"] = get_idp_context(program_id)

    data["suggested_activities"] = suggest_activities(
        data["program"],
        data["idp_context"]
    )

    from ..db import query

    for activity in data.get("activities", []):

        records = query(
            """
            select detail from audit_log
            where entity_type = 'plan'
              and entity_id = %s
              and action = 'aktivitas_idp_disetujui'
            order by id desc limit 1
            """,
            (activity["id"],)
        )

        activity["expected_evidence"] = (
            records[0]["detail"].get("expected_evidence")
            if records else None
        )

    from ..services.idp_monitoring import monitoring_context

    data["idp_monitoring"] = monitoring_context(
        program_id,
        data.get("activities", [])
    )

    return templates.TemplateResponse(request, "program_detail.html", data)


@router.post("/programs")
def program_create(
    request: Request,
    title: str = Form(...),
    goal: str = Form(""),
    method: str = Form(""),
    starts_on: str = Form(""),
    ends_on: str = Form(""),
    success_indicator: str = Form(""),
    cycle_id: str = Form(""),
    participant_ids: list[int] = Form([]),
    next: str = Form("/plans"),
    csrf_token: str = Form(""),
):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    csrf.check(request, csrf_token)
    try:
        program_id = programs.create_program(
            request.session.get("hr", "hr"),
            title,
            goal or None,
            method or None,
            _parse_date(starts_on),
            _parse_date(ends_on),
            success_indicator or None,
            _int_or_none(cycle_id),
            participant_ids,
        )
    except ValueError as exc:
        # Kembali ke halaman asal form dengan pesan galat.
        if next.startswith("/employees/") and next.endswith("/plan"):
            try:
                pid = int(next.split("/")[2])
            except (IndexError, ValueError):
                pid = 0
            data = repository.person_plan_detail(pid) or {}
            return templates.TemplateResponse(
                request, "plan_detail.html", {**data, "error": str(exc)}, status_code=400
            )
        return templates.TemplateResponse(
            request, "plans.html", {**repository.monitoring(), "error": str(exc)}, status_code=400
        )
    flash(request, "Program pengembangan dibuat sebagai draf.")
    return RedirectResponse(f"/programs/{program_id}" if next == "detail" else _safe_next(next), status_code=303)


@router.post("/plans/{plan_id}/activity")
def plan_activity(
    request: Request,
    plan_id: int,
    activity_status: str = Form(...),
    note: str = Form(""),
    next: str = Form("/plans"),
    csrf_token: str = Form(""),
):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    csrf.check(request, csrf_token)
    try:
        programs.update_activity_status(
            request.session.get("hr", "hr"), plan_id, activity_status, note or None
        )
    except ValueError as exc:
        return templates.TemplateResponse(
            request, "not_found.html", {"what": f"rencana ({exc})"}, status_code=400
        )
    flash(request, "Status aktivitas disimpan.")
    return RedirectResponse(_safe_next(next), status_code=303)


# --- Layar 2: Riwayat Penilaian ----------------------------------------------

@router.get("/employees/{person_id}/history", response_class=HTMLResponse)
def person_history(request: Request, person_id: int):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    data = repository.person_history(person_id)
    if data is None:
        return templates.TemplateResponse(request, "not_found.html", {"what": "karyawan"}, status_code=404)
    return templates.TemplateResponse(request, "history.html", data)


# --- Layar 3: Pola Hasil Penilaian -------------------------------------------

@router.get("/reports/patterns", response_class=HTMLResponse)
def patterns(request: Request):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    return templates.TemplateResponse(request, "patterns.html", repository.org_patterns())


# --- Layar 4: Temuan Prioritas ------------------------------------------------


def kk_review_context():

    data = repository.review_queue()

    for item in data.get("people_items", []):

        item["profile_summary"] = (
            repository.priority_profile_summary(
                item["person_id"]
            )
        )

    return data


@router.get("/review", response_class=HTMLResponse)
def findings(request: Request):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    csrf.token(request)
    return templates.TemplateResponse(request, "review.html", kk_review_context())


@router.post("/review/{alert_id}/priority")
def finding_priority(
    request: Request,
    alert_id: int,
    impact: str = Form(""),
    readiness: str = Form(""),
    priority: str = Form(""),
    reason: str = Form(""),
    csrf_token: str = Form(""),
):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    csrf.check(request, csrf_token)
    try:
        programs.update_alert_priority(
            request.session.get("hr", "hr"),
            alert_id,
            impact or None,
            readiness or None,
            priority or None,
            reason or None,
        )
    except ValueError as exc:
        return templates.TemplateResponse(
            request, "review.html", {**kk_review_context(), "error": str(exc)}, status_code=400
        )
    flash(request, "Penilaian prioritas disimpan.")
    return RedirectResponse("/review", status_code=303)


# --- Layar 5: Monitoring Pengembangan -----------------------------------------

@router.get("/plans", response_class=HTMLResponse)
def monitoring(request: Request):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    csrf.token(request)
    return templates.TemplateResponse(request, "plans.html", repository.monitoring())


# --- Layar 6-7: Pusat Laporan -------------------------------------------------

@router.get("/reports", response_class=HTMLResponse)
def kk_report_center(request: Request):

    if not hr_required(request):
        return RedirectResponse(
            "/login", status_code=303
        )

    return templates.TemplateResponse(
        request,
        "report_center.html",
        {
            "people": repository.people_options()
        }
    )


@router.get("/reports/organization", response_class=HTMLResponse)
def reports(request: Request):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    return templates.TemplateResponse(request, "reports.html", repository.report_overview())


@router.get("/reports/outputs", response_class=HTMLResponse)
def report_outputs(request: Request):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    return templates.TemplateResponse(request, "report_outputs.html", repository.report_outputs())


# --- Layar 8: Dasar Hasil Analisis --------------------------------------------

@router.get("/reports/basis", response_class=HTMLResponse)
def analysis_basis(request: Request):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    return templates.TemplateResponse(request, "analysis_basis.html", {})


# --- Layar 9: Lampiran Rencana Pengembangan Tim --------------------------------

@router.get("/plans/team", response_class=HTMLResponse)
def team_plan(request: Request):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    return templates.TemplateResponse(request, "team_plan.html", repository.team_plan())


# --- Cetak laporan (Unduh Laporan tanpa dependensi PDF baru) --------------------

@router.get("/reports/print", response_class=HTMLResponse)
def report_print(request: Request, kind: str = "individual", person_id: int | None = None):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    if kind not in REPORT_KINDS:
        return templates.TemplateResponse(request, "not_found.html", {"what": "jenis laporan"}, status_code=404)
    from datetime import datetime
    from zoneinfo import ZoneInfo

    data: dict = {
        "kind": kind,
        "generated_at": datetime.now(
            ZoneInfo("Asia/Jakarta")
        ).date()
    }
    if kind == "individual":
        if person_id is None:
            return templates.TemplateResponse(request, "not_found.html", {"what": "karyawan"}, status_code=404)
        detail = repository.person_detail(person_id)
        if detail is None:
            return templates.TemplateResponse(request, "not_found.html", {"what": "karyawan"}, status_code=404)
        data["detail"] = detail
    elif kind == "priority":
        data["queue"] = repository.priority_report_data()
    elif kind == "idp":
        if person_id is None:
            return templates.TemplateResponse(request, "not_found.html", {"what": "karyawan"}, status_code=404)
        detail = repository.idp_report_data(person_id)
        if detail is None:
            return templates.TemplateResponse(request, "not_found.html", {"what": "karyawan"}, status_code=404)
        data["plan"] = detail
    elif kind == "progress":
        data["monitoring"] = repository.progress_report_data()
        if person_id is not None:
            data["history"] = repository.person_history(person_id)
    else:
        data["overview"] = repository.organization_report_data()
    return templates.TemplateResponse(request, "report_print.html", data)


# --- Alamat lama diarahkan ke alamat baru (tautan tersimpan tetap jalan) ---------------------------
for _old, _new in (("/patterns", "/reports/patterns"), ("/findings", "/review"), ("/monitoring", "/plans"), ("/team-plan", "/plans/team")):
    router.add_api_route(_old, (lambda target: (lambda: RedirectResponse(target, status_code=308)))(_new), methods=["GET"], include_in_schema=False)


@router.post("/employees/{person_id}/confirm-need")
def confirm_idp_need(
    request: Request,
    person_id: int,
    indicator: str = Form(...),
    review_id: int = Form(...),
    version: str = Form(...),
    status: str = Form(...),
    choice: str = Form(""),
    other_cause: str = Form(""),
    note: str = Form(""),
    csrf_token: str = Form("")
):

    if not hr_required(request):
        return RedirectResponse(
            "/login", status_code=303
        )

    csrf.check(request, csrf_token)

    from ..services.idp_context import confirm_need

    url = f"/employees/{person_id}/plan"

    try:

        confirm_need(
            person_id,
            request.session["hr"],
            indicator,
            review_id,
            version,
            status,
            choice,
            other_cause,
            note
        )

    except ValueError as exc:

        flash(request, str(exc), "error")

        return RedirectResponse(url, status_code=303)

    flash(request, "Hasil klarifikasi tersimpan.")

    return RedirectResponse(url, status_code=303)


@router.post("/employees/{person_id}/idp-draft")
def create_contextual_idp(
    request: Request,
    person_id: int,
    indicator: str = Form(...),
    confirmation_id: int = Form(...),
    title: str = Form(...),
    goal: str = Form(...),
    method: str = Form(...),
    baseline: str = Form(...),
    target: str = Form(...),
    measure: str = Form(...),
    support: str = Form(...),
    owner: str = Form(...),
    starts_on: str = Form(...),
    ends_on: str = Form(...),
    cycle_id: int = Form(...),
    csrf_token: str = Form("")
):

    if not hr_required(request):
        return RedirectResponse(
            "/login", status_code=303
        )

    csrf.check(request, csrf_token)

    from ..services.idp_context import create_idp_draft

    try:

        pid = create_idp_draft(
            person_id,
            request.session["hr"],
            indicator,
            confirmation_id,
            title, goal, method,
            baseline, target, measure,
            support, owner,
            starts_on, ends_on, cycle_id
        )

    except ValueError as exc:

        flash(request, str(exc), "error")

        return RedirectResponse(
            f"/employees/{person_id}/plan",
            status_code=303
        )

    flash(
        request,
        "Draf program pengembangan berhasil dibuat."
    )

    return RedirectResponse(
        f"/programs/{pid}",
        status_code=303
    )


@router.post("/programs/{program_id}/approve-idp")
def approve_idp_program(
    request: Request,
    program_id: int,
    items: list[str] = Form(...),
    due_dates: list[str] = Form(...),
    expected_evidence: list[str] = Form(...),
    approval_note: str = Form(""),
    csrf_token: str = Form("")
):

    if not hr_required(request):
        return RedirectResponse(
            "/login", status_code=303
        )

    csrf.check(request, csrf_token)

    from ..services.idp_activities import approve_activities

    try:

        approve_activities(
            program_id,
            request.session["hr"],
            items,
            due_dates,
            expected_evidence,
            approval_note
        )

    except ValueError as exc:

        flash(request, str(exc), "error")

        return RedirectResponse(
            f"/programs/{program_id}",
            status_code=303
        )

    flash(
        request,
        "Program dan aktivitas pengembangan disetujui."
    )

    return RedirectResponse(
        f"/programs/{program_id}",
        status_code=303
    )


@router.post("/programs/{program_id}/evaluate-idp")
def evaluate_idp_program(
    request: Request,
    program_id: int,
    passed: int = Form(...),
    measured: int = Form(...),
    measured_on: str = Form(...),
    note: str = Form(""),
    csrf_token: str = Form("")
):

    if not hr_required(request):
        return RedirectResponse(
            "/login", status_code=303
        )

    csrf.check(request, csrf_token)

    from ..services.idp_monitoring import save_evaluation

    url = f"/programs/{program_id}"

    try:

        save_evaluation(
            program_id,
            request.session["hr"],
            passed,
            measured,
            measured_on,
            note
        )

    except ValueError as exc:

        flash(request, str(exc), "error")

        return RedirectResponse(url, status_code=303)

    flash(
        request,
        "Hasil evaluasi pengembangan tersimpan."
    )

    return RedirectResponse(url, status_code=303)


@router.get("/monitoring-center", response_class=HTMLResponse)
def monitoring_center(request: Request):

    if not hr_required(request):
        return RedirectResponse(
            "/login", status_code=303
        )

    from ..services.idp_activities import get_idp_context

    data = repository.monitoring()

    cards = []

    for pr in data.get("programs", []):

        detail = repository.program_detail(pr["id"])

        if not detail:
            continue

        acts = detail.get("activities", [])

        valid = [
            a for a in acts
            if a["activity_status"] != "dibatalkan"
        ]

        verified = sum(
            1 for a in valid
            if a["activity_status"]
            == "selesai terverifikasi"
        )

        cards.append({
            **detail,
            "idp_context": get_idp_context(pr["id"]),
            "total": len(valid),
            "verified": verified
        })


    # kk_monitor_person_filter

    selected = request.query_params.get("person_id")

    if selected:

        cards = [
            c for c in cards
            if any(
                str(p["id"]) == selected
                for p in c.get("participants", [])
            )
        ]

    data["selected_person"] = selected

    data["cards"] = cards

    return templates.TemplateResponse(
        request,
        "monitoring_center.html",
        data
    )
