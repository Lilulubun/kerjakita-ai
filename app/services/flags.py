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

PERSPECTIVE_SPLIT = 2.0
DROP_THRESHOLD = 1.0

SEVERITY = {
    "gap_persisten": "high",
    "penurunan": "high",
    "perbedaan_perspektif": "high",
    "gap": "medium",
    "informasi_terbatas": "medium",
    "perkembangan_positif": "low",
    "tren_dinonaktifkan": "low",
}

KIND_LABEL = {
    "gap": "Gap terhadap standar",
    "gap_persisten": "Gap persisten",
    "penurunan": "Penurunan skor",
    "perbedaan_perspektif": "Perbedaan perspektif",
    "informasi_terbatas": "Informasi terbatas",
    "perkembangan_positif": "Perkembangan positif",
    "tren_dinonaktifkan": "Tren dinonaktifkan",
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


def agreed_average(values: dict[str, float]) -> float | None:
    """Rata-rata bila peran sepakat (selisih max-min < 2); None bila berselisih."""
    if not values:
        return None
    if max(values.values()) - min(values.values()) >= PERSPECTIVE_SPLIT:
        return None
    return sum(values.values()) / len(values)


def review_flags(
    person_id: int,
    cycles: list[str],
    assessments: list[dict],
    indicators: dict[str, float | None],
    scale_changes: set[tuple[int, str, str]] | None = None,
) -> list[dict]:
    """Hitung flag review untuk satu orang.

    cycles: periode sebanding, terurut dari terlama ke terbaru.
    assessments: {person_id, cycle, assessor_role, ratings: {indikator: nilai}, feedback_text}.
    indicators: {nama_indikator: standar (target) atau None bila standar tidak ada}.
    scale_changes: {(person_id, indikator, cycle)} tempat skala berubah.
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
        # Perubahan skala: tren untuk indikator ini diblokir dari periode itu.
        changed_cycles = {c for (p, i, c) in scale_changes if p == person_id and i == indicator}
        if changed_cycles:
            flag(
                indicator,
                "tren_dinonaktifkan",
                f"Skala penilaian {indicator} berubah pada {sorted(changed_cycles)[0]}; "
                "tren lintas periode tidak dibandingkan.",
                "V4 §4: periode hanya dibandingkan bila skala sebanding.",
            )
        comparable = [c for c in cycles if c not in changed_cycles]
        if target is None:
            flag(
                indicator,
                "informasi_terbatas",
                f"Standar {indicator} belum tersedia; klaim gap tidak dibuat.",
                "V4 §7: tanpa standar, hanya deskripsi.",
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
                    f"Tidak ada umpan balik tertulis pada {latest}; kesimpulan ditahan.",
                    "V4 §4: kolom kosong bukan bukti.",
                )
        # Gap per periode (rata-rata sepakat) + perbedaan perspektif.
        gaps: list[str] = []
        for cycle in comparable:
            values = _role_values(assessments, person_id, cycle, indicator)
            if not values:
                continue
            if max(values.values()) - min(values.values()) >= PERSPECTIVE_SPLIT:
                parts = ", ".join(f"{role} {v:g}" for role, v in sorted(values.items()))
                flag(
                    indicator,
                    "perbedaan_perspektif",
                    f"Penilaian {indicator} pada {cycle} berselisih: {parts} "
                    "(selisih >= 2 poin); tidak dirata-rata.",
                    "V4 §7: perbedaan perspektif, jangan dirata-rata otomatis.",
                )
                continue
            avg = sum(values.values()) / len(values)
            if avg < target:
                gaps.append(cycle)
                flag(
                    indicator,
                    "gap",
                    f"Rata-rata {indicator} pada {cycle} {avg:g}, di bawah standar {target:g}.",
                    "V4 §7: aktual < standar.",
                )
        if len(gaps) >= 2:
            flag(
                indicator,
                "gap_persisten",
                f"{indicator} di bawah standar pada {len(gaps)} periode sebanding "
                f"({', '.join(gaps)}).",
                "V4 §7: gap >= 2 periode sebanding.",
            )
        # Penurunan per peran penilai lintas periode sebanding.
        for role in ("manager", "peer", "self", "report"):
            series = []
            for cycle in comparable:
                values = _role_values(assessments, person_id, cycle, indicator)
                if role in values:
                    series.append((cycle, values[role]))
            for (c0, v0), (c1, v1) in zip(series, series[1:]):
                if v0 - v1 >= DROP_THRESHOLD:
                    flag(
                        indicator,
                        "penurunan",
                        f"{indicator} turun {v0:g} → {v1:g} menurut peran {role} "
                        f"({c0} ke {c1}).",
                        "V4 §7: penurunan >= 1 poin.",
                    )
        # Perkembangan positif: rata-rata sepakat terbaru mencapai standar.
        if comparable:
            values = _role_values(assessments, person_id, comparable[-1], indicator)
            avg = agreed_average(values)
            if avg is not None and avg >= target:
                prev = None
                for cycle in reversed(comparable[:-1]):
                    prev_values = _role_values(assessments, person_id, cycle, indicator)
                    prev = agreed_average(prev_values)
                    if prev is not None:
                        break
                if prev is None or prev < target:
                    flag(
                        indicator,
                        "perkembangan_positif",
                        f"{indicator} mencapai standar {target:g} pada {comparable[-1]} "
                        f"(rata-rata {avg:g}).",
                        "V4 §7: memenuhi/melampaui standar.",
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
