from __future__ import annotations

import json
import re

from .. import ai
from ..assistant_policy import build_prompt
from . import repository

QA = {"atasan": "manager", "rekan": "peer", "rekan sejawat": "peer", "bawahan": "report", "diri": "self", "self": "self"}
STOP = set("bagaimana yang dan di ke dari untuk dengan adalah apa apakah siapa kapan dimana mengapa kenapa boleh bisa sudah telah atau ini itu dalam pada menjadi juga agar oleh tentang sejak hingga terhadap selama kami kita mereka".split())
PEOPLE = {"karyawan", "orang", "pegawai", "staf", "people", "employee", "employees", "tim"}
LIST = {"daftar", "list", "semua", "seluruh"}
COUNT = {"berapa", "jumlah", "banyak"}

SCHEMA = {
    "type": "object",
    "properties": {
        "answer": {"type": "string"},
        "citation_ids": {"type": "array", "items": {"type": "integer"}},
        "suggestions": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["answer", "citation_ids", "suggestions"],
    "additionalProperties": False,
}


def _tokens(question: str) -> list[str]:
    return [w.lower() for w in re.findall(r"\w+", question.lower()) if w.lower() not in STOP and len(w) > 2]


def _subject(question: str) -> dict | None:
    """Cocokkan nama lengkap dulu, lalu nama depan bila unik. Kembalikan {id, name} atau None."""
    people = repository.people_options()
    low = question.lower()
    for person in people:  # exact full name first
        if person["name"].lower() in low:
            return person
    firsts = {}
    for person in people:
        first = person["name"].split()[0].lower()
        firsts.setdefault(first, []).append(person)
    for word in re.findall(r"\w+", low):
        if word in firsts and len(firsts[word]) == 1:
            return firsts[word][0]
    return None


def _people_intent(question: str) -> str | None:
    words = set(re.findall(r"\w+", question.lower()))
    if not words & PEOPLE:
        return None
    if words & COUNT:
        return "count"
    if words & LIST:
        return "list"
    return None


def _people_answer(intent: str) -> dict:
    names = [row["name"] for row in repository.people_options()]
    if intent == "count":
        text = f"Ada {len(names)} karyawan."
    else:
        text = f"Daftar karyawan ({len(names)}): " + ", ".join(names)
    return {"answer": text, "text": text, "citations": [], "sources": [], "suggestions": [], "context": None, "people": names}


def _context(catalog: dict) -> dict:
    return {
        "indicators": [{"id": i["id"], "name": i["name"], "unit": i.get("unit")} for i in catalog.get("indicators", [])],
        "cycles": [{"id": c["id"], "label": c["label"]} for c in catalog.get("cycles", [])],
        "counts": catalog.get("counts", {}),
    }


def _scope_text(catalog: dict) -> str:
    indicators = ", ".join(i["name"] for i in catalog.get("indicators", [])[:8])
    cycles = ", ".join(c["label"] for c in catalog.get("cycles", []))
    return f"Indikator yang ada: {indicators}. Periode: {cycles}."


def _default_suggestions() -> list[str]:
    return [
        "Tambahkan indikator yang sesuai ke peran orang tersebut.",
        "Isi penilaian 360 untuk periode ini agar ada bukti baru.",
        "Buat rencana pengembangan dengan target terukur.",
    ]


def _clean_suggestions(sugg: list) -> list[str]:
    """Buang saran yang membawa angka yang tidak ada di graph (sederhananya: angka apa pun)."""
    kept = []
    for s in sugg or []:
        if not isinstance(s, str) or not s.strip():
            continue
        if re.search(r"\d", s):
            continue
        kept.append(s.strip())
    return kept


def _citation(hit: dict) -> dict:
    return {
        "quote": hit["quote"],
        "assessor_role": _role(hit),
        "person_name": hit.get("person_name") or "",
        "theme_label": hit.get("theme_label") or "",
    }


def _role(ev: dict) -> str:
    return QA.get((ev.get("assessor_role") or "").lower(), ev.get("assessor_role") or "penilai")


def _citations(question: str):
    seen: dict[int, dict] = {}
    people: list[str] = []
    for token in _tokens(question):
        found = repository.search(token)
        for ev in found.get("evidence", []):
            seen.setdefault(ev["id"], ev)
        people.extend(p["name"] for p in found.get("people", []))
    return list(seen.values()), sorted(set(people))


def _keyword_answer(hits: list[dict], people: list[str]) -> dict:
    citations = [_citation(h) for h in hits]
    lines = []
    if people:
        lines.append("Orang yang cocok: " + ", ".join(people))
    if citations:
        lines.append(f"Menemukan {len(citations)} bukti terkait pertanyaan Anda:")
        lines.append("")
        lines.extend(f'- "{c["quote"]}" ({c["assessor_role"]})' for c in citations)
    elif not people:
        lines.append("Tidak ada bukti terkait pertanyaan ini.")
    text = "\n".join(lines)
    return {"answer": text, "text": text, "citations": citations, "sources": citations, "suggestions": [], "context": None, "people": people}


def _subject_coverage(subject: dict) -> str:
    """Ringkas bukti yang benar-benar milik subjek, tanpa kutipan dan tanpa pinjam orang lain."""
    rows = repository.person_evidence(subject["id"], [])
    themes = sorted({r["theme_label"] for r in rows if r.get("theme_label")})
    if not rows:
        return f"{subject['name']} belum punya bukti apa pun di graph."
    tail = f" dengan tema: {', '.join(themes)}." if themes else "."
    return f"Bukti milik {subject['name']}: {len(rows)} baris{tail}"


def _scope_answer(subject: dict | None, catalog: dict) -> dict:
    """Tidak ada dimensi/bukti yang cocok: jawab informatif + saran, tanpa kutipan."""
    name = subject["name"] if subject else None
    who = f"{name} " if name else ""
    coverage = _subject_coverage(subject) if subject else ""
    text = (
        f"Tidak ada data tentang {who}pada dimensi yang ditanyakan. "
        f"{_scope_text(catalog)} "
        f"{coverage} "
        "Saran konkret ada di bawah."
    )
    suggestions = _default_suggestions()
    return {
        "answer": text, "text": text, "citations": [], "sources": [],
        "suggestions": suggestions, "context": _context(catalog),
        "people": [name] if name else [],
    }


def _llm_answer(question: str, hits: list[dict], people: list[str], catalog: dict, subject: dict | None) -> dict | None:
    """Jawaban model hanya lolos bila sitasi subset bukti retrieval; subjek tunggal terisolasi."""
    allowed = {h["id"]: h for h in hits}
    if subject is not None:
        allowed = {i: h for i, h in allowed.items() if h.get("person_name") == subject["name"]}
        if not allowed:
            return None
    if not allowed:
        return None
    evidence = [
        {"id": h["id"], "quote": h["quote"], "person": h.get("person_name", ""), "theme": h.get("theme_label", ""), "role": _role(h)}
        for h in allowed.values()
    ]
    payload = json.dumps(
        {
            "question": question,
            "subject": subject,
            "evidence": evidence,
            "people": people,
            "catalog": _context(catalog),
        },
        ensure_ascii=False,
    )
    try:
        out = ai.chat_json(
            [{"role": "system", "content": build_prompt(catalog)}, {"role": "user", "content": payload}],
            SCHEMA,
        ) or {}
    except Exception:
        return None
    text = (out.get("answer") or "").strip()
    ids = [i for i in dict.fromkeys(out.get("citation_ids") or []) if i in allowed]
    if not text or not ids:
        return None
    citations = [_citation(allowed[i]) for i in ids]
    suggestions = _clean_suggestions(out.get("suggestions") or [])
    return {
        "answer": text, "text": text, "citations": citations, "sources": citations,
        "suggestions": suggestions, "context": _context(catalog), "people": people,
    }


def answer(question: str) -> dict:
    """Intent daftar/hitung deterministik; sisanya LLM bersitasi per orang, fallback kata kunci."""
    intent = _people_intent(question)
    if intent:
        return _people_answer(intent)
    subject = _subject(question)
    catalog = repository.catalog()
    if subject is not None:
        # Nama subjek sendiri bukan dimensi: jangan dipakai sebagai kata kunci bukti.
        name_words = {w.lower() for w in re.findall(r"\w+", subject["name"])}
        hits = repository.person_evidence(subject["id"], [t for t in _tokens(question) if t not in name_words])
        if not hits:
            return _scope_answer(subject, catalog)
        return _llm_answer(question, hits, [subject["name"]], catalog, subject) or _keyword_answer(hits, [subject["name"]])
    hits, people = _citations(question)
    if not hits:
        return _keyword_answer([], people) if people else _scope_answer(None, catalog)
    return _llm_answer(question, hits, people, catalog, None) or _keyword_answer(hits, people)

