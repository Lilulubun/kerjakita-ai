from fastapi import APIRouter, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse

from ..services import repository
from ..services.development import (
    build_recommendations,
    enrich_recommendations,
)
from ..templating import templates
from .auth import hr_required

router = APIRouter()


@router.get("/employees", response_class=HTMLResponse)
def employees(request: Request):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    return templates.TemplateResponse(request, "employees.html", {"people": repository.employees()})


@router.get("/employees/{person_id}", response_class=HTMLResponse)
def person(request: Request, person_id: int):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    detail = repository.person_detail(person_id)
    if detail is None:
        return templates.TemplateResponse(request, "not_found.html", {"what": "karyawan"}, status_code=404)
    detail["development_recommendations"] = build_recommendations(
        detail.get("profile"),
        detail.get("evidence", [])
    )
    detail["development_recommendations"] = enrich_recommendations(
        detail.get("profile"),
        detail["development_recommendations"]
    )
    from .. import csrf
    from ..services.development_review import load_reviews

    csrf.token(request)

    detail["development_reviews"] = load_reviews(
        person_id,
        detail.get("profile"),
        detail.get("development_recommendations", {})
    )

    return templates.TemplateResponse(request, "person.html", detail)


@router.get("/employees/{person_id}/graph", response_class=HTMLResponse)
def person_graph(request: Request, person_id: int):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    return templates.TemplateResponse(request, "partials/graph.svg.html", repository.evidence_graph(person_id))


@router.post(
    "/employees/{person_id}/analyze-evidence",
    response_class=HTMLResponse
)
def analyze_person_evidence(
    request: Request,
    person_id: int,
    indicator: str = Form(...),
    csrf_token: str = Form("")
):

    if not hr_required(request):
        return RedirectResponse(
            "/login", status_code=303
        )

    from .. import csrf

    csrf.check(request, csrf_token)

    from ..services.evidence_analysis import (
        analyze_indicator
    )

    detail = repository.person_detail(person_id)

    if detail is None:
        return HTMLResponse(
            "Karyawan tidak ditemukan.",
            status_code=404
        )

    result = analyze_indicator(
        detail.get("profile"),
        indicator,
        detail.get("evidence", [])
    )

    return templates.TemplateResponse(
        request,
        "partials/evidence_analysis.html",
        {
            "result": result,
            "indicator": indicator
        }
    )


@router.post("/employees/{person_id}/review-development")
def review_development(
    request: Request,
    person_id: int,
    indicator: str = Form(...),
    decision: str = Form(...),
    note: str = Form(""),
    revision: str = Form(""),
    version: str = Form(""),
    csrf_token: str = Form("")
):

    if not hr_required(request):
        return RedirectResponse(
            "/login", status_code=303
        )

    from .. import csrf
    from ..templating import flash
    from ..services.development_review import (
        recommendation_snapshot,
        fingerprint,
        save_review
    )

    csrf.check(request, csrf_token)

    detail = repository.person_detail(person_id)

    if detail is None:
        return HTMLResponse(
            "Karyawan tidak ditemukan.",
            status_code=404
        )

    profile = detail.get("profile")

    recommendations = enrich_recommendations(
        profile,
        build_recommendations(
            profile,
            detail.get("evidence", [])
        )
    )

    rec = recommendations.get(indicator)

    url = (
        f"/employees/{person_id}"
        "#area-pengembangan"
    )

    if not profile or not rec:

        flash(
            request,
            "Rekomendasi tidak tersedia.",
            "error"
        )

        return RedirectResponse(url, status_code=303)

    try:

        snapshot = recommendation_snapshot(
            profile, indicator, rec
        )

        if version != fingerprint(snapshot):
            raise ValueError(
                "Data rekomendasi telah berubah. "
                "Silakan tinjau ulang."
            )

        save_review(
            person_id=person_id,
            actor=request.session["hr"],
            snapshot=snapshot,
            decision=decision,
            note=note,
            revision=revision
        )

    except ValueError as exc:

        flash(request, str(exc), "error")

        return RedirectResponse(url, status_code=303)

    flash(
        request,
        "Keputusan peninjauan berhasil disimpan."
    )

    return RedirectResponse(url, status_code=303)
