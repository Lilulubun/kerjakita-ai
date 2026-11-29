"""Stage + review XLSX assessment uploads (no direct graph writes before approval)."""
from __future__ import annotations

import io

import openpyxl
import psycopg
from psycopg.types.json import Jsonb

from ..db import connect

CORE_COLUMNS = ["nama", "jabatan", "periode", "peran_penilai", "feedback"]
ASSESSOR_ROLES = ("self", "peer", "manager", "report")


def build_template() -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(CORE_COLUMNS + ["rating_Ketelitian dokumen", "rating_Komunikasi klien", "rating_Pengelolaan peluang", "rating_Kolaborasi lintas tim"])
    ws.append(["Ana", "Business Development", "2026-H2", "manager", "Dokumen keputusan mulai lengkap setelah template diterapkan.", 3, 4, 3, 4])
    ws.append(["Budi Santoso", "Business Development", "2026-H2", "peer", "Komunikasi ke klien cepat, tindak lanjut peluang perlu lebih rapi.", 3, 4, 3, 4])
    bio = io.BytesIO()
    wb.save(bio)
    return bio.getvalue()


def _parse(filename: str, data: bytes) -> tuple[list[dict], dict]:
    if not filename.lower().endswith(".xlsx"):
        raise ValueError(f"File {filename!r} ditolak: hanya file xlsx yang diterima.")
    try:
        wb = openpyxl.load_workbook(io.BytesIO(data), data_only=True)
    except Exception as exc:
        raise ValueError(f"File {filename!r} ditolak: tidak dapat dibaca sebagai xlsx ({exc}).") from exc
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        raise ValueError("File kosong: tidak ada baris data.")
    headers = [str(h).strip() if h is not None else "" for h in rows[0]]
    missing = [c for c in CORE_COLUMNS if c not in headers]
    # also require at least one indicator-rating column
    rating_cols = [h for h in headers if h.startswith("rating_") or h in ("rating", "ratings")]
    if missing:
        raise ValueError(f"Kolom inti hilang: {', '.join(missing)}. Kolom wajib: {', '.join(CORE_COLUMNS)}.")
    if not rating_cols:
        raise ValueError("Minimal satu kolom rating indikator wajib ada (mis. rating_Kualitas kode).")
    index = {h: i for i, h in enumerate(headers)}
    extra_cols = [h for h in headers if h not in CORE_COLUMNS and h not in rating_cols]
    parsed: list[dict] = []
    for row in rows[1:]:
        if all(v is None for v in row):
            continue
        def cell(col: str):
            v = row[index[col]] if index[col] < len(row) else None
            return v.strip() if isinstance(v, str) else v
        name, role, period, assessor = cell("nama"), cell("jabatan"), cell("periode"), cell("peran_penilai")
        if not name or not role or not period or not assessor:
            raise ValueError("Baris tanpa kolom inti (nama/jabatan/periode/peran_penilai) tidak dapat diproses.")
        ratings = {}
        for h in rating_cols:
            try:
                v = row[index[h]] if index[h] < len(row) else None
                ratings[h.removeprefix("rating_")] = float(v) if v is not None else None
            except (TypeError, ValueError):
                ratings[h.removeprefix("rating_")] = None
        extras = {h: (row[index[h]] if index[h] < len(row) else None) for h in extra_cols}
        parsed.append({"nama": name, "jabatan": role, "periode": period, "peran_penilai": assessor,
                       "feedback": cell("feedback") or "", "ratings": ratings, "extras": extras})
    if not parsed:
        raise ValueError("Tidak ada baris data yang dapat dibaca.")
    mapping = {"core": CORE_COLUMNS, "rating_columns": rating_cols, "extra_columns": extra_cols}
    return parsed, mapping


