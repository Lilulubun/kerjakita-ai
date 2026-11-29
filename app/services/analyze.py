from __future__ import annotations

import json
from collections import Counter

from .. import ai, config
from ..db import connect, query
from .sentiment import classify

SCHEMA = {"type": "object", "properties": {"themes": {"type": "array", "items": {"type": "object", "properties": {"label": {"type": "string"}, "kind": {"type": "string"}, "summary": {"type": "string"}}, "required": ["label", "kind", "summary"], "additionalProperties": False}}}, "required": ["themes"], "additionalProperties": False}


def _rows(cycle_label: str | None):
    if cycle_label:
        return query("select a.assessor_role, a.feedback_text, p.name as person_name from assessments a left join people p on p.id=a.person_id join cycles c on c.id=a.cycle_id where c.label=%s", (cycle_label,)), cycle_label
    cyc = query("select label from cycles order by starts_on desc limit 1")
    if not cyc:
        return [], None
    label = cyc[0]["label"]
    return query("select a.assessor_role, a.feedback_text, p.name as person_name from assessments a left join people p on p.id=a.person_id join cycles c on c.id=a.cycle_id where c.label=%s", (label,)), label


def _fallback(rows):
    words = Counter()
    for r in rows:
        if r.get("feedback_text"):
            words.update(w.strip(".,;:!?()\"'").lower() for w in r["feedback_text"].split() if len(w) > 4)
    themes = [{"label": f"pola-{w}", "kind": "pattern", "summary": f"Fallback deterministik: kata '{w}' paling sering."} for w, n in words.most_common(3)]
    return themes or [{"label": "pola-umum", "kind": "pattern", "summary": "Tidak ada feedback pada periode ini."}]


def analyze(cycle_label: str | None = None) -> dict:
    rows, label = _rows(cycle_label)
    cyc = query("select * from cycles where label=%s", (label,))
    if not cyc:
        return {"cycle": label, "themes": [], "source": "fallback-empty"}
    cycle = cyc[0]
    themes = None
    if config.OPENAI_API_KEY():
        try:
            data = ai.chat_json(
                [
                    {"role": "system", "content": "Ringkaskan feedback 360 menjadi max 3 tema singkat Bahasa Indonesia."},
                    {"role": "user", "content": json.dumps([{"role": r["assessor_role"], "text": r["feedback_text"]} for r in rows if r.get("feedback_text")], ensure_ascii=False)},
                ],
                SCHEMA,
            )
            themes = data["themes"]
        except Exception:
            themes = None
    source = "ai" if themes is not None else "fallback"
    if themes is None:
        themes = _fallback(rows)
    # Satu transaksi: tema analysis tanpa bukti/keputusan diganti bersih tiap run,
    # tema manual (source='manual') tidak pernah disentuh.
    with connect() as conn, conn.cursor() as cur:
        cur.execute(
            """delete from alerts a using themes t
               where a.theme_id = t.id and t.first_cycle_id = %s and t.source = 'analysis'
                 and not exists (select 1 from evidence e where e.theme_id = t.id)
                 and not exists (select 1 from decisions d where d.theme_id = t.id)""",
            (cycle["id"],),
        )
        cur.execute(
            """delete from themes t where t.first_cycle_id = %s and t.source = 'analysis'
                 and not exists (select 1 from evidence e where e.theme_id = t.id)
                 and not exists (select 1 from decisions d where d.theme_id = t.id)""",
            (cycle["id"],),
        )
        for t in themes:
            cur.execute(
                "insert into themes (label, kind, summary, first_cycle_id, source) values (%s,%s,%s,%s,'analysis') on conflict (label, first_cycle_id) do update set summary=excluded.summary where themes.source = 'analysis'",
                (t["label"], t["kind"] if t["kind"] in ("strength", "risk", "pattern") else "pattern", t["summary"], cycle["id"]),
            )
            cur.execute("select id from themes where label=%s and first_cycle_id=%s", (t["label"], cycle["id"]))
            theme_id = cur.fetchone()["id"]
            cur.execute(
                "insert into alerts (theme_id, cycle_id, kind, severity, action) select %s,%s,'new','medium',%s where not exists (select 1 from alerts where theme_id=%s and cycle_id=%s and kind='new')",
                (theme_id, cycle["id"], t["summary"], theme_id, cycle["id"]),
            )
        conn.commit()
    classified = analyze_sentiments()
    return {"cycle": label, "themes": themes, "source": source, "sentiments_classified": classified}


def analyze_sentiments() -> int:
    """Klasifikasikan sentimen semua assessment ber-feedback yang belum punya
    sentimen, memakai aturan deterministik (sentiment_source='aturan').

    Mengembalikan jumlah baris yang diklasifikasi. Teks kosong tidak punya
    sentimen (tetap NULL), bukan netral.
    """
    rows = query(
        "select id, feedback_text from assessments where sentiment is null "
        "and feedback_text is not null and feedback_text <> ''"
    )
    done = 0
    with connect() as conn, conn.cursor() as cur:
        for r in rows:
            sentiment = classify(r["feedback_text"])
            if sentiment is None:
                continue
            cur.execute(
                "update assessments set sentiment = %s, sentiment_source = 'aturan' where id = %s",
                (sentiment, r["id"]),
            )
            done += 1
        conn.commit()
    return done


if __name__ == "__main__":
    print(json.dumps(analyze(), ensure_ascii=False, indent=1))
