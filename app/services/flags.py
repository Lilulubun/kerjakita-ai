"""Flag prioritas review — aturan V4 §7 + tiket 23.

Fungsi murni: tidak menyentuh database, bisa dites tanpa Postgres.
Aturan yang dipakai (tercatat supaya bisa diubah tanpa migrasi):

- Periode hanya dibandingkan bila indikator, skala, standar, dan konteksnya sebanding.
  Perubahan skala memblokir flag tren untuk indikator itu (kind `tren_dinonaktifkan`).
- Gap dinilai dari rata-rata peran penilai BILA peran-peran itu sepakat (selisih < 2 poin).
  Bila peran berbeda >= 2 poin, yang muncul adalah `perbedaan_perspektif` — sistem tidak
  merata-rata otomatis dan tidak menyimpulkan gap dari data yang berselisih.
- Penurunan: turun >= 1 poin (skala 1-5) pada satu peran penilai yang sama lintas periode
  sebanding; peran yang turun dicantumkan di alasan.
- Gap persisten: gap pada >= 2 periode sebanding.
- Informasi terbatas: standar tidak ada, atau umpan balik kosong pada periode itu —
  kesimpulan ditahan, bukan diisi asumsi.
- Perkembangan positif: rata-rata sepakat terakhir mencapai/melampaui standar.
- Selisih skor ordinal adalah indikasi kategori, bukan ukuran presisi.
"""
from __future__ import annotations

# Ambang dinyatakan sebagai pecahan rentang skala (skala 1-5 punya rentang 4: 0,5 x 4 = 2 poin; 0,25 x 4 = 1 poin).
PERSPECTIVE_SPLIT_FRACTION = 0.5
DROP_FRACTION = 0.25
DEFAULT_SPAN = 4.0
PERSPECTIVE_SPLIT = DEFAULT_SPAN * PERSPECTIVE_SPLIT_FRACTION
DROP_THRESHOLD = DEFAULT_SPAN * DROP_FRACTION

SEVERITY = {
    "gap_persisten": "high",
    "penurunan": "high",
    "perbedaan_perspektif": "high",
    "gap": "medium",
    "informasi_terbatas": "medium",
    "perkembangan_positif": "low",
    "tren_dinonaktifkan": "low",
}

ROLE_ID = {"manager": "atasan", "peer": "rekan", "self": "diri sendiri", "report": "bawahan"}

KIND_LABEL = {
    "gap": "Di bawah standar",
    "gap_persisten": "Di bawah standar 2 periode berturut-turut",
    "penurunan": "Nilai turun",
    "perbedaan_perspektif": "Pendapat penilai berbeda",
    "informasi_terbatas": "Data belum cukup",
    "perkembangan_positif": "Perkembangan positif",
    "tren_dinonaktifkan": "Tidak dibandingkan (skala berubah)",
}


# Langkah yang diusulkan per jenis flag (V4: klarifikasi dulu, bukan pelatihan otomatis; bukan keputusan promosi/sanksi).
NEXT_STEP = {
    "gap_persisten": "Klarifikasi penyebab bersama atasan dan karyawan (standar jelas? format baku? waktu dan beban cukup?) sebelum memilih tindakan. Jangan langsung menyimpulkan perlu pelatihan.",
    "gap": "Bahas hasil ini dengan atasan dan pantau pada periode berikutnya; belum cukup untuk menyimpulkan pola.",
    "penurunan": "Tanyakan konteks perubahan pada peran penilai yang menilainya turun; kumpulkan contoh konkret.",
    "perbedaan_perspektif": "Minta contoh perilaku dari tiap peran penilai; jangan dirata-rata otomatis, bedanya sendiri adalah informasi.",
    "informasi_terbatas": "Lengkapi standar atau umpan balik tertulis dahulu; kesimpulan ditahan sampai ada dasarnya.",
    "perkembangan_positif": "Catat dan pertahankan; pertimbangkan membagikan praktik baiknya ke tim.",
    "tren_dinonaktifkan": "Samakan skala/standar antarperiode sebelum membandingkan.",
}


def _role_values(assessments: list[dict], person_id: int, cycle: str, indicator: str) -> dict[str, float]:
    """Nilai per peran penilai untuk satu orang, satu periode, satu indikator."""
    values: dict[str, float] = {}
    for a in assessments:
        if a["person_id"] != person_id or a["cycle"] != cycle:
            continue
        ratings = a.get("ratings") or {}
        if indicator in ratings and ratings[indicator] is not None:
            values[a["assessor_role"]] = float(ratings[indicator])
    return values


def agreed_average(values: dict[str, float], span: float = DEFAULT_SPAN) -> float | None:
    """Rata-rata bila peran sepakat (selisih max-min < separuh rentang skala); None bila berselisih."""
    if not values:
        return None
    if max(values.values()) - min(values.values()) >= span * PERSPECTIVE_SPLIT_FRACTION:
        return None
    return sum(values.values()) / len(values)


