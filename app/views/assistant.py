from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from .. import csrf
from ..templating import templates
from .auth import hr_required

router = APIRouter()


@router.get("/assistant", response_class=HTMLResponse)
def index(request: Request):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    return templates.TemplateResponse(request, "assistant.html", {"answer": None, "question": ""})


@router.post("/assistant/ask", response_class=HTMLResponse)
def ask(request: Request, question: str = Form(...), csrf_token: str = Form("")):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    csrf.check(request, csrf_token)
    from ..services.assistant import answer

    result = answer(question)
    return templates.TemplateResponse(request, "partials/answer.html", {"answer": result, "question": question})
