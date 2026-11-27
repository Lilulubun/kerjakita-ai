"""Regresi yang sudah terbukti di review dua sumbu: tes mengunci perbaikan.

xfail(strict=True): selama bug ada hasilnya xfail (suite tetap hijau). Setelah
diperbaiki tes jadi XPASS yang gagal -> hapus penanda xfail saat itu.
"""

from __future__ import annotations

import pytest


@pytest.mark.xfail(strict=True, reason="K4: analyze() menambah alert tiap run (tidak idempoten)")
def test_analyze_keeps_alerts_stable(seeded):
    from app.db import one
    from app.services.analyze import analyze

    analyze()
    before = one("select count(*) as n from alerts")["n"]
    analyze()
    assert one("select count(*) as n from alerts")["n"] == before


@pytest.mark.xfail(strict=True, reason="K4: answer() pakai seluruh kalimat sebagai satu LIKE, kalimat wajar 0 kutipan")
def test_assistant_answers_natural_question(seeded, ids):
    from app.db import one
    from app.services.assistant import answer

    name = one("select name from people where id = %s", (ids["person"],))["name"]
    result = answer(f"bagaimana dokumentasi {name}?")
    assert result["citations"], "pertanyaan wajar harus dapat kutipan dari graph"
    assert all(c["quote"] and c["assessor_role"] for c in result["citations"])
