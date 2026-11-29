"""Analisis tema: tiap tema wajib berbukti, confidence, alert hanya untuk risiko, tanpa key tanpa tema palsu."""
from __future__ import annotations

import json

import pytest

import app.ai as ai_module
from app.db import execute, execute_returning, one, query
from app.services.analyze import analyze

CYCLE = "2026-H1"


def _fake(monkeypatch, make):
    """make(evidence_ids) -> daftar tema. Kunci API dipasang agar jalur AI aktif."""
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")

    def chat(messages, schema):
        ids = [e["id"] for e in json.loads(messages[1]["content"])]
        return {"themes": make(ids)}

    monkeypatch.setattr(ai_module, "chat_json", chat)


def _theme(label, kind, ids, conf=0.9):
    return {"label": label, "kind": kind, "summary": f"ringkasan {label}", "evidence_ids": ids, "confidence": conf}


def _count(table, where="true", params=()):
    return one(f"select count(*) as n from {table} where {where}", params)["n"]


def test_without_key_creates_no_themes(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    before = (_count("themes"), _count("alerts"))
    out = analyze(CYCLE)
    assert out["source"] == "skipped-no-key" and out["themes"] == []
    assert (_count("themes"), _count("alerts")) == before
    assert _count("themes", "label like 'pola-%%'") == 0


def test_themes_link_evidence_with_confidence_and_alert_only_for_risk(monkeypatch):
    _fake(monkeypatch, lambda ids: [
        _theme("Uji risiko analisis", "risk", ids[:7], 0.8),
        _theme("Uji kekuatan analisis", "strength", ids[7:10], 1.0),
        _theme("Uji tanpa bukti", "risk", [999999, 888888]),
        _theme("Uji satu bukti", "risk", ids[10:11]),
    ])
    out = analyze(CYCLE)
    assert out["source"] == "ai"
    labels = {t["label"] for t in out["themes"]}
    assert labels == {"Uji risiko analisis", "Uji kekuatan analisis"}, "tema tanpa bukti sah harus dibuang"
    risk = one("select * from themes where label = 'Uji risiko analisis'")
    assert risk["source"] == "analysis" and float(risk["confidence"]) == pytest.approx(0.8)
    assert _count("theme_evidence", "theme_id = %s", (risk["id"],)) == 7
    strength = one("select * from themes where label = 'Uji kekuatan analisis'")
    assert float(strength["confidence"]) == pytest.approx(0.6), "kepercayaan dibatasi jumlah bukti (3/5 x 1.0)"
    assert _count("alerts", "theme_id = %s", (risk["id"],)) == 1
    assert one("select severity from alerts where theme_id = %s", (risk["id"],))["severity"] == "high"
    assert _count("alerts", "theme_id = %s", (strength["id"],)) == 0
    assert _count("themes", "label in ('Uji tanpa bukti','Uji satu bukti')") == 0


def test_idempotent_when_labels_change_and_manual_survives(monkeypatch):
    manual = execute_returning(
        "insert into themes (label, kind, summary, first_cycle_id) values ('Tema manual analisis','pattern','manusia',"
        "(select id from cycles where label=%s)) returning id", (CYCLE,))
    runs = {"n": 0}

    def make(ids):
        runs["n"] += 1
        return [_theme(f"Label berubah {runs['n']}", "risk", ids[:4])]

    _fake(monkeypatch, make)
    analyze(CYCLE)
    first = (_count("themes", "source='analysis'"), _count("alerts"))
    analyze(CYCLE)
    analyze(CYCLE)
    assert (_count("themes", "source='analysis'"), _count("alerts")) == first, "tema/alert tidak boleh menumpuk"
    assert _count("themes", "id = %s", (manual["id"],)) == 1
    execute("delete from themes where id = %s", (manual["id"],))


def test_model_error_keeps_previous_results(monkeypatch):
    _fake(monkeypatch, lambda ids: [_theme("Bertahan saat error", "pattern", ids[:3])])
    analyze(CYCLE)
    assert _count("themes", "label = 'Bertahan saat error'") == 1

    def boom(messages, schema):
        raise RuntimeError("router mati")

    monkeypatch.setattr(ai_module, "chat_json", boom)
    out = analyze(CYCLE)
    assert out["source"] == "ai-error"
    assert _count("themes", "label = 'Bertahan saat error'") == 1


def test_hr_touched_alert_theme_is_kept(monkeypatch):
    _fake(monkeypatch, lambda ids: [_theme("Disentuh HR", "risk", ids[:4])])
    analyze(CYCLE)
    theme = one("select id from themes where label = 'Disentuh HR'")
    execute("update alerts set status = 'ack' where theme_id = %s", (theme["id"],))
    _fake(monkeypatch, lambda ids: [_theme("Label lain sama sekali", "risk", ids[:4])])
    analyze(CYCLE)
    assert _count("themes", "id = %s", (theme["id"],)) == 1, "tema yang sudah ditindaklanjuti HR tidak dihapus"


def test_empty_cycle_is_skipped(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    out = analyze("2027-H1")
    assert out["source"] == "skipped-no-data"


def test_default_cycle_is_latest_with_evidence(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    out = analyze()
    expected = query(
        "select c.label from cycles c where exists (select 1 from evidence e where e.cycle_id = c.id) order by c.starts_on desc limit 1"
    )[0]["label"]
    assert out["cycle"] == expected
