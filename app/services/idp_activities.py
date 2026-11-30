
"""Usulan aktivitas IDP dan persetujuan oleh HR."""

import json
from datetime import date, timedelta

from ..db import connect, one


def get_idp_context(program_id):

    row = one(
        """
        select detail from audit_log
        where entity_type = 'program'
          and entity_id = %s
          and action = 'idp_dari_klarifikasi'
        order by id desc
        limit 1
        """,
        (program_id,)
    )

    return row["detail"] if row else None


def suggest_activities(program, context):

    if not context:
        return []

    start = program.get("starts_on")
    end = program.get("ends_on")

    if not start or not end or end < start:
        return []

    indicator = context.get("indicator", "")
    cause = context.get("cause", "")

    if (
        indicator.casefold() == "ketelitian dokumen"
        and cause.casefold()
        == "prosedur pemeriksaan belum jelas"
    ):

        items = [
            (
                "Identifikasi standar pemeriksaan dokumen",
                "Daftar kriteria pemeriksaan yang disepakati atasan."
            ),
            (
                "Penyusunan checklist pemeriksaan akhir",
                "Checklist yang ditinjau dan disetujui atasan."
            ),
            (
                "Penerapan checklist pada pekerjaan aktual",
                "Dokumen dan catatan pemeriksaan menggunakan checklist."
            ),
            (
                "Evaluasi hasil dan umpan balik",
                "Hasil pengukuran dokumen dan catatan evaluasi atasan."
            ),
        ]

    else:

        items = [
            (
                "Persiapan dan penetapan standar pelaksanaan",
                "Standar, kebutuhan dan sumber daya disepakati."
            ),
            (
                "Persiapan tindakan pengembangan",
                "Rencana pelaksanaan ditinjau bersama atasan."
            ),
            (
                "Pelaksanaan tindakan pengembangan",
                "Catatan pelaksanaan dan hasil pekerjaan."
            ),
            (
                "Evaluasi pencapaian target",
                "Hasil pengukuran dan umpan balik atasan."
            ),
        ]

    days = (end - start).days

    fractions = [0.10, 0.23, 0.88, 1.0]

    return [
        {
            "item": item,
            "expected_evidence": evidence,
            "due_on": (
                start + timedelta(
                    days=round(days * fraction)
                )
            ).isoformat()
        }
        for (item, evidence), fraction
        in zip(items, fractions)
    ]


def approve_activities(
    program_id, actor, items,
    due_dates, expected_evidence,
    approval_note
):

    from .idp_context import (
        current_context,
        load_confirmations
    )

    context = get_idp_context(program_id)

    if not context:
        raise ValueError(
            "Program tidak memiliki konteks IDP."
        )

    person_id = context["person_id"]
    indicator = context["indicator"]

    profile, recs, reviews = current_context(
        person_id
    )

    confirmations = load_confirmations(
        person_id, profile, reviews
    )

    conf = confirmations.get(indicator)

    if (
        not conf
        or not conf["current"]
        or conf["status"] != "confirmed"
        or conf["id"] != context["confirmation_id"]
    ):
        raise ValueError(
            "Konfirmasi kebutuhan perlu ditinjau ulang."
        )

    if not (
        len(items) == len(due_dates)
        == len(expected_evidence)
    ):
        raise ValueError("Data aktivitas tidak lengkap.")

    if not 1 <= len(items) <= 12:
        raise ValueError("Jumlah aktivitas tidak valid.")

    if not approval_note.strip():
        raise ValueError(
            "Dasar persetujuan wajib diisi."
        )

    with connect() as conn, conn.cursor() as cur:

        cur.execute(
            """
            select * from programs
            where id = %s
            for update
            """,
            (program_id,)
        )

        program = cur.fetchone()

        if (
            not program
            or program["status"] != "Draf"
        ):
            raise ValueError(
                "Hanya program draf dapat disetujui."
            )

        if not (
            program["starts_on"]
            and program["ends_on"]
            and program["cycle_id"]
        ):
            raise ValueError(
                "Periode program belum lengkap."
            )

        cur.execute(
            """
            select person_id
            from program_participants
            where program_id = %s
            """,
            (program_id,)
        )

        participants = [
            r["person_id"]
            for r in cur.fetchall()
        ]

        if participants != [person_id]:
            raise ValueError(
                "Fitur ini khusus program individu."
            )

        cur.execute(
            """
            select id from plans
            where program_id = %s
            limit 1
            """,
            (program_id,)
        )

        if cur.fetchone():
            raise ValueError(
                "Aktivitas sudah tersedia."
            )

        cur.execute(
            """
            select i.id
            from indicators i
            join people p on p.role_id = i.role_id
            where p.id = %s and i.name = %s
            """,
            (person_id, indicator)
        )

        ind = cur.fetchone()

        if not ind:
            raise ValueError(
                "Indikator program tidak ditemukan."
            )

        validated = []

        for item, due, evidence in zip(
            items, due_dates, expected_evidence
        ):

            item = item.strip()
            evidence = evidence.strip()

            if (
                not item or not evidence
                or len(item) > 2000
                or len(evidence) > 2000
            ):
                raise ValueError(
                    "Judul dan bukti aktivitas wajib diisi."
                )

            try:
                due_on = date.fromisoformat(due)

            except ValueError:
                raise ValueError(
                    "Tanggal tenggat tidak valid."
                )

            if not (
                program["starts_on"]
                <= due_on
                <= program["ends_on"]
            ):
                raise ValueError(
                    "Tenggat harus dalam periode program."
                )

            validated.append(
                (item, due_on, evidence)
            )

        if len({
            item.casefold()
            for item, _, _ in validated
        }) != len(validated):
            raise ValueError(
                "Aktivitas tidak boleh berulang."
            )

        for item, due, evidence in validated:

            cur.execute(
                """
                insert into plans
                    (person_id, cycle_id, item,
                     indicator_id, status, due_on,
                     program_id, activity_status)
                values
                    (%s,%s,%s,%s,'open',%s,
                     %s,'belum dimulai')
                returning id
                """,
                (
                    person_id,
                    program["cycle_id"],
                    item,
                    ind["id"],
                    due,
                    program_id
                )
            )

            activity_id = cur.fetchone()["id"]

            cur.execute(
                """
                insert into audit_log
                    (actor, action, entity_type,
                     entity_id, detail)
                values
                    (%s,'aktivitas_idp_disetujui',
                     'plan',%s,%s::jsonb)
                """,
                (
                    actor,
                    activity_id,
                    json.dumps({
                        "program_id": program_id,
                        "expected_evidence": evidence,
                        "due_on": due.isoformat()
                    }, ensure_ascii=False)
                )
            )

        cur.execute(
            """
            update programs
            set status = 'disetujui'
            where id = %s
            """,
            (program_id,)
        )

        cur.execute(
            """
            insert into audit_log
                (actor, action, entity_type,
                 entity_id, detail)
            values
                (%s,'program_idp_disetujui',
                 'program',%s,%s::jsonb)
            """,
            (
                actor,
                program_id,
                json.dumps({
                    "approval_note": approval_note,
                    "activity_count": len(validated),
                    "confirmation_id":
                        context["confirmation_id"]
                }, ensure_ascii=False)
            )
        )

        conn.commit()
