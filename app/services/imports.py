"""Impor fleksibel Excel HR: deteksi kolom, target, dan skala dari file HR sendiri.

Alur: stage_upload (deteksi + simpan sel mentah) -> pratinjau (apa yang akan dibuat) ->
remap (HR koreksi kolom/target/skala) -> review (setujui: buat yang belum ada + masuk graph).
Model/impor tidak pernah menulis ke graph sebelum persetujuan HR.
"""
from __future__ import annotations

import io
import math
import re
from datetime import date

import openpyxl
import psycopg
from psycopg.types.json import Jsonb

from ..db import connect

CORE_COLUMNS = ["nama", "jabatan", "periode", "peran_penilai", "feedback"]
ASSESSOR_ROLES = ("self", "peer", "manager", "report")

ALIASES = {
    "nama": {"nama", "nama karyawan", "nama pegawai", "karyawan", "pegawai", "name", "employee", "employee name", "dinilai", "yang dinilai"},
    "jabatan": {"jabatan", "posisi", "role", "position", "job title", "title", "job"},
    "periode": {"periode", "periode penilaian", "period", "siklus", "cycle", "semester"},
    "peran_penilai": {"peran penilai", "peran", "penilai", "rater", "assessor", "hubungan", "relasi", "tipe penilai", "sumber penilaian", "jenis penilai"},
    "feedback": {"feedback", "umpan balik", "komentar", "catatan", "masukan", "comment", "comments", "feedback tertulis", "saran"},
}
RATER_ALIASES = {
    "self": {"self", "diri", "diri sendiri", "sendiri", "swa", "penilaian diri"},
    "peer": {"peer", "rekan", "rekan sejawat", "sejawat", "teman", "rekan kerja"},
    "manager": {"manager", "manajer", "atasan", "atasan langsung", "supervisor", "lead", "leader"},
    "report": {"report", "bawahan", "direct report", "anak buah"},
}
TARGET_WORDS = {"target", "standar", "standard"}
SCALE_RE = re.compile(r"[\(\[]\s*(\d+(?:[.,]\d+)?)\s*(?:-|–|—|sampai|s/d|to)\s*(\d+(?:[.,]\d+)?)\s*[\)\]]", re.I)


def _norm(value) -> str:
    return re.sub(r"\s+", " ", str(value or "").replace("_", " ").strip().lower())


def _num(value) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value) if not math.isnan(value) else None
    if isinstance(value, str):
        text = value.strip().replace(",", ".")
        try:
            return float(text)
        except ValueError:
            return None
    return None


def _jsonable(value):
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def build_template() -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Penilaian"
    ws.append(CORE_COLUMNS + ["Ketelitian dokumen", "Komunikasi klien", "Pengelolaan peluang", "Kolaborasi lintas tim"])
    ws.append(["Ana", "Business Development", "2026-H2", "manager", "Dokumen keputusan mulai lengkap setelah template diterapkan.", 3, 4, 3, 4])
    ws.append(["Budi Santoso", "Business Development", "2026-H2", "peer", "Komunikasi ke klien cepat, tindak lanjut peluang perlu lebih rapi.", 3, 4, 3, 4])
    ws.append(["Target", "", "", "", "", 4, 4, 4, 4])
    note = wb.create_sheet("Petunjuk")
    note.append(["Template ini fleksibel: pakai nama kolom Anda sendiri."])
    note.append(["Kolom angka otomatis dibaca sebagai indikator. Skala boleh apa saja (mis. 1-10): tulis di header, contoh 'Komunikasi (1-10)'."])
    note.append(["Standar/target: baris 'Target' (seperti contoh), kolom 'Target <indikator>', atau sheet bernama 'Standar'."])
    note.append(["Peran penilai: self/diri, peer/rekan, manager/atasan, report/bawahan. Periode contoh: 2026-H1."])
    bio = io.BytesIO()
    wb.save(bio)
    return bio.getvalue()


# ---------------------------------------------------------------- deteksi

