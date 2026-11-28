"""Kontrak H3-3/H3-6/H3-7: loop tool, audit, source, plafon, retensi."""
from __future__ import annotations

import json
import uuid

from conftest import db_one


def _rows(sql: str, params: tuple = ()):
    from app.db import query

    return query(sql, params)


def _conversation(email: str | None = None) -> str:
    from app.services import conversations

    return conversations.create_conversation(email or f"agent-{uuid.uuid4()}@test.local")


def _reply(answer="", ids=None, tool=None, args=None, clarify=None, suggestions=None) -> dict:
    return {
        "tool": tool,
        "arguments": args or {},
        "answer": answer,
        "citation_ids": ids or [],
        "suggestions": suggestions or [],
        "clarify": clarify,
    }


def _script(monkeypatch, replies: list[dict]) -> list[list[dict]]:
    import app.ai as ai_module

    seen: list[list[dict]] = []

    def fake(messages, schema):
        seen.append(messages)
        assert schema is not None
        return replies.pop(0)

    monkeypatch.setattr(ai_module, "chat_json", fake)
    return seen


def _evidence_id(term: str = "dokumentasi") -> int:
    from app.services import repository

    return repository.search(term)["evidence"][0]["id"]


def test_zero_tool_call_answers_with_citation(monkeypatch):
    from app.services.assistant import answer

    eid = _evidence_id()
    _script(monkeypatch, [_reply("Dokumentasi masih menumpuk.", [eid], suggestions=["Buat template keputusan."])])
    out = answer("dokumentasi", _conversation())
    assert out["source"] == "llm"
    assert [c["quote"] for c in out["citations"]]
    assert out["suggestions"] == ["Buat template keputusan."]


def test_one_tool_call_then_answer(monkeypatch):
    from app.services.assistant import answer

    eid = _evidence_id()
    seen = _script(
        monkeypatch,
        [
            _reply(tool="search_evidence", args={"query": "dokumentasi"}),
            _reply("Hasil tool dipakai.", [eid]),
        ],
    )
    out = answer("dokumentasi", _conversation())
    assert out["source"] == "llm"
    assert len(seen) == 2
    assert "HASIL TOOL" in seen[1][-1]["content"]
    assert str(eid) in seen[1][-1]["content"]


def test_five_tool_calls_still_answered(monkeypatch):
    from app.services.assistant import answer

    eid = _evidence_id()
    replies = [_reply(tool="list_themes") for _ in range(5)] + [_reply("Rangkuman tema.", [eid])]
    _script(monkeypatch, replies)
    out = answer("dokumentasi", _conversation())
    assert out["source"] == "llm"
    assert "Rangkuman tema." in out["answer"]


def test_more_than_five_tool_calls_hits_limit_not_exception(monkeypatch):
    from app.services.assistant import answer

    _script(monkeypatch, [_reply(tool="list_themes") for _ in range(6)])
    out = answer("dokumentasi", _conversation())
    assert "Batas tool tercapai" in out["answer"]
    assert out["source"] == "fallback"


def test_foreign_citation_id_is_dropped(monkeypatch):
    from app.services.assistant import answer

    eid = _evidence_id()
    _script(monkeypatch, [_reply("Sebagian sah.", [eid, 10**9])])
    out = answer("dokumentasi", _conversation())
    assert 10**9 not in [c.get("id") for c in out["citations"]]
    assert len(out["citations"]) == 1


def test_write_tool_is_rejected_and_writes_nothing(monkeypatch):
    from app.services.assistant import answer

    before = db_one("select count(*) as n from import_rows")["n"]
    imports_before = db_one("select count(*) as n from imports")["n"]
    eid = _evidence_id()
    seen = _script(
        monkeypatch,
        [
            _reply(tool="submit_evidence", args={"person_id": 1, "quote": "palsu"}),
            _reply(tool="propose_decision", args={"title": "palsu"}),
            _reply("Tidak menulis apa pun.", [eid]),
        ],
    )
    out = answer("dokumentasi", _conversation())
    assert out["source"] == "llm"
    assert "tool_not_allowed" in json.dumps(seen[1][-1], ensure_ascii=False)
    assert "tool_not_allowed" in seen[2][-1]["content"]
    assert db_one("select count(*) as n from import_rows")["n"] == before
    assert db_one("select count(*) as n from imports")["n"] == imports_before


def test_clarify_path_has_source_and_no_citations(monkeypatch):
    from app.services.assistant import answer

    _script(monkeypatch, [_reply(clarify="Orang mana yang dimaksud?")])
    out = answer("dokumentasi", _conversation())
    assert out["source"] == "clarify"
    assert out["answer"] == "Orang mana yang dimaksud?"
    assert out["citations"] == []


def test_fallback_when_model_raises(monkeypatch):
    import app.ai as ai_module
    from app.services.assistant import answer

    def boom(messages, schema):
        raise RuntimeError("router mati")

    monkeypatch.setattr(ai_module, "chat_json", boom)
    out = answer("dokumentasi", _conversation())
    assert out["source"] == "fallback"
    assert out["text"]


