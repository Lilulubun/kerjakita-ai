"""Tes jumlah data seed dan idempotensi (kontrak K2)."""

from __future__ import annotations

import pytest

# Kontrak seed demo BD (PRD V4 §9): 1 jabatan, 8 orang, 3 periode
# (termasuk 2027-H1 yang kosong untuk impor P3), 48 assessment
# (8 orang x 2 periode x 3 peran penilai).
EXPECTED = {"roles": 1, "people": 8, "cycles": 3, "assessments": 48}


@pytest.fixture(autouse=True)
def _clean_db():
    """Tes lain (impor, profil) menambah orang/penilaian; hitung seed pada DB tes yang bersih."""
    from tests.conftest import reset_test_database

    reset_test_database()


def _counts() -> dict[str, int]:
    from app.db import one

    return {table: one(f"select count(*) as n from {table}")["n"] for table in EXPECTED}


def _seed_twice() -> None:
    from app.services import seed

    for name in ("run", "main", "seed", "seed_all"):
        entry = getattr(seed, name, None)
        if callable(entry):
            entry()
            entry()
            return
    pytest.fail("app/services/seed.py tidak punya entry point run()/main()/seed()")


def test_seed_matches_contract_counts(seeded):
    counts = _counts()
    assert counts == EXPECTED, f"jumlah seed tidak sesuai kontrak: {counts} != {EXPECTED}"


def test_seed_is_idempotent():
    pytest.importorskip("app.services.seed", reason="menunggu K2: app/services/seed.py belum merge")
    _seed_twice()
    first = _counts()
    _seed_twice()
    assert _counts() == first, "seed kedua menambah/mengurangi baris"
    assert first == EXPECTED, f"jumlah seed tidak sesuai kontrak: {first} != {EXPECTED}"