def _split_indicator_header(header: str) -> tuple[str, tuple[float, float] | None]:
    name = re.sub(r"^rating[_ ]", "", str(header).strip(), flags=re.I)
    scale = None
    match = SCALE_RE.search(name)
    if match:
        scale = (float(match.group(1).replace(",", ".")), float(match.group(2).replace(",", ".")))
        name = SCALE_RE.sub("", name)
    return re.sub(r"\s+", " ", name).strip(" _-"), scale


def _infer_scale(values: list[float], target: float | None) -> tuple[float, float]:
    pool = [v for v in values if v is not None] + ([target] if target is not None else [])
    top = max(pool) if pool else 5.0
    low = min(pool) if pool else 1.0
    if top <= 5:
        return (0.0 if low < 1 else 1.0), 5.0
    if top <= 10:
        return (0.0 if low < 1 else 1.0), 10.0
    if top <= 100:
        return 0.0, 100.0
    return 0.0, float(math.ceil(top))


def _targets_from_sheet(wb) -> dict[str, dict]:
    """Sheet bernama standar/target: kolom indikator, target, (skala maks)."""
    found: dict[str, dict] = {}
    for ws in wb.worksheets[1:]:
        if not any(word in _norm(ws.title) for word in TARGET_WORDS):
            continue
        rows = list(ws.iter_rows(values_only=True))
        if len(rows) < 2:
            continue
        heads = [_norm(h) for h in rows[0]]
        name_i = next((i for i, h in enumerate(heads) if h in {"indikator", "indicator", "kompetensi", "aspek", "kpi", "nama"}), 0)
        target_i = next((i for i, h in enumerate(heads) if h in TARGET_WORDS or any(h.startswith(w) for w in TARGET_WORDS)), None)
        scale_i = next((i for i, h in enumerate(heads) if h in {"skala", "skala maks", "skala maksimum", "scale", "max"}), None)
        if target_i is None:
            continue
        for row in rows[1:]:
            name = row[name_i] if name_i < len(row) else None
            if not name:
                continue
            entry = {"target": _num(row[target_i]) if target_i < len(row) else None, "source": f"sheet {ws.title}"}
            if scale_i is not None and scale_i < len(row) and _num(row[scale_i]):
                entry["scale_max"] = _num(row[scale_i])
            found[_norm(name)] = entry
    return found


