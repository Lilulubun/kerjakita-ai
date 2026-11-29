from fastapi import APIRouter, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from .. import csrf
from ..services import repository
from ..templating import templates
from .auth import hr_required

router = APIRouter()


@router.get("/imports", response_class=HTMLResponse)
def index(request: Request):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    return templates.TemplateResponse(request, "imports.html", {"imports": repository.imports_list()})


@router.get("/imports/template")
def download_template(request: Request):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    from ..services.imports import build_template

    return Response(
        build_template(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="template-penilaian-360.xlsx"'},
    )


@router.post("/imports")
async def upload(request: Request, file: UploadFile = File(...), csrf_token: str = Form("")):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    csrf.check(request, csrf_token)
    from ..services.imports import stage_upload

    try:
        import_id = stage_upload(file.filename or "upload.xlsx", await file.read(), request.session.get("hr", "hr"))
    except ValueError as exc:
        return templates.TemplateResponse(
            request,
            "imports.html",
            {"imports": repository.imports_list(), "error": str(exc)},
            status_code=400,
        )
    return RedirectResponse(f"/imports/{import_id}", status_code=303)


@router.get("/imports/{import_id}", response_class=HTMLResponse)
def detail(request: Request, import_id: int):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    data = repository.import_detail(import_id)
    if data is None:
        return templates.TemplateResponse(request, "not_found.html", {"what": "impor"}, status_code=404)
    return templates.TemplateResponse(request, "import_detail.html", data)


@router.post("/imports/{import_id}/approve")
def approve(request: Request, import_id: int, csrf_token: str = Form("")):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    csrf.check(request, csrf_token)
    from ..services.imports import review

    try:
        review(import_id, approve=True, reviewer=request.session.get("hr", "hr"))
    except ValueError as exc:
        return templates.TemplateResponse(
            request, "import_detail.html", {**repository.import_detail(import_id), "error": str(exc)}, status_code=400
        )
    return RedirectResponse(f"/imports/{import_id}", status_code=303)


@router.post("/imports/{import_id}/reject")
def reject(request: Request, import_id: int, csrf_token: str = Form("")):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    csrf.check(request, csrf_token)
    from ..services.imports import review

    try:
        review(import_id, approve=False, reviewer=request.session.get("hr", "hr"))
    except ValueError as exc:
        return templates.TemplateResponse(
            request, "import_detail.html", {**repository.import_detail(import_id), "error": str(exc)}, status_code=400
        )
    return RedirectResponse(f"/imports/{import_id}", status_code=303)
