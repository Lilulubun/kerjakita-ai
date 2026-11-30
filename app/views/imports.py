from fastapi import APIRouter, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from .. import csrf
from ..services import repository
from ..templating import flash, templates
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
        headers={"Content-Disposition": 'attachment; filename="template-penilaian-kinerja.xlsx"'},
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


def _detail(import_id: int) -> dict | None:
    from ..services.imports import preview

    data = repository.import_detail(import_id)
    if data is None:
        return None
    data["plan"] = preview(import_id)
    data["fields"] = FIELD_CHOICES
    return data


FIELD_CHOICES = [
    ("nama", "Nama karyawan"), ("jabatan", "Jabatan"), ("periode", "Periode"),
    ("peran_penilai", "Peran penilai"), ("feedback", "Umpan balik tertulis"),
    ("indicator", "Indikator (angka)"), ("extra", "Info tambahan"), ("ignore", "Abaikan"),
]


@router.get("/imports/{import_id}", response_class=HTMLResponse)
def detail(request: Request, import_id: int):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    data = _detail(import_id)
    if data is None:
        return templates.TemplateResponse(request, "not_found.html", {"what": "impor"}, status_code=404)
    csrf.token(request)
    return templates.TemplateResponse(request, "import_detail.html", data)


@router.post("/imports/{import_id}/approve")
def approve(request: Request, import_id: int, csrf_token: str = Form("")):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    csrf.check(request, csrf_token)
    from ..services.imports import review

    try:
        review(import_id, approve=True, reviewer=request.session.get("hr", "hr"))
        flash(request, "Hasil penilaian kinerja disetujui dan masuk ke analisis.")
    except ValueError as exc:
        return templates.TemplateResponse(
            request, "import_detail.html", {**_detail(import_id), "error": str(exc)}, status_code=400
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
        flash(request, "Unggahan ditolak. Data tidak dimasukkan.")
    except ValueError as exc:
        return templates.TemplateResponse(
            request, "import_detail.html", {**_detail(import_id), "error": str(exc)}, status_code=400
        )
    return RedirectResponse(f"/imports/{import_id}", status_code=303)


def _float(value: str | None) -> float | None:
    value = (value or "").strip().replace(",", ".")
    if not value:
        return None
    return float(value)


@router.post("/imports/{import_id}/mapping")
async def mapping(request: Request, import_id: int):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    form = await request.form()
    csrf.check(request, str(form.get("csrf_token", "")))
    from ..services.imports import remap

    columns = {int(k[4:]): str(v) for k, v in form.items() if k.startswith("col_") and k[4:].isdigit()}
    indicators: dict[str, dict] = {}
    for key, value in form.items():
        for prefix, field in (("tgt_", "target"), ("min_", "scale_min"), ("max_", "scale_max")):
            if key.startswith(prefix):
                try:
                    number = _float(str(value))
                except ValueError:
                    return templates.TemplateResponse(
                        request, "import_detail.html", {**_detail(import_id), "error": f"Angka tidak valid: {value!r}"}, status_code=400
                    )
                if field != "target" and number is None:
                    continue
                indicators.setdefault(key[len(prefix):], {})[field] = number
    try:
        remap(import_id, columns, indicators)
        flash(request, "Pemetaan kolom diterapkan.")
    except ValueError as exc:
        return templates.TemplateResponse(request, "import_detail.html", {**_detail(import_id), "error": str(exc)}, status_code=400)
    return RedirectResponse(f"/imports/{import_id}", status_code=303)
