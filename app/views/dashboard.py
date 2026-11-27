from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from ..services import repository
from ..templating import templates
from .auth import hr_required

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    return templates.TemplateResponse(request, "dashboard.html", repository.dashboard())
