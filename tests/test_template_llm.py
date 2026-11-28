"""Gate tiket template-LLM: tool baca `person_scores` dan `person_plans` sebagai jawaban siap pakai.

Kontrak yang dikunci:
1. `assistant_tools` punya `person_scores` dan `person_plans`, argumen `id` atau `nama`. Hasilnya
   dict dengan `answer` (str tidak kosong), `citations` `[]`, `suggestions` list, `template` `True`,
   plus `result` dan `note`.
2. Loop menerima hasil tool yang membawa `answer` sebagai jawaban final `source='tool'` tanpa
   `citation_ids`, menyimpannya sebagai pesan assistant, dan tidak memanggil model lagi.
3. Jawaban teks model tanpa `citation_ids` tetap ditolak (bukan `source='llm'`).
4. Registry tetap tanpa tool tulis, sitasi tetap subset, plafon dan audit tidak berubah.

Selama tiket belum merge, tes ini `skip` dengan alasan jelas; bukan `xfail`.
"""

from __future__ import annotations

import json

import pytest

TEMPLATE_TOOLS = ("person_scores", "person_plans")
WRITE_TOOLS = ("submit_evidence", "submit_360_results", "propose_decision", "ask_user", "person_scores_write")
REQUIRED_KEYS = {"answer", "citations", "suggestions", "template", "result", "note"}


# ------------------------------------------------------------------ helper

def _tools_module():
    from app.services import assistant_tools

    return assistant_tools


def _require_template_tools() -> None:
    """Skip dengan alasan jelas selama tool kontrak belum ada di registry."""
    registry = _tools_module().TOOL_SPECS
    missing = [name for name in TEMPLATE_TOOLS if name not in registry]
    if missing:
        pytest.skip(f"menunggu tiket template-LLM: tool {missing} belum ada di registry")


def _conversations():
    from app.services import conversations

    return conversations


@pytest.fixture()
def conversation(seeded):
    """Percakapan nyata untuk loop; dibersihkan setelah tes."""
    conversations = _conversations()
    conversation_id = conversations.create_conversation("qa-template-llm@local")
    try:
        yield conversation_id
    finally:
        from app.db import execute

        execute("delete from conversations where id = %s", (conversation_id,))


def db_one(sql: str, params: tuple = ()):
    from app.db import one

    return one(sql, params)


def db_rows(sql: str, params: tuple = ()):
    from app.db import query

    return query(sql, params)


def _agent_reply(tool: str | None = None, arguments: dict | None = None, *, answer: str = "",
                 citations: list | None = None, clarify: str | None = None) -> dict:
    """Balasan model sesuai AGENT_SCHEMA implementasi."""
    return {
        "tool": tool,
        "arguments": arguments or {},
        "answer": answer,
        "citation_ids": citations or [],
        "suggestions": [],
        "clarify": clarify,
    }


def _fake_model(monkeypatch, replies: list[dict], *, fail_after: bool = True):
    """Kembalikan balasan berurutan; setelah habis, panggilan berikutnya melempar error bila diminta."""
    calls: list[list[dict]] = []
    queue = list(replies)

    def fake(messages, schema=None):
        calls.append(messages)
        if not queue:
            if fail_after:
                raise AssertionError("model dipanggil lagi padahal jawaban template sudah final")
            return _agent_reply(answer="selesai")
        return queue.pop(0)

    from app.services import assistant as assistant_module

    monkeypatch.setattr(assistant_module.ai, "chat_json", fake, raising=False)
    return calls


def _answer():
    from app.services.assistant import answer

    return answer


def _run_tool(name: str, args: dict) -> dict:
    return _tools_module().run_tool(name, args)


# ------------------------------------------------------------------ kontrak 1: bentuk hasil tool

@pytest.mark.parametrize("tool_name", TEMPLATE_TOOLS)
def test_template_tool_returns_ready_answer_and_graph_result(tool_name):
    """Setiap tool template: `answer` terisi, `citations` kosong, `template` True, ada `result`/`note`."""
    _require_template_tools()
    person = db_one("select id, name from people order by id limit 1")
    assert person, "data seed kosong"

    by_id = _run_tool(tool_name, {"id": person["id"]})
    assert isinstance(by_id, dict), by_id
    missing = REQUIRED_KEYS - set(by_id)
    assert not missing, f"{tool_name} kurang kunci {sorted(missing)}; ada {sorted(by_id)}"
    assert isinstance(by_id["answer"], str) and by_id["answer"].strip(), by_id["answer"]
    assert by_id["citations"] == [], f"{tool_name} template tidak boleh membawa sitasi: {by_id['citations']}"
    assert isinstance(by_id["suggestions"], list), by_id["suggestions"]
    assert by_id["template"] is True, by_id["template"]
    assert by_id["result"] is not None, "result harus membawa data graph, bukan kosong"
    assert isinstance(by_id["note"], str), by_id["note"]

    by_name = _run_tool(tool_name, {"nama": person["name"]})
    assert by_name.get("answer"), f"{tool_name} harus menerima argumen nama, dapat {by_name}"


# ------------------------------------------------------------------ kontrak 2: loop berhenti di tool

