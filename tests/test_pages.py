"""Tes halaman: redirect login, 6 route utama 200, 404, anonimitas penilai di HTML."""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import form_post

ROOT = Path(__file__).resolve().parents[1]

# 6 route utama Horizon 1 beserta template yang harus ada (K3).
MAIN_PAGES = {
    "dashboard": ("/", "dashboard.html"),
    "employees": ("/employees", "employees.html"),
    "person": ("/employees/{person}", "person.html"),
    "theme": ("/themes/{theme}", "theme.html"),
    "evidence": ("/evidence", "evidence.html"),
    "imports": ("/imports", "imports.html"),
}


def _require_template(name: str) -> None:
    if not (ROOT / "templates" / name).exists():
        pytest.skip(f"menunggu K3: templates/{name} belum ada")


def _path(key: str, ids: dict) -> str:
    return MAIN_PAGES[key][0].format(**{"person": ids["person"], "theme": ids["theme"]})


def test_login_redirect_from_dashboard(client):
    response = client.get("/")
    assert response.status_code == 303
    assert response.headers["location"] == "/login"


@pytest.mark.parametrize("key", sorted(MAIN_PAGES))
def test_main_page_returns_200(hr_client, ids, key):
    _require_template(MAIN_PAGES[key][1])
    path = _path(key, ids)
    response = hr_client.get(path)
    assert response.status_code == 200, f"{path} -> {response.status_code}"


@pytest.mark.parametrize("path", ["/employees/999999", "/themes/999999"])
def test_unknown_records_return_404(hr_client, path):
    response = hr_client.get(path)
    assert response.status_code == 404, f"{path} -> {response.status_code}"


def test_person_page_shows_roles_not_assessor_names(hr_client, ids):
    _require_template("person.html")
    from app.db import one, query

    subject = one("select name, manager_id from people where id = %s", (ids["person"],))
    manager = one("select name from people where id = %s", (subject["manager_id"],)) if subject["manager_id"] else None
    allowed = {subject["name"]} | ({manager["name"]} if manager else set())
    others = [row["name"] for row in query("select name from people") if row["name"] not in allowed]

    body = hr_client.get(f"/employees/{ids['person']}").text
    leaked = [name for name in others if name in body]
    assert not leaked, f"nama penilai lain tampil di halaman orang: {leaked}"
    assert "assessor_name" not in body and "assessor_email" not in body


def test_evidence_page_has_no_assessor_identity(hr_client, ids):
    _require_template("evidence.html")
    body = hr_client.get("/evidence").text
    assert "assessor_name" not in body
    assert "assessor_email" not in body


def test_upload_valid_xlsx_goes_to_staging(hr_client, ids):
    """Seam HTTP: unggah xlsx valid -> 303 ke detail, baris masuk staging, bukan graph."""
    pytest.importorskip("app.services.imports", reason="menunggu K2: app/services/imports.py belum merge")
    _require_template("imports.html")
    import io

    import openpyxl

    from app.db import one

    person = one("select name from people where id = %s", (ids["person"],))["name"]
    cycle = one("select label from cycles order by id limit 1")["label"]
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["nama", "jabatan", "periode", "peran_penilai", "feedback", "rating_Kualitas kode"])
    ws.append([person, "Backend Engineer", cycle, "peer", "Bukti dari tes QA.", 4])
    bio = io.BytesIO()
    wb.save(bio)

    before_graph = one("select count(*) as n from assessments")["n"]
    response = form_post(
        hr_client,
        "/imports",
        page="/imports",
        files={"file": ("qa.xlsx", bio.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert response.status_code == 303, response.text
    import_id = int(response.headers["location"].rsplit("/", 1)[-1])
    head = one("select status, row_count from imports where id = %s", (import_id,))
    assert head["status"] == "staging" and head["row_count"] == 1
    assert one("select count(*) as n from assessments")["n"] == before_graph, "staging tidak boleh menulis graph"


def test_approve_import_with_unknown_person_without_role_skips_row(hr_client):
    """Baris tanpa jabatan untuk orang tak dikenal tidak boleh jadi 500: baris dilewati, impor tetap selesai."""
    from psycopg.types.json import Jsonb

    from app.db import execute_returning, one

    head = execute_returning(
        "insert into imports (filename, status, row_count) values ('qa-unknown.xlsx','staging',1) returning id"
    )
    execute_returning(
        "insert into import_rows (import_id, payload) values (%s,%s) returning id",
        (head["id"], Jsonb({"nama": "Orang Tidak Ada", "periode": "2026-H1", "peran_penilai": "peer", "ratings": {"Ketelitian dokumen": 4}})),
    )
    response = form_post(hr_client, f"/imports/{head['id']}/approve", page="/imports")
    assert response.status_code == 303, response.text
    row = one("select status, error from import_rows where import_id = %s", (head["id"],))
    assert row["status"] == "rejected" and "tidak ada di graph" in row["error"]
    assert one("select count(*) as n from people where name = 'Orang Tidak Ada'")["n"] == 0


def test_template_download_requires_login_and_returns_xlsx(client, hr_client):
    anon = client.__class__(client.app, follow_redirects=False)
    assert anon.get("/imports/template").status_code == 303
    response = hr_client.get("/imports/template")
    assert response.status_code == 200
    assert response.content[:2] == b"PK"


def test_login_page_has_no_nav(client):
    html = client.get("/login").text
    assert "Keluar" not in html and 'href="/employees"' not in html
