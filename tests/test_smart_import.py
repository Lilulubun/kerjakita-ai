"""Impor fleksibel: alias kolom, target (baris/kolom/sheet), skala per indikator, pratinjau, pemetaan ulang."""
from __future__ import annotations

import io

import openpyxl
import pytest

from app.db import one, query
from app.services import imports as imp
from tests.conftest import form_post


def _xlsx(rows: list[list], extra_sheet: tuple[str, list[list]] | None = None) -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    for r in rows:
        ws.append(r)
    if extra_sheet:
        s2 = wb.create_sheet(extra_sheet[0])
        for r in extra_sheet[1]:
            s2.append(r)
    bio = io.BytesIO()
    wb.save(bio)
    return bio.getvalue()


HEAD = ["Nama Karyawan", "Posisi", "Semester", "Penilai", "Komentar", "Kepemimpinan (1-10)", "Disiplin"]


def test_aliases_scale_hint_and_target_row():
    data = _xlsx([
        HEAD,
        ["Sari Wulandari", "Operasional QA", "2028-H1", "Atasan", "Tegas dan jelas.", 8, 4],
        ["Sari Wulandari", "Operasional QA", "2028-H1", "Rekan", "Disiplin tinggi.", 7, 5],
        ["Target", None, None, None, None, 8, 4],
    ])
    import_id = imp.stage_upload("hr.xlsx", data, "hr")
    mapping = one("select mapping from imports where id = %s", (import_id,))["mapping"]
    fields = {c["header"]: c["field"] for c in mapping["columns"]}
    assert fields["Nama Karyawan"] == "nama" and fields["Posisi"] == "jabatan"
    assert fields["Semester"] == "periode" and fields["Penilai"] == "peran_penilai" and fields["Komentar"] == "feedback"
    spec = mapping["indicators"]["Kepemimpinan"]
    assert (spec["scale_min"], spec["scale_max"], spec["target"]) == (1.0, 10.0, 8.0)
    assert mapping["indicators"]["Disiplin"]["scale_max"] == 5.0
    rows = query("select payload, error from import_rows where import_id = %s order by id", (import_id,))
    assert len(rows) == 2, "baris Target bukan baris data"
    assert rows[0]["payload"]["peran_penilai"] == "manager" and rows[1]["payload"]["peran_penilai"] == "peer"
    assert all(r["error"] is None for r in rows)


def test_target_from_sheet_and_target_column():
    data = _xlsx(
        [["nama", "jabatan", "periode", "peran_penilai", "feedback", "Kualitas", "Target Kualitas", "Kecepatan"],
         ["Dewi Anggraini", "Analis", "2028-H1", "manager", "Teliti.", 70, 75, 4]],
        extra_sheet=("Standar", [["Indikator", "Target", "Skala maks"], ["Kecepatan", 4, 5]]),
    )
    import_id = imp.stage_upload("t.xlsx", data, "hr")
    spec = one("select mapping from imports where id = %s", (import_id,))["mapping"]["indicators"]
    assert spec["Kualitas"]["target"] == 75 and spec["Kualitas"]["scale_max"] == 100
    assert spec["Kecepatan"]["target"] == 4 and "sheet" in spec["Kecepatan"]["source"]


def test_no_target_means_none():
    data = _xlsx([HEAD, ["Rina Marlina", "Operasional QA", "2028-H1", "diri", "Cukup.", 6, 3]])
    import_id = imp.stage_upload("n.xlsx", data, "hr")
    spec = one("select mapping from imports where id = %s", (import_id,))["mapping"]["indicators"]
    assert spec["Kepemimpinan"]["target"] is None


