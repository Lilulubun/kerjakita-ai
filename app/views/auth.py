import os

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from .. import csrf
from ..ratelimit import check as throttle_check
from ..ratelimit import fail as throttle_fail
from ..ratelimit import reset as throttle_reset
from ..templating import templates

router = APIRouter()

COOKIE = "kerjakita_hr"


@router.get("/login", response_class=HTMLResponse)
def login_form(request: Request):
    csrf.token(request)
    return templates.TemplateResponse(request, "login.html", {"error": None})


@router.post("/login")
def login(request: Request, email: str = Form(...), password: str = Form(...), csrf_token: str = Form("")):
    csrf.check(request, csrf_token)
    forwarded = (request.headers.get("x-forwarded-for") or "").split(",")[0].strip()
    key = forwarded or (request.client.host if request.client else "")
    try:
        throttle_check(key)
    except RuntimeError as exc:
        return templates.TemplateResponse(
            request, "login.html", {"error": str(exc)}, status_code=429, headers={"Retry-After": "60"}
        )
    if email == os.environ.get("HR_EMAIL", "hr@kerjakita.local") and password == os.environ.get("HR_PASSWORD", "kerjakita-demo"):
        throttle_reset(key)
        request.session["hr"] = email
        return RedirectResponse("/", status_code=303)
    throttle_fail(key)
    return templates.TemplateResponse(request, "login.html", {"error": "Email atau kata sandi salah."}, status_code=401)


@router.post("/logout")
def logout(request: Request, csrf_token: str = Form("")):
    csrf.check(request, csrf_token)
    request.session.clear()
    return RedirectResponse("/login", status_code=303)


def hr_required(request: Request) -> bool:
    return bool(request.session.get("hr"))

