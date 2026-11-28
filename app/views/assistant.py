from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from .. import csrf
from ..conversations import COOKIE, read_conversation, sign_conversation
from ..services import conversations
from ..templating import templates
from .auth import hr_required

router = APIRouter()


def _conversation_id(request: Request) -> str | None:
    """Cookie sah hanya dipakai bila transkripnya milik sesi HR aktif (M25)."""
    conversation_id = read_conversation(request.cookies.get(COOKIE))
    if not conversation_id:
        return None
    conversation = conversations.get_conversation(conversation_id)
    if conversation is None or conversation["user_email"] != request.session.get("hr"):
        return None
    return conversation_id


@router.get("/assistant", response_class=HTMLResponse)
def index(request: Request):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    conversation_id = _conversation_id(request)
    messages = conversations.list_messages(conversation_id) if conversation_id else []
    return templates.TemplateResponse(
        request, "assistant.html", {"answer": None, "question": "", "messages": messages}
    )


@router.post("/assistant/ask", response_class=HTMLResponse)
def ask(request: Request, question: str = Form(...), csrf_token: str = Form("")):
    if not hr_required(request):
        return RedirectResponse("/login", status_code=303)
    csrf.check(request, csrf_token)
    from ..services.assistant import answer

    conversation_id = _conversation_id(request)
    if not conversation_id or conversations.get_conversation(conversation_id) is None:
        conversation_id = conversations.create_conversation(request.session.get("hr", ""))

    result = answer(question, conversation_id=conversation_id)

    response = templates.TemplateResponse(
        request, "partials/answer.html", {"answer": result, "question": question}
    )
    response.set_cookie(COOKIE, sign_conversation(conversation_id), httponly=True, samesite="lax")
    return response
