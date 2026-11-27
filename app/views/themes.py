from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from ..services import repository
from ..templating import templates
from .auth import hr_required

router = APIRouter()


@router.get("/themes/{theme_id}", response_class=HTMLResponse)
def theme(request: Request, theme_id: int):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    detail = repository.theme_detail(theme_id)
    if detail is None:
        return templates.TemplateResponse(request, "not_found.html", {"what": "tema"}, status_code=404)
    return templates.TemplateResponse(request, "theme.html", detail)
