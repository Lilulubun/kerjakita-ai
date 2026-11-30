"""Jalur tulis layar mockup: program, status aktivitas, prioritas temuan.

Semua tulis menulis jejak audit (audit_log). Status aktivitas memakai 5 tingkat
tiket 15; kolom `status` lama plans ikut disinkronkan (terverifikasi -> closed,
selain itu -> open) supaya daftar aksi dashboard tetap konsisten.
"""
from __future__ import annotations

import json
from datetime import date

from ..db import connect, one

ACTIVITY_STATUSES = (
    "belum dimulai",
    "berjalan",
    "selesai menunggu verifikasi",
    "selesai terverifikasi",
    "dibatalkan",
)
PROGRAM_METHODS = ("Pelatihan", "Project", "Coaching")
PROGRAM_STATUSES = ("Draf", "disetujui", "berjalan", "selesai", "dibatalkan")
PRIORITY_LEVELS = ("rendah", "sedang", "tinggi")


def create_program(
    actor: str,
    title: str,
    goal: str | None,
    method: str | None,
    starts_on: date | None,
    ends_on: date | None,
    success_indicator: str | None,
    cycle_id: int | None,
    participant_ids: list[int],
) -> int:
    """Buat program bersama level tim (status awal Draf) + peserta + audit."""
    if method is not None and method not in PROGRAM_METHODS:
        raise ValueError(f"Metode {method!r} tidak valid (Pelatihan/Project/Coaching).")
    if not title.strip():
        raise ValueError("Judul program wajib diisi.")
    if not participant_ids:
        raise ValueError("Program butuh minimal satu peserta.")
    with connect() as conn, conn.cursor() as cur:
        cur.execute(
            """
            insert into programs (title, goal, method, starts_on, ends_on, status,
                                  success_indicator, cycle_id, created_by)
            values (%s, %s, %s, %s, %s, 'Draf', %s, %s, %s) returning id
            """,
            (title.strip(), goal, method, starts_on, ends_on, success_indicator, cycle_id, actor),
        )
        program_id = cur.fetchone()["id"]
        for person_id in participant_ids:
            cur.execute(
                "insert into program_participants (program_id, person_id) values (%s, %s) on conflict do nothing",
                (program_id, person_id),
            )
        cur.execute(
            "insert into audit_log (actor, action, entity_type, entity_id, detail) values (%s, %s, %s, %s, %s::jsonb)",
            (actor, "program_dibuat", "program", program_id, json.dumps({"title": title.strip()}, ensure_ascii=False)),
        )
        conn.commit()
    return program_id


def update_activity_status(
    actor: str,
    plan_id: int,
    activity_status: str,
    note: str | None = None,
    evidence_id: int | None = None,
) -> dict:
    """Ubah status satu aktivitas + verifikasi + bukti pendukung (opsional).

    Bila status 'selesai terverifikasi', isi verified_by/verified_at dan
    sinkronkan status lama plans ke 'closed'. Bila kembali ke status lain
    (kecuali 'dibatalkan'), status lama kembali 'open'.
    """
    if activity_status not in ACTIVITY_STATUSES:
        raise ValueError(f"Status aktivitas {activity_status!r} tidak valid.")
    plan = one("select * from plans where id = %s", (plan_id,))
    if plan is None:
        raise ValueError(f"Rencana {plan_id} tidak ditemukan.")

    # kk_idp_verification_guard
    if plan.get("program_id"):

        from .idp_activities import get_idp_context

        context = get_idp_context(
            plan["program_id"]
        )

        if context:

            if (
                activity_status
                == "selesai terverifikasi"
                and not (note or "").strip()
            ):
                raise ValueError(
                    "Catatan bukti pemeriksaan "
                    "wajib diisi sebelum verifikasi."
                )


    with connect() as conn, conn.cursor() as cur:
        if activity_status == "selesai terverifikasi":
            cur.execute(
                """
                update plans set activity_status = %s, verified_by = %s, verified_at = now(), status = 'closed'
                where id = %s
                """,
                (activity_status, actor, plan_id),
            )
        elif activity_status == "dibatalkan":
            cur.execute("update plans set activity_status = %s where id = %s", (activity_status, plan_id))
        else:
            cur.execute(
                """
                update plans set activity_status = %s, verified_by = null, verified_at = null, status = 'open'
                where id = %s
                """,
                (activity_status, plan_id),
            )
        if note and note.strip():
            cur.execute(
                """
                insert into plan_activity_evidence (plan_id, note, evidence_id, created_by)
                values (%s, %s, %s, %s)
                """,
                (plan_id, note.strip(), evidence_id, actor),
            )
        cur.execute(
            "insert into audit_log (actor, action, entity_type, entity_id, detail) values (%s, %s, %s, %s, %s::jsonb)",
            (
                actor,
                "status_aktivitas_diubah",
                "plan",
                plan_id,
                json.dumps({"dari": plan["activity_status"], "ke": activity_status}, ensure_ascii=False),
            ),
        )
        conn.commit()
    return one("select * from plans where id = %s", (plan_id,))


def update_alert_priority(
    actor: str,
    alert_id: int,
    impact: str | None,
    readiness: str | None,
    priority: str | None,
    reason: str | None,
) -> dict:
    """HR menilai Dampak/Kesiapan/Prioritas satu temuan dengan alasan tercatat.

    Penempatan kuadran matriks (tiket 24) adalah penilaian HR, bukan skor sistem.
    """
    for name, value in (("impact", impact), ("readiness", readiness), ("priority", priority)):
        if value is not None and value not in PRIORITY_LEVELS:
            raise ValueError(f"{name} {value!r} tidak valid (rendah/sedang/tinggi).")
    if reason is not None and not reason.strip():
        reason = None
    alert = one("select * from alerts where id = %s", (alert_id,))
    if alert is None:
        raise ValueError(f"Alert {alert_id} tidak ditemukan.")
    with connect() as conn, conn.cursor() as cur:
        cur.execute(
            """
            update alerts
            set impact = coalesce(%s, impact), readiness = coalesce(%s, readiness),
                priority = coalesce(%s, priority), priority_reason = coalesce(%s, priority_reason),
                assessed_by = %s
            where id = %s
            """,
            (impact, readiness, priority, reason, actor, alert_id),
        )
        cur.execute(
            "insert into audit_log (actor, action, entity_type, entity_id, detail) values (%s, %s, %s, %s, %s::jsonb)",
            (
                actor,
                "prioritas_temuan_diubah",
                "alert",
                alert_id,
                json.dumps(
                    {"impact": impact, "readiness": readiness, "priority": priority, "alasan": reason},
                    ensure_ascii=False,
                ),
            ),
        )
        conn.commit()
    return one("select * from alerts where id = %s", (alert_id,))


def link_plan_to_program(plan_id: int, program_id: int | None) -> None:
    """Tautkan (atau lepas) satu rencana ke program bersama."""
    if program_id is not None and one("select id from programs where id = %s", (program_id,)) is None:
        raise ValueError(f"Program {program_id} tidak ditemukan.")
    if one("select id from plans where id = %s", (plan_id,)) is None:
        raise ValueError(f"Rencana {plan_id} tidak ditemukan.")
    with connect() as conn, conn.cursor() as cur:
        cur.execute("update plans set program_id = %s where id = %s", (program_id, plan_id))
        conn.commit()
