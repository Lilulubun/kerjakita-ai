"""Jawaban pengembangan berdasarkan data tersimpan."""

from . import repository
from ..copy import period_label, long_date


def fmt(value):

    if value is None:
        return "Belum tersedia"

    return f"{float(value):.0f}%"


def result(text, suggestions=None):

    return {
        "answer": text,
        "text": text,
        "citations": [],
        "sources": [],
        "suggestions": suggestions or [],
        "context": None,
        "people": [],
        "source": "fallback"
    }


def development_answer(subject):

    data = repository.idp_report_data(
        subject["id"]
    )

    if not data:

        return result(
            "Data pengembangan karyawan "
            "belum tersedia."
        )

    lines = [
        f"Pengembangan {subject['name']}",
        "",
        f"Jumlah program: "
        f"{len(data['report_programs'])}",
        f"Progres aktivitas: "
        f"{fmt(data['progress'])}",
    ]

    for pr in data["report_programs"]:

        ctx = pr.get(
            "development_context"
        ) or {}

        lines.extend([
            "",
            f"Program: {pr['title']}",
            f"Status: {pr['status']}",
            f"Metode: "
            f"{pr.get('method') or 'Belum ditetapkan'}",
            f"Tujuan: "
            f"{pr.get('goal') or 'Belum ditetapkan'}",
            f"Indikator keberhasilan: "
            f"{pr.get('success_indicator') or 'Belum ditetapkan'}",
        ])

        if ctx.get("indicator"):

            lines.append(
                f"Indikator pengembangan: "
                f"{ctx['indicator']}"
            )

        if ctx.get("cause"):

            lines.append(
                "Hasil klarifikasi tercatat: "
                + str(ctx["cause"])
            )

        if ctx.get("baseline") is not None:

            lines.append(
                f"Kondisi awal: "
                f"{ctx['baseline']}"
            )

        if ctx.get("target") is not None:

            lines.append(
                f"Target: {ctx['target']}"
            )

        lines.append(
            f"Periode pelaksanaan: "
            f"{long_date(pr.get('starts_on'))} "
            f"sampai "
            f"{long_date(pr.get('ends_on'))}"
        )

        lines.append(
            f"Progres program: "
            f"{fmt(pr['individual_progress'])}"
        )

        lines.append(
            f"Aktivitas terverifikasi: "
            f"{pr['individual_verified']} "
            f"dari {pr['individual_total']}"
        )

        if pr["individual_activities"]:

            lines.append("")
            lines.append("Rincian aktivitas:")

            for a in pr["individual_activities"]:

                lines.append(
                    f"- {a['item']} | "
                    f"{a['activity_status']} | "
                    f"Tenggat: "
                    f"{long_date(a.get('due_on'))}"
                )

    if data.get("standalone_activities"):

        lines.append("")
        lines.append(
            "Aktivitas di luar program:"
        )

        for a in data["standalone_activities"]:

            lines.append(
                f"- {a['item']}: "
                f"{a['activity_status']}"
            )

    if not data["report_programs"]:

        lines.append(
            "Belum ada program "
            "pengembangan tersimpan."
        )

    lines.extend([
        "",
        "Progres menunjukkan penyelesaian "
        "aktivitas terverifikasi, bukan "
        "pencapaian tujuan pengembangan.",
        "",
        "Sumber: program IDP dan "
        "catatan aktivitas karyawan."
    ])

    return result("\n".join(lines))


def decision_answer(subject):

    data = repository.decisions_list()

    records = [
        d for d in data["decisions"]
        if d.get("person_id") == subject["id"]
    ]

    lines = [
        f"Catatan keputusan HR terkait "
        f"{subject['name']}"
    ]

    if not records:

        lines.append(
            "Belum tersedia catatan keputusan "
            "untuk karyawan ini."
        )

    for d in records[:10]:

        lines.extend([
            "",
            f"- {d['title']}",
            f"  Tanggal: "
            f"{long_date(d.get('decided_at'))}",
            f"  Dicatat oleh: "
            f"{d.get('decided_by') or '-'}"
        ])

        if d.get("rationale"):

            lines.append(
                "  Dasar keputusan: "
                + str(d["rationale"])
            )

    if len(records) > 10:

        lines.append(
            "Menampilkan 10 catatan terbaru. "
            "Riwayat lengkap tersedia pada "
            "menu Catatan Keputusan."
        )

    lines.append("")
    lines.append(
        "Sumber: catatan keputusan tersimpan."
    )

    return result("\n".join(lines))


