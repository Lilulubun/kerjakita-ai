from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from ..services import repository
from ..templating import templates
from .auth import hr_required

router = APIRouter()


@router.get("/evidence", response_class=HTMLResponse)
def evidence(request: Request, person_id: int | None = None, theme_id: int | None = None):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    return templates.TemplateResponse(
        request,
        "evidence.html",
        {"evidence": repository.evidence_list(person_id, theme_id), "person_id": person_id, "theme_id": theme_id},
    )
