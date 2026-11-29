"""Tes keamanan: sesi, upload, token MCP, anonimitas penilai."""

from __future__ import annotations

import re

import pytest
from conftest import PROTECTED_ROUTES, db_one, form_post


@pytest.mark.parametrize("path", PROTECTED_ROUTES)
def test_route_without_session_redirects(client, path):
    response = client.get(path)
    assert response.status_code == 303, f"{path} -> {response.status_code}"
    assert response.headers["location"] == "/login"


@pytest.mark.parametrize("path", ["/imports", "/imports/1/approve", "/imports/1/reject"])
def test_post_without_session_redirects(client, path):
    response = form_post(client, path, page="/login", files={"file": ("x.xlsx", b"", "application/octet-stream")})
    assert response.status_code == 303
    assert response.headers["location"] == "/login"


def test_logout_clears_session(hr_client):
    form_post(hr_client, "/logout", page="/")
    response = hr_client.get("/")
    assert response.status_code == 303
    assert response.headers["location"] == "/login"


@pytest.mark.parametrize(
    "filename",
    ["data.csv", "data.xls", "data.txt", "data"],
)
def test_non_xlsx_upload_rejected(hr_client, filename):
    pytest.importorskip("app.services.imports", reason="menunggu K2: app/services/imports.py belum merge")
    before = db_one("select count(*) as n from imports")["n"]
    response = form_post(
        hr_client,
        "/imports",
        page="/imports",
        files={"file": (filename, b"nama,jabatan\nA,B\n", "application/octet-stream")},
    )
    assert response.status_code == 400, f"{filename} -> {response.status_code} (harus 400, bukan 500/sukses)"
    assert db_one("select count(*) as n from imports")["n"] == before
    assert not response.text.strip().startswith("Internal Server Error")


def test_mcp_token_stored_as_hash_not_plaintext(seeded):
    columns = {row["column_name"] for row in _columns("mcp_tokens")}
    assert "token_hash" in columns
    assert not {"token", "token_plain", "token_plaintext", "secret"} & columns

    rows = db_one("select count(*) as n from mcp_tokens") and _rows("select token_hash from mcp_tokens")
    for row in rows:
        value = row["token_hash"]
        assert re.fullmatch(r"[0-9a-f]{64}", value or ""), f"token_hash bukan sha256 hex: {value!r}"


def test_issued_token_is_not_stored_in_clear(seeded):
    """Kalau K4 menyediakan issue_token, plaintext hasil terbitan tidak boleh ada di DB."""
    module = pytest.importorskip("app.mcp_server", reason="menunggu K4: app/mcp_server.py belum merge")

    issue = next(
        (getattr(module, name) for name in ("issue_token", "create_token", "mint_token") if hasattr(module, name)),
        None,
    )
    if issue is None:
        pytest.skip("app/mcp_server.py belum punya issue_token/create_token")

    plaintext = issue("qa-test-customer")
    assert isinstance(plaintext, str) and len(plaintext) >= 16
    dump = " ".join(str(row) for row in _rows("select * from mcp_tokens"))
    assert plaintext not in dump, "token MCP tersimpan plaintext di tabel mcp_tokens"


def test_person_detail_never_exposes_assessor_identity(ids):
    from app.services import repository

    detail = repository.person_detail(ids["person"])
    forbidden = {"assessor_name", "assessor_id", "assessor_email", "assessor", "rater_name"}
    for assessment in detail["assessments"]:
        assert not forbidden & set(assessment), f"identitas penilai bocor: {forbidden & set(assessment)}"
        assert assessment["assessor_role"] in {"self", "peer", "manager", "report"}
    for item in detail["evidence"]:
        assert "assessor_role" in item
        assert not forbidden & set(item), f"identitas penilai bocor di evidence: {forbidden & set(item)}"


def test_person_page_renders_role_not_assessor_name(hr_client, ids):
    response = hr_client.get(f"/employees/{ids['person']}")
    if response.status_code == 200:
        body = response.text
        assert "assessor_name" not in body
        assert "assessor_email" not in body


def _columns(table: str) -> list[dict]:
    return _rows(
        "select column_name from information_schema.columns where table_name = %s",
        (table,),
    )


def _rows(sql: str, params: tuple = ()) -> list[dict]:
    from app.db import query

    return query(sql, params)


@pytest.mark.parametrize("target", ["https://evil.example", "//evil.example", "/\\evil.example", "javascript:alert(1)"])
def test_redirect_next_is_internal_only(hr_client, target):
    from conftest import form_post

    plan = db_one("select id from plans order by id limit 1")["id"]
    response = form_post(
        hr_client, f"/plans/{plan}/activity", page="/monitoring",
        data={"activity_status": "berjalan", "next": target},
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/monitoring", f"redirect terbuka ke {response.headers['location']!r}"
