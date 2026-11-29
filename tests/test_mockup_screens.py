"""Layar mockup baru (tiket 14-24): route 200/404, POST tulis, migrasi 004.

Butuh DB + seed (fixture `seeded`). Tes yang mengubah data mengembalikan
keadaan semula supaya tidak mengganggu tes lain.
"""
from __future__ import annotations

from conftest import db_one, form_post

from app.db import execute, query


def _ana_id():
    return db_one("select id from people where name = 'Ana'")["id"]


def test_migration_004_objects_exist(seeded):
    assert db_one("select to_regclass('public.programs') as t")["t"] == "programs"
    assert db_one("select to_regclass('public.audit_log') as t")["t"] == "audit_log"
    assert db_one("select to_regclass('public.program_participants') as t")["t"] == "program_participants"
    assert db_one("select to_regclass('public.plan_activity_evidence') as t")["t"] == "plan_activity_evidence"
    assert db_one(
        "select column_name from information_schema.columns where table_name = 'people' and column_name = 'team'"
    ) is not None
    assert db_one(
        "select column_name from information_schema.columns where table_name = 'assessments' and column_name = 'sentiment'"
    ) is not None
    assert db_one(
        "select column_name from information_schema.columns where table_name = 'plans' and column_name = 'activity_status'"
    ) is not None


def test_migration_004_is_idempotent(seeded):
    from migrations import migrate

    migrate.main()
    migrate.main()
    assert db_one("select count(*) as n from programs")["n"] >= 1


def test_seed_creates_ana_idp_program(seeded):
    program = db_one("select * from programs where title = 'Dokumentasi keputusan yang konsisten'")
    assert program is not None
    assert program["status"] == "disetujui"
    linked = db_one(
        "select count(*) as n from plans where program_id = %s",
        (program["id"],),
    )["n"]
    assert linked == 4
    team = db_one("select team from people where name = 'Ana'")["team"]
    assert team == "Business Development"


def test_nine_screens_return_200(hr_client, seeded):
    ana = _ana_id()
    for path in (
        f"/employees/{ana}/plan",
        f"/employees/{ana}/history",
        "/reports/patterns",
        "/review",
        "/plans",
        "/reports",
        "/reports/outputs",
        "/reports/basis",
        "/plans/team",
        "/reports/print?kind=priority",
        "/reports/print?kind=org",
        f"/reports/print?kind=individual&person_id={ana}",
        f"/reports/print?kind=idp&person_id={ana}",
        "/reports/print?kind=progress",
    ):
        resp = hr_client.get(path)
        assert resp.status_code == 200, f"{path}: {resp.status_code}"
        assert "KerjaKitaAI" in resp.text


def test_person_screens_404_for_unknown_person(hr_client, seeded):
    assert hr_client.get("/employees/999999/plan").status_code == 404
    assert hr_client.get("/employees/999999/history").status_code == 404
    assert hr_client.get("/programs/999999").status_code == 404
    assert hr_client.get("/reports/print?kind=tidak-ada").status_code == 404


def test_screens_require_hr_session(client, seeded):
    for path in ("/reports/patterns", "/review", "/plans", "/reports", "/plans/team"):
        resp = client.get(path)
        assert resp.status_code == 303
        assert resp.headers["location"] == "/login"


def test_plan_page_shows_ana_idp_and_50_percent_after_verification(hr_client, seeded):
    ana = _ana_id()
    resp = hr_client.get(f"/employees/{ana}/plan")
    assert resp.status_code == 200
    assert "Dokumentasi keputusan yang konsisten" in resp.text
    assert "belum tersedia" in resp.text or "0%" in resp.text
    # Verifikasi 2 dari 4 aktivitas -> 50% (rumus tiket 15).
    plans = [r["id"] for r in query("select id from plans where person_id = %s order by id", (ana,))]
    try:
        for pid in plans[:2]:
            r = form_post(hr_client, f"/plans/{pid}/activity", page=f"/employees/{ana}/plan",
                          data={"activity_status": "selesai terverifikasi", "note": "Dicek dari bukti P3",
                                "next": f"/employees/{ana}/plan"})
            assert r.status_code == 303, r.text
        resp = hr_client.get(f"/employees/{ana}/plan")
        assert "50%" in resp.text
        row = db_one("select status, verified_by from plans where id = %s", (plans[0],))
        assert row["status"] == "closed"  # status lama ikut tersinkron
        assert row["verified_by"] is not None
        audit = db_one(
            "select count(*) as n from audit_log where entity_type = 'plan' and action = 'status_aktivitas_diubah'"
        )["n"]
        assert audit >= 2
    finally:
        for pid in plans:
            execute("update plans set activity_status = 'belum dimulai', verified_by = null, verified_at = null, status = 'open' where id = %s", (pid,))
            execute("delete from plan_activity_evidence where plan_id = %s", (pid,))


def test_priority_assessment_saved_with_reason(hr_client, seeded):
    alert = db_one("select id from alerts where status = 'open' order by id limit 1")
    assert alert is not None
    resp = form_post(
        hr_client,
        f"/review/{alert['id']}/priority",
        page="/review",
        data={"impact": "tinggi", "readiness": "sedang", "priority": "tinggi",
              "reason": "Gap persisten dua periode, dampak ke klien langsung."},
    )
    assert resp.status_code == 303, resp.text
    row = db_one("select impact, readiness, priority, priority_reason from alerts where id = %s", (alert["id"],))
    assert row["impact"] == "tinggi"
    assert row["readiness"] == "sedang"
    assert row["priority"] == "tinggi"
    assert "Gap persisten" in (row["priority_reason"] or "")
    page = hr_client.get("/review")
    assert "Dampak tinggi" in page.text
    assert "Gap persisten dua periode" in page.text
    execute(
        "update alerts set impact = null, readiness = null, priority = null, priority_reason = null, assessed_by = null where id = %s",
        (alert["id"],),
    )


def test_create_program_flow(hr_client, seeded):
    ana = _ana_id()
    resp = form_post(
        hr_client,
        "/programs",
        page=f"/employees/{ana}/plan",
        data={
            "title": "Program uji otomatis",
            "goal": "Uji alur tambah program",
            "method": "Project",
            "starts_on": "2026-12-01",
            "ends_on": "2027-01-31",
            "success_indicator": "Selesai tepat waktu",
            "cycle_id": "",
            "participant_ids": [str(ana)],
            "next": "detail",
        },
    )
    assert resp.status_code == 303, resp.text
    assert resp.headers["location"].startswith("/programs/")
    program = db_one("select * from programs where title = 'Program uji otomatis'")
    assert program is not None
    assert program["status"] == "Draf"
    detail = hr_client.get(f"/programs/{program['id']}")
    assert detail.status_code == 200
    assert "Program uji otomatis" in detail.text
    execute("delete from program_participants where program_id = %s", (program["id"],))
    execute("delete from programs where id = %s", (program["id"],))


def test_create_program_rejects_empty_participants(hr_client, seeded):
    ana = _ana_id()
    resp = form_post(
        hr_client,
        "/programs",
        page=f"/employees/{ana}/plan",
        data={"title": "Tanpa peserta", "participant_ids": [], "next": f"/employees/{ana}/plan"},
    )
    assert resp.status_code == 400


def test_old_urls_redirect_permanently(hr_client):
    for old, new in (("/patterns", "/reports/patterns"), ("/findings", "/review"), ("/monitoring", "/plans"), ("/team-plan", "/plans/team")):
        response = hr_client.get(old)
        assert response.status_code == 308 and response.headers["location"] == new