def _analyze(filename: str, data: bytes) -> tuple[list[list], dict]:
    if not filename.lower().endswith(".xlsx"):
        raise ValueError(f"File {filename!r} ditolak: hanya file xlsx yang diterima.")
    try:
        wb = openpyxl.load_workbook(io.BytesIO(data), data_only=True)
    except Exception as exc:
        raise ValueError(f"File {filename!r} ditolak: tidak dapat dibaca sebagai xlsx ({exc}).") from exc
    ws = wb.worksheets[0]
    rows = [list(r) for r in ws.iter_rows(values_only=True)]
    if not rows:
        raise ValueError("File kosong: tidak ada baris data.")
    headers = [str(h).strip() if h is not None else "" for h in rows[0]]
    body = [r for r in rows[1:] if any(v is not None and str(v).strip() != "" for v in r)]

    def column(i: int) -> list:
        return [r[i] if i < len(r) else None for r in body]

    columns: list[dict] = []
    used_fields: set[str] = set()
    for i, header in enumerate(headers):
        norm = _norm(header)
        field = next((f for f, names in ALIASES.items() if norm in names), None)
        if norm.replace(" ", "_") in CORE_COLUMNS:
            field = norm.replace(" ", "_")
        entry = {"header": header, "field": "extra", "indicator": None}
        if not header:
            entry["field"] = "ignore"
        elif field and field not in used_fields:
            entry["field"] = field
            used_fields.add(field)
        elif norm.startswith(("target ", "standar ", "standard ")):
            entry["field"] = "target"
            entry["indicator"] = _split_indicator_header(header.split(" ", 1)[1])[0]
        elif re.match(r"^rating[_ ]", header, flags=re.I) or header.lower() in ("rating", "ratings"):
            entry["field"] = "indicator"
            entry["indicator"] = _split_indicator_header(header)[0]
        else:
            vals = [v for v in column(i) if v is not None and str(v).strip() != ""]
            numeric = [v for v in vals if _num(v) is not None]
            if vals and len(numeric) / len(vals) >= 0.8:
                entry["field"] = "indicator"
                entry["indicator"] = _split_indicator_header(header)[0]
        columns.append(entry)

    missing = [f for f in CORE_COLUMNS if f not in used_fields]
    if missing:
        raise ValueError(
            f"Kolom inti hilang: {', '.join(missing)}. Kolom wajib: {', '.join(CORE_COLUMNS)} "
            f"(nama kolom lain seperti 'Nama Karyawan', 'Posisi', 'Periode', 'Penilai', 'Komentar' juga dikenali). "
            f"Kolom di file: {', '.join(h for h in headers if h) or '-'}."
        )
    if not any(c["field"] == "indicator" for c in columns):
        raise ValueError("Minimal satu kolom rating indikator wajib ada (kolom berisi angka, mis. 'Komunikasi klien').")

    # Baris "Target"/"Standar" di dalam sheet data.
    name_col = next(i for i, c in enumerate(columns) if c["field"] == "nama")
    target_row = None
    data_rows = []
    for r in body:
        if _norm(r[name_col] if name_col < len(r) else "") in TARGET_WORDS:
            target_row = r
        else:
            data_rows.append(r)

    sheet_targets = _targets_from_sheet(wb)
    indicators: dict[str, dict] = {}
    for i, c in enumerate(columns):
        if c["field"] != "indicator":
            continue
        name, hinted = _split_indicator_header(c["header"])
        c["indicator"] = name
        values = [_num(r[i]) if i < len(r) else None for r in data_rows]
        target, source = None, None
        if target_row is not None and i < len(target_row) and _num(target_row[i]) is not None:
            target, source = _num(target_row[i]), "baris Target"
        for j, other in enumerate(columns):
            if other["field"] == "target" and _norm(other["indicator"]) == _norm(name):
                vals = [_num(r[j]) for r in data_rows if j < len(r) and _num(r[j]) is not None]
                if vals:
                    target, source = vals[0], f"kolom {other['header']}"
        st = sheet_targets.get(_norm(name))
        if st and st.get("target") is not None:
            target, source = st["target"], st["source"]
        lo, hi = hinted or _infer_scale([v for v in values if v is not None], target)
        if st and st.get("scale_max"):
            hi = st["scale_max"]
        indicators[name] = {"target": target, "scale_min": lo, "scale_max": hi, "source": source}

    mapping = {
        "core": CORE_COLUMNS,
        "rating_columns": [c["header"] for c in columns if c["field"] == "indicator"],
        "extra_columns": [c["header"] for c in columns if c["field"] == "extra"],
        "columns": columns,
        "indicators": indicators,
    }
    raw = [[_jsonable(v) for v in r] for r in data_rows]
    if not raw:
        raise ValueError("Tidak ada baris data yang dapat dibaca.")
    return raw, mapping


# ---------------------------------------------------------------- turunan baris

def normalize_rater(value) -> str | None:
    norm = _norm(value)
    for role, names in RATER_ALIASES.items():
        if norm in names:
            return role
    return None


def _clean_period(value) -> str:
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value).strip() if value is not None else ""


def derive(raw: list, mapping: dict) -> tuple[dict, str | None]:
    """Sel mentah + pemetaan -> payload terstruktur dan pesan galat (None bila baris sah)."""
    payload: dict = {"raw": raw, "feedback": "", "ratings": {}, "extras": {}}
    for i, col in enumerate(mapping.get("columns", [])):
        cell = raw[i] if i < len(raw) else None
        if isinstance(cell, str):
            cell = cell.strip()
        field = col["field"]
        if field in ("nama", "jabatan"):
            payload[field] = cell if cell not in (None, "") else None
        elif field == "periode":
            payload["periode"] = _clean_period(cell) or None
        elif field == "peran_penilai":
            payload["peran_penilai"] = normalize_rater(cell) if cell not in (None, "") else None
            payload["peran_penilai_asli"] = cell
        elif field == "feedback":
            payload["feedback"] = cell or ""
        elif field == "indicator":
            payload["ratings"][col["indicator"]] = _num(cell)
        elif field == "extra":
            payload["extras"][col["header"]] = cell
    missing = [f for f in ("nama", "jabatan", "periode") if not payload.get(f)]
    if missing:
        return payload, f"Kolom inti kosong: {', '.join(missing)}."
    if not payload.get("peran_penilai"):
        return payload, f"Peran penilai {payload.get('peran_penilai_asli')!r} tidak dikenali (self/diri, peer/rekan, manager/atasan, report/bawahan)."
    if _parse_cycle(payload["periode"]) is None:
        return payload, f"Format periode {payload['periode']!r} tidak dikenali; pakai 2026-H1, 2026-Q3, atau 2026."
    if all(v is None for v in payload["ratings"].values()) and not payload["feedback"]:
        return payload, "Tidak ada rating maupun feedback pada baris ini."
    for name, value in payload["ratings"].items():
        spec = mapping.get("indicators", {}).get(name)
        if value is not None and spec and not (spec["scale_min"] <= value <= spec["scale_max"]):
            return payload, f"Nilai {value:g} untuk {name} di luar skala {spec['scale_min']:g}-{spec['scale_max']:g}."
    return payload, None


