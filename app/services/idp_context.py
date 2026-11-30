
"""Konfirmasi kebutuhan dan penyusunan draf program."""

import json
from datetime import date

from ..db import connect, query


def current_context(person_id):

    from . import repository

    from .development import (
        build_recommendations,
        enrich_recommendations
    )

    from .development_review import load_reviews

    detail = repository.person_detail(person_id)

    if detail is None:
        raise ValueError("Karyawan tidak ditemukan.")

    profile = detail.get("profile")

    recommendations = enrich_recommendations(
        profile,
        build_recommendations(
            profile,
            detail.get("evidence", [])
        )
    )

    reviews = load_reviews(
        person_id,
        profile,
        recommendations
    )

    return profile, recommendations, reviews


def load_confirmations(person_id, profile, reviews):

    if not profile:
        return {}

    rows = query(
        """
        select d.id, d.decided_at,
               d.decided_by, a.detail
        from audit_log a
        join decisions d on d.id = a.entity_id
        where a.entity_type = 'decision'
          and a.action = 'konfirmasi_pengembangan'
          and d.person_id = %s
          and a.detail->>'cycle' = %s
        order by d.decided_at desc, d.id desc
        """,
        (person_id, profile.get("cycle"))
    )

    result = {}

    for row in rows:

        item = row["detail"]
        name = item["indicator"]

        if name in result:
            continue

        review = reviews.get(name, {})

        current = (
            review.get("decision_id")
            == item.get("review_id")
            and review.get("version")
            == item.get("version")
            and review.get("status")
            in {"approved", "revision"}
        )

        result[name] = {
            **item,
            "id": row["id"],
            "current": current,
            "actor": row["decided_by"],
            "date": row["decided_at"]
        }

    return result


def confirm_need(
    person_id, actor, indicator,
    review_id, version, status,
    choice, other_cause, note
):

    profile, recs, reviews = current_context(
        person_id
    )

    rec = recs.get(indicator, {})
    review = reviews.get(indicator, {})

    if rec.get("status") != "pengembangan":
        raise ValueError(
            "Indikator belum dapat ditetapkan "
            "sebagai kebutuhan pengembangan."
        )

    if (
        review.get("status")
        not in {"approved", "revision"}
        or review.get("decision_id") != review_id
        or review.get("version") != version
    ):
        raise ValueError(
            "Tinjau rekomendasi terbaru dahulu."
        )

    if status not in {"pending", "confirmed"}:
        raise ValueError("Status tidak valid.")

    note = note.strip()

    if not note or len(note) > 4000:
        raise ValueError(
            "Dasar klarifikasi wajib diisi, "
            "maksimal 4000 karakter."
        )

    cause = ""
    action = ""

    if status == "confirmed":

        actions = rec.get("actions", [])

        if choice == "other":

            cause = other_cause.strip()

            if not cause or len(cause) > 1000:
                raise ValueError(
                    "Tuliskan penyebab yang ditemukan."
                )

        else:

            try:
                index = int(choice)

                if index < 0:
                    raise ValueError()

                cause, action = actions[index]

            except (ValueError, IndexError):
                raise ValueError(
                    "Pilih penyebab yang sesuai."
                )

    payload = {
        "indicator": indicator,
        "cycle": profile.get("cycle"),
        "review_id": review_id,
        "version": version,
        "status": status,
        "cause": cause,
        "action": action,
        "note": note
    }

    title = (
        "Hasil klarifikasi: " + indicator
    )

    rationale = (
        "Periode: " + str(payload["cycle"])
        + "\nStatus: "
        + (
            "Penyebab dikonfirmasi"
            if status == "confirmed"
            else "Belum terkonfirmasi"
        )
        + "\nPenyebab: "
        + (cause or "Belum ditemukan")
        + "\nDasar klarifikasi: " + note
    )

    with connect() as conn, conn.cursor() as cur:

        cur.execute(
            """
            insert into decisions
                (person_id, title, rationale, decided_by)
            values (%s,%s,%s,%s)
            returning id
            """,
            (person_id, title, rationale, actor)
        )

        did = cur.fetchone()["id"]

        cur.execute(
            """
            insert into audit_log
                (actor, action, entity_type,
                 entity_id, detail)
            values
                (%s,'konfirmasi_pengembangan',
                 'decision',%s,%s::jsonb)
            """,
            (
                actor, did,
                json.dumps(
                    payload,
                    ensure_ascii=False,
                    default=str
                )
            )
        )

        conn.commit()

    return did


