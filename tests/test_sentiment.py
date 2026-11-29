"""Klasifikasi sentimen aturan Bahasa Indonesia (sentiment_source='aturan').

Kalimat diambil dari seed demo BD+Ana (FEEDBACK_OVERRIDE + COMMENT_POOLS).
"""
from __future__ import annotations

from app.services.sentiment import classify, distribution


def test_seed_feedback_sentences():
    assert classify("Komunikasi ke klien tetap cepat dan jelas.") == "positif"
    assert classify("Respons ke klien melambat, follow-up tidak tercatat.") == "perlu perhatian"
    assert classify("Catatan keputusannya rapi dan mudah diikuti tim.") == "positif"
    assert classify("Klien memuji respons yang cepat dan solutif.") == "positif"
    assert (
        classify("Dokumentasi keputusan Ana belum konsisten — beberapa keputusan tidak tercatat dan pemeriksaan akhir sering terlewat.")
        == "perlu perhatian"
    )
    assert (
        classify("Standar pengelolaan peluang untuk Fajar belum ditetapkan, jadi penilaian I3 ditahan.")
        == "perlu perhatian"
    )
    assert classify("Skala penilaian kolaborasi berubah di P2, jadi angka Hadi tidak dibandingkan dengan P1.") == "netral"


def test_empty_text_has_no_sentiment():
    assert classify("") is None
    assert classify(None) is None
    assert classify("   ") is None


def test_negated_positive_word_counts_negative():
    assert classify("Catatan belum lengkap dan tidak konsisten.") == "perlu perhatian"
    assert classify("Kerja bagus dan rapi.") == "positif"


def test_distribution_per_assessor_role():
    rows = [
        {"assessor_role": "manager", "sentiment": "perlu perhatian"},
        {"assessor_role": "manager", "sentiment": "positif"},
        {"assessor_role": "peer", "sentiment": "positif"},
        {"assessor_role": "peer", "sentiment": None},
    ]
    out = distribution(rows)
    assert out["manager"] == {"positif": 1, "netral": 0, "perlu perhatian": 1}
    assert out["peer"] == {"positif": 1, "netral": 0, "perlu perhatian": 0}