def _parse_cycle(label: str) -> tuple[date, date] | None:
    text = label.strip().upper().replace(" ", "")
    m = re.fullmatch(r"(\d{4})[-/]?H([12])", text)
    if m:
        y, h = int(m.group(1)), int(m.group(2))
        return (date(y, 1, 1), date(y, 6, 30)) if h == 1 else (date(y, 7, 1), date(y, 12, 31))
    m = re.fullmatch(r"(\d{4})[-/]?Q([1-4])", text)
    if m:
        y, q = int(m.group(1)), int(m.group(2))
        start = date(y, 3 * q - 2, 1)
        end = date(y, 3 * q + 1, 1) if q < 4 else date(y + 1, 1, 1)
        return start, date.fromordinal(end.toordinal() - 1)
    m = re.fullmatch(r"(\d{4})", text)
    if m:
        y = int(m.group(1))
        return date(y, 1, 1), date(y, 12, 31)
    return None


# ---------------------------------------------------------------- staging

def stage_upload(filename: str, data: bytes, uploaded_by: str = "hr") -> int:
    raw_rows, mapping = _analyze(filename, data)
    with connect() as conn, conn.cursor() as cur:
        cur.execute(
            "insert into imports (filename, status, mapping, row_count, uploaded_by) values (%s, 'staging', %s, %s, %s) returning id",
            (filename, Jsonb(mapping), len(raw_rows), uploaded_by),
        )
        import_id = cur.fetchone()["id"]
        for raw in raw_rows:
            payload, error = derive(raw, mapping)
            cur.execute(
                "insert into import_rows (import_id, payload, status, error) values (%s, %s, 'pending', %s)",
                (import_id, Jsonb(payload), error),
            )
        conn.commit()
    return import_id