def stage_upload(filename: str, data: bytes, uploaded_by: str = "hr") -> int:
    parsed, mapping = _parse(filename, data)
    with connect() as conn, conn.cursor() as cur:
        cur.execute(
            "insert into imports (filename, status, mapping, row_count, uploaded_by) values (%s, 'staging', %s, %s, %s) returning id",
            (filename, Jsonb(mapping), len(parsed), uploaded_by),
        )
        import_id = cur.fetchone()["id"]
        for item in parsed:
            cur.execute(
                "insert into import_rows (import_id, payload, status) values (%s, %s, 'pending')",
                (import_id, Jsonb(item)),
            )
        conn.commit()
    return import_id


def review(import_id: int, approve: bool, reviewer: str = "hr") -> str:
    with connect() as conn, conn.cursor() as cur:
        cur.execute("select * from imports where id = %s for update", (import_id,))
        head = cur.fetchone()
        if head is None:
            raise ValueError(f"Import {import_id} tidak ditemukan.")
        if head["status"] == "approved" and approve:
            return "approved"
        if head["status"] == "rejected" and not approve:
            return "rejected"
        if not approve:
            cur.execute("update imports set status = 'rejected', reviewed_at = now() where id = %s", (import_id,))
            cur.execute("update import_rows set status = 'rejected' where import_id = %s and status = 'pending'", (import_id,))
            cur.execute(
                "insert into audit_log (actor, action, entity_type, entity_id, detail) values (%s, %s, %s, %s, %s::jsonb)",
                (reviewer, "impor_ditolak", "import", import_id, '{"status": "rejected"}'),
            )
            conn.commit()
            return "rejected"
        cur.execute("select payload from import_rows where import_id = %s order by id", (import_id,))
        rows = [r["payload"] for r in cur.fetchall()]
        for payload in rows:
            person_id = _person_id(cur, payload.get("nama", ""))
            if person_id is None:
                raise ValueError(f"Orang {payload.get('nama')!r} tidak ada di graph; import digagalkan.")
            cycle_id = _id_by_label(cur, "cycles", payload.get("periode", ""))
            if cycle_id is None:
                raise ValueError(f"Periode {payload.get('periode')!r} tidak dikenal; import digagalkan.")
            assessor = (payload.get("peran_penilai") or "").lower()
            if assessor not in ASSESSOR_ROLES:
                raise ValueError(f"Peran penilai {payload.get('peran_penilai')!r} tidak valid (self/peer/manager/report).")
            ratings = payload.get("ratings") or {}
            feedback = payload.get("feedback") or ""
            cur.execute(
                """
                insert into assessments (person_id, cycle_id, assessor_role, ratings, feedback_text, import_id)
                values (%s, %s, %s, %s, %s, %s)
                on conflict (person_id, cycle_id, assessor_role)
                do update set ratings = excluded.ratings, feedback_text = excluded.feedback_text, import_id = excluded.import_id
                """,
                (person_id, cycle_id, assessor, Jsonb(ratings), feedback, import_id),
            )
            if feedback:
                cur.execute(
                    """
                    insert into evidence (person_id, cycle_id, quote, source, assessor_role)
                    select %s, %s, %s, 'import', %s
                    where not exists (
                        select 1 from evidence where person_id = %s and cycle_id = %s and quote = %s
                    )
                    """,
                    (person_id, cycle_id, feedback, assessor, person_id, cycle_id, feedback),
                )
        cur.execute("update import_rows set status = 'accepted' where import_id = %s", (import_id,))
        cur.execute("update imports set status = 'approved', reviewed_at = now() where id = %s", (import_id,))
        cur.execute(
            "insert into audit_log (actor, action, entity_type, entity_id, detail) values (%s, %s, %s, %s, %s::jsonb)",
            (reviewer, "impor_disetujui", "import", import_id, '{"status": "approved"}'),
        )
        conn.commit()
    return "approved"


def _person_id(cur: psycopg.Cursor, name: str) -> int | None:
    cur.execute("select id from people where name = %s order by id limit 1", (name,))
    row = cur.fetchone()
    return row["id"] if row else None


def _id_by_label(cur: psycopg.Cursor, table: str, label: str) -> int | None:
    cur.execute(f"select id from {table} where label = %s order by id limit 1", (label,))
    row = cur.fetchone()
    return row["id"] if row else None

