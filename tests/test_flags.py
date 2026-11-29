"""Flag review V4 §7 + tiket 23 — fungsi murni, tanpa DB.

Data mengikuti spesifikasi seed demo BD+Ana (tiket 21 §3): Ana I1 2/2,
Budi I2 turun + selisih peran, Dina I1 mencapai standar, Hadi I4 ganti skala,
Fajar I3 tanpa standar.
"""
from __future__ import annotations

from app.services.flags import (
    review_flags,
    score_change,
    theme_frequency,
    unique_people_with_open_flags,
)

CYCLES = ["2026-H1", "2026-H2"]
INDICATORS = {
    "Ketelitian dokumen": 4.0,
    "Komunikasi klien": 4.0,
    "Pengelolaan peluang": 4.0,
    "Kolaborasi lintas tim": 4.0,
}


def _a(person, cycle, role, ratings, feedback="ada feedback"):
    return {"person_id": person, "cycle": cycle, "assessor_role": role, "ratings": ratings, "feedback_text": feedback}


def _assessments():
    rows = []
    # Ana: I1 2/2 semua peran; I4 3 -> 4; P2 feedback kosong.
    for cycle, i1, i4 in (("2026-H1", 2, 3), ("2026-H2", 2, 4)):
        for role in ("self", "peer", "manager"):
            rows.append(
                _a(1, cycle, role, {"Ketelitian dokumen": i1, "Kolaborasi lintas tim": i4},
                   "" if cycle == "2026-H2" else "ada feedback")
            )
    # Budi: I2 P1 4 semua peran; P2 manager 2 / peer 4 / self 3.
    for role in ("self", "peer", "manager"):
        rows.append(_a(2, "2026-H1", role, {"Komunikasi klien": 4}))
    rows.append(_a(2, "2026-H2", "manager", {"Komunikasi klien": 2}))
    rows.append(_a(2, "2026-H2", "peer", {"Komunikasi klien": 4}))
    rows.append(_a(2, "2026-H2", "self", {"Komunikasi klien": 3}))
    # Dina: I1 3 -> 4.
    for cycle, i1 in (("2026-H1", 3), ("2026-H2", 4)):
        for role in ("self", "peer", "manager"):
            rows.append(_a(3, cycle, role, {"Ketelitian dokumen": i1}))
    # Hadi: I4 3 -> 4 tapi skala berubah di P2.
    for cycle, i4 in (("2026-H1", 3), ("2026-H2", 4)):
        for role in ("self", "peer", "manager"):
            rows.append(_a(4, cycle, role, {"Kolaborasi lintas tim": i4}))
    # Fajar: I3 tanpa standar (target None) — dinilai terpisah.
    for cycle in CYCLES:
        for role in ("self", "peer", "manager"):
            rows.append(_a(5, cycle, role, {"Pengelolaan peluang": 3}))
    return rows


def _flags(person, assessments, indicators=None, scale_changes=None):
    return review_flags(person, CYCLES, assessments, indicators or INDICATORS, scale_changes)


def test_ana_persistent_gap_and_empty_feedback():
    flags = _flags(1, _assessments())
    kinds = {(f["indicator"], f["kind"]) for f in flags}
    assert ("Ketelitian dokumen", "gap") in kinds
    assert ("Ketelitian dokumen", "gap_persisten") in kinds
    assert ("Ketelitian dokumen", "informasi_terbatas") in kinds  # P2 feedback kosong
    assert ("Kolaborasi lintas tim", "perkembangan_positif") in kinds  # 3 -> 4


def test_budi_drop_and_perspective_split_no_auto_gap():
    flags = _flags(2, _assessments())
    kinds = {(f["indicator"], f["kind"]) for f in flags}
    assert ("Komunikasi klien", "penurunan") in kinds  # atasan 4 -> 2
    assert ("Komunikasi klien", "perbedaan_perspektif") in kinds  # 2 vs 4
    assert ("Komunikasi klien", "gap") not in kinds  # peran berselisih: jangan rata-rata
    drop = next(f for f in flags if f["kind"] == "penurunan")
    assert "manager" in drop["reason"]


def test_dina_meets_standard_no_gap():
    flags = _flags(3, _assessments())
    kinds = {(f["indicator"], f["kind"]) for f in flags}
    assert ("Ketelitian dokumen", "perkembangan_positif") in kinds
    # P1 3 < 4 memang gap satu periode; yang tidak ada adalah gap persisten.
    assert ("Ketelitian dokumen", "gap") in kinds
    assert ("Ketelitian dokumen", "gap_persisten") not in kinds


def test_hadi_scale_change_blocks_trend():
    flags = _flags(4, _assessments(), scale_changes={(4, "Kolaborasi lintas tim", "2026-H2")})
    kinds = {(f["indicator"], f["kind"]) for f in flags}
    assert ("Kolaborasi lintas tim", "tren_dinonaktifkan") in kinds
    assert ("Kolaborasi lintas tim", "penurunan") not in kinds
    assert ("Kolaborasi lintas tim", "perkembangan_positif") not in kinds


def test_fajar_missing_standard_holds_conclusion():
    indicators = dict(INDICATORS, **{"Pengelolaan peluang": None})
    flags = _flags(5, _assessments(), indicators=indicators)
    kinds = {(f["indicator"], f["kind"]) for f in flags}
    assert ("Pengelolaan peluang", "informasi_terbatas") in kinds
    assert ("Pengelolaan peluang", "gap") not in kinds


def test_score_change_needs_two_measurements():
    assert score_change([("2026-H1", 3.0), ("2026-H2", 4.0)]) == 1.0
    assert score_change([("2026-H1", 3.0), ("2026-H2", None)]) is None
    assert score_change([("2026-H1", 3.0)]) is None


def test_theme_frequency_and_zero_denominator():
    assert theme_frequency(3, 10) == 0.3
    assert theme_frequency(0, 0) is None


def test_unique_people_with_open_flags():
    flags = [
        {"person_id": 1, "kind": "gap"},
        {"person_id": 1, "kind": "gap_persisten"},
        {"person_id": 2, "kind": "penurunan"},
        {"person_id": 3, "kind": "perkembangan_positif"},
    ]
    assert unique_people_with_open_flags(flags) == 2
