from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from ..services import repository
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
    return templates.TemplateResponse(request, "person.html", detail)


@router.get("/employees/{person_id}/graph", response_class=HTMLResponse)
def person_graph(request: Request, person_id: int):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    return templates.TemplateResponse(request, "partials/graph.svg.html", repository.evidence_graph(person_id))
