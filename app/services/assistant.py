from __future__ import annotations

import json
import re
import time

from .. import ai, config
from ..assistant_policy import build_prompt
from . import assistant_tools, conversations, repository

QA = {"atasan": "manager", "rekan": "peer", "rekan sejawat": "peer", "bawahan": "report", "diri": "self", "self": "self"}
STOP = set("bagaimana yang dan di ke dari untuk dengan adalah apa apakah siapa kapan dimana mengapa kenapa boleh bisa sudah telah atau ini itu dalam pada menjadi juga agar oleh tentang sejak hingga terhadap selama kami kita mereka".split())
PEOPLE = {"karyawan", "orang", "pegawai", "staf", "people", "employee", "employees", "tim"}
LIST = {"daftar", "list", "semua", "seluruh", "siapa", "saja"}
COUNT = {"berapa", "jumlah", "banyak"}
STRENGTH = {"bagus", "baik", "kuat", "kelebihan", "unggul", "terbaik", "paling", "aspek", "dimensi", "lemah", "kelemahan", "skor", "rating", "nilai", "performa", "kompetensi"}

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


def _stem(word: str) -> str:
    """Stem ringan: potong ke 6 huruf pertama untuk kata panjang ('dokumentasi' cocok dengan 'dokumen')."""
    return word[:6] if len(word) >= 7 else word


def _tokens(question: str) -> list[str]:
    words = [w.lower() for w in re.findall(r"\w+", question.lower()) if w.lower() not in STOP and len(w) > 2]
    return list(dict.fromkeys(_stem(w) for w in words))


def _subject(question: str) -> dict | None:
    """Cocokkan nama lengkap dulu, lalu nama depan bila unik. Kembalikan {id, name} atau None."""
    people = repository.people_options()
    low = question.lower()
    for person in people:  # nama lengkap utuh dulu (kata utuh, bukan potongan kata)
        if re.search(rf"(?<!\w){re.escape(person['name'].lower())}(?!\w)", low):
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



def _asks_strength(question: str) -> bool:

    words = set(
        re.findall(r"\\w+", question.lower())
    )

    evidence_words = {
        "bukti", "kutipan", "umpan balik",
        "penyebab", "kenapa", "mengapa"
    }

    if any(
        word in question.lower()
        for word in evidence_words
    ):
        return False

    return bool(
        words & (
            STRENGTH | {
                "profil", "kinerja", "kesenjangan",
                "kekuatan", "standar"
            }
        )
    )


def _strength_answer(subject: dict, catalog: dict) -> dict:

    profile = repository.person_profile(
        subject["id"]
    ) or {}

    rows = profile.get("rows", [])

    if not rows:
        return _scope_answer(subject, catalog)

    above = []
    meets = []
    below = []
    unclear = []

    def fmt(value):
        return (
            f"{float(value):.1f}".replace(".", ",")
            if value is not None else "-"
        )

    for r in rows:

        name = r["indicator"]

        if r.get("split"):

            roles = ", ".join(
                f"{role}: {fmt(value)}"
                for role, value
                in r["by_role"].items()
            )

            unclear.append(
                f"- {name}: perbedaan antarpenilai "
                f"({roles}). Nilai gabungan "
                "tidak ditetapkan."
            )

        elif r.get("gap") is None:

            unclear.append(
                f"- {name}: standar atau "
                "nilai pembanding belum tersedia."
            )

        else:

            line = (
                f"- {name}: nilai {fmt(r['value'])}, "
                f"standar {fmt(r['target'])}."
            )

            if r["gap"] > 0:
                above.append(line)
            elif r["gap"] == 0:
                meets.append(line)
            else:
                below.append(
                    line + " Kesenjangan "
                    + fmt(-r["gap"]) + "."
                )

    from ..copy import period_label

    lines = [
        f"Profil kinerja {subject['name']}",
        f"Periode: {period_label(profile.get('cycle'))}"
    ]

    for title, group in [
        ("Melampaui standar", above),
        ("Memenuhi standar", meets),
        ("Di bawah standar", below),
        ("Memerlukan klarifikasi", unclear)
    ]:

        lines.append(
            f"\\n{title} ({len(group)})"
        )

        lines.extend(
            group or ["- Tidak ada indikator tercatat."]
        )

    lines.append(
        "\\nInterpretasi: kesenjangan kinerja "
        "tidak otomatis menunjukkan kebutuhan "
        "pelatihan. Penyebab perlu diklarifikasi."
    )

    lines.append(
        "\\nSumber: profil penilaian kinerja "
        "karyawan pada periode terbaru."
    )

    text = "\\n".join(lines)

    return {
        "answer": text,
        "text": text,
        "citations": [],
        "sources": [],
        "suggestions": [
            "Tinjau bukti pekerjaan terkait indikator "
            "yang berada di bawah standar.",
            "Klarifikasi perbedaan penilaian sebelum "
            "menentukan tindakan pengembangan."
        ],
        "context": _context(catalog),
        "people": [subject["name"]],
        "source": "fallback"
    }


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
        lines.append(f"Menemukan {len(citations)} kutipan yang terkait dengan pertanyaan Anda. Kutipannya ada di bawah, lengkap dengan peran penilainya.")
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
    who = f"tentang {name} " if name else ""
    coverage = _subject_coverage(subject) if subject else ""
    text = (
        f"Tidak ada data {who}pada dimensi yang ditanyakan. "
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
        "source": "llm",
    }


