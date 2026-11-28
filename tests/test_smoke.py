"""Tes asap: login, 6 route utama, 404 untuk data yang tidak ada."""

from __future__ import annotations

import pytest

from conftest import HR_EMAIL, HR_PASSWORD, MAIN_ROUTES, form_post


def test_root_without_session_redirects_to_login(client):
    response = client.get("/")
    assert response.status_code == 303
    assert response.headers["location"] == "/login"


def test_login_correct_credentials_redirect(client):
    response = form_post(client, "/login", page="/login", data={"email": HR_EMAIL, "password": HR_PASSWORD})
    assert response.status_code == 303
    assert response.headers["location"] == "/"


def test_login_wrong_password_is_401(client):
    response = form_post(client, "/login", page="/login", data={"email": HR_EMAIL, "password": "salah"})
    assert response.status_code == 401
    assert "salah" in response.text.lower()


@pytest.mark.parametrize("path", MAIN_ROUTES)
def test_main_routes_with_seed_return_200(hr_client, ids, path):
    response = hr_client.get(path)
    assert response.status_code == 200, f"{path} -> {response.status_code}"


def test_person_detail_200_with_seed(hr_client, ids):
    response = hr_client.get(f"/employees/{ids['person']}")
    assert response.status_code == 200


def test_theme_detail_200_with_seed(hr_client, ids):
    response = hr_client.get(f"/themes/{ids['theme']}")
    assert response.status_code == 200


@pytest.mark.parametrize(
    "path",
    ["/employees/999999", "/themes/999999", "/imports/999999"],
)
def test_missing_data_returns_404(hr_client, seeded, path):
    response = hr_client.get(path)
    assert response.status_code == 404, f"{path} -> {response.status_code}"
