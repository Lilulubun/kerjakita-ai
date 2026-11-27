"""Regresi yang sudah diperbaiki: mengunci M1 (alert idempoten) dan M2 (asisten token).

Dulu xfail(strict=True) saat bug masih ada; sekarang assert biasa supaya bug
yang muncul kembali langsung menggagalkan suite.
"""

from __future__ import annotations


def test_analyze_keeps_alerts_stable(seeded, monkeypatch):
    """Jalur fallback (tanpa AI) harus idempoten.

    Jalur AI tidak dikunci di sini: label tema dari model berbeda tiap panggilan
    sehingga jumlah tema/alert tetap bertambah (lihat QA-REPORT R1).
    """
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    from app.db import one
    from app.services.analyze import analyze

    analyze()
    before = one("select count(*) as n from alerts")["n"]
    result = analyze()
    assert result["source"] in ("fallback", "fallback-empty")
    assert one("select count(*) as n from alerts")["n"] == before


def test_assistant_answers_natural_question(seeded, ids):
    from app.db import one
    from app.services.assistant import answer

    name = one("select name from people where id = %s", (ids["person"],))["name"]
    result = answer(f"bagaimana dokumentasi {name}?")
    assert result["citations"], "pertanyaan wajar harus dapat kutipan dari graph"
    assert all(c["quote"] and c["assessor_role"] for c in result["citations"])
