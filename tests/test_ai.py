import asyncio
import os

os.environ.setdefault("DATABASE_URL", "postgresql://bubunnn@127.0.0.1:5433/kerjakita")

from app.mcp_server import issue_token, revoke_token, server
from app.services.assistant import answer


def test_answer_uses_citations(monkeypatch):
    out = answer("komunikasi")
    if out["citations"]:
        assert all(c["quote"] and c["assessor_role"] for c in out["citations"])
    else:
        assert "Tidak ada data" in out["answer"]


def test_mcp_tool_count():
    tools = asyncio.run(server.list_tools())
    assert len(tools) == 13
    assert {t.name for t in tools} == {"describe_schema", "list_imports", "list_people", "get_person", "search_evidence", "get_evidence", "list_themes", "list_alerts", "list_development_plans", "get_progress", "submit_360_results", "submit_evidence", "propose_decision"}


def test_token_stored_hashed():
    token = issue_token("test-customer", ["read"])
    from app.db import query

    assert token not in str(query("select * from mcp_tokens"))
    revoke_token(token)


def test_assistant_hybrid_intent_and_llm_citations(monkeypatch):
    """Intent daftar deterministik; jalur LLM hanya lolos dengan sitasi bukti nyata."""
    listing = answer("coba list semua nama karyawan")
    assert listing["people"] and listing["citations"] == []
    assert "Daftar karyawan" in listing["answer"]

    import json

    import app.ai as ai_module

    def grounded(messages, schema):
        first = json.loads(messages[1]["content"])["evidence"][0]
        return {"answer": "Dokumentasi kuat.", "citation_ids": [first["id"]]}

    monkeypatch.setattr(ai_module, "chat_json", grounded)
    out = answer("bagaimana dokumentasi tim?")
    assert out["answer"] == "Dokumentasi kuat."
    assert out["citations"] and out["citations"][0]["quote"]

    monkeypatch.setattr(ai_module, "chat_json", lambda messages, schema: {"answer": "Ngawur.", "citation_ids": [99999999]})
    out = answer("bagaimana dokumentasi tim?")
    assert out["answer"] != "Ngawur."
    assert all(c["quote"] for c in out["citations"])


def test_person_citations_belong_to_subject(monkeypatch):
    """Subjek tunggal: semua citation person_name == orang itu; bukti orang lain tidak bocor."""
    monkeypatch.setenv("OPENAI_API_KEY", "")
    out = answer("bagaimana komunikasi Budi Santoso?")
    if out["citations"]:
        assert all(c["person_name"] == "Budi Santoso" for c in out["citations"])
    assert "Budi Santoso" in out["answer"] or out["people"] == ["Budi Santoso"]


def test_missing_dimension_is_informative(monkeypatch):
    """Dimensi tidak ada: citations kosong, suggestions terisi, tidak meminjam kutipan komunikasi."""
    monkeypatch.setenv("OPENAI_API_KEY", "")
    out = answer("seberapa rajin Budi?")
    assert out["citations"] == []
    assert out["suggestions"]
    assert "Ketelitian dokumen" in out["answer"]
    assert '"komunikasi' not in out["answer"].lower()



def test_subject_retrieval_excludes_other_people(monkeypatch):
    """Subjek tunggal: payload hanya berisi bukti orang itu, id orang lain dibuang."""
    import json

    import app.ai as ai_module
    from app.db import query

    foreign = query(
        "select e.id from evidence e where e.person_id <> (select id from people where name = 'Budi Santoso') "
        "and e.quote ilike %s order by e.id limit 1",
        ("%dokumen%",),
    )[0]["id"]

    def fake(messages, schema):
        payload = json.loads(messages[1]["content"])
        assert payload["subject"]["name"] == "Budi Santoso"
        assert payload["evidence"] and all(ev["person"] == "Budi Santoso" for ev in payload["evidence"])
        return {"answer": "Dokumentasi Budi perlu dirapikan.", "citation_ids": [payload["evidence"][0]["id"], foreign]}

    monkeypatch.setattr(ai_module, "chat_json", fake)
    out = answer("bagaimana komunikasi klien Budi Santoso?")
    assert out["citations"], out
    assert all(c["person_name"] == "Budi Santoso" for c in out["citations"])
    assert len(out["citations"]) == 1, "id bukti orang lain harus dibuang"


def test_strength_question_answers_from_ratings(monkeypatch):
    from app.services import assistant, conversations, repository

    def boom(*args, **kwargs):
        raise AssertionError('LLM tidak boleh dipanggil untuk pertanyaan rating')

    monkeypatch.setattr(assistant.ai, 'chat_json', boom)
    budi = [p for p in repository.people_options() if p['name'] == 'Budi Santoso'][0]
    rows = repository.person_profile(budi['id'])['rows']
    assert rows
    out = answer('Budi bagus di aspek apa?')
    assert 'Profil kinerja Budi Santoso' in out['text']
    assert 'standar' in out['text']
    assert '\\n' not in out['text'], 'baris baru tidak boleh tampil sebagai teks'
    assert all(r['indicator'] in out['text'] for r in rows)
    assert out['citations'] == []

    conversation_id = conversations.create_conversation('hr@kerjakita.local')
    turn = answer('Budi bagus di aspek apa?', conversation_id=conversation_id)
    assert turn['source'] == 'fallback' and rows[0]['indicator'] in turn['text']
    roles = [m['role'] for m in conversations.list_messages(conversation_id)]
    assert roles == ['user', 'assistant']