def remap(import_id: int, columns: dict[int, str], indicators: dict[str, dict]) -> None:
    """HR mengoreksi pemetaan kolom (index -> 'nama'|...|'indicator'|'extra'|'ignore') dan target/skala indikator."""
    valid = set(CORE_COLUMNS) | {"indicator", "extra", "ignore", "target"}
    with connect() as conn, conn.cursor() as cur:
        cur.execute("select * from imports where id = %s for update", (import_id,))
        head = cur.fetchone()
        if head is None or head["status"] != "staging":
            raise ValueError("Impor tidak dapat diubah: sudah disetujui/ditolak atau tidak ditemukan.")
        mapping = head["mapping"]
        if "columns" not in mapping:
            raise ValueError("Impor ini tidak berasal dari Excel; pemetaan tidak dapat diubah.")
        taken: set[str] = set()
        for i, col in enumerate(mapping["columns"]):
            field = columns.get(i, col["field"])
            if field not in valid:
                raise ValueError(f"Pemetaan kolom {col['header']!r} tidak valid: {field!r}.")
            if field in CORE_COLUMNS:
                if field in taken:
                    raise ValueError(f"Kolom inti {field!r} dipetakan ke lebih dari satu kolom.")
                taken.add(field)
            if field == "indicator" and col["field"] != "indicator":
                col["indicator"] = _split_indicator_header(col["header"])[0]
            col["field"] = field
        missing = [f for f in CORE_COLUMNS if f not in taken]
        if missing:
            raise ValueError(f"Kolom inti belum dipetakan: {', '.join(missing)}.")
        names = {c["indicator"] for c in mapping["columns"] if c["field"] == "indicator"}
        old = mapping.get("indicators", {})
        new_ind = {}
        for name in names:
            spec = dict(old.get(name) or {"target": None, "scale_min": 1.0, "scale_max": 5.0, "source": None})
            edit = indicators.get(name) or {}
            for key in ("target", "scale_min", "scale_max"):
                if key in edit:
                    spec[key] = edit[key]
                    if key == "target":
                        spec["source"] = "diubah HR" if edit[key] is not None else None
            if spec["scale_min"] >= spec["scale_max"]:
                raise ValueError(f"Skala {name} tidak valid: minimum harus lebih kecil dari maksimum.")
            if spec.get("target") is not None and not (spec["scale_min"] <= spec["target"] <= spec["scale_max"]):
                raise ValueError(f"Target {name} ({spec['target']:g}) di luar skala {spec['scale_min']:g}-{spec['scale_max']:g}.")
            new_ind[name] = spec
        mapping["indicators"] = new_ind
        mapping["rating_columns"] = [c["header"] for c in mapping["columns"] if c["field"] == "indicator"]
        mapping["extra_columns"] = [c["header"] for c in mapping["columns"] if c["field"] == "extra"]
        cur.execute("update imports set mapping = %s where id = %s", (Jsonb(mapping), import_id))
        cur.execute("select id, payload from import_rows where import_id = %s", (import_id,))
        for row in cur.fetchall():
            raw = row["payload"].get("raw")
            if raw is None:
                continue
            payload, error = derive(raw, mapping)
            cur.execute("update import_rows set payload = %s, error = %s, status = 'pending' where id = %s", (Jsonb(payload), error, row["id"]))
        cur.execute(
            "insert into audit_log (actor, action, entity_type, entity_id, detail) values ('hr', 'impor_pemetaan_diubah', 'import', %s, '{}'::jsonb)",
            (import_id,),
        )
        conn.commit()


def preview(import_id: int) -> dict | None:
    """Apa yang akan dibuat bila disetujui: peran, orang, indikator, periode baru + jumlah baris sah/bermasalah."""
    with connect() as conn, conn.cursor() as cur:
        cur.execute("select * from imports where id = %s", (import_id,))
        head = cur.fetchone()
        if head is None:
            return None
        cur.execute("select id, payload, error, status from import_rows where import_id = %s order by id", (import_id,))
        rows = cur.fetchall()
        mapping = head["mapping"]
        known_roles = {r["name"].lower(): r["id"] for r in _all(cur, "select id, name from roles")}
        known_people = {p["name"].lower() for p in _all(cur, "select name from people")}
        known_cycles = {c["label"].lower() for c in _all(cur, "select label from cycles")}
        known_ind = {(i["role_name"].lower(), i["name"].lower()): i for i in _all(
            cur, "select i.name, i.target, i.scale_min, i.scale_max, r.name as role_name from indicators i join roles r on r.id = i.role_id")}
        new_roles, new_people, new_cycles, new_ind, scale_warnings = set(), {}, set(), set(), []
        valid = bad = 0
        for row in rows:
            p = row["payload"]
            if row["error"]:
                bad += 1
                continue
            if "nama" not in p:
                continue
            valid += 1
            role = (p.get("jabatan") or "").strip()
            if role and role.lower() not in known_roles:
                new_roles.add(role)
            if p.get("nama") and p["nama"].lower() not in known_people:
                new_people[p["nama"]] = role
            if p.get("periode") and p["periode"].lower() not in known_cycles:
                new_cycles.add(p["periode"])
            for name in (p.get("ratings") or {}):
                existing = known_ind.get((role.lower(), name.lower()))
                spec = (mapping.get("indicators") or {}).get(name)
                if existing is None:
                    new_ind.add((role, name))
                elif spec and (float(existing["scale_max"]) != spec["scale_max"] or float(existing["scale_min"]) != spec["scale_min"]):
                    scale_warnings.append({"indicator": name, "role": role, "db": f"{float(existing['scale_min']):g}-{float(existing['scale_max']):g}",
                                           "excel": f"{spec['scale_min']:g}-{spec['scale_max']:g}"})
        return {
            "valid_rows": valid, "error_rows": bad, "new_roles": sorted(new_roles),
            "new_people": sorted(new_people.items()), "new_cycles": sorted(new_cycles),
            "new_indicators": sorted(new_ind), "scale_warnings": scale_warnings,
        }


