"""Regresi yang sudah diperbaiki: mengunci M1 (alert idempoten) dan M2 (asisten token).

Dulu xfail(strict=True) saat bug masih ada; sekarang assert biasa supaya bug
yang muncul kembali langsung menggagalkan suite.
"""

from __future__ import annotations


def test_assistant_answers_natural_question(seeded, ids):
    from app.db import one
    from app.services.assistant import answer

    name = one("select name from people where id = %s", (ids["person"],))["name"]
    result = answer(f"bagaimana dokumentasi {name}?")
    assert result["citations"], "pertanyaan wajar harus dapat kutipan dari graph"
    assert all(c["quote"] and c["assessor_role"] for c in result["citations"])
