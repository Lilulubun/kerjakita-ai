"""Tes halaman: redirect login, 6 route utama 200, 404, anonimitas penilai di HTML."""

from __future__ import annotations

from pathlib import Path

import pytest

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
