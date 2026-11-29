import time

from fastapi import Request
from fastapi.templating import Jinja2Templates

from . import copy as ui

_REVIEW_COUNT = {"at": 0.0, "n": 0}


def _review_badge() -> int:
    """Jumlah orang yang perlu ditinjau untuk lencana menu; di-cache 20 detik agar halaman tetap ringan."""
    now = time.monotonic()
    if now - _REVIEW_COUNT["at"] > 20:
        try:
            from .services import repository

            _REVIEW_COUNT["n"] = len(repository.review_people())
        except Exception:  # noqa: BLE001 - lencana tidak boleh merusak halaman
            _REVIEW_COUNT["n"] = 0
        _REVIEW_COUNT["at"] = now
    return _REVIEW_COUNT["n"]


def flash(request: Request, message: str, kind: str = "success") -> None:
    """Pesan singkat setelah aksi (tampil sebagai toast di halaman berikutnya)."""
    request.session.setdefault("flash", []).append({"message": message, "kind": kind})
    _REVIEW_COUNT["at"] = 0.0


def _context(request: Request) -> dict:
    logged_in = bool(request.session.get("hr"))
    path = request.url.path
    nav = []
    for item in ui.NAV:
        if "group" in item:
            nav.append(item)
            continue
        active = (path == "/") if item.get("exact") else any(path == m or path.startswith(m + "/") for m in item["match"])
        nav.append({**item, "active": active, "badge_value": _review_badge() if (logged_in and item.get("badge") == "review") else None})
    messages = request.session.pop("flash", []) if logged_in or request.session.get("flash") else []
    return {"nav": nav, "flashes": messages, "logged_in": logged_in}


templates = Jinja2Templates(directory="templates", context_processors=[_context])


def rating(value) -> str:
    return ui.number(value)


def status_label(value: str | None) -> str:
    return {
        "closed": "Selesai",
        "open": "Berjalan",
        "no_evidence": "Belum ada bukti",
        "open_alert": "Terbuka",
        "ack": "Sudah ditindaklanjuti",
        "dismissed": "Diabaikan",
        "staging": "Menunggu persetujuan",
        "approved": "Disetujui",
        "rejected": "Ditolak",
        # Status aktivitas (tiket 15).
        "belum dimulai": "Belum dimulai",
        "berjalan": "Berjalan",
        "selesai menunggu verifikasi": "Menunggu verifikasi",
        "selesai terverifikasi": "Terverifikasi",
        "dibatalkan": "Dibatalkan",
        # Status program (tiket 23).
        "Draf": "Draf",
        "disetujui": "Disetujui",
        "selesai": "Selesai",
        # Prioritas / dampak / kesiapan.
        "rendah": "Rendah",
        "sedang": "Sedang",
        "tinggi": "Tinggi",
        # Sentimen.
        "positif": "Positif",
        "netral": "Netral",
        "perlu perhatian": "Perlu perhatian",
    }.get(value or "", value or "-")


def percent(value) -> str:
    """Persen progres; None -> 'belum tersedia', bukan 0% (tiket 15)."""
    if value is None:
        return "belum tersedia"
    return f"{float(value):.0f}%"


LABELS = {
    "severity": {"high": "Mendesak", "medium": "Perlu perhatian", "low": "Rendah"},
    "alert_kind": {"new": "Baru", "spike": "Naik tajam"},
    "theme_kind": {"strength": "Kekuatan", "risk": "Perlu perhatian", "pattern": "Pola"},
    "rater": {"self": "Diri sendiri", "peer": "Rekan", "manager": "Atasan", "report": "Bawahan"},
}


def label(value, group: str) -> str:
    """Terjemahkan nilai internal (high/spike/manager/...) ke label Bahasa Indonesia."""
    return LABELS[group].get(value or "", value or "-")


templates.env.filters["label"] = label
templates.env.filters["rating"] = rating
templates.env.filters["status_label"] = status_label
templates.env.filters["percent"] = percent
templates.env.filters["period"] = ui.period_label
templates.env.filters["ptext"] = ui.period_text
templates.env.filters["num"] = ui.number
templates.env.filters["plain"] = ui.plain
templates.env.filters["signed"] = ui.signed
templates.env.filters["date"] = ui.long_date
templates.env.globals["STATUS"] = ui.STATUS
templates.env.globals["SEVERITY_STATUS"] = ui.SEVERITY_STATUS
templates.env.filters["month"] = ui.month_label
