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
    }.get(value or "", value or "-")


templates.env.filters["rating"] = rating
templates.env.filters["status_label"] = status_label