def _all(cur, sql: str) -> list[dict]:
    cur.execute(sql)
    return cur.fetchall()


# ---------------------------------------------------------------- persetujuan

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
            _audit(cur, reviewer, "impor_ditolak", import_id, {"status": "rejected"})
            conn.commit()
            return "rejected"
        mapping = head["mapping"] or {}
        kind = mapping.get("kind")
        cur.execute("select id, payload, error from import_rows where import_id = %s order by id", (import_id,))
        rows = cur.fetchall()
        created = {"roles": 0, "people": 0, "indicators": 0, "cycles": 0}
        accepted = skipped = 0
        for row in rows:
            payload = row["payload"]
            if row["error"]:
                cur.execute("update import_rows set status = 'rejected' where id = %s", (row["id"],))
                skipped += 1
                continue
            try:
                if kind == "evidence":
                    _apply_evidence(cur, payload, import_id)
                elif kind == "decision_proposal":
                    _apply_decision(cur, payload, reviewer)
                else:
                    _apply_assessment(cur, payload, mapping, import_id, created)
            except ValueError as exc:
                cur.execute("update import_rows set status = 'rejected', error = %s where id = %s", (str(exc), row["id"]))
                skipped += 1
                continue
            cur.execute("update import_rows set status = 'accepted' where id = %s", (row["id"],))
            accepted += 1
        cur.execute("update imports set status = 'approved', reviewed_at = now() where id = %s", (import_id,))
        _audit(cur, reviewer, "impor_disetujui", import_id, {"status": "approved", "diterima": accepted, "dilewati": skipped, "dibuat": created})
        conn.commit()
    if not kind:
        _after_approval(import_id)
    return "approved"


def _after_approval(import_id: int) -> None:
    """Analisis otomatis atas periode yang baru diimpor; gagal tidak membatalkan persetujuan."""
    try:
        from ..db import query
        from .analyze import analyze

        labels = [
            r["periode"]
            for r in query(
                "select distinct payload->>'periode' as periode from import_rows where import_id = %s and status = 'accepted'",
                (import_id,),
            )
            if r["periode"]
        ]
        for label in labels[:5]:
            analyze(label)
    except Exception:  # noqa: BLE001 - analisis tambahan, bukan bagian transaksi impor
        pass


def _audit(cur, actor: str, action: str, import_id: int, detail: dict) -> None:
    cur.execute(
        "insert into audit_log (actor, action, entity_type, entity_id, detail) values (%s, %s, %s, %s, %s)",
        (actor, action, "import", import_id, Jsonb(detail)),
    )


