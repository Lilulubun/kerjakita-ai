"""Tes jumlah data seed dan idempotensi (kontrak K2)."""

from __future__ import annotations

import pytest

EXPECTED = {"roles": 3, "people": 12, "cycles": 2, "assessments": 96}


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
