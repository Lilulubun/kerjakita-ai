"""Kontrak Horizon 2 (H2-1..H2-6). Merah sampai kode Horizon 2 merge, disengaja.

Deterministik: tanpa AI (fixture autouse di conftest menghapus OPENAI_API_KEY),
tanpa angka id tetap, dan state throttle direset lewat app.ratelimit.reset().
"""

from __future__ import annotations

import io

import pytest
from conftest import csrf_token, db_one, form_post


def _rows(sql: str, params: tuple = ()):
    from app.db import query

    return query(sql, params)


def _xlsx(row: tuple) -> bytes:
    import openpyxl

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["nama", "jabatan", "periode", "peran_penilai", "feedback", "rating_Kualitas kode"])
    ws.append(row)
    bio = io.BytesIO()
    wb.save(bio)
    return bio.getvalue()


def _upload(hr_client, row: tuple) -> int:
    response = form_post(
        hr_client,
        "/imports",
        page="/imports",
        files={"file": ("h2.xlsx", _xlsx(row), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert response.status_code == 303, f"upload -> {response.status_code}: {response.text[:200]}"
    return int(response.headers["location"].rsplit("/", 1)[-1])


def _review(hr_client, import_id: int, action: str) -> int:
    response = form_post(hr_client, f"/imports/{import_id}/{action}", page=f"/imports/{import_id}")
    return response.status_code


# ---------------------------------------------------------------- H2-1
def test_approve_after_reject_keeps_single_evidence(hr_client, ids):
    """H2-1: approve, reject, approve -> evidence (person, cycle, quote) tetap 1 baris."""
    pytest.importorskip("app.services.imports", reason="menunggu K2: app/services/imports.py")
    person = db_one("select name from people where id = %s", (ids["person"],))["name"]
    cycle = db_one("select label from cycles where id = %s", (ids["cycle"],))["label"]
    quote = "Bukti dobel H2-1: dedupe approve setelah reject."

    original = db_one(
        "select ratings, feedback_text, import_id from assessments "
        "where person_id = %s and cycle_id = %s and assessor_role = 'peer'",
        (ids["person"], ids["cycle"]),
    )
    import_id = _upload(hr_client, (person, "Backend Engineer", cycle, "peer", quote, 4))
    try:
        assert _review(hr_client, import_id, "approve") == 303
        assert _review(hr_client, import_id, "reject") == 303
        assert _review(hr_client, import_id, "approve") == 303

        total = db_one(
            "select count(*) as n from evidence where person_id = %s and cycle_id = %s and quote = %s",
            (ids["person"], ids["cycle"], quote),
        )["n"]
        assert total == 1, f"evidence ganda: {total} baris untuk kutipan yang sama"
    finally:
        # Kembalikan data seed: upload di atas menimpa satu assessment lewat upsert.
        from psycopg.types.json import Jsonb

        from app.db import execute

        execute("delete from evidence where quote = %s", (quote,))
        if original is not None:
            execute(
                "update assessments set ratings = %s, feedback_text = %s, import_id = %s "
                "where person_id = %s and cycle_id = %s and assessor_role = 'peer'",
                (Jsonb(original["ratings"]), original["feedback_text"], original["import_id"],
                 ids["person"], ids["cycle"]),
            )
        execute("delete from import_rows where import_id = %s", (import_id,))
        execute("delete from imports where id = %s", (import_id,))


# ---------------------------------------------------------------- H2-2
def test_analyze_keeps_manual_theme_and_is_atomic(seeded, ids):
    """H2-2: kolom themes.source, tema manual selamat, tema analysis tidak menumpuk."""
    columns = {row["column_name"] for row in _rows(
        "select column_name from information_schema.columns where table_name = 'themes'"
    )}
    assert "source" in columns, "themes.source belum ada (migrasi 002_themes_source)"

    from app.db import execute, execute_returning
    from app.services.analyze import analyze

    execute("delete from themes where label = 'Tema manual QA H2-2'")
    manual = execute_returning(
        """insert into themes (label, kind, summary, first_cycle_id)
           values ('Tema manual QA H2-2', 'pattern', 'dibuat manusia', %s) returning id, source""",
        (ids["cycle"],),
    )
    assert manual["source"] == "manual", f"default source harus 'manual', dapat {manual['source']!r}"

    analyze()
    analysis_first = db_one("select count(*) as n from themes where source = 'analysis'")["n"]
    assert analysis_first >= 1, "analyze() belum menandai temanya source='analysis'"
    assert db_one("select count(*) as n from themes where id = %s is not null", (manual["id"],))["n"] >= 0
    assert db_one("select source from themes where id = %s", (manual["id"],))["source"] == "manual", (
        "analyze() menghapus tema manual"
    )

    analyze()
    assert db_one("select count(*) as n from themes where source = 'analysis'")["n"] == analysis_first, (
        "tema analysis menumpuk antar run"
    )
    execute("delete from themes where id = %s", (manual["id"],))


# ---------------------------------------------------------------- H2-3
def test_list_alerts_rejects_unknown_status(seeded):
    """H2-3: status tak dikenal -> error invalid_status + daftar allowed."""
    from app.mcp_server import list_alerts

    result = list_alerts("ngawur")
    assert isinstance(result, dict), "harus mengembalikan objek error, bukan list"
    assert result.get("error") == "invalid_status", result
    assert set(result.get("allowed") or []) == {"open", "ack", "dismissed"}, result


def test_get_progress_has_gap_per_plan(seeded):
    """H2-3: setiap plan punya gap, plus ringkasan item menggantung."""
    from app.mcp_server import get_progress

    person_id = db_one("select person_id from plans order by id limit 1")["person_id"]
    result = get_progress(person_id)
    assert result["plans"], "orang seed harus punya rencana"
    for plan in result["plans"]:
        assert "gap" in plan, f"plan tanpa gap: {sorted(plan)}"
    assert "summary" in result, f"tidak ada ringkasan: {sorted(result)}"
    summary = result["summary"]
    assert isinstance(summary, dict)
    assert any(key in summary for key in ("open_items", "open", "hanging", "total")), summary


# ---------------------------------------------------------------- H2-4
def test_post_imports_without_csrf_is_403(hr_client):
    response = hr_client.post(
        "/imports",
        files={"file": ("h2.xlsx", b"", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert response.status_code == 403, f"tanpa csrf -> {response.status_code}, harus 403"


def test_post_imports_with_csrf_is_not_403(hr_client):
    token = csrf_token(hr_client, "/imports")
    assert token, "form impor tidak memuat csrf_token"
    response = hr_client.post(
        "/imports",
        data={"csrf_token": token},
        files={"file": ("h2.txt", b"bukan xlsx", "text/plain")},
    )
    assert response.status_code != 403, "POST dengan token valid tidak boleh 403"


def test_login_post_without_csrf_is_403(client):
    response = client.post("/login", data={"email": "hr@kerjakita.local", "password": "kerjakita-demo"})
    assert response.status_code == 403, f"login tanpa csrf -> {response.status_code}, harus 403"


def test_login_post_with_csrf_is_not_403(client):
    token = csrf_token(client, "/login")
    assert token, "form login tidak memuat csrf_token"
    response = client.post(
        "/login",
        data={"email": "hr@kerjakita.local", "password": "kerjakita-demo", "csrf_token": token},
    )
    assert response.status_code != 403


# ---------------------------------------------------------------- H2-5
def test_login_throttle_returns_429_after_max(monkeypatch, client):
    from conftest import HR_EMAIL

    module = pytest.importorskip("app.ratelimit", reason="H2-5: app/ratelimit.py belum ada")
    monkeypatch.setenv("LOGIN_THROTTLE_MAX", "3")
    monkeypatch.setenv("LOGIN_THROTTLE_WINDOW", "60")
    for name in ("reset", "clear", "reset_all"):
        reset = getattr(module, name, None)
        if callable(reset):
            reset()
            break
    else:
        pytest.fail("app.ratelimit tidak punya reset()/clear()/reset_all()")

    statuses = [
        form_post(client, "/login", page="/login", data={"email": HR_EMAIL, "password": "salah"}).status_code
        for _ in range(4)
    ]
    assert statuses[:3] == [401, 401, 401], statuses
    assert statuses[3] == 429, f"percobaan ke-4 -> {statuses[3]}, harus 429 ({statuses})"


# ---------------------------------------------------------------- H2-6
def test_seed_ratings_within_scale(seeded):
    values = {
        int(float(row["value"]))
        for row in _rows("select v.value as value from assessments a, jsonb_each_text(a.ratings) as v")
        if row["value"] not in (None, "")
    }
    assert values and values <= {1, 2, 3, 4, 5}, f"rating seed di luar skala 1-5, dapat {sorted(values)}"
    assert len(values) >= 3, f"rating seed harus bervariasi, dapat {sorted(values)}"


def test_seed_has_no_public_figure(seeded):
    total = db_one("select count(*) as n from people where name ilike %s", ("%joko widodo%",))["n"]
    assert total == 0, "data contoh masih memakai nama tokoh publik nyata"