def _apply_assessment(cur: psycopg.Cursor, p: dict, mapping: dict, import_id: int, created: dict) -> None:
    name = (p.get("nama") or "").strip()
    cycle_label = _clean_period(p.get("periode"))
    assessor = (p.get("peran_penilai") or "").lower()
    if assessor not in ASSESSOR_ROLES:
        assessor = normalize_rater(assessor) or ""
    if not name or not cycle_label:
        raise ValueError("Nama/periode kosong.")
    if assessor not in ASSESSOR_ROLES:
        raise ValueError(f"Peran penilai {p.get('peran_penilai')!r} tidak valid (self/peer/manager/report).")

    person = _one(cur, "select id, role_id from people where lower(name) = lower(%s) order by id limit 1", (name,))
    if person is None:
        role_name = (p.get("jabatan") or "").strip()
        if not role_name:
            raise ValueError(f"Orang {name!r} tidak ada di graph dan tidak ada jabatan untuk membuatnya.")
        role = _one(cur, "select id from roles where lower(name) = lower(%s)", (role_name,))
        if role is None:
            role = _one(cur, "insert into roles (name) values (%s) returning id", (role_name,))
            created["roles"] += 1
        person = _one(cur, "insert into people (name, role_id) values (%s, %s) returning id, role_id", (name, role["id"]))
        created["people"] += 1

    cycle = _one(cur, "select id from cycles where lower(label) = lower(%s)", (cycle_label,))
    if cycle is None:
        span = _parse_cycle(cycle_label)
        if span is None:
            raise ValueError(f"Periode {cycle_label!r} tidak dikenal dan formatnya tidak dapat dibuat otomatis (pakai 2026-H1).")
        cycle = _one(cur, "insert into cycles (label, starts_on, ends_on) values (%s, %s, %s) returning id", (cycle_label, span[0], span[1]))
        created["cycles"] += 1

    ratings = {}
    specs = mapping.get("indicators") or {}
    for ind_name, value in (p.get("ratings") or {}).items():
        spec = specs.get(ind_name) or {}
        ind = _one(cur, "select id from indicators where role_id = %s and lower(name) = lower(%s)", (person["role_id"], ind_name))
        if ind is None:
            _one(cur, "insert into indicators (role_id, name, target, scale_min, scale_max) values (%s, %s, %s, %s, %s) returning id",
                 (person["role_id"], ind_name, spec.get("target"), spec.get("scale_min", 1), spec.get("scale_max", 5)))
            created["indicators"] += 1
        elif spec.get("target") is not None:
            cur.execute("update indicators set target = %s where id = %s and target is null", (spec["target"], ind["id"]))
        ratings[ind_name] = value

    feedback = p.get("feedback") or ""
    cur.execute(
        """
        insert into assessments (person_id, cycle_id, assessor_role, ratings, feedback_text, import_id)
        values (%s, %s, %s, %s, %s, %s)
        on conflict (person_id, cycle_id, assessor_role)
        do update set ratings = excluded.ratings, feedback_text = excluded.feedback_text, import_id = excluded.import_id
        """,
        (person["id"], cycle["id"], assessor, Jsonb(ratings), feedback, import_id),
    )
    if feedback:
        cur.execute(
            """
            insert into evidence (person_id, cycle_id, quote, source, assessor_role)
            select %s, %s, %s, 'import', %s
            where not exists (select 1 from evidence where person_id = %s and cycle_id = %s and quote = %s)
            """,
            (person["id"], cycle["id"], feedback, assessor, person["id"], cycle["id"], feedback),
        )


def _apply_evidence(cur: psycopg.Cursor, p: dict, import_id: int) -> None:
    quote = (p.get("quote") or "").strip()
    if not quote or not (p.get("person_id") or p.get("theme_id")):
        raise ValueError("Bukti tanpa kutipan atau tanpa person_id/theme_id.")
    if p.get("person_id") and not _one(cur, "select id from people where id = %s", (p["person_id"],)):
        raise ValueError(f"person_id {p['person_id']} tidak ditemukan.")
    theme_id = p.get("theme_id")
    if theme_id and not _one(cur, "select id from themes where id = %s", (theme_id,)):
        raise ValueError(f"theme_id {theme_id} tidak ditemukan.")
    role = (p.get("assessor_role") or "").lower() or None
    if role and role not in ASSESSOR_ROLES:
        role = normalize_rater(role)
    cur.execute(
        """
        insert into evidence (person_id, cycle_id, theme_id, quote, source, assessor_role)
        select %s, %s, %s, %s, 'mcp', %s
        where not exists (select 1 from evidence where person_id is not distinct from %s and quote = %s)
        """,
        (p.get("person_id"), p.get("cycle_id"), theme_id, quote, role, p.get("person_id"), quote),
    )


def _apply_decision(cur: psycopg.Cursor, p: dict, reviewer: str) -> None:
    title = (p.get("title") or "").strip()
    if not title:
        raise ValueError("Usulan keputusan tanpa judul.")
    cur.execute(
        "insert into decisions (person_id, theme_id, title, rationale, decided_by) values (%s, %s, %s, %s, %s)",
        (p.get("person_id"), p.get("theme_id"), title, p.get("rationale"), reviewer),
    )


def _one(cur: psycopg.Cursor, sql: str, params: tuple = ()) -> dict | None:
    cur.execute(sql, params)
    return cur.fetchone()
