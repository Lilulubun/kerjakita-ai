import os

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from ..templating import templates

router = APIRouter()

COOKIE = "kerjakita_hr"


@router.get("/login", response_class=HTMLResponse)
def login_form(request: Request):
    return templates.TemplateResponse(request, "login.html", {"error": None})


@router.post("/login")
def login(request: Request, email: str = Form(...), password: str = Form(...)):
    if email == os.environ.get("HR_EMAIL", "hr@kerjakita.local") and password == os.environ.get("HR_PASSWORD", "kerjakita-demo"):
        request.session["hr"] = email
        return RedirectResponse("/", status_code=303)
    return templates.TemplateResponse(request, "login.html", {"error": "Email atau kata sandi salah."}, status_code=401)


@router.post("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/login", status_code=303)


def hr_required(request: Request) -> bool:
    return bool(request.session.get("hr"))
