"""Klasifikasi sentimen feedback — aturan deterministik Bahasa Indonesia.

Dipakai analyze.py sebagai fallback tanpa API (sentiment_source='aturan').
Aturan kata kunci eksplisit; keterbatasan dicatat jujur:
- Tidak memahami sarkasme, ironi, atau konteks kalimat majemuk.
- Kata positif yang dinegasi ("tidak konsisten", "belum lengkap") dihitung negatif
  lewat frasa negasi eksplisit; "tidak" sendiri bukan penanda (kalimat faktual
  seperti "tidak dibandingkan" bukan sentimen negatif).
- Teks kosong -> None (tidak ada sentimen, bukan netral).

Kelas: 'positif' / 'netral' / 'perlu perhatian'.
"""
from __future__ import annotations

import re

POSITIVE = {
    "bagus", "baik", "hebat", "cepat", "tepat", "jelas", "konsisten",
    "membantu", "proaktif", "rapi", "teliti", "akurat", "kolaboratif", "komunikatif",
    "inisiatif", "mandiri", "disiplin", "teratur", "lengkap",
    "meningkat", "berkembang", "positif", "memuaskan", "efektif", "efisien",
    "terbuka", "kooperatif", "solutif", "kreatif", "tanggap", "sopan", "ramah",
    "terampil", "andal", "fokus", "detail", "sistematis", "terencana",
}

NEGATIVE = {
    "kurang", "belum", "lambat", "telat", "perlu", "perbaikan", "bingung",
    "sulit", "tertunda", "menumpuk", "jarang", "lupa", "salah", "keliru", "buruk",
    "berantakan", "terbengkalai", "terlewat", "tertinggal", "minim", "lemah",
    "membingungkan", "berlebihan", "beban", "terbebani",
    "diperbaiki", "ditingkatkan",
}

NEGATIVE_PHRASES = {
    "tidak konsisten", "belum konsisten", "tidak jelas", "belum jelas",
    "tidak lengkap", "belum lengkap", "tidak tepat", "belum tepat",
    "tidak teratur", "kurang jelas", "kurang konsisten", "perlu perbaikan",
    "perlu ditingkatkan", "perlu diperbaiki", "belum selesai", "tidak selesai",
}

_WORD = re.compile(r"[a-z]+")

# 'luar biasa' dan 'tanggung jawab' adalah frasa dua kata; hitung sebagai satu penanda.
POSITIVE_PHRASES = {"luar biasa", "tanggung jawab"}

_PREFIXES = ("meng", "meny", "men", "mem", "me", "di", "ter", "ber", "ke", "per", "pe", "se")
_SUFFIXES = ("kan", "an", "i")


def _stems(word: str):
    """Kata dasar + satu kali kupas imbuhan (me-/di-/ter-/ber- + -kan/-an/-i).

    Bahasa Indonesia memakai imbuhan: 'melambat' -> 'lambat', 'kecepatan' ->
    'cepat'. Cek kata mentah dulu, lalu hasil kupasan.
    """
    yield word
    for pre in _PREFIXES:
        if word.startswith(pre) and len(word) > len(pre) + 2:
            stem = word[len(pre):]
            yield stem
            for suf in _SUFFIXES:
                if stem.endswith(suf) and len(stem) > len(suf) + 2:
                    yield stem[: -len(suf)]
            break


def _count(words: set[str], markers: set[str]) -> int:
    return sum(1 for w in words if any(s in markers for s in _stems(w)))


def classify(text: str | None) -> str | None:
    """Klasifikasikan satu teks feedback. None bila teks kosong."""
    if not text or not text.strip():
        return None
    lowered = text.lower()
    words = set(_WORD.findall(lowered))
    pos = _count(words, POSITIVE) + sum(1 for p in POSITIVE_PHRASES if p in lowered)
    neg = _count(words, NEGATIVE) + sum(1 for p in NEGATIVE_PHRASES if p in lowered)
    if neg > 0 and neg >= pos:
        return "perlu perhatian"
    if pos > neg:
        return "positif"
    return "netral"


def distribution(rows: list[dict]) -> dict[str, dict[str, int]]:
    """Distribusi sentimen per peran penilai: {peran: {kelas: jumlah}}.

    rows: {assessor_role, sentiment}. Baris tanpa sentimen dilewati.
    """
    out: dict[str, dict[str, int]] = {}
    for r in rows:
        sentiment = r.get("sentiment")
        if not sentiment:
            continue
        role = r.get("assessor_role") or "-"
        bucket = out.setdefault(role, {"positif": 0, "netral": 0, "perlu perhatian": 0})
        if sentiment in bucket:
            bucket[sentiment] += 1
    return out