def answer(question: str, conversation_id: str | None = None) -> dict:
    """Tanpa conversation_id: one-shot lama. Dengan conversation_id: loop tool + audit + plafon."""
    if conversation_id is not None:
        return _agent_answer(question, conversation_id)
    out = _answer_once(question)
    out.setdefault("source", "fallback")
    return out


def _answer_once(question: str) -> dict:
    """Intent daftar/hitung deterministik; sisanya LLM bersitasi per orang, fallback kata kunci."""
    intent = _people_intent(question)
    if intent:
        return _people_answer(intent)
    subject = _subject(question)
    catalog = repository.catalog()
    if subject is not None and _asks_strength(question):
        return _strength_answer(subject, catalog)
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


# ------------------------------------------------------------------ H3-3 agent

AGENT_SCHEMA = {
    "type": "object",
    "properties": {
        "tool": {"anyOf": [{"type": "string"}, {"type": "null"}]},
        "arguments": {"type": "object"},
        "answer": {"type": "string"},
        "citation_ids": {"type": "array", "items": {"type": "integer"}},
        "suggestions": {"type": "array", "items": {"type": "string"}},
        "clarify": {"anyOf": [{"type": "string"}, {"type": "null"}]},
    },
    "required": ["tool", "arguments", "answer", "citation_ids", "suggestions", "clarify"],
    "additionalProperties": False,
}

AGENT_PROTOCOL = """Protokol jawab:
- Balas JSON sesuai schema. Untuk memakai data, isi "tool" dengan nama tool dan "arguments".
  Satu balasan = satu tool. Setelah hasil tool diberikan lagi, lanjutkan.
- Tool di luar daftar akan ditolak; jangan meminta tool tulis.
- Bila cukup bukti, isi "answer" + "citation_ids" (subset id bukti yang diberikan).
- Bila pertanyaan ambigu, isi "clarify" dengan satu pertanyaan singkat.
- Jangan mengarang angka atau klaim di luar bukti."""


def _collect_evidence(target: dict[int, dict], value: object) -> None:
    """Kumpulkan semua dict {id, quote} dari retrieval/tool sebagai bukti yang boleh disitasi."""
    if isinstance(value, dict):
        if isinstance(value.get("id"), int) and value.get("quote"):
            target.setdefault(value["id"], value)
            return
        for item in value.values():
            _collect_evidence(target, item)
    elif isinstance(value, list):
        for item in value:
            _collect_evidence(target, item)


def _agent_messages(history: list[dict], question: str, catalog: dict, subject: dict | None, hits: list[dict]) -> list[dict]:
    system = (
        build_prompt(catalog)
        + "\n\nTool baca yang tersedia:\n"
        + assistant_tools.tools_prompt()
        + "\n\n"
        + AGENT_PROTOCOL
    )
    messages = [{"role": "system", "content": system}]
    for row in history[-20:]:
        role = "assistant" if row["role"] == "assistant" else "user"
        messages.append({"role": role, "content": json.dumps(row["content"], ensure_ascii=False, default=str)})
    evidence = [
        {"id": h["id"], "quote": h.get("quote"), "person": h.get("person_name") or "", "role": _role(h)}
        for h in hits
    ]
    messages.append(
        {
            "role": "user",
            "content": json.dumps(
                {"question": question, "subject": subject, "evidence": evidence}, ensure_ascii=False, default=str
            ),
        }
    )
    return messages


def _agent_payload(
    text: str, citations: list[dict], suggestions: list[str], source: str, catalog: dict, people: list | None = None
) -> dict:
    return {
        "answer": text,
        "text": text,
        "citations": citations,
        "sources": citations,
        "suggestions": suggestions,
        "context": _context(catalog),
        "people": people or [],
        "source": source,
    }