def create_idp_draft(
    person_id, actor, indicator,
    confirmation_id, title, goal,
    method, baseline, target,
    measure, support, owner,
    starts_on, ends_on, cycle_id
):

    profile, recs, reviews = current_context(
        person_id
    )

    confirmations = load_confirmations(
        person_id,
        profile,
        reviews
    )

    confirmed = confirmations.get(indicator)

    if (
        not confirmed
        or not confirmed["current"]
        or confirmed["status"] != "confirmed"
        or confirmed["id"] != confirmation_id
    ):
        raise ValueError(
            "Konfirmasi kebutuhan terbaru "
            "belum tersedia."
        )

    fields = [
        title, goal, baseline, target,
        measure, support, owner
    ]

    if any(
        not v.strip() or len(v) > 2000
        for v in fields
    ):
        raise ValueError(
            "Seluruh komponen draf wajib diisi."
        )

    if method not in {
        "Pelatihan", "Project", "Coaching"
    }:
        raise ValueError("Metode tidak valid.")

    try:
        start = date.fromisoformat(starts_on)
        end = date.fromisoformat(ends_on)

    except ValueError:
        raise ValueError(
            "Tanggal mulai dan selesai wajib valid."
        )

    if end < start:
        raise ValueError(
            "Tanggal selesai mendahului tanggal mulai."
        )

    with connect() as conn, conn.cursor() as cur:

        # Mencegah pembuatan draf ganda
        # dari konfirmasi yang sama.

        cur.execute(
            "select pg_advisory_xact_lock(%s::bigint)",
            (confirmation_id,)
        )

        cur.execute(
            """
            select entity_id
            from audit_log
            where action = 'idp_dari_klarifikasi'
              and detail->>'confirmation_id' = %s
            limit 1
            """,
            (str(confirmation_id),)
        )

        if cur.fetchone():
            raise ValueError(
                "Draf dari konfirmasi ini sudah dibuat."
            )

        cur.execute(
            "select id from cycles where id = %s",
            (cycle_id,)
        )

        if cur.fetchone() is None:
            raise ValueError(
                "Periode program tidak tersedia."
            )

        success_text = (
            measure.strip()
            + " | Baseline: " + baseline.strip()
            + " | Target: " + target.strip()
        )

        goal_text = (
            goal.strip()
            + "\nArea: " + indicator
            + "\nDukungan: " + support.strip()
            + "\nPenanggung jawab: " + owner.strip()
        )

        cur.execute(
            """
            insert into programs
                (title, goal, method,
                 starts_on, ends_on, status,
                 success_indicator,
                 cycle_id, created_by)
            values
                (%s,%s,%s,%s,%s,'Draf',%s,%s,%s)
            returning id
            """,
            (
                title.strip(), goal_text, method,
                start, end, success_text,
                cycle_id, actor
            )
        )

        pid = cur.fetchone()["id"]

        cur.execute(
            """
            insert into program_participants
                (program_id, person_id)
            values (%s,%s)
            """,
            (pid, person_id)
        )

        payload = {
            "confirmation_id": confirmation_id,
            "person_id": person_id,
            "indicator": indicator,
            "cause": confirmed["cause"],
            "confirmation": confirmed,
            "baseline": baseline,
            "target": target,
            "measure": measure,
            "support": support,
            "owner": owner,
            "title": title,
            "goal": goal,
            "method": method,
            "starts_on": starts_on,
            "ends_on": ends_on,
            "cycle_id": cycle_id
        }

        cur.execute(
            """
            insert into audit_log
                (actor, action, entity_type,
                 entity_id, detail)
            values
                (%s,'idp_dari_klarifikasi',
                 'program',%s,%s::jsonb)
            """,
            (
                actor, pid,
                json.dumps(
                    payload,
                    ensure_ascii=False,
                    default=str
                )
            )
        )

        conn.commit()

    return pid