def priority_answer():

    data = repository.priority_report_data()

    counts = data["severity_counts"]

    lines = [
        "Ringkasan prioritas pengembangan",
        "",
        f"Karyawan perlu ditinjau: "
        f"{data['needs_review']}",
        f"Perlu ditinjau segera: "
        f"{counts['high']}",
        f"Perlu perhatian: "
        f"{counts['medium']}",
        f"Peninjauan lanjutan: "
        f"{counts['low']}",
        ""
    ]

    for p in data["people_items"]:

        lines.append(
            f"- {p['name']}: "
            f"{p['severity_label']}"
        )

        if p["below"]:

            lines.append(
                "  Di bawah standar: "
                + ", ".join(
                    r["indicator"]
                    for r in p["below"]
                )
            )

        if p["unclear"]:

            lines.append(
                "  Perlu klarifikasi: "
                + ", ".join(
                    r["indicator"]
                    for r in p["unclear"]
                )
            )

    lines.extend([
        "",
        "Urgensi merupakan kebutuhan "
        "peninjauan, bukan klasifikasi "
        "karyawan berkinerja buruk.",
        "",
        "Sumber: laporan prioritas "
        "pengembangan."
    ])

    return result("\n".join(lines))


def team_answer():

    data = repository.organization_report_data()

    lines = [
        "Pola kebutuhan pengembangan organisasi",
        "",
        f"Jumlah karyawan: "
        f"{data['people_count']}",
        f"Karyawan dengan data indikator: "
        f"{data['assessed_people']}",
        ""
    ]

    if data["shared_gaps"]:

        lines.append(
            "Indikator di bawah standar:"
        )

        for g in data["shared_gaps"]:

            lines.append(
                f"- {g['indicator']}: "
                f"{g['count']} dari "
                f"{g['measured']} karyawan "
                "dengan nilai yang "
                "dapat dibandingkan."
            )

    else:

        lines.append(
            "Belum ditemukan pola kesenjangan "
            "pada nilai yang dapat dibandingkan."
        )

    if data["feedback_themes"]:

        lines.append("")
        lines.append("Pola umpan balik:")

        for t in data["feedback_themes"][:5]:

            lines.append(
                f"- {t['label']}: "
                f"{t['n']} kutipan."
            )

    lines.extend([
        "",
        "Frekuensi kesenjangan atau tema "
        "tidak membuktikan penyebab yang sama.",
        "",
        "Sumber: laporan pengembangan organisasi."
    ])

    return result(
        "\n".join(lines),
        [
            "Klarifikasi kebutuhan bersama "
            "sebelum menentukan program kolektif.",
            "Tinjau faktor kompetensi, prosedur, "
            "sumber daya dan dukungan kerja."
        ]
    )


def route(question, subject):

    q = question.lower()

    if subject:

        if any(
            k in q for k in (
                "keputusan",
                "catatan hr",
                "riwayat keputusan"
            )
        ):

            return decision_answer(subject)

        if any(
            k in q for k in (
                "program pengembangan",
                "rencana pengembangan",
                "progres pengembangan",
                "aktivitas pengembangan",
                "target pengembangan",
                "status program",
                "idp"
            )
        ):

            return development_answer(subject)

    else:

        if any(
            k in q for k in (
                "siapa yang perlu ditinjau",
                "prioritas pengembangan",
                "ditinjau terlebih dahulu"
            )
        ):

            return priority_answer()

        if any(
            k in q for k in (
                "kebutuhan pengembangan tim",
                "kebutuhan pengembangan organisasi",
                "kesenjangan tim",
                "pola umpan balik tim"
            )
        ):

            return team_answer()

    return None