def test_daily_cap_returns_plafon_without_model(monkeypatch):
    import app.ai as ai_module
    from app.services import conversations
    from app.services.assistant import answer

    email = f"cap-{uuid.uuid4()}@test.local"
    cid = conversations.create_conversation(email)
    for i in range(60):
        conversations.append_message(cid, "user", {"text": f"tanya {i}"})

    def boom(messages, schema):
        raise AssertionError("model tidak boleh dipanggil saat plafon")

    monkeypatch.setattr(ai_module, "chat_json", boom)
    out = answer("dokumentasi", cid)
    assert out["source"] == "plafon"
    assert "Plafon harian" in out["answer"]
    assert conversations.count_turns_today(email) == 61


def test_multi_turn_history_reaches_prompt(monkeypatch):
    from app.services import repository
    from app.services.assistant import answer

    budi = next(p for p in repository.people_options() if p["name"] == "Budi Santoso")
    eid = repository.person_evidence(budi["id"], ["dokumentasi"])[0]["id"]
    cid = _conversation(f"multi-{uuid.uuid4()}@test.local")
    _script(monkeypatch, [_reply("Budi punya 5 bukti.", [eid])])
    answer("bagaimana dokumentasi Budi Santoso?", cid)

    seen = _script(monkeypatch, [_reply("Tema itu Dokumentasi menumpuk.", [eid])])
    answer("yang tadi itu tema apa?", cid)
    history = json.dumps(seen[0], ensure_ascii=False)
    assert "Budi punya 5 bukti." in history


def test_retention_purges_only_older_than_90_days():
    from app.services import conversations

    old = conversations.create_conversation(f"old-{uuid.uuid4()}@test.local")
    fresh = conversations.create_conversation(f"fresh-{uuid.uuid4()}@test.local")
    from app.db import execute

    execute("update conversations set created_at = now() - interval '91 days' where id = %s", (old,))
    execute("update conversations set created_at = now() - interval '89 days' where id = %s", (fresh,))
    conversations.purge_older_than(90)
    assert conversations.get_conversation(old) is None
    assert conversations.get_conversation(fresh) is not None


def test_tool_calls_are_audited(monkeypatch):
    from app.services.assistant import answer

    eid = _evidence_id()
    cid = _conversation(f"audit-{uuid.uuid4()}@test.local")
    _script(monkeypatch, [_reply(tool="list_themes"), _reply("Rangkuman.", [eid])])
    answer("dokumentasi", cid)

    tools = _rows(
        "select role, source, content from messages where conversation_id = %s and role = 'tool' order by id",
        (cid,),
    )
    assert len(tools) == 1
    assert tools[0]["source"] == "tool"
    content = tools[0]["content"]
    assert content["tool_name"] == "list_themes"
    assert content["ok"] is True
    assert isinstance(content["ms"], int)
    assert content["result"]["note"]


def test_rejected_write_tool_is_audited(monkeypatch):
    from app.services.assistant import answer

    eid = _evidence_id()
    cid = _conversation(f"reject-{uuid.uuid4()}@test.local")
    _script(monkeypatch, [_reply(tool="submit_evidence", args={"person_id": 1}), _reply("Tidak menulis.", [eid])])
    answer("dokumentasi", cid)

    row = _rows("select content from messages where conversation_id = %s and role = 'tool'", (cid,))[0]
    assert row["content"]["tool_name"] == "submit_evidence"
    assert row["content"]["ok"] is False
    assert row["content"]["result"] == {"error": "tool_not_allowed"}


def test_usage_tokens_persisted_per_assistant_message(monkeypatch):
    import app.ai as ai_module
    from app.services.assistant import answer

    eid = _evidence_id()
    cid = _conversation(f"usage-{uuid.uuid4()}@test.local")

    def fake(messages, schema):
        ai_module.LAST_USAGE = {"prompt_tokens": 123, "completion_tokens": 45}
        return _reply("Dengan sitasi.", [eid])

    monkeypatch.setattr(ai_module, "chat_json", fake)
    answer("dokumentasi", cid)
    row = _rows(
        "select role, source, prompt_tokens, completion_tokens from messages where conversation_id = %s order by id desc limit 1",
        (cid,),
    )[0]
    assert row["role"] == "assistant"
    assert row["source"] == "llm"
    assert row["prompt_tokens"] == 123
    assert row["completion_tokens"] == 45


def test_retention_cli_runs(monkeypatch, capsys):
    from app.jobs import retention

    retention.main(90)
    assert "purged" in capsys.readouterr().out


def test_template_tool_answer_becomes_final(monkeypatch):
    from app.services.assistant import answer

    cid = _conversation()
    seen = _script(monkeypatch, [_reply(tool="person_scores", args={"person": "Budi Santoso"})])
    out = answer("bagaimana Budi Santoso?", cid)
    assert out["source"] == "tool"
    assert out["citations"] == []
    assert "Penilaian 360 Budi Santoso" in out["answer"]
    assert len(out["suggestions"]) == 2
    assert len(seen) == 1, "jawaban template tidak boleh memanggil model lagi"
    assert out["text"]
