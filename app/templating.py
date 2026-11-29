from fastapi.templating import Jinja2Templates

templates = Jinja2Templates(directory="templates")


def rating(value) -> str:
    if value is None:
        return "-"
    return f"{float(value):.1f}"


def status_label(value: str | None) -> str:
    return {
        "closed": "Tertutup",
        "open": "Belum tertutup",
        "no_evidence": "Tanpa bukti",
        "open_alert": "Terbuka",
        "ack": "Ditindaklanjuti",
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
    "severity": {"high": "Tinggi", "medium": "Sedang", "low": "Rendah"},
    "alert_kind": {"new": "Baru", "spike": "Lonjakan"},
    "theme_kind": {"strength": "Kekuatan", "risk": "Risiko", "pattern": "Pola"},
    "rater": {"self": "Diri sendiri", "peer": "Rekan", "manager": "Atasan", "report": "Bawahan"},
}


def label(value, group: str) -> str:
    """Terjemahkan nilai internal (high/spike/manager/...) ke label Bahasa Indonesia."""
    return LABELS[group].get(value or "", value or "-")


templates.env.filters["label"] = label
templates.env.filters["rating"] = rating
templates.env.filters["status_label"] = status_label
templates.env.filters["percent"] = percent
