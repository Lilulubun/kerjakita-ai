
"""Monitoring dan evaluasi hasil pengembangan."""

import json
import re
from datetime import date

from ..db import connect, query
from .idp_activities import get_idp_context


def percentage(value):

    match = re.match(
        r"^\s*(\d+(?:[.,]\d+)?)\s*%",
        str(value or "")
    )

    if not match:
        return None

    number = float(
        match.group(1).replace(",", ".")
    )

    return number if 0 <= number <= 100 else None


def monitoring_context(program_id, activities):

    counts = {
        "belum dimulai": 0,
        "berjalan": 0,
        "selesai menunggu verifikasi": 0,
        "selesai terverifikasi": 0,
        "dibatalkan": 0,
    }

    for item in activities:

        status = item.get("activity_status")

        if status in counts:
            counts[status] += 1

    total = (
        len(activities) - counts["dibatalkan"]
    )

    verified = counts["selesai terverifikasi"]

    context = get_idp_context(program_id) or {}

    baseline = percentage(context.get("baseline"))
    target = percentage(context.get("target"))

    evaluations = query(
        """
        select actor, created_at, detail
        from audit_log
        where entity_type = 'program'
          and entity_id = %s
          and action = 'evaluasi_hasil_idp'
        order by created_at desc, id desc
        """,
        (program_id,)
    )

    latest = (
        evaluations[0]["detail"]
        if evaluations else None
    )

    return {
        "counts": counts,
        "total": total,
        "verified": verified,
        "progress": (
            verified / total * 100
            if total else None
        ),
        "baseline": baseline,
        "target": target,
        "latest": latest,
        "evaluations": evaluations,
        "supported": (
            baseline is not None
            and target is not None
            and target > baseline
        )
    }


def save_evaluation(
    program_id, actor, passed,
    measured, measured_on, note
):

    context = get_idp_context(program_id)

    if not context:
        raise ValueError(
            "Konteks pengembangan belum tersedia."
        )

    baseline = percentage(context.get("baseline"))
    target = percentage(context.get("target"))

    if (
        baseline is None
        or target is None
        or target <= baseline
    ):
        raise ValueError(
            "Evaluasi persentase belum didukung "
            "untuk ukuran keberhasilan ini."
        )

    if measured <= 0 or not 0 <= passed <= measured:
        raise ValueError(
            "Jumlah hasil pengukuran tidak valid."
        )

    try:
        measurement_date = date.fromisoformat(
            measured_on
        )

    except ValueError:
        raise ValueError(
            "Tanggal pengukuran tidak valid."
        )

    if measurement_date > date.today():
        raise ValueError(
            "Tanggal pengukuran tidak boleh "
            "berada di masa depan."
        )

    note = note.strip()

    if not note or len(note) > 4000:
        raise ValueError(
            "Bukti pengukuran wajib diisi, "
            "maksimal 4000 karakter."
        )

    actual = passed / measured * 100

    with connect() as conn, conn.cursor() as cur:

        cur.execute(
            """
            select status, starts_on, ends_on
            from programs
            where id = %s
            for update
            """,
            (program_id,)
        )

        program = cur.fetchone()

        if (
            not program
            or program["status"]
            not in {
                "disetujui", "berjalan", "selesai"
            }
        ):
            raise ValueError(
                "Program belum dapat dievaluasi."
            )

        if (
            program["starts_on"]
            and measurement_date < program["starts_on"]
        ):
            raise ValueError(
                "Tanggal pengukuran mendahului "
                "awal pelaksanaan program."
            )

        payload = {
            "baseline": baseline,
            "target": target,
            "actual": actual,
            "passed": passed,
            "measured": measured,
            "measured_on": measured_on,
            "change": actual - baseline,
            "target_met": actual >= target,
            "indicator": context.get("measure"),
            "person_id": context.get("person_id"),
            "note": note,
            "phase": (
                "akhir"
                if program["ends_on"]
                and measurement_date
                >= program["ends_on"]
                else "sementara"
            )
        }

        cur.execute(
            """
            insert into audit_log
                (actor, action, entity_type,
                 entity_id, detail)
            values
                (%s,'evaluasi_hasil_idp',
                 'program',%s,%s::jsonb)
            """,
            (
                actor,
                program_id,
                json.dumps(
                    payload,
                    ensure_ascii=False
                )
            )
        )

        conn.commit()