def review_flags(
    person_id: int,
    cycles: list[str],
    assessments: list[dict],
    indicators: dict[str, float | None],
    scale_changes: set[tuple[int, str, str]] | None = None,
    spans: dict[str, float] | None = None,
) -> list[dict]:
    """Hitung flag review untuk satu orang.

    cycles: periode sebanding, terurut dari terlama ke terbaru.
    assessments: {person_id, cycle, assessor_role, ratings: {indikator: nilai}, feedback_text}.
    indicators: {nama_indikator: standar (target) atau None bila standar tidak ada}.
    scale_changes: {(person_id, indikator, cycle)} tempat skala berubah.
    spans: {indikator: rentang skala (maks - min)}; bawaan 4 (skala 1-5).
    """
    scale_changes = scale_changes or set()
    flags: list[dict] = []

    def flag(indicator: str, kind: str, reason: str, rule: str) -> None:
        flags.append(
            {
                "person_id": person_id,
                "indicator": indicator,
                "kind": kind,
                "label": KIND_LABEL[kind],
                "reason": reason,
                "rule": rule,
                "severity": SEVERITY[kind],
            }
        )

    for indicator, target in indicators.items():
        span = (spans or {}).get(indicator, DEFAULT_SPAN)
        split, drop = span * PERSPECTIVE_SPLIT_FRACTION, span * DROP_FRACTION
        # Perubahan skala: tren untuk indikator ini diblokir dari periode itu.
        changed_cycles = {c for (p, i, c) in scale_changes if p == person_id and i == indicator}
        if changed_cycles:
            flag(
                indicator,
                "tren_dinonaktifkan",
                f"Skala penilaian {indicator} berubah pada {sorted(changed_cycles)[0]}, "
                "jadi nilainya tidak dibandingkan dengan periode sebelumnya.",
                "Periode hanya dibandingkan bila skalanya sama.",
            )
        comparable = [c for c in cycles if c not in changed_cycles]
        if target is None:
            flag(
                indicator,
                "informasi_terbatas",
                f"Standar {indicator} belum ditetapkan, jadi belum bisa dinilai di bawah atau di atas standar.",
                "Tanpa standar, sistem hanya menampilkan nilai, tidak menyimpulkan.",
            )
            continue
        # Umpan balik kosong pada periode terbaru -> informasi terbatas.
        latest = cycles[-1] if cycles else None
        if latest is not None:
            texts = [
                (a.get("feedback_text") or "").strip()
                for a in assessments
                if a["person_id"] == person_id and a["cycle"] == latest
            ]
            if texts and all(not t for t in texts):
                flag(
                    indicator,
                    "informasi_terbatas",
                    f"Tidak ada umpan balik tertulis pada {latest}, jadi alasan di balik nilai belum bisa dibaca.",
                    "Kolom kosong bukan bukti.",
                )
        # Gap per periode (rata-rata sepakat) + perbedaan perspektif.
        gaps: list[str] = []
        for cycle in comparable:
            values = _role_values(assessments, person_id, cycle, indicator)
            if not values:
                continue
            if max(values.values()) - min(values.values()) >= split:
                parts = ", ".join(f"{role} {v:g}" for role, v in sorted(values.items()))
                flag(
                    indicator,
                    "perbedaan_perspektif",
                    f"Penilaian {indicator} pada {cycle} berbeda jauh antarpenilai ({parts}), jadi tidak dirata-rata.",
                    "Bila nilai antarpenilai berbeda cukup jauh, perbedaannya sendiri yang dilaporkan.",
                )
                continue
            avg = sum(values.values()) / len(values)
            if avg < target:
                gaps.append(cycle)
                flag(
                    indicator,
                    "gap",
                    f"Rata-rata {indicator} pada {cycle} adalah {avg:g}, di bawah standar {target:g}.",
                    "Nilai rata-rata lebih rendah dari standar.",
                )
        if len(gaps) >= 2:
            flag(
                indicator,
                "gap_persisten",
                f"{indicator} di bawah standar pada {len(gaps)} periode berturut-turut "
                f"({', '.join(gaps)}).",
                "Di bawah standar pada dua periode atau lebih yang sebanding.",
            )
        # Penurunan per peran penilai lintas periode sebanding.
        for role in ("manager", "peer", "self", "report"):
            series = []
            for cycle in comparable:
                values = _role_values(assessments, person_id, cycle, indicator)
                if role in values:
                    series.append((cycle, values[role]))
            for (c0, v0), (c1, v1) in zip(series, series[1:]):
                if v0 - v1 >= drop:
                    flag(
                        indicator,
                        "penurunan",
                        f"{indicator} turun dari {v0:g} ke {v1:g} menurut {ROLE_ID.get(role, role)} "
                        f"({c0} ke {c1}).",
                        "Turun seperempat rentang skala (1 poin pada skala 1–5) atau lebih.",
                    )
        # Perkembangan positif: rata-rata sepakat terbaru mencapai standar.
        if comparable:
            values = _role_values(assessments, person_id, comparable[-1], indicator)
            avg = agreed_average(values, span)
            if avg is not None and avg >= target:
                prev = None
                for cycle in reversed(comparable[:-1]):
                    prev_values = _role_values(assessments, person_id, cycle, indicator)
                    prev = agreed_average(prev_values, span)
                    if prev is not None:
                        break
                if prev is None or prev < target:
                    flag(
                        indicator,
                        "perkembangan_positif",
                        f"{indicator} mencapai standar {target:g} pada {comparable[-1]} "
                        f"(rata-rata {avg:g}).",
                        "Rata-rata terbaru memenuhi atau melampaui standar.",
                    )
    return flags


def score_change(values_by_cycle: list[tuple[str, float | None]]) -> float | None:
    """Perubahan skor = terbaru - awal sebanding; None bila tidak ada pengukuran lanjutan."""
    measured = [(c, v) for c, v in values_by_cycle if v is not None]
    if len(measured) < 2:
        return None
    return measured[-1][1] - measured[0][1]


def theme_frequency(linked_feedback: int, total_feedback: int) -> float | None:
    """Frekuensi tema = feedback unik terkait tema / total feedback relevan.

    Multi-label bisa membuat total > 100% bila dijumlahkan lintas tema.
    """
    if total_feedback <= 0:
        return None
    return linked_feedback / total_feedback


def unique_people_with_open_flags(flags: list[dict]) -> int:
    """Jumlah karyawan unik dengan flag review terbuka — jangan menjumlahkan alert."""
    return len({f["person_id"] for f in flags if f["kind"] != "perkembangan_positif"})
