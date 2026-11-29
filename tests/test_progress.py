"""Rumus progres tiket 15 (adopsi §12: hanya aktivitas selesai terverifikasi)."""
from __future__ import annotations

from datetime import date

from app.services.progress import (
    activity_progress,
    format_percent,
    monthly_cumulative,
    team_progress,
)


def test_ana_p3_fifty_percent():
    acts = [
        {"status": "selesai terverifikasi"},
        {"status": "selesai terverifikasi"},
        {"status": "berjalan"},
        {"status": "belum dimulai"},
    ]
    assert activity_progress(acts) == 50.0


def test_waiting_verification_does_not_count():
    acts = [{"status": "selesai menunggu verifikasi"}, {"status": "belum dimulai"}]
    assert activity_progress(acts) == 0.0


def test_cancelled_excluded_from_denominator():
    acts = [{"status": "selesai terverifikasi"}, {"status": "dibatalkan"}]
    assert activity_progress(acts) == 100.0


def test_zero_denominator_is_not_available_not_zero():
    assert activity_progress([]) is None
    assert activity_progress([{"status": "dibatalkan"}]) is None
    assert format_percent(None) == "belum tersedia"
    assert format_percent(50.0) == "50%"


def test_team_progress_counts_unique_activities_not_program_averages():
    # Aktivitas yang sama muncul di dua program: dihitung sekali.
    acts = [
        {"id": 1, "status": "selesai terverifikasi"},
        {"id": 1, "status": "selesai terverifikasi"},
        {"id": 2, "status": "berjalan"},
    ]
    assert team_progress(acts) == 50.0  # 1/2 unik, bukan rata-rata (100% + 0%) / 2


def test_monthly_cumulative_uses_frozen_baseline():
    verified = [date(2026, 7, 10), date(2026, 9, 5)]
    months = [(2026, 7), (2026, 8), (2026, 9), (2026, 10)]
    out = monthly_cumulative(verified, 4, months)
    assert [m["done"] for m in out] == [1, 1, 2, 2]
    assert [m["percent"] for m in out] == [25.0, 25.0, 50.0, 50.0]
    assert monthly_cumulative([], 0, [(2026, 7)])[0]["percent"] is None
