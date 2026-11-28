"""CSRF token helpers for HR form posts (stdlib only)."""
from __future__ import annotations

import secrets

from fastapi import HTTPException, Request


def token(request: Request) -> str:
    return request.session.setdefault("csrf", secrets.token_urlsafe(32))


def check(request: Request, supplied: str) -> None:
    expected = request.session.get("csrf", "")
    if not expected or not secrets.compare_digest(str(supplied), expected):
        raise HTTPException(status_code=403, detail="csrf token tidak valid")