def _agent_answer(question: str, conversation_id: str) -> dict:
    conversation = conversations.get_conversation(conversation_id)
    email = conversation["user_email"] if conversation else ""
    cap = config.AGENT_DAILY_TURNS()
    history = conversations.list_messages(conversation_id)

    if conversations.count_turns_today(email) >= cap:
        conversations.append_message(conversation_id, "user", {"text": question})
        text = f"Plafon harian tercapai ({cap} pertanyaan). Coba lagi besok."
        conversations.append_message(conversation_id, "assistant", {"text": text}, source="plafon")
        return _agent_payload(text, [], [], "plafon", repository.catalog())

    subject = _subject(question)
    catalog = repository.catalog()

    # kk_development_route_v1
    from .assistant_development import route

    development = route(question, subject)

    if development is not None:

        if subject:
            development["people"] = [
                subject["name"]
            ]

        conversations.append_message(
            conversation_id,
            "user",
            {"text": question}
        )

        conversations.append_message(
            conversation_id,
            "assistant",
            {
                "text": development["text"],
                "citations": development["citations"],
                "suggestions": development["suggestions"]
            },
            source="fallback"
        )

        return development

    if subject is not None and _asks_strength(question):
        conversations.append_message(conversation_id, "user", {"text": question})
        out = _strength_answer(subject, catalog)
        conversations.append_message(
            conversation_id,
            "assistant",
            {"text": out["text"], "citations": [], "suggestions": out["suggestions"]},
            source="fallback",
        )
        out["source"] = "fallback"
        return out
    if subject is not None:
        name_words = {w.lower() for w in re.findall(r"\w+", subject["name"])}
        hits = repository.person_evidence(subject["id"], [t for t in _tokens(question) if t not in name_words])
    else:
        hits, _people = _citations(question)
    allowed: dict[int, dict] = {}
    _collect_evidence(allowed, hits)

    conversations.append_message(conversation_id, "user", {"text": question})
    messages = _agent_messages(history, question, catalog, subject, hits)
    max_tools = config.AGENT_MAX_TOOL_CALLS_PER_TURN()
    max_final = config.AGENT_MAX_REQUESTS_PER_TURN()
    tool_calls = final_attempts = 0
    limit_note = ""

    usage: dict[str, int] = {}
    for _ in range(max_tools + max_final + 2):
        ai.LAST_USAGE = {}
        try:
            out = ai.chat_json(messages, AGENT_SCHEMA) or {}
        except Exception:
            return _agent_fallback(allowed, subject, catalog, conversation_id, usage=usage)
        usage = dict(getattr(ai, "LAST_USAGE", {}) or {})

        tool = out.get("tool") or None
        if tool:
            tool_calls += 1
            if tool_calls > max_tools:
                limit_note = "Batas tool tercapai untuk pertanyaan ini. "
                break
            started = time.monotonic()
            if tool in assistant_tools.ALLOWED_TOOLS:
                result = assistant_tools.run_tool(tool, out.get("arguments") or {})
                _collect_evidence(allowed, result)
                ok = True
            else:
                result = {"error": "tool_not_allowed"}
                ok = False
            # H3-6 audit: setiap pemanggilan tool (termasuk yang ditolak) tercatat sebagai messages.role='tool'.
            conversations.append_message(
                conversation_id,
                "tool",
                {
                    "tool_name": tool,
                    "tool_args": out.get("arguments") or {},
                    "ok": ok,
                    "ms": int((time.monotonic() - started) * 1000),
                    "result": result,
                },
                source="tool",
            )
            messages.append({"role": "assistant", "content": json.dumps(out, ensure_ascii=False, default=str)})
            messages.append(
                {
                    "role": "user",
                    "content": "HASIL TOOL "
                    + json.dumps({"tool": tool, "ok": ok, "result": result}, ensure_ascii=False, default=str),
                }
            )
            continue

        final_attempts += 1
        clarify = (out.get("clarify") or "").strip()
        if clarify:
            conversations.append_message(conversation_id, "assistant", {"text": clarify}, source="clarify", usage=usage)
            return _agent_payload(clarify, [], [], "clarify", catalog, [subject["name"]] if subject else [])

        text = (out.get("answer") or "").strip()
        ids = [i for i in dict.fromkeys(out.get("citation_ids") or []) if i in allowed]
        if subject is not None:
            ids = [i for i in ids if (allowed[i].get("person_name") or "") == subject["name"]]
        if text and ids:
            citations = [_citation(allowed[i]) for i in ids]
            suggestions = _clean_suggestions(out.get("suggestions") or [])
            conversations.append_message(
                conversation_id,
                "assistant",
                {"text": text, "citations": citations, "suggestions": suggestions},
                source="llm",
                usage=usage,
            )
            return _agent_payload(text, citations, suggestions, "llm", catalog, [subject["name"]] if subject else [])

        if final_attempts >= max_final:
            limit_note = "Batas percobaan model tercapai. "
            break

    return _agent_fallback(allowed, subject, catalog, conversation_id, limit_note, usage)


def _agent_fallback(
    allowed: dict[int, dict],
    subject: dict | None,
    catalog: dict,
    conversation_id: str,
    prefix: str = "",
    usage: dict[str, int] | None = None,
) -> dict:
    hits = list(allowed.values())
    if subject is not None:
        hits = [h for h in hits if (h.get("person_name") or "") == subject["name"]]
    if hits:
        out = _keyword_answer(hits, [subject["name"]] if subject else [])
    else:
        out = _scope_answer(subject, catalog)
    text = (prefix + out["text"]).strip()
    out.update(answer=text, text=text, context=_context(catalog), source="fallback")
    conversations.append_message(
        conversation_id,
        "assistant",
        {"text": text, "citations": out["citations"], "suggestions": out["suggestions"]},
        source="fallback",
        usage=usage,
    )
    return out
