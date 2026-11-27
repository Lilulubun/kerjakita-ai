from __future__ import annotations

from . import repository

QA = {"atasan": "manager", "rekan": "peer", "rekan sejawat": "peer", "bawahan": "report", "diri": "self", "self": "self"}


def _citations(question: str):
    found = repository.search(question)
    return found.get("evidence", [])


def answer(question: str) -> dict:
    """Answer with mandatory citations (quote + assessor role only, never identity)."""
    hits = _citations(question)
    if not hits:
        text = "Tidak ada data pendukung di graph untuk pertanyaan ini."
        return {"answer": text, "text": text, "citations": [], "sources": []}
    lines = [f"Menemukan {len(hits)} bukti terkait pertanyaan Anda:"]
    citations = []
    for h in hits:
        ev = next((e for e in repository.evidence_list() if e["id"] == h["id"]), None)
        role = (ev or {}).get("assessor_role") or "penilai"
        role = QA.get(role.lower(), role)
        citations.append({"quote": h["quote"], "assessor_role": role})
    text = "\n".join(lines) + "\n\n" + "\n".join(f'- "{c["quote"]}" ({c["assessor_role"]})' for c in citations)
    return {"answer": text, "text": text, "citations": citations, "sources": citations}
