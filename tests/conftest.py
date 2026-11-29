"""Fixture bersama untuk tes QA (K5).

DB memakai Postgres lokal dari BUILD-PLAN; tes tidak membuat DB sendiri.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("SESSION_SECRET", "qa-test-secret")


def _use_test_database() -> None:
    """Tes tidak boleh menyentuh DB demo: pakai DB terpisah berakhiran _test, dibuat + dimigrasi otomatis."""
    from urllib.parse import urlsplit, urlunsplit

    import psycopg

    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        base = os.environ.get("DATABASE_URL", "postgresql://bubunnn@127.0.0.1:5433/kerjakita")
        parts = urlsplit(base)
        name = parts.path.lstrip("/") or "kerjakita"
        if not name.endswith("_test"):
            name += "_test"
        url = urlunsplit(parts._replace(path="/" + name))
    name = urlsplit(url).path.lstrip("/")
    if not name.endswith("_test"):
        raise RuntimeError(f"Tes menolak berjalan di database {name!r}: nama harus berakhiran _test")
    admin = urlsplit(url)._replace(path="/postgres")
    with psycopg.connect(urlunsplit(admin), autocommit=True) as conn:
        exists = conn.execute("select 1 from pg_database where datname = %s", (name,)).fetchone()
        if not exists:
            conn.execute(f'create database "{name}"')
    os.environ["DATABASE_URL"] = url
    reset_test_database()


def reset_test_database() -> None:
    """Kosongkan DB tes lalu migrasi + seed ulang. Aman: nama database dipastikan *_test."""
    from urllib.parse import urlsplit

    import psycopg

    url = os.environ["DATABASE_URL"]
    if not urlsplit(url).path.lstrip("/").endswith("_test"):
        raise RuntimeError("reset_test_database menolak database non-_test")
    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute("drop schema public cascade")
        conn.execute("create schema public")
    from migrations import migrate

    migrate.main()
    from app.services import seed

    seed.seed()


_use_test_database()

HR_EMAIL = os.environ.get("HR_EMAIL", "hr@kerjakita.local")
HR_PASSWORD = os.environ.get("HR_PASSWORD", "kerjakita-demo")

# 6 route utama Horizon 1 (dashboard, karyawan, orang, tema, bukti, impor).
MAIN_ROUTES = ["/", "/employees", "/evidence", "/imports"]

# Semua route yang wajib minta sesi HR.
PROTECTED_ROUTES = ["/", "/employees", "/evidence", "/imports", "/assistant", "/themes/1", "/employees/1"]


@pytest.fixture(scope="session")
def app_module():
    from app.main import app

    return app


@pytest.fixture()
def client(app_module):
    from fastapi.testclient import TestClient

    return TestClient(app_module, follow_redirects=False)


CSRF_RE = re.compile(r'name="csrf_token"[^>]*value="([^"]+)"|value="([^"]+)"[^>]*name="csrf_token"')


def csrf_token(client, page: str = "/") -> str | None:
    """Ambil token CSRF dari form di halaman; None bila aplikasi belum punya CSRF (H2-4)."""
    match = CSRF_RE.search(client.get(page).text)
    return (match.group(1) or match.group(2)) if match else None


def form_post(client, path: str, page: str = "/", data: dict | None = None, **kwargs):
    """POST dengan field csrf_token bila halaman menyediakannya."""
    payload = dict(data or {})
    token = csrf_token(client, page)
    if token:
        payload["csrf_token"] = token
    if payload:
        kwargs["data"] = payload
    return client.post(path, **kwargs)


@pytest.fixture()
def hr_client(client):
    response = form_post(client, "/login", page="/login", data={"email": HR_EMAIL, "password": HR_PASSWORD})
    assert response.status_code == 303, response.text
    return client


def db_one(sql: str, params: tuple = ()):
    from app.db import one

    return one(sql, params)


@pytest.fixture(scope="session", autouse=True)
def _cleanup_conversations():
    """Tes menulis percakapan asisten nyata; hapus lagi supaya DB dev dan plafon harian tetap bersih."""
    try:
        from app.db import execute, query

        before = {str(row["id"]) for row in query("select id from conversations", ())}
    except Exception:
        yield
        return
    yield
    after = [row["id"] for row in query("select id from conversations", ()) if str(row["id"]) not in before]
    if after:
        execute("delete from conversations where id = any(%s)", (after,))


@pytest.fixture(scope="session")
def seeded():
    """Jalankan seed K2 sekali. Skip bila tiket K2 belum merge."""
    pytest.importorskip("app.services.seed", reason="menunggu K2: app/services/seed.py belum merge")

    from app.services import seed

    for name in ("run", "main", "seed", "seed_all"):
        entry = getattr(seed, name, None)
        if callable(entry):
            entry()
            break
    else:
        pytest.fail("app/services/seed.py tidak punya entry point run()/main()/seed()")

    assert db_one("select id from people order by id limit 1"), "seed jalan tapi tabel people kosong"
    return True


@pytest.fixture(scope="session")
def ids(seeded):
    """ID nyata dari data seed, dipakai tes 200 supaya tidak bergantung angka tetap."""
    return {
        "person": db_one("select id from people order by id limit 1")["id"],
        "theme": db_one("select id from themes order by id limit 1")["id"],
        "cycle": db_one("select id from cycles order by id limit 1")["id"],
    }


@pytest.fixture(autouse=True)
def _no_live_ai(monkeypatch):
    """Tes tidak boleh memanggil router AI: analyze/asisten selalu jalur fallback."""
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
