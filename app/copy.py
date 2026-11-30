"""Kosakata antarmuka untuk HR: satu sumber untuk istilah, format angka/tanggal/periode, dan status.

Aturan bahasa: Indonesia baku yang hangat, kalimat pendek, sapaan "Anda", tanpa istilah internal
(flag, staging, payload, V4 §, I1..I4, P1/P2). Tes `tests/test_copy.py` menjaga daftar kata terlarang.
"""
from __future__ import annotations

import re
from datetime import date, datetime

# Istilah yang tidak boleh muncul di halaman yang dilihat HR (dicek tes terhadap template + HTML hasil render).
BANNED_WORDS = [
    "Dashboard", "Alert", "Flag", "flag", "staging", "Staging", "payload", "Payload", "V4 §", "Insight AI",
    "Rating", "Siklus", "PIC", "Gap persisten", "Output 1-4", "Impor assessment",
]

MONTHS = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]

# Status berpasangan: warna + ikon + teks (status tidak boleh hanya warna).
STATUS = {
    "ok": {"label": "Sesuai standar", "icon": "check", "tone": "success"},
    "attention": {"label": "Perlu perhatian", "icon": "alert-triangle", "tone": "warning"},
    "urgent": {"label": "Perlu ditinjau segera", "icon": "alert-circle", "tone": "error"},
    "info": {"label": "Data belum cukup", "icon": "info", "tone": "info"},
}
SEVERITY_STATUS = {"high": "urgent", "medium": "attention", "low": "ok"}

NAV = [
    {
        "href": "/",
        "label": "Beranda",
        "icon": "home",
        "match": ["/"],
        "exact": True
    },

    {"group": "Manajemen kinerja"},

    {
        "href": "/employees",
        "label": "Karyawan",
        "icon": "users",
        "match": ["/employees", "/themes", "/evidence"]
    },

    {
        "href": "/review",
        "label": "Prioritas pengembangan",
        "icon": "flag",
        "match": ["/review", "/findings"],
        "badge": "review"
    },

    {"group": "Pengembangan karyawan"},

    {
        "href": "/plans",
        "label": "Rencana pengembangan",
        "icon": "plan",
        "match": ["/plans", "/team-plan"]
    },

    {
        "href": "/monitoring-center",
        "label": "Monitoring & evaluasi",
        "icon": "bar-chart",
        "match": ["/monitoring-center", "/programs"]
    },

    {
        "href": "/decisions",
        "label": "Catatan keputusan",
        "icon": "book",
        "match": ["/decisions"]
    },

    {"group": "Data dan laporan"},

    {
        "href": "/imports",
        "label": "Unggah hasil penilaian kinerja",
        "icon": "upload",
        "match": ["/imports"]
    },

    {
        "href": "/reports",
        "label": "Laporan",
        "icon": "bar-chart",
        "match": ["/reports", "/patterns"]
    },

    {
        "href": "/setup",
        "label": "Pengaturan",
        "icon": "settings",
        "match": ["/setup"]
    },
]


def period_label(value: str | None) -> str:
    """'2026-H1' -> 'Semester 1 2026'; '2026-Q3' -> 'Kuartal 3 2026'; '2026' -> 'Tahun 2026'; lainnya apa adanya."""
    if not value:
        return "-"
    text = str(value).strip()
    m = re.fullmatch(r"(\d{4})[-/]?H([12])", text, re.I)
    if m:
        return f"Semester {m.group(2)} {m.group(1)}"
    m = re.fullmatch(r"(\d{4})[-/]?Q([1-4])", text, re.I)
    if m:
        return f"Kuartal {m.group(2)} {m.group(1)}"
    if re.fullmatch(r"\d{4}", text):
        return f"Tahun {text}"
    return text


_PERIOD_IN_TEXT = re.compile(r"\b(\d{4})[-/]?([HQ])([1-4])\b")


def period_text(text: str | None) -> str:
    """Ganti kode periode di dalam kalimat ('pada 2026-H2') dengan nama yang mudah dibaca."""
    if not text:
        return ""
    return _PERIOD_IN_TEXT.sub(lambda m: period_label(m.group(0)), str(text))


def number(value, digits: int = 1) -> str:
    """Angka Indonesia: koma desimal, tanpa nol berlebih untuk bilangan bulat besar."""
    if value is None or value == "":
        return "-"
    return f"{float(value):.{digits}f}".replace(".", ",")


def signed(value, digits: int = 1) -> str:
    if value is None:
        return "-"
    text = f"{float(value):+.{digits}f}".replace(".", ",")
    return text.replace("-", "−")


def plain(value) -> str:
    """Bilangan tanpa nol di belakang koma: 4.0 -> '4', 3.5 -> '3,5'."""
    if value is None:
        return "-"
    return f"{float(value):g}".replace(".", ",")


def long_date(value) -> str:
    """'28 Jan 2027'; terima date/datetime/string ISO."""
    if value in (None, ""):
        return "-"
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value[:19])
        except ValueError:
            return value
    if isinstance(value, datetime):
        value = value.date()
    if isinstance(value, date):
        return f"{value.day} {MONTHS[value.month - 1]} {value.year}"
    return str(value)


def month_label(value: str | None) -> str:
    """'2026-07' -> 'Jul 2026'; lainnya apa adanya."""
    m = re.fullmatch(r"(\d{4})-(\d{2})", str(value or "").strip())
    if m and 1 <= int(m.group(2)) <= 12:
        return f"{MONTHS[int(m.group(2)) - 1]} {m.group(1)}"
    return str(value) if value else "-"
