"""Tests for the import pipeline: parse, approve idempotency, reject."""
from __future__ import annotations

import io

import openpyxl
import pytest

from app.db import one, query
from app.services import imports as imp


def _rows_count(table: str) -> int:
    return one(f"select count(*) as n from {table}")["n"]


def _make_xlsx(rows: list[tuple]) -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["nama", "jabatan", "periode", "peran_penilai", "feedback", "rating_Kualitas kode"])
    for row in rows:
        ws.append(row)
    bio = io.BytesIO()
    wb.save(bio)
    return bio.getvalue()


def test_stage_upload_rejects_non_xlsx():
    with pytest.raises(ValueError, match="xlsx"):
        imp.stage_upload("data.csv", b"a,b,c", "hr")


def test_stage_upload_rejects_missing_core_column():
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["nama", "jabatan", "periode"])
    ws.append(["Andi Pratama", "Backend Engineer", "2026-H2"])
    bio = io.BytesIO()
    wb.save(bio)
    with pytest.raises(ValueError, match="Kolom inti"):
        imp.stage_upload("broken.xlsx", bio.getvalue(), "hr")


def test_stage_upload_parse_flexible(tmp_path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["nama", "jabatan", "periode", "peran_penilai", "feedback", "rating_Kualitas kode", "KPI lain"])
    ws.append(["Andi Pratama", "Backend Engineer", "2026-H2", "manager", "RFC rutin.", 4, "nilai-kpi"])
    bio = io.BytesIO()
    wb.save(bio)

    import_id = imp.stage_upload("upload.xlsx", bio.getvalue(), "hr")
    head = one("select * from imports where id = %s", (import_id,))
    assert head["status"] == "staging"
    assert head["row_count"] == 1
    assert "KPI lain" in head["mapping"]["extra_columns"]
    rows = query("select payload from import_rows where import_id = %s", (import_id,))
    assert rows[0]["payload"]["nama"] == "Andi Pratama"
    assert rows[0]["payload"]["ratings"]["Kualitas kode"] == 4.0
    assert rows[0]["payload"]["extras"]["KPI lain"] == "nilai-kpi"


def test_review_approve_moves_rows_into_graph(tmp_path):
    data = _make_xlsx([
        ("Andi Pratama", "Backend Engineer", "2026-H2", "manager", "Review PR jadi cepat.", 4),
    ])
    import_id = imp.stage_upload("upload.xlsx", data, "hr")
    before = _rows_count("assessments")
    status = imp.review(import_id, approve=True, reviewer="hr")
    assert status == "approved"
    after = _rows_count("assessments")
    assert after >= before
    head = one("select status from imports where id = %s", (import_id,))
    assert head["status"] == "approved"
    row_status = one("select status from import_rows where import_id = %s limit 1", (import_id,))
    assert row_status["status"] == "accepted"


def test_review_approve_is_idempotent():
    data = _make_xlsx([
        ("Budi Santoso", "Backend Engineer", "2026-H2", "peer", "Catatan keputusan rapi.", 4),
    ])
    import_id = imp.stage_upload("upload.xlsx", data, "hr")
    imp.review(import_id, approve=True, reviewer="hr")
    count_after_first = _rows_count("evidence")
    assert imp.review(import_id, approve=True, reviewer="hr") == "approved"
    assert _rows_count("evidence") == count_after_first


def test_review_reject_does_not_touch_graph():
    data = _make_xlsx([
        ("Andi Pratama", "Backend Engineer", "2026-H2", "self", "Menunda dokumentasi.", 3),
    ])
    import_id = imp.stage_upload("upload.xlsx", data, "hr")
    before_a = _rows_count("assessments")
    before_e = _rows_count("evidence")
    status = imp.review(import_id, approve=False, reviewer="hr")
    assert status == "rejected"
    assert _rows_count("assessments") == before_a
    assert _rows_count("evidence") == before_e
    head = one("select status from imports where id = %s", (import_id,))
    assert head["status"] == "rejected"