def test_person_scores_through_loop_is_final_without_second_model_call(monkeypatch, conversation):
    """(a) person_scores lewat loop -> source tool, angka cocok repository.progress, sitasi kosong."""
    _require_template_tools()
    from app.services import repository

    person = db_one("select id, name from people order by id limit 1")
    expected = repository.progress(person["id"])
    assert expected is not None
    assert expected["averages"], "data seed tidak punya penilaian 360 untuk orang pertama"

    calls = _fake_model(monkeypatch, [_agent_reply("person_scores", {"id": person["id"]})])
    out = _answer()("bagaimana skor penilaian orang ini?", conversation_id=conversation)

    assert len(calls) == 1, f"model tidak boleh dipanggil lagi setelah jawaban template, dapat {len(calls)} panggilan"
    assert out.get("source") == "tool", f"source harus 'tool', dapat {out.get('source')}"
    assert out.get("citations") == [], f"sitasi harus kosong, dapat {out.get('citations')}"
    text = out.get("answer") or out.get("text") or ""
    assert text.strip(), "jawaban template tidak boleh kosong"

    missing = [row["indicator"] for row in expected["averages"] if str(row["avg_rating"]) not in text]
    assert not missing, f"angka penilaian tidak cocok dengan repository.progress: {missing[:3]} hilang dari {text[:200]}"

    stored = db_rows(
        "select role, source, content from messages where conversation_id = %s order by id", (conversation,)
    )
    assistant_rows = [row for row in stored if row["role"] == "assistant"]
    assert assistant_rows, "jawaban template harus tersimpan sebagai pesan assistant"
    assert assistant_rows[-1]["source"] == "tool", assistant_rows[-1]
    content = assistant_rows[-1]["content"]
    content = json.loads(content) if isinstance(content, str) else content
    assert (content.get("text") or "").strip() == text.strip(), "isi pesan tersimpan berbeda dari jawaban"


def test_person_plans_through_loop_shows_real_plan(monkeypatch, conversation):
    """(b) person_plans lewat loop -> jawaban memuat data rencana nyata dari DB."""
    _require_template_tools()
    plan = db_one("select p.person_id, p.item, p.status from plans p order by p.id limit 1")
    if plan is None:
        pytest.skip("data seed tidak punya rencana pengembangan")

    calls = _fake_model(monkeypatch, [_agent_reply("person_plans", {"id": plan["person_id"]})])
    out = _answer()("apa rencana pengembangan orang ini?", conversation_id=conversation)

    assert len(calls) == 1, f"model dipanggil {len(calls)} kali padahal jawaban template sudah final"
    assert out.get("source") == "tool", f"source harus 'tool', dapat {out.get('source')}"
    text = out.get("answer") or out.get("text") or ""
    assert plan["item"] in text, f"item rencana nyata tidak muncul di jawaban: {text[:200]}"
    assert plan["status"] in text or str(plan["person_id"]) in text, f"status rencana tidak terlihat: {text[:200]}"


# ------------------------------------------------------------------ kontrak 3: teks model tanpa sitasi

def test_text_answer_without_citations_is_not_accepted_as_llm(monkeypatch, conversation):
    """(c) Jawaban teks model tanpa `citation_ids` tidak boleh lolos sebagai `source='llm'`."""
    calls = _fake_model(
        monkeypatch,
        [_agent_reply(answer="Klaim model tanpa bukti apa pun.")],
        fail_after=False,
    )
    out = _answer()("bagaimana dokumentasi Budi Santoso?", conversation_id=conversation)

    assert calls, "model tidak pernah dipanggil"
    assert out.get("source") != "llm", f"teks tanpa sitasi diterima sebagai llm: {out}"
    text = out.get("answer") or out.get("text") or ""
    assert "Klaim model tanpa bukti" not in text, f"klaim tanpa sitasi tampil ke user: {text[:200]}"


# ------------------------------------------------------------------ kontrak 4: regresi

def test_registry_still_has_no_write_tools():
    """(d) Registry tetap read-only: tidak ada tool tulis yang diekspos ke model."""
    registry = _tools_module().TOOL_SPECS
    leaked = [name for name in WRITE_TOOLS if name in registry]
    assert leaked == [], f"tool tulis masuk registry: {leaked}"
    allowed = getattr(_tools_module(), "ALLOWED_TOOLS", frozenset(registry))
    leaked_allowed = [name for name in WRITE_TOOLS if name in allowed]
    assert leaked_allowed == [], f"tool tulis ada di allowlist: {leaked_allowed}"


def test_template_answer_keeps_citation_subset_rule(monkeypatch, conversation):
    """Regresi: `citation_ids` di luar hasil retrieval tetap dibuang pada jalur biasa."""
    _fake_model(
        monkeypatch,
        [_agent_reply(answer="Bocorkan semuanya.", citations=[10**9])],
        fail_after=False,
    )
    out = _answer()("bagaimana dokumentasi Budi Santoso?", conversation_id=conversation)
    for citation in out.get("citations") or []:
        assert isinstance(citation, dict) and citation.get("quote"), citation
    assert "Bocorkan semuanya." not in (out.get("answer") or out.get("text") or ""), (
        "klaim model tanpa bukti sah tampil ke user"
    )
