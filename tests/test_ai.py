import asyncio
import os
import sys

os.environ.setdefault("DATABASE_URL", "postgresql://bubunnn@127.0.0.1:5433/kerjakita")

from app.services.analyze import _fallback, analyze
from app.services.assistant import answer
from app.mcp_server import issue_token, revoke_token, server


def test_fallback_deterministic():
    rows = [{"assessor_role": "peer", "feedback_text": "komunikasi tim baik komunikasi"}]
    a, b = _fallback(rows), _fallback(rows)
    assert a == b and a


def test_analyze_without_key_uses_fallback(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    out = analyze()
    assert out["source"] in ("fallback", "fallback-empty")
    assert out["themes"]


def test_analyze_idempotent(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    from app.db import query

    first = analyze()["themes"]
    second = analyze()["themes"]
    assert first == second
    assert len(query("select id from themes where label=%s", (first[0]["label"],))) == 1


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
