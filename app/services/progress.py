"""Rumus progres pengembangan — tiket 15 (adopsi §12 panduan: hanya yang terverifikasi).

- Progres = aktivitas selesai terverifikasi / total aktivitas disetujui x 100%.
- Status aktivitas: belum dimulai, berjalan, selesai menunggu verifikasi,
  selesai terverifikasi, dibatalkan. Hanya 'selesai terverifikasi' yang dihitung.
- 'dibatalkan' tidak masuk penyebut. Penyebut nol -> None ("belum tersedia"), bukan 0%.
- Progres tim = aktivitas unik selesai terverifikasi / total aktivitas unik disetujui
  dalam cakupan tim — bukan rata-rata persentase program.
- Progres dibedakan dari keberhasilan: 100% aktivitas selesai tidak sama dengan
  tujuan tercapai (evaluasi terpisah).
"""
from __future__ import annotations

from datetime import date

VERIFIED = "selesai terverifikasi"
CANCELLED = "dibatalkan"


def activity_progress(activities: list[dict]) -> float | None:
    """Progres satu orang/program dari daftar aktivitas (dict dengan kunci 'status').

    Aktivitas 'dibatalkan' dikeluarkan dari penyebut. Mengembalikan persen (0-100)
    atau None bila tidak ada aktivitas disetujui.
    """
    approved = [a for a in activities if a.get("status") != CANCELLED]
    if not approved:
        return None
    done = sum(1 for a in approved if a.get("status") == VERIFIED)
    return done / len(approved) * 100


def team_progress(activities: list[dict]) -> float | None:
    """Progres tim: aktivitas unik (dedupe berdasarkan 'id') dalam cakupan tim."""
    seen: dict = {}
    for a in activities:
        seen.setdefault(a.get("id"), a)
    return activity_progress(list(seen.values()))


def monthly_cumulative(
    verified_dates: list[date],
    baseline_total: int,
    months: list[tuple[int, int]],
) -> list[dict]:
    """Grafik penyelesaian bulanan: akumulasi aktivitas selesai terverifikasi
    sampai akhir bulan / total baseline periode (baseline dibekukan).

    verified_dates: tanggal verifikasi tiap aktivitas. months: [(tahun, bulan)]
    terurut. Draf dan aktivitas di luar baseline tidak masuk daftar ini.
    """
    out = []
    for year, month in months:
        end = date(year, month, 1)
        # Akhir bulan: hari pertama bulan berikut dikurangi satu hari.
        if month == 12:
            end = date(year + 1, 1, 1)
        else:
            end = date(year, month + 1, 1)
        done = sum(1 for d in verified_dates if d < end)
        out.append(
            {
                "year": year,
                "month": month,
                "label": f"{year}-{month:02d}",
                "done": done,
                "total": baseline_total,
                "percent": (done / baseline_total * 100) if baseline_total > 0 else None,
            }
        )
    return out


def format_percent(value: float | None) -> str:
    """Tampilkan persen; penyebut nol -> 'belum tersedia', bukan 0%."""
    if value is None:
        return "belum tersedia"
    return f"{value:.0f}%"
