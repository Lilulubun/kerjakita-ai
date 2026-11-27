from __future__ import annotations

import re

from . import repository

QA = {"atasan": "manager", "rekan": "peer", "rekan sejawat": "peer", "bawahan": "report", "diri": "self", "self": "self"}
STOP = set("bagaimana yang dan di ke dari untuk dengan adalah apa apakah siapa kapan dimana mengapa kenapa boleh bisa sudah telah atau ini itu dalam pada menjadi juga agar oleh tentang sejak hingga terhadap selama kami kita mereka".split())


def _tokens(question: str) -> list[str]:
    return [w.lower() for w in re.findall(r"\w+", question.lower()) if w.lower() not in STOP and len(w) > 2]


def _citations(question: str):
    seen: dict[int, dict] = {}
    people: list[str] = []
    for token in _tokens(question):
        found = repository.search(token)
        for ev in found.get("evidence", []):
            seen.setdefault(ev["id"], ev)
        people.extend(p["name"] for p in found.get("people", []))
    return list(seen.values()), sorted(set(people))


def answer(question: str) -> dict:
    """Answer with mandatory citations (quote + assessor role only, never identity)."""
    hits, people = _citations(question)
    if not hits and not people:
        text = "Tidak ada data pendukung di graph untuk pertanyaan ini."
        return {"answer": text, "text": text, "citations": [], "sources": []}
    citations = []
    for h in hits:
        ev = next((e for e in repository.evidence_list() if e["id"] == h["id"]), None)
        role = (ev or {}).get("assessor_role") or "penilai"
        role = QA.get(role.lower(), role)
        citations.append({"quote": h["quote"], "assessor_role": role})
    lines = []
    if people:
        lines.append("Orang yang cocok: " + ", ".join(people))
    lines.append(f"Menemukan {len(citations)} bukti terkait pertanyaan Anda:")
    text = "\n".join(lines) + "\n\n" + "\n".join(f'- "{c["quote"]}" ({c["assessor_role"]})' for c in citations) if citations else "\n".join(lines)
    return {"answer": text, "text": text, "citations": citations, "sources": citations, "people": people}
