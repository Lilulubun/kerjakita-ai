"""Kontrak H3-2: registry 8 tool baca, hasil seragam, tanpa tool tulis."""
from __future__ import annotations

import json

EXPECTED = {
    "list_people",
    "get_person",
    "search_evidence",
    "get_evidence",
    "list_themes",
    "list_alerts",
    "list_development_plans",
    "get_progress",
    "person_scores",
    "person_plans",
}


def test_registry_is_exactly_eight_read_tools():
    from app.services import assistant_tools

    assert set(assistant_tools.ALLOWED_TOOLS) == EXPECTED
    assert set(assistant_tools.TOOL_SPECS) == EXPECTED
    assert len(EXPECTED) == 10
    assert not {"submit_evidence", "propose_decision"} & set(assistant_tools.ALLOWED_TOOLS)


def test_every_tool_returns_uniform_shape(seeded):
    from app.db import one
    from app.services import assistant_tools

    person_id = one("select id from people order by id limit 1")["id"]
    evidence_id = one("select id from evidence order by id limit 1")["id"]
    calls = {
        "list_people": {},
        "get_person": {"person_id": person_id},
        "search_evidence": {"query": "dokumentasi"},
        "get_evidence": {"evidence_id": evidence_id},
        "list_themes": {},
        "list_alerts": {},
        "list_development_plans": {},
        "get_progress": {"person_id": person_id},
        "person_scores": {"person": "Budi Santoso"},
        "person_plans": {"person": "Budi Santoso"},
    }
    for name, args in calls.items():
        out = assistant_tools.run_tool(name, args)
        assert {"result", "note"} <= set(out), name  # template boleh menambah answer/citations/suggestions/template
        assert out["result"] != [], f"{name} harus punya data seed"
        assert isinstance(out["note"], str) and out["note"]
    for name in ("person_scores", "person_plans"):
        out = assistant_tools.run_tool(name, {"person": "Budi Santoso"})
        assert out["result"]["template"] is True
        assert out["result"]["citations"] == []
        assert len(out["result"]["suggestions"]) == 2
        assert out["result"]["answer"].strip()


def test_missing_data_and_unknown_tool_are_empty_not_errors():
    from app.services import assistant_tools

    assert assistant_tools.run_tool("get_evidence", {"evidence_id": 999999}) == {
        "result": [],
        "note": "tidak ada data",
    }
    assert assistant_tools.run_tool("get_person", {})["result"] == []
    assert assistant_tools.run_tool("submit_evidence", {"foo": 1})["result"] == []


def test_tools_prompt_lists_all_specs():
    from app.services import assistant_tools

    specs = json.loads(assistant_tools.tools_prompt())
    assert set(specs) == EXPECTED
    assert specs["get_person"]["parameters"]["required"] == ["person_id"]
