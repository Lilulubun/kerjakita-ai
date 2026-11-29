"""Profil per orang (output 1), langkah yang diusulkan, dan ambang flag yang mengikuti skala."""
from __future__ import annotations

from app.db import one
from app.services import flags, repository


def _fresh_person() -> int:
    """Orang uji sendiri (data demo Ana bisa berubah oleh tes impor lain)."""
    from psycopg.types.json import Jsonb

    from app.db import execute, execute_returning

    role = one("select id from roles order by id limit 1")["id"]
    person = execute_returning("insert into people (name, role_id) values ('Profil Uji', %s) returning id", (role,))["id"]
    cycles = {c["label"]: c["id"] for c in __import__("app.db", fromlist=["query"]).query("select id, label from cycles")}
    data = [
        ("2026-H1", "manager", {"Ketelitian dokumen": 2, "Komunikasi klien": 3, "Kolaborasi lintas tim": 3}),
        ("2026-H1", "peer", {"Ketelitian dokumen": 2, "Komunikasi klien": 3, "Kolaborasi lintas tim": 3}),
        ("2026-H2", "manager", {"Ketelitian dokumen": 4, "Komunikasi klien": 3, "Kolaborasi lintas tim": 4}),
        ("2026-H2", "peer", {"Ketelitian dokumen": 2, "Komunikasi klien": 3, "Kolaborasi lintas tim": 4}),
    ]
    for label, role_name, ratings in data:
        execute(
            "insert into assessments (person_id, cycle_id, assessor_role, ratings, feedback_text) values (%s,%s,%s,%s,'uji')",
            (person, cycles[label], role_name, Jsonb(ratings)),
        )
    return person


def test_profile_matches_demo_story():
    profile = repository.person_profile(_fresh_person())
    assert profile["cycle"] == "2026-H2" and profile["previous_cycle"] == "2026-H1"
    rows = {r["indicator"]: r for r in profile["rows"]}
    doc = rows["Ketelitian dokumen"]
    assert doc["split"] and doc["value"] is None, "peran penilai berselisih: tidak dirata-rata"
    assert doc["target"] == 4.0 and doc["previous"] == 2.0
    comm = rows["Komunikasi klien"]
    assert comm["value"] == 3.0 and comm["gap"] == -1.0 and "pada 2026-H2" in comm["source"]
    assert [r["indicator"] for r in profile["strengths"]] == ["Kolaborasi lintas tim"]
    assert [r["indicator"] for r in profile["gaps"]] == ["Komunikasi klien"]


def test_profile_empty_for_person_without_assessments():
    from app.db import execute_returning

    role = one("select id from roles limit 1")["id"]
    p = execute_returning("insert into people (name, role_id) values ('Tanpa Nilai Uji', %s) returning id", (role,))
    assert repository.person_profile(p["id"])["rows"] == []


def test_person_page_shows_profile_steps_and_no_promotion(hr_client):
    html = hr_client.get(f"/employees/{_fresh_person()}").text
    assert "Profil kekuatan dan area pengembangan" in html
    assert "Dari mana angka ini" in html and "Langkah yang diusulkan" in html
    assert "Minta contoh perilaku" in html or "contoh perilaku" in html
    assert "promosi" in html and "tidak merekomendasikan" in html  # hanya sebagai penjelasan batasan
    assert "Output 1-4" not in html


def test_flag_thresholds_follow_scale():
    def assess(manager, peer, scale_span):
        rows = [
            {"person_id": 1, "cycle": "P1", "assessor_role": "manager", "ratings": {"K": manager}, "feedback_text": "x"},
            {"person_id": 1, "cycle": "P1", "assessor_role": "peer", "ratings": {"K": peer}, "feedback_text": "x"},
        ]
        return [f["kind"] for f in flags.review_flags(1, ["P1"], rows, {"K": 5.0}, None, {"K": scale_span})]

    # skala 1-5 (rentang 4): selisih 2 = berselisih (perilaku lama tidak berubah)
    assert "perbedaan_perspektif" in assess(4, 2, 4.0)
    # skala 1-10 (rentang 9): selisih 2 masih sepakat, selisih 5 berselisih
    assert "perbedaan_perspektif" not in assess(7, 5, 9.0)
    assert "perbedaan_perspektif" in assess(8, 3, 9.0)
    # skala 0-100 (rentang 100): selisih 20 masih sepakat
    assert "perbedaan_perspektif" not in assess(80, 60, 100.0)


def test_agreed_average_default_is_unchanged():
    assert flags.agreed_average({"a": 4, "b": 2}) is None
    assert flags.agreed_average({"a": 4, "b": 3}) == 3.5
    assert flags.agreed_average({"a": 80, "b": 60}, 100.0) == 70.0
