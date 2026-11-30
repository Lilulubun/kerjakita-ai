
"""Peninjauan rekomendasi pengembangan oleh HR."""

import hashlib
import json

from ..db import connect, query


DECISION_LABELS = {
    "approved": "Langkah klarifikasi disetujui",
    "revision": "Rekomendasi disesuaikan",
    "rejected": "Rekomendasi ditolak",
}


def recommendation_snapshot(profile, indicator, rec):

    row = next(
        (
            r for r in profile.get("rows", [])
            if r["indicator"] == indicator
        ),
        None
    )

    if row is None or not rec.get("primary"):
        raise ValueError("Rekomendasi tidak tersedia.")

    return {
        "cycle": profile.get("cycle"),
        "indicator": indicator,
        "actual": row.get("value"),
        "target": row.get("target"),
        "gap": row.get("gap"),
        "scale": row.get("scale"),
        "scores_by_role": row.get("by_role"),
        "primary": rec.get("primary"),
        "basis": rec.get("basis"),
        "next_action": rec.get("next_action"),
        "objective": rec.get("objective"),
        "source": "aturan_kontekstual",
        "evidence": [
            {
                "id": e.get("id"),
                "quote": e.get("quote"),
                "role": e.get("assessor_role"),
            }
            for e in rec.get("evidence", [])
        ],
    }


def fingerprint(snapshot):

    raw = json.dumps(
        snapshot,
        ensure_ascii=False,
        sort_keys=True,
        default=str
    )

    return hashlib.sha256(
        raw.encode("utf-8")
    ).hexdigest()


def load_reviews(person_id, profile, recommendations):

    result = {}

    if not profile:
        return result

    for name, rec in recommendations.items():

        snapshot = recommendation_snapshot(
            profile, name, rec
        )

        version = fingerprint(snapshot)

        rows = query(
            """
            select d.id, d.decided_at, d.decided_by,
                   a.detail
            from audit_log a
            join decisions d on d.id = a.entity_id
            where a.entity_type = 'decision'
              and a.action = 'validasi_pengembangan'
              and d.person_id = %s
              and a.detail->>'indicator' = %s
              and a.detail->>'cycle' = %s
            order by d.decided_at desc, d.id desc
            limit 1
            """,
            (
                person_id,
                name,
                profile.get("cycle")
            )
        )

        if not rows:

            result[name] = {
                "status": "pending",
                "label": "Belum ditinjau",
                "version": version
            }

            continue

        last = rows[0]
        detail = last["detail"]

        stale = detail.get("version") != version

        result[name] = {
            "status": (
                "stale" if stale
                else detail.get("decision", "pending")
            ),
            "label": (
                "Perlu ditinjau ulang"
                if stale
                else DECISION_LABELS.get(
                    detail.get("decision"),
                    "Belum ditinjau"
                )
            ),
            "version": version,
            "note": detail.get("note"),
            "revision": detail.get("revision"),
            "actor": last["decided_by"],
            "date": last["decided_at"],
            "decision_id": last["id"],
        }

    return result


def save_review(
    person_id,
    actor,
    snapshot,
    decision,
    note,
    revision=""
):

    if decision not in DECISION_LABELS:
        raise ValueError("Keputusan tidak valid.")

    note = note.strip()
    revision = revision.strip()

    if not note or len(note) > 4000:
        raise ValueError(
            "Alasan keputusan wajib diisi, maksimal 4000 karakter."
        )

    if decision == "revision":
        if not revision or len(revision) > 4000:
            raise ValueError(
                "Usulan penyesuaian wajib diisi."
            )
    else:
        revision = ""

    label = DECISION_LABELS[decision]

    title = (
        label + ": " + snapshot["indicator"]
    )

    rationale = (
        "Periode: " + str(snapshot["cycle"])
        + "\nRekomendasi: " + snapshot["primary"]
        + "\nLangkah: " + snapshot["next_action"]
        + "\nPertimbangan HR: " + note
    )

    if revision:
        rationale += "\nPenyesuaian HR: " + revision

    detail = {
        "indicator": snapshot["indicator"],
        "cycle": snapshot["cycle"],
        "version": fingerprint(snapshot),
        "decision": decision,
        "note": note,
        "revision": revision,
        "snapshot": snapshot,
    }

    # Keputusan dan audit disimpan dalam
    # satu transaksi database.

    with connect() as conn, conn.cursor() as cur:

        cur.execute(
            """
            insert into decisions
                (person_id, title, rationale, decided_by)
            values (%s, %s, %s, %s)
            returning id
            """,
            (
                person_id,
                title,
                rationale,
                actor
            )
        )

        decision_id = cur.fetchone()["id"]

        cur.execute(
            """
            insert into audit_log
                (actor, action, entity_type,
                 entity_id, detail)
            values
                (%s, 'validasi_pengembangan',
                 'decision', %s, %s::jsonb)
            """,
            (
                actor,
                decision_id,
                json.dumps(
                    detail,
                    ensure_ascii=False,
                    default=str
                )
            )
        )

        conn.commit()

    return decision_id