def test_preview_then_approve_creates_everything():
    data = _xlsx([
        HEAD,
        ["Tono Baru", "Peran Baru QA", "2028-Q2", "Atasan", "Baik sekali.", 9, 4],
        ["Target", None, None, None, None, 8, 4],
    ])
    import_id = imp.stage_upload("new.xlsx", data, "hr")
    plan = imp.preview(import_id)
    assert plan["new_roles"] == ["Peran Baru QA"] and plan["new_people"] == [("Tono Baru", "Peran Baru QA")]
    assert plan["new_cycles"] == ["2028-Q2"] and len(plan["new_indicators"]) == 2
    assert one("select count(*) as n from people where name = 'Tono Baru'")["n"] == 0, "pratinjau tidak boleh menulis"

    assert imp.review(import_id, approve=True, reviewer="hr") == "approved"
    person = one("select p.id, r.name as role from people p join roles r on r.id = p.role_id where p.name = 'Tono Baru'")
    assert person["role"] == "Peran Baru QA"
    ind = one("select i.target, i.scale_max from indicators i join roles r on r.id = i.role_id where r.name = 'Peran Baru QA' and i.name = 'Kepemimpinan'")
    assert (float(ind["target"]), float(ind["scale_max"])) == (8.0, 10.0)
    cycle = one("select starts_on, ends_on from cycles where label = '2028-Q2'")
    assert str(cycle["starts_on"]) == "2028-04-01" and str(cycle["ends_on"]) == "2028-06-30"
    assert one("select count(*) as n from assessments where person_id = %s", (person["id"],))["n"] == 1
    assert one("select count(*) as n from audit_log where action = 'impor_disetujui' and entity_id = %s", (import_id,))["n"] == 1


def test_bad_rows_are_flagged_and_skipped_not_fatal():
    data = _xlsx([
        HEAD,
        ["Ok Orang", "Operasional QA", "2028-H1", "atasan", "Baik.", 5, 4],
        ["Salah Skala", "Operasional QA", "2028-H1", "atasan", "Hm.", 15, 4],
        ["Salah Peran", "Operasional QA", "2028-H1", "tetangga", "Hm.", 5, 4],
        ["Salah Periode", "Operasional QA", "kapan-kapan", "atasan", "Hm.", 5, 4],
    ])
    import_id = imp.stage_upload("bad.xlsx", data, "hr")
    errors = [r["error"] for r in query("select error from import_rows where import_id = %s order by id", (import_id,))]
    assert errors[0] is None and all(errors[1:])
    assert "di luar skala" in errors[1] and "tidak dikenali" in errors[2] and "Format periode" in errors[3]
    assert imp.preview(import_id)["error_rows"] == 3
    imp.review(import_id, approve=True, reviewer="hr")
    statuses = [r["status"] for r in query("select status from import_rows where import_id = %s order by id", (import_id,))]
    assert statuses == ["accepted", "rejected", "rejected", "rejected"]
    assert one("select count(*) as n from people where name in ('Salah Skala','Salah Peran','Salah Periode')")["n"] == 0


def test_remap_changes_scale_and_rederives_rows(hr_client):
    data = _xlsx([HEAD, ["Wawan Remap", "Operasional QA", "2028-H1", "atasan", "Oke.", 9, 4]])
    import_id = imp.stage_upload("remap.xlsx", data, "hr")
    # 9 di skala 1-10 sah; HR memperkecil skala menjadi 1-5 -> baris jadi bermasalah
    imp.remap(import_id, {}, {"Kepemimpinan": {"scale_max": 5.0}})
    assert one("select error from import_rows where import_id = %s", (import_id,))["error"]
    imp.remap(import_id, {}, {"Kepemimpinan": {"scale_max": 10.0, "target": 7.0}})
    assert one("select error from import_rows where import_id = %s", (import_id,))["error"] is None
    assert one("select mapping from imports where id = %s", (import_id,))["mapping"]["indicators"]["Kepemimpinan"]["target"] == 7.0
    with pytest.raises(ValueError, match="belum dipetakan"):
        imp.remap(import_id, {0: "extra"}, {})


def test_detail_page_and_mapping_form(hr_client):
    data = _xlsx([HEAD, ["Lala Form", "Operasional QA", "2028-H1", "atasan", "Oke.", 6, 4]])
    import_id = imp.stage_upload("form.xlsx", data, "hr")
    html = hr_client.get(f"/imports/{import_id}").text
    assert "Cek pemetaan kolom" in html and "Yang akan terjadi" in html and "Lala Form" in html
    response = form_post(
        hr_client, f"/imports/{import_id}/mapping", page=f"/imports/{import_id}",
        data={"tgt_Kepemimpinan": "8", "min_Kepemimpinan": "1", "max_Kepemimpinan": "10"},
    )
    assert response.status_code == 303
    assert one("select mapping from imports where id = %s", (import_id,))["mapping"]["indicators"]["Kepemimpinan"]["target"] == 8.0
    bad = form_post(hr_client, f"/imports/{import_id}/mapping", page=f"/imports/{import_id}", data={"tgt_Kepemimpinan": "abc"})
    assert bad.status_code == 400


