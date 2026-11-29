from __future__ import annotations

import json

from .. import ai, config
from ..db import connect, query
from .sentiment import classify

SCHEMA = {
    "type": "object",
    "properties": {
        "themes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "label": {"type": "string"},
                    "kind": {"type": "string"},
                    "summary": {"type": "string"},
                    "evidence_ids": {"type": "array", "items": {"type": "integer"}},
                    "confidence": {"type": "number"},
                },
                "required": ["label", "kind", "summary", "evidence_ids", "confidence"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["themes"],
    "additionalProperties": False,
}

PROMPT = (
    "Anda analis HR. Dari daftar kutipan feedback 360 (id, peran penilai, kutipan), susun maksimal 5 tema "
    "berbahasa Indonesia. Tiap tema: label singkat, kind (strength/risk/pattern), ringkasan satu kalimat, "
    "evidence_ids = id kutipan yang MENDUKUNG tema itu (hanya id dari daftar, minimal 2), dan confidence 0-1. "
    "Jangan mengarang kutipan atau angka. Tema tanpa kutipan pendukung tidak boleh dibuat."
)
MIN_EVIDENCE = 2
MAX_EVIDENCE_TO_MODEL = 150


def _cycle(cycle_label: str | None) -> dict | None:
    """Periode yang diminta, atau periode terbaru yang punya bukti (periode kosong dilewati)."""
    if cycle_label:
        rows = query("select * from cycles where label = %s", (cycle_label,))
    else:
        rows = query(
            "select c.* from cycles c where exists (select 1 from evidence e where e.cycle_id = c.id) order by c.starts_on desc limit 1"
        )
    return rows[0] if rows else None


def _severity(n_evidence: int) -> str:
    return "high" if n_evidence >= 6 else ("medium" if n_evidence >= 3 else "low")


def analyze(cycle_label: str | None = None) -> dict:
    """Tema + alert dari bukti satu periode. Setiap tema WAJIB menyertakan bukti nyata (id dari daftar yang diberikan).

    Tanpa API key: tidak ada tema yang dibuat (tidak ada pola palsu); hanya sentimen aturan yang diklasifikasi.
    """
    classified = analyze_sentiments()
    cycle = _cycle(cycle_label)
    if cycle is None:
        return {"cycle": cycle_label, "themes": [], "source": "skipped-no-data", "sentiments_classified": classified}
    if not config.OPENAI_API_KEY():
        return {"cycle": cycle["label"], "themes": [], "source": "skipped-no-key", "sentiments_classified": classified}

    evidence = query(
        "select id, quote, assessor_role from evidence where cycle_id = %s order by id limit %s",
        (cycle["id"], MAX_EVIDENCE_TO_MODEL),
    )
    if len(evidence) < MIN_EVIDENCE:
        return {"cycle": cycle["label"], "themes": [], "source": "skipped-no-data", "sentiments_classified": classified}
    allowed = {e["id"] for e in evidence}
    try:
        data = ai.chat_json(
            [
                {"role": "system", "content": PROMPT},
                {"role": "user", "content": json.dumps(
                    [{"id": e["id"], "peran": e["assessor_role"], "kutipan": e["quote"]} for e in evidence], ensure_ascii=False)},
            ],
            SCHEMA,
        )
        raw_themes = data["themes"]
    except Exception:  # noqa: BLE001 - kegagalan model tidak boleh menghapus hasil analisis sebelumnya
        return {"cycle": cycle["label"], "themes": [], "source": "ai-error", "sentiments_classified": classified}

    themes = []
    for t in raw_themes:
        ids = [i for i in dict.fromkeys(t.get("evidence_ids") or []) if i in allowed]
        if len(ids) < MIN_EVIDENCE or not (t.get("label") or "").strip():
            continue  # tanpa bukti yang bisa ditelusuri, bukan tema
        try:
            model_conf = min(1.0, max(0.0, float(t.get("confidence"))))
        except (TypeError, ValueError):
            model_conf = 0.5
        themes.append({
            "label": t["label"].strip()[:120],
            "kind": t.get("kind") if t.get("kind") in ("strength", "risk", "pattern") else "pattern",
            "summary": (t.get("summary") or "").strip(),
            "evidence_ids": ids,
            "confidence": round(min(1.0, len(ids) / 5) * model_conf, 2),
        })

    # Satu transaksi. Tema 'analysis' lama dibersihkan kecuali yang sudah disentuh manusia (keputusan / alert bukan 'open').
    with connect() as conn, conn.cursor() as cur:
        cur.execute(
            """select t.id from themes t where t.first_cycle_id = %s and t.source = 'analysis'
                 and not exists (select 1 from decisions d where d.theme_id = t.id)
                 and not exists (select 1 from alerts a where a.theme_id = t.id and a.status <> 'open')""",
            (cycle["id"],),
        )
        stale = [r["id"] for r in cur.fetchall()]
        if stale:
            cur.execute("delete from alerts where theme_id = any(%s)", (stale,))
            cur.execute("update evidence set theme_id = null where theme_id = any(%s)", (stale,))
            cur.execute("delete from themes where id = any(%s)", (stale,))
        for t in themes:
            cur.execute(
                """insert into themes (label, kind, summary, confidence, first_cycle_id, source)
                   values (%s,%s,%s,%s,%s,'analysis')
                   on conflict (label, first_cycle_id) do update
                     set summary = excluded.summary, confidence = excluded.confidence, kind = excluded.kind
                     where themes.source = 'analysis'
                   returning id""",
                (t["label"], t["kind"], t["summary"], t["confidence"], cycle["id"]),
            )
            row = cur.fetchone()
            if row is None:  # label bentrok dengan tema manual: tema manual tidak disentuh
                continue
            theme_id = row["id"]
            for evidence_id in t["evidence_ids"]:
                cur.execute("insert into theme_evidence (theme_id, evidence_id) values (%s,%s) on conflict do nothing", (theme_id, evidence_id))
                cur.execute("update evidence set theme_id = %s where id = %s and theme_id is null", (theme_id, evidence_id))
            if t["kind"] == "risk":
                cur.execute(
                    """insert into alerts (theme_id, cycle_id, kind, severity, action)
                       select %s,%s,'new',%s,%s
                       where not exists (select 1 from alerts where theme_id=%s and cycle_id=%s and kind='new')""",
                    (theme_id, cycle["id"], _severity(len(t["evidence_ids"])), t["summary"], theme_id, cycle["id"]),
                )
        conn.commit()
    return {"cycle": cycle["label"], "themes": themes, "source": "ai", "sentiments_classified": classified}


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
