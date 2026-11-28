"""Cookie percakapan asisten: HMAC-SHA256(conversation_id, SESSION_SECRET) hex (H3-1)."""
from __future__ import annotations

import hashlib
import hmac

from .config import SESSION_SECRET

COOKIE = "kk_conversation"


def sign_conversation(conversation_id: str) -> str:
    mac = hmac.new(SESSION_SECRET().encode(), conversation_id.encode(), hashlib.sha256).hexdigest()
    return f"{conversation_id}.{mac}"


def read_conversation(value: str | None) -> str | None:
    """Kembalikan conversation_id bila signature valid, selain itu None."""
    if not value or "." not in value:
        return None
    conversation_id, _, mac = value.rpartition(".")
    if not conversation_id:
        return None
    expected = hmac.new(SESSION_SECRET().encode(), conversation_id.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(mac, expected):
        return None
    return conversation_id