def test_mcp_evidence_and_decision_imports_apply_on_approval():
    from psycopg.types.json import Jsonb

    from app.db import execute_returning

    person_id = one("select id from people order by id limit 1")["id"]
    ev = execute_returning(
        "insert into imports (filename, status, mapping, row_count) values ('mcp-evidence','staging',%s,1) returning id",
        (Jsonb({"kind": "evidence", "idempotency_key": "ev-1"}),),
    )
    execute_returning("insert into import_rows (import_id, payload) values (%s,%s) returning id",
                      (ev["id"], Jsonb({"quote": "Kutipan MCP uji.", "person_id": person_id, "assessor_role": "peer"})))
    dec = execute_returning(
        "insert into imports (filename, status, mapping, row_count) values ('decision-proposal','staging',%s,1) returning id",
        (Jsonb({"kind": "decision_proposal", "idempotency_key": "dec-1"}),),
    )
    execute_returning("insert into import_rows (import_id, payload) values (%s,%s) returning id",
                      (dec["id"], Jsonb({"title": "Keputusan usulan MCP uji", "person_id": person_id, "idempotency_key": "dec-1"})))
    assert imp.review(ev["id"], approve=True) == "approved"
    assert imp.review(dec["id"], approve=True, reviewer="hr") == "approved"
    assert one("select count(*) as n from evidence where quote = 'Kutipan MCP uji.'")["n"] == 1
    assert one("select decided_by from decisions where title = 'Keputusan usulan MCP uji'")["decided_by"] == "hr"


def test_setup_page_edit_and_validation(hr_client):
    assert "Jabatan, standar, dan skala" in hr_client.get("/setup").text
    ind = one("select id from indicators order by id limit 1")["id"]
    ok = form_post(hr_client, "/setup/indicators", page="/setup",
                   data={"indicator_id": str(ind), "target": "4", "scale_min": "1", "scale_max": "5", "direction": "up"})
    assert ok.status_code == 303
    bad = form_post(hr_client, "/setup/indicators", page="/setup",
                    data={"indicator_id": str(ind), "target": "9", "scale_min": "1", "scale_max": "5", "direction": "up"})
    assert bad.status_code == 400
    new_role = form_post(hr_client, "/setup/roles", page="/setup", data={"name": "Jabatan Setup Uji"})
    assert new_role.status_code == 303
    dup = form_post(hr_client, "/setup/roles", page="/setup", data={"name": "jabatan setup uji"})
    assert dup.status_code == 400


def test_decision_log_page_create_and_pending(hr_client):
    from psycopg.types.json import Jsonb

    from app.db import execute_returning

    props = execute_returning(
        "insert into imports (filename, status, mapping, row_count) values ('decision-proposal','staging',%s,1) returning id",
        (Jsonb({"kind": "decision_proposal"}),),
    )
    execute_returning("insert into import_rows (import_id, payload) values (%s,%s) returning id",
                      (props["id"], Jsonb({"title": "Usulan agen uji tampil", "rationale": "alasan"})))
    html = hr_client.get("/decisions").text
    assert "Usulan agen uji tampil" in html and f"/imports/{props['id']}" in html
    assert form_post(hr_client, "/decisions", page="/decisions", data={"title": "  "}).status_code == 400
    ok = form_post(hr_client, "/decisions", page="/decisions", data={"title": "Keputusan HR uji", "rationale": "dasar"})
    assert ok.status_code == 303
    assert "Keputusan HR uji" in hr_client.get("/decisions").text
    assert one("select count(*) as n from audit_log where action = 'keputusan_dicatat'")["n"] >= 1


def test_dashboard_shows_agent_recipes(hr_client):
    html = hr_client.get("/").text
    assert "Resep agen terpandu" in html
    title = one("select title from agent_recipes order by sort, id limit 1")["title"]
    assert title in html
