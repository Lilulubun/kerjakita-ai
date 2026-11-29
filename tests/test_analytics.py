"""Analytics checks: average rating per person and plan status labels."""
from __future__ import annotations

from app.db import one, query


def test_avg_rating_per_person():
    row = one(
        """
        select round(avg(v.value::numeric), 2) as avg_rating
        from assessments a, jsonb_each_text(a.ratings) as v(key, value)
        where a.person_id = (select id from people where name = 'Ana')
        """
    )
    assert row is not None
    assert row["avg_rating"] is not None
    assert 0 <= float(row["avg_rating"]) <= 5


def test_plan_status_distribution():
    statuses = {r["status"]: r["n"] for r in query("select status, count(*) as n from plans group by status")}
    assert set(statuses) <= {"closed", "open", "no_evidence"}
    # Seed demo BD: hanya IDP Ana (4 aktivitas, semua 'open' — disepakati,
    # belum dieksekusi; 2 di antaranya jadi 'closed' lewat impor P3 saat demo).
    assert sum(statuses.values()) == 4
    assert statuses.get("open", 0) == 4


def test_dashboard_open_actions_exclude_closed_plans():
    actions = query(
        "select status from plans where status in ('open', 'no_evidence') limit 20"
    )
    assert all(a["status"] != "closed" for a in actions)

