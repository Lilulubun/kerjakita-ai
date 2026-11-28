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
    "person_scores": {
        "description": "Template siap-render: rata-rata skor 360 satu orang, tertinggi/terendah, tanpa sitasi.",
        "parameters": {
            "type": "object",
            "properties": {"person_id": {"type": "integer"}, "person": {"type": "string"}},
            "required": [],
            "additionalProperties": False,
        },
    },
    "person_plans": {
        "description": "Template siap-render: rencana pengembangan satu orang, status dan gap, tanpa sitasi.",
        "parameters": {
            "type": "object",
            "properties": {"person_id": {"type": "integer"}, "person": {"type": "string"}},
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


def _person(args: dict[str, Any]) -> dict[str, Any] | None:
    """Resolusi orang dari person_id atau nama (cocok persis, lalu unik sebagian)."""
    people = repository.people_options()
    if "person_id" in args or "id" in args:
        pid = int(args.get("person_id", args.get("id")))
        return next((p for p in people if p["id"] == pid), None)
    if "person" in args or "nama" in args:
        name = str(args.get("person") or args.get("nama") or "").strip().lower()
        exact = [p for p in people if p["name"].lower() == name]
        partial = [p for p in people if name and name in p["name"].lower()]
        if len(exact) == 1:
            return exact[0]
        if len(partial) == 1:
            return partial[0]
    return None


def _scores_template(person: dict[str, Any]) -> dict[str, Any]:
    name = person["name"]
    data = repository.progress(person["id"]) or {}
    rows = sorted(data.get("averages") or [], key=lambda r: float(r["avg_rating"]), reverse=True)
    if not rows:
        text = f"Belum ada penilaian 360 untuk {name}."
        suggestions = [f"Isi penilaian 360 untuk {name}.", f"Tambahkan indikator ke peran {name}."]
    else:
        lines = [f"Penilaian 360 {name} (rata-rata semua peran):"]
        lines += [f"- {r['indicator']}: {r['avg_rating']}/5 ({r['ratings']} penilaian)" for r in rows]
        best, worst = rows[0], rows[-1]
        lines.append(
            f"Tertinggi: {best['indicator']} ({best['avg_rating']}/5). "
            f"Terendah: {worst['indicator']} ({worst['avg_rating']}/5)."
        )
        text = "\n".join(lines)
        suggestions = [
            f"Bukti apa yang mendukung {best['indicator']} {name}?",
            f"Bukti apa yang mendukung {worst['indicator']} {name}?",
        ]
    return {"answer": text, "citations": [], "suggestions": suggestions, "template": True}


def _plans_template(person: dict[str, Any]) -> dict[str, Any]:
    name = person["name"]
    rows = repository.plans(person["id"])
    if not rows:
        text = f"Belum ada rencana pengembangan untuk {name}."
        suggestions = [f"Buat rencana pengembangan untuk {name}.", "Isi penilaian 360 untuk periode ini."]
    else:
        lines = [f"Rencana pengembangan {name}:"]
        for r in rows:
            parts = [f"{r['item']} ({r['status']})"]
            if r.get("indicator_name"):
                parts.append(r["indicator_name"])
            if r.get("value_prev") is not None or r.get("value_now") is not None:
                parts.append(f"gap {r.get('value_prev')} -> {r.get('value_now')}")
            if r.get("due_on"):
                parts.append(f"tenggat {r['due_on']}")
            if r.get("cycle_label"):
                parts.append(r["cycle_label"])
            lines.append("- " + ", ".join(parts))
        text = "\n".join(lines)
        suggestions = [
            f"Tanyakan bukti yang mendukung rencana {name}.",
            f"Cek status rencana {name} di periode berikutnya.",
        ]
    return {"answer": text, "citations": [], "suggestions": suggestions, "template": True}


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
    if name in ("person_scores", "person_plans"):
        person = _person(args)
        if person is None:
            return None
        return _scores_template(person) if name == "person_scores" else _plans_template(person)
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
    if isinstance(result, dict) and result.get("template"):
        return {
            "answer": result.get("answer", ""),
            "citations": result.get("citations") or [],
            "suggestions": result.get("suggestions") or [],
            "template": True,
            "result": result,
            "note": "template siap-render",
        }
    count = len(result) if isinstance(result, (list, dict)) else 1
    return {"result": result, "note": f"{count} baris"}


def tools_prompt() -> str:
    """Spesifikasi tool untuk system prompt."""
    return json.dumps(TOOL_SPECS, ensure_ascii=False, indent=2)
