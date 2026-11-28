"""Registry tool baca untuk asisten (H3-2). Tidak ada tool tulis di file ini."""
from __future__ import annotations

import json
from typing import Any

from . import repository

TOOL_SPECS: dict[str, dict[str, Any]] = {
    "list_people": {
        "description": "Daftar karyawan beserta jabatan dan ringkasan penilaian.",
        "parameters": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
    },
    "get_person": {
        "description": "Detail satu orang: jabatan, atasan, penilaian, rencana, tema, bukti.",
        "parameters": {
            "type": "object",
            "properties": {"person_id": {"type": "integer"}},
            "required": ["person_id"],
            "additionalProperties": False,
        },
    },
    "search_evidence": {
        "description": "Cari bukti kutipan berdasarkan kata kunci.",
        "parameters": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    "get_evidence": {
        "description": "Ambil satu bukti berdasarkan id.",
        "parameters": {
            "type": "object",
            "properties": {"evidence_id": {"type": "integer"}},
            "required": ["evidence_id"],
            "additionalProperties": False,
        },
    },
    "list_themes": {
        "description": "Daftar tema beserta jumlah bukti.",
        "parameters": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
    },
    "list_alerts": {
        "description": "Daftar alert terbuka beserta tema dan periode.",
        "parameters": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
    },
    "list_development_plans": {
        "description": "Rencana pengembangan; opsional filter satu orang.",
        "parameters": {
            "type": "object",
            "properties": {"person_id": {"type": "integer"}},
            "required": [],
            "additionalProperties": False,
        },
    },
    "get_progress": {
        "description": "Rata-rata rating per indikator dan rencana satu orang.",
        "parameters": {
            "type": "object",
            "properties": {"person_id": {"type": "integer"}},
            "required": ["person_id"],
            "additionalProperties": False,
        },
    },
}

ALLOWED_TOOLS = frozenset(TOOL_SPECS)


def _whole(args: dict[str, Any], key: str) -> int:
    return int(args[key])


def _text(args: dict[str, Any], key: str) -> str:
    return str(args[key]).strip()


def _run(name: str, args: dict[str, Any]) -> Any:
    if name == "list_people":
        return repository.employees()
    if name == "get_person":
        return repository.person_detail(_whole(args, "person_id"))
    if name == "search_evidence":
        return repository.search(_text(args, "query"))["evidence"]
    if name == "get_evidence":
        return repository.evidence_by_id(_whole(args, "evidence_id"))
    if name == "list_themes":
        return repository.themes()
    if name == "list_alerts":
        return repository.alerts()
    if name == "list_development_plans":
        return repository.plans(_whole(args, "person_id") if "person_id" in args else None)
    if name == "get_progress":
        return repository.progress(_whole(args, "person_id"))
    raise KeyError(name)


def run_tool(name: str, args: dict[str, Any] | None) -> dict[str, Any]:
    """Jalankan satu tool baca; hasil selalu {"result": ..., "note": str}."""
    if name not in ALLOWED_TOOLS:
        return {"result": [], "note": "tidak ada data"}
    try:
        result = _run(name, args or {})
    except (KeyError, TypeError, ValueError):
        return {"result": [], "note": "argumen tidak valid"}
    if result is None or result == [] or result == {}:
        return {"result": [], "note": "tidak ada data"}
    count = len(result) if isinstance(result, (list, dict)) else 1
    return {"result": result, "note": f"{count} baris"}


def tools_prompt() -> str:
    """Spesifikasi tool untuk system prompt."""
    return json.dumps(TOOL_SPECS, ensure_ascii=False, indent=2)
