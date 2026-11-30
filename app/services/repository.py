from __future__ import annotations

from typing import Any

from ..db import one, query
from . import vega


def dashboard() -> dict[str, list[dict[str, Any]]]:
    alerts = query(
        """
        select a.*, t.label as theme_label, t.kind as theme_kind, c.label as cycle_label
        from alerts a
        join themes t on t.id = a.theme_id
        join cycles c on c.id = a.cycle_id
        where a.status = 'open'
        order by case a.severity when 'high' then 0 when 'medium' then 1 else 2 end, a.created_at desc
        """
    )
    themes = query(
        """
        select t.*, count(te.evidence_id) as evidence_count
        from themes t
        left join theme_evidence te on te.theme_id = t.id
        group by t.id
        order by evidence_count desc, t.label
        """
    )
    actions = query(
        """
        select p.*, pe.name as person_name, c.label as cycle_label
        from plans p
        join people pe on pe.id = p.person_id
        join cycles c on c.id = p.cycle_id
        where p.status in ('open', 'no_evidence')
        order by p.due_on nulls last
        limit 20
        """
    )
    review = review_people()
    today = {
        "review_count": len(review),
        "pending_imports": one("select count(*) as n from imports where status = 'staging'")["n"],
        "overdue": one("select count(*) as n from plans where status in ('open','no_evidence') and due_on is not null and due_on < current_date")["n"],
        "open_actions": len(actions),
    }
    return {
        "alerts": alerts, "themes": themes, "actions": actions, "recipes": agent_recipes(),
        "review": review[:5], "today": today,
    }


def decisions_list() -> dict[str, Any]:
    """Decision log (output 8) + usulan keputusan dari agen (MCP) yang menunggu persetujuan HR."""
    decisions = query(
        """
        select d.*, p.name as person_name, t.label as theme_label
        from decisions d
        left join people p on p.id = d.person_id
        left join themes t on t.id = d.theme_id
        order by d.decided_at desc, d.id desc
        """
    )

    # kk_decision_history_v1

    records = query(
        """
        select distinct on (entity_id)
               entity_id, action, detail
        from audit_log
        where entity_type = 'decision'
        order by entity_id, created_at desc, id desc
        """
    )

    audit = {
        r["entity_id"]: r for r in records
    }

    labels = {
        "validasi_pengembangan":
            "Peninjauan rekomendasi",
        "konfirmasi_pengembangan":
            "Konfirmasi kebutuhan",
        "keputusan_dicatat":
            "Keputusan HR"
    }

    for d in decisions:

        entry = audit.get(d["id"], {})
        action = entry.get("action")
        detail = entry.get("detail") or {}

        d["category"] = labels.get(
            action, "Keputusan HR"
        )

        d["indicator"] = detail.get("indicator")
        d["cycle"] = detail.get("cycle")
        d["audit_detail"] = detail
        d["summary_note"] = detail.get("note")

    program_records = query(
        """
        select a.id, a.actor, a.created_at,
               a.action, a.detail,
               pr.title as program_title,
               pr.id as program_id,
               p.id as person_id,
               p.name as person_name
        from audit_log a
        join programs pr on pr.id = a.entity_id
        join program_participants pp
          on pp.program_id = pr.id
        join people p on p.id = pp.person_id
        where a.entity_type = 'program'
          and a.action in (
              'idp_dari_klarifikasi',
              'program_idp_disetujui'
          )
        order by a.created_at desc
        """
    )

    for r in program_records:

        approved = (
            r["action"]
            == "program_idp_disetujui"
        )

        detail = r.get("detail") or {}

        decisions.append({
            "id": "program-" + str(r["id"])
                  + "-" + str(r["person_id"]),
            "title": (
                "Program dan aktivitas disetujui"
                if approved
                else "Draf program pengembangan dibuat"
            ),
            "category": (
                "Persetujuan program"
                if approved
                else "Penyusunan IDP"
            ),
            "person_id": r["person_id"],
            "person_name": r["person_name"],
            "program_id": r["program_id"],
            "program_title": r["program_title"],
            "theme_id": None,
            "theme_label": None,
            "decided_at": r["created_at"],
            "decided_by": r["actor"],
            "indicator": detail.get("indicator"),
            "cycle": None,
            "summary_note": detail.get(
                "approval_note"
            ),
            "rationale": detail.get(
                "approval_note"
            ) or detail.get("goal"),
            "audit_detail": detail
        })

    decisions.sort(
        key=lambda d: d["decided_at"],
        reverse=True
    )

    pending = query(
        """
        select i.id as import_id, i.created_at, r.payload
        from imports i join import_rows r on r.import_id = i.id
        where i.status = 'staging' and i.mapping->>'kind' = 'decision_proposal'
        order by i.created_at desc
        """
    )
    return {
        "decisions": decisions,
        "pending": pending,
        "people": people_options(),
        "themes": query("select id, label from themes order by label"),
    }


def agent_recipes() -> list[dict[str, Any]]:
    """Resep agent terpandu (output 9)."""
    return query("select id, title, body from agent_recipes order by sort, id")


def employees() -> list[dict[str, Any]]:
    """Daftar karyawan dengan status tinjauan (ikon + teks), rencana aktif, dan periode terakhir yang dinilai."""
    rows = query(
        """
        select p.id, p.name, r.name as role_name,
               (select count(*) from plans pl where pl.person_id = p.id and pl.status <> 'closed') as open_plans,
               (select c.label from assessments a join cycles c on c.id = a.cycle_id where a.person_id = p.id order by c.starts_on desc limit 1) as last_cycle
        from people p
        join roles r on r.id = p.role_id
        order by p.name
        """
    )
    items = {i["person_id"]: i for i in review_people()}
    for row in rows:
        item = items.get(row["id"])
        if item:
            row["status"] = {"high": "urgent", "medium": "attention", "low": "info"}[item["severity"]]
            row["reason_count"] = len(item["reasons"])
            row["top_reason"] = item["reasons"][0]["indicator"] if item["reasons"] else None
        else:
            row["status"] = "ok" if row["last_cycle"] else "info"
            row["reason_count"] = 0
            row["top_reason"] = None

    # kk_employee_summary_v2

    for row in rows:

        profile = person_profile(row["id"]) or {}

        indicators = profile.get("rows", [])

        below = [
            r for r in indicators
            if not r.get("split")
            and r.get("gap") is not None
            and r["gap"] < 0
        ]

        unclear = [
            r for r in indicators
            if r.get("split")
            or r.get("gap") is None
        ]

        row["below_count"] = len(below)

        row["unclear_count"] = len(unclear)

        row["below_indicators"] = [
            r["indicator"] for r in below
        ]

        row["unclear_indicators"] = [
            r["indicator"] for r in unclear
        ]

        row["has_profile"] = bool(indicators)

    return rows


def person_profile(person_id: int) -> dict[str, Any] | None:
    """Output 1: profil per indikator (angka dihitung deterministik; tiap angka membawa sumber + rumus)."""
    from .flags import agreed_average

    person = one("select id, role_id from people where id = %s", (person_id,))
    if person is None:
        return None
    cycles = [c for c in _cycles() if any(a["cycle_id"] == c["id"] for a in _assessments(person_id))]
    if not cycles:
        return {"cycle": None, "rows": [], "strengths": [], "gaps": [], "no_standard": []}
    latest = cycles[-1]
    previous = cycles[-2] if len(cycles) > 1 else None
    assessments = _assessments(person_id)

    def values_for(cycle, name):
        out = {}
        for a in assessments:
            if a["cycle_id"] == cycle["id"] and (a.get("ratings") or {}).get(name) is not None:
                out[a["assessor_role"]] = float(a["ratings"][name])
        return out

    rows = []
    for ind in _indicators(person["role_id"]):
        vals = values_for(latest, ind["name"])
        if not vals:
            continue
        lo, hi = float(ind["scale_min"]), float(ind["scale_max"])
        agreed = agreed_average(vals, hi - lo)
        mean = sum(vals.values()) / len(vals)
        target = float(ind["target"]) if ind["target"] is not None else None
        prev_vals = values_for(previous, ind["name"]) if previous else {}
        prev = agreed_average(prev_vals, hi - lo) if prev_vals else None
        gap = (agreed - target) if (agreed is not None and target is not None) else None
        rows.append({
            "indicator": ind["name"], "value": agreed, "mean": mean, "split": agreed is None,
            "by_role": vals, "target": target, "gap": gap, "previous": prev, "scale": (lo, hi),
            "bullet_spec": vega.bullet(agreed, target, lo, hi),
            "change": (agreed - prev) if (agreed is not None and prev is not None) else None,
            "source": f"Rata-rata penilaian {', '.join(sorted(vals))} pada {latest['label']} ({len(vals)} penilai)",
            "formula": "jumlah nilai ÷ jumlah penilai" if agreed is not None else "peran penilai berselisih; tidak dirata-rata",
        })
    scored = [r for r in rows if r["value"] is not None]
    gaps = sorted([r for r in scored if r["gap"] is not None and r["gap"] < 0], key=lambda r: r["gap"])
    meets = sorted([r for r in scored if r["gap"] is not None and r["gap"] >= 0], key=lambda r: -r["gap"])
    return {
        "cycle": latest["label"], "previous_cycle": previous["label"] if previous else None, "rows": rows,
        "strengths": meets, "gaps": gaps, "no_standard": [r for r in rows if r["target"] is None],
        "split": [r for r in rows if r["split"]],
    }


def person_detail(person_id: int) -> dict[str, Any] | None:
    person = one(
        """
        select p.*, r.name as role_name, m.name as manager_name
        from people p
        join roles r on r.id = p.role_id
        left join people m on m.id = p.manager_id
        where p.id = %s
        """,
        (person_id,),
    )
    if person is None:
        return None
    assessments = query(
        """
        select a.*, c.label as cycle_label
        from assessments a
        join cycles c on c.id = a.cycle_id
        where a.person_id = %s
        order by c.starts_on desc, a.assessor_role
        """,
        (person_id,),
    )
    plans = query(
        """
        select p.*, c.label as cycle_label, i.name as indicator_name, i.unit
        from plans p
        join cycles c on c.id = p.cycle_id
        left join indicators i on i.id = p.indicator_id
        where p.person_id = %s
        order by p.due_on nulls last
        """,
        (person_id,),
    )
    themes = query(
        """
        select distinct t.*, count(e.id) over (partition by t.id) as evidence_count
        from themes t
        join evidence e on e.theme_id = t.id
        where e.person_id = %s
        order by t.label
        """,
        (person_id,),
    )
    evidence = evidence_list(person_id=person_id)
    from .flags import KIND_LABEL, NEXT_STEP

    flags = [f for f in all_review_flags() if f["person_id"] == person_id]
    steps, seen = [], set()
    for f in sorted(flags, key=lambda f: {"high": 0, "medium": 1, "low": 2}[f["severity"]]):
        key = (f["kind"], f["indicator"])
        if key not in seen:
            seen.add(key)
            steps.append({**f, "step": NEXT_STEP[f["kind"]]})
    groups: dict[str, dict[str, Any]] = {}
    for st in steps:
        name = "Umpan balik tertulis" if (st["kind"] == "informasi_terbatas" and "umpan balik" in st["reason"].lower()) else st["indicator"]
        g = groups.setdefault(name, {"indicator": name, "severity": st["severity"], "reasons": [], "steps": []})
        g["reasons"].append({"label": st["label"], "reason": st["reason"], "rule": st["rule"], "severity": st["severity"]})
        if st["step"] not in g["steps"]:
            g["steps"].append(st["step"])
    return {
        "step_groups": list(groups.values()),
        "next_steps": steps,
        "person": person, "assessments": assessments, "plans": plans, "themes": themes, "evidence": evidence,
        "profile": person_profile(person_id), "flags": flags, "flag_labels": KIND_LABEL,
    }


def theme_detail(theme_id: int) -> dict[str, Any] | None:
    theme = one("select * from themes where id = %s", (theme_id,))
    if theme is None:
        return None
    evidence = query(
        """
        select e.*, p.name as person_name, c.label as cycle_label
        from evidence e
        left join people p on p.id = e.person_id
        left join cycles c on c.id = e.cycle_id
        where e.theme_id = %s
        order by e.created_at desc
        """,
        (theme_id,),
    )
    return {"theme": theme, "evidence": evidence}


def evidence_list(person_id: int | None = None, theme_id: int | None = None) -> list[dict[str, Any]]:
    clauses, params = [], []
    if person_id is not None:
        clauses.append("e.person_id = %s")
        params.append(person_id)
    if theme_id is not None:
        clauses.append("e.theme_id = %s")
        params.append(theme_id)
    where = ("where " + " and ".join(clauses)) if clauses else ""
    return query(
        f"""
        select e.*, p.name as person_name, c.label as cycle_label, t.label as theme_label
        from evidence e
        left join people p on p.id = e.person_id
        left join cycles c on c.id = e.cycle_id
        left join themes t on t.id = e.theme_id
        {where}
        order by e.created_at desc
        """,
        tuple(params),
    )


def evidence_graph(person_id: int) -> dict[str, list[dict[str, Any]]]:
    rows = query(
        """
        select e.id as evidence_id, e.quote, e.assessor_role,
               p.id as person_id, p.name as person_name,
               t.id as theme_id, t.label as theme_label
        from evidence e
        join people p on p.id = e.person_id
        left join themes t on t.id = e.theme_id
        where e.person_id = %s
        order by e.id
        """,
        (person_id,),
    )
    nodes: dict[str, dict[str, Any]] = {}
    edges: list[dict[str, Any]] = []
    for row in rows:
        person = f"person-{row['person_id']}"
        nodes.setdefault(person, {"id": person, "label": row["person_name"], "kind": "person"})
        evidence = f"evidence-{row['evidence_id']}"
        nodes.setdefault(evidence, {"id": evidence, "label": row["assessor_role"] or "bukti", "kind": "evidence"})
        edges.append({"source": person, "target": evidence})
        if row["theme_id"]:
            theme = f"theme-{row['theme_id']}"
            nodes.setdefault(theme, {"id": theme, "label": row["theme_label"], "kind": "theme"})
            edges.append({"source": evidence, "target": theme})
    return {"nodes": list(nodes.values()), "edges": edges}


def imports_list() -> list[dict[str, Any]]:
    return query("select * from imports order by created_at desc")


def import_detail(import_id: int) -> dict[str, Any] | None:
    head = one("select * from imports where id = %s", (import_id,))
    if head is None:
        return None
    rows = query("select * from import_rows where import_id = %s order by id", (import_id,))
    return {"import": head, "rows": rows}


def people_options() -> list[dict[str, Any]]:
    return query("select id, name from people order by name")


def _search_terms(term: str) -> list[str]:
    """Kata kunci pencarian: kata >= 3 huruf, kata panjang dipotong 6 huruf supaya 'dokumentasi' menemukan 'dokumen'."""
    import re

    words = [w.lower() for w in re.findall(r"\w+", term) if len(w) >= 3] or [term.strip().lower()]
    return list(dict.fromkeys(w[:6] if len(w) >= 7 else w for w in words if w))[:6]


def search(term: str) -> dict[str, list[dict[str, Any]]]:
    like = f"%{term}%"
    stems = [f"%{t}%" for t in _search_terms(term)]
    clause = " or ".join(["(e.quote ilike %s or t.label ilike %s)"] * len(stems))
    params: list[Any] = []
    for stem in stems:
        params.extend([stem, stem])
    return {
        "people": query("select id, name from people where name ilike %s order by name limit 10", (like,)),
        "evidence": query(
            "select e.id, e.quote, e.assessor_role, p.name as person_name, t.label as theme_label from evidence e left join people p on p.id = e.person_id left join themes t on t.id = e.theme_id where "
            + clause
            + " order by e.id desc limit 10",
            tuple(params),
        ),
        "themes": query("select id, label from themes where label ilike %s order by label limit 10", (like,)),
    }


def catalog() -> dict[str, Any]:
    """Indikator, periode, dan jumlah baris nyata untuk katalog prompt asisten."""
    indicators = query("select id, name, unit from indicators order by id")
    cycles = query("select id, label from cycles order by id")
    counts = {
        "people": one("select count(*) as n from people")["n"],
        "assessments": one("select count(*) as n from assessments")["n"],
        "evidence": one("select count(*) as n from evidence")["n"],
        "themes": one("select count(*) as n from themes")["n"],
        "plans": one("select count(*) as n from plans")["n"],
    }
    return {"indicators": indicators, "cycles": cycles, "counts": counts}


def person_evidence(person_id: int, tokens: list[str]) -> list[dict[str, Any]]:
    """Bukti milik satu orang saja; bila token kosong, kembalikan semua bukti orang itu."""
    clauses, params = ["e.person_id = %s"], [person_id]
    if tokens:
        clauses.append("(" + " or ".join(["(e.quote ilike %s or t.label ilike %s)"] * len(tokens)) + ")")
        for t in tokens:
            params.extend([f"%{t}%", f"%{t}%"])
    where = " and ".join(clauses)
    return query(
        f"""
        select e.id, e.quote, e.assessor_role, p.name as person_name, t.label as theme_label
        from evidence e
        left join people p on p.id = e.person_id
        left join themes t on t.id = e.theme_id
        where {where}
        order by e.id desc limit 20
        """,
        tuple(params),
    )


def evidence_by_id(evidence_id: int) -> dict[str, Any] | None:
    return one(
        """
        select e.id, e.person_id, e.cycle_id, e.quote, e.source, e.assessor_role,
               p.name as person_name, t.label as theme_label, c.label as cycle_label
        from evidence e
        left join people p on p.id = e.person_id
        left join themes t on t.id = e.theme_id
        left join cycles c on c.id = e.cycle_id
        where e.id = %s
        """,
        (evidence_id,),
    )


def themes() -> list[dict[str, Any]]:
    return query(
        """
        select t.id, t.label, t.kind, t.summary, t.confidence, count(te.evidence_id) as evidence_count
        from themes t
        left join theme_evidence te on te.theme_id = t.id
        group by t.id
        order by evidence_count desc, t.label
        """
    )


def alerts() -> list[dict[str, Any]]:
    return query(
        """
        select a.id, a.kind, a.severity, a.action, a.status, t.label as theme_label, c.label as cycle_label
        from alerts a
        join themes t on t.id = a.theme_id
        join cycles c on c.id = a.cycle_id
        where a.status = 'open'
        order by case a.severity when 'high' then 0 when 'medium' then 1 else 2 end, a.created_at desc
        """
    )


def plans(person_id: int | None = None) -> list[dict[str, Any]]:
    where, params = ("where p.person_id = %s", (person_id,)) if person_id is not None else ("", ())
    return query(
        f"""
        select p.id, p.person_id, pe.name as person_name, p.item, i.name as indicator_name,
               p.status, p.activity_status, p.verified_by, p.verified_at,
               p.program_id, pr.title as program_title,
               p.value_prev, p.value_now, p.due_on, c.label as cycle_label
        from plans p
        join people pe on pe.id = p.person_id
        join cycles c on c.id = p.cycle_id
        left join indicators i on i.id = p.indicator_id
        left join programs pr on pr.id = p.program_id
        {where}
        order by p.due_on nulls last, p.id
        """,
        params,
    )


def _assessments(person_id: int | None = None) -> list[dict[str, Any]]:
    where, params = ("where a.person_id = %s", (person_id,)) if person_id is not None else ("", ())
    return query(
        f"""
        select a.person_id, a.cycle_id, c.label as cycle, a.assessor_role, a.ratings,
               a.feedback_text, a.sentiment
        from assessments a
        join cycles c on c.id = a.cycle_id
        {where}
        order by c.starts_on, a.assessor_role
        """,
        params,
    )


def _cycles(with_data: bool = False) -> list[dict[str, Any]]:
    """Periode urut waktu. with_data=True: hanya periode yang punya penilaian (periode kosong tidak ikut grafik/ringkasan)."""
    if with_data:
        return query(
            "select c.id, c.label from cycles c where exists (select 1 from assessments a where a.cycle_id = c.id) order by c.starts_on"
        )
    return query("select id, label from cycles order by starts_on")


def _indicators(role_id: int | None = None) -> list[dict[str, Any]]:
    where, params = ("where role_id = %s", (role_id,)) if role_id is not None else ("", ())
    return query(f"select id, role_id, name, target, scale_min, scale_max from indicators {where} order by id", params)


def _scale_change_indicators(person_id: int, cycle_id: int) -> set[str]:
    """Indikator yang skalanya berubah untuk satu orang pada satu periode.

    Diturunkan dari bukti pada tema 'Perubahan skala penilaian': kutipan yang
    menyebut nama indikator. Heuristik yang jujur — tidak ada kolom khusus di
    skema 001 untuk perubahan skala (lihat docstring seed).
    """
    rows = query(
        """
        select e.quote
        from evidence e
        join themes t on t.id = e.theme_id
        where e.person_id = %s and e.cycle_id = %s and t.label ilike %s
        """,
        (person_id, cycle_id, "perubahan skala%"),
    )
    found: set[str] = set()
    names = [r["name"] for r in query("select name from indicators")]
    for row in rows:
        quote = (row["quote"] or "").lower()
        for name in names:
            if name.lower() in quote:
                found.add(name)
    return found


def _uniform(values: list[Any]) -> float | None:
    """Nilai yang sama untuk semua elemen (bukan None), atau None bila berbeda/kosong."""
    nums = {float(v) for v in values if v is not None}
    return nums.pop() if len(nums) == 1 and all(v is not None for v in values) else None


def person_history(person_id: int) -> dict[str, Any] | None:
    """Tren skor satu orang lintas periode (layar 2 Riwayat Penilaian)."""
    from .flags import score_change

    person = one(
        "select p.*, r.name as role_name from people p join roles r on r.id = p.role_id where p.id = %s",
        (person_id,),
    )
    if person is None:
        return None
    cycles = _cycles(with_data=True)
    labels = [c["label"] for c in cycles]
    indicators = _indicators(person["role_id"])
    assessments = _assessments(person_id)
    series = []
    table = []
    for ind in indicators:
        points = []
        blocked_cycles = []
        for c in cycles:
            values = {}
            for a in assessments:
                if a["cycle_id"] == c["id"]:
                    ratings = a.get("ratings") or {}
                    if ind["name"] in ratings and ratings[ind["name"]] is not None:
                        values[a["assessor_role"]] = float(ratings[ind["name"]])
            avg = None
            if values and max(values.values()) - min(values.values()) < 2:
                avg = round(sum(values.values()) / len(values), 2)
            blocked = ind["name"] in _scale_change_indicators(person_id, c["id"])
            if blocked:
                blocked_cycles.append(c["label"])
            points.append((c["label"], None if blocked else avg))
        series.append({"label": ind["name"], "points": points})
        change = score_change([(lab, v) for lab, v in points])
        table.append(
            {
                "indicator": ind["name"],
                "target": ind["target"],
                "points": points,
                "change": change,
                "blocked": blocked_cycles,
            }
        )
    return {
        "person": person,
        "cycles": labels,
        "trend_spec": vega.trend_line(
            series,
            target=_uniform([i.get("target") for i in indicators]),
            scale=(lambda lo, hi: (lo, hi) if lo is not None and hi is not None else None)(
                _uniform([i["scale_min"] for i in indicators]), _uniform([i["scale_max"] for i in indicators])),
        ),
        "table": table,
        "plans": plans(person_id),
    }


def org_averages() -> dict[str, Any]:
    """Rata-rata organisasi per indikator per periode (dipakai layar 3, 5, 6).

    Rata-rata dihitung dari rata-rata sepakat per orang; orang-indikator yang
    peran penilainya berselisih >= 2 poin dikeluarkan dari rata-rata itu dan
    dicatat jumlahnya.
    """
    from .flags import agreed_average

    cycles = _cycles(with_data=True)
    labels = [c["label"] for c in cycles]
    indicators = _indicators()
    by_role: dict[int, list[str]] = {}
    for ind in indicators:
        by_role.setdefault(ind["role_id"], []).append(ind["name"])
    assessments = _assessments()
    people = query("select id, role_id from people")
    series = []
    table = []
    for ind in indicators:
        points = []
        excluded = 0
        for c in cycles:
            per_person = []
            for p in people:
                if p["role_id"] != ind["role_id"]:
                    continue
                values = {}
                for a in assessments:
                    if a["person_id"] == p["id"] and a["cycle_id"] == c["id"]:
                        ratings = a.get("ratings") or {}
                        if ind["name"] in ratings and ratings[ind["name"]] is not None:
                            values[a["assessor_role"]] = float(ratings[ind["name"]])
                avg = agreed_average(values, float(ind["scale_max"]) - float(ind["scale_min"]))
                if values and avg is None:
                    excluded += 1
                elif avg is not None:
                    per_person.append(avg)
            points.append((c["label"], round(sum(per_person) / len(per_person), 2) if per_person else None))
        series.append({"label": ind["name"], "points": points})
        table.append({"indicator": ind["name"], "target": ind["target"], "points": points, "excluded_splits": excluded,
                      "scale_min": float(ind["scale_min"]), "scale_max": float(ind["scale_max"])})
    return {"cycles": labels, "series": series, "table": table}


def org_patterns() -> dict[str, Any]:
    """Pola hasil penilaian level organisasi (layar 3)."""
    from .sentiment import distribution

    avgs = org_averages()
    _indicators()
    sentiment_rows = query("select assessor_role, sentiment from assessments where sentiment is not null")
    themes = query(
        """
        select t.id, t.label, t.kind, t.summary,
               (select count(*) from theme_evidence te where te.theme_id = t.id) as evidence_count
        from themes t order by evidence_count desc, t.label
        """
    )
    total_feedback = one("select count(*) as n from assessments where feedback_text is not null and feedback_text <> ''")["n"]
    return {
        "cycles": avgs["cycles"],
        "radar_spec": vega.radar(avgs["table"], avgs["cycles"]),
        "trend_spec": vega.trend_line(avgs["series"]),
        "sentiment_spec": vega.stacked_share(distribution(sentiment_rows)),
        "trend_table": avgs["table"],
        "sentiment": distribution(sentiment_rows),
        "themes": themes,
        "total_feedback": total_feedback,
    }


def all_review_flags() -> list[dict[str, Any]]:
    """Semua flag review V4 §7 untuk semua orang (dipakai layar 4 dan 6)."""
    from .flags import review_flags

    cycles = _cycles(with_data=True)
    labels = [c["label"] for c in cycles]
    people = query("select id, role_id from people order by id")
    assessments = _assessments()
    out: list[dict[str, Any]] = []
    for p in people:
        role_inds = _indicators(p["role_id"])
        indicators = {i["name"]: (float(i["target"]) if i["target"] is not None else None) for i in role_inds}
        spans = {i["name"]: float(i["scale_max"]) - float(i["scale_min"]) for i in role_inds}
        scale_changes = set()
        for c in cycles:
            for name in _scale_change_indicators(p["id"], c["id"]):
                scale_changes.add((p["id"], name, c["label"]))
        out.extend(review_flags(p["id"], labels, assessments, indicators, scale_changes, spans))
    return out


def review_people(flags: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """Orang yang perlu ditinjau: flag dikelompokkan per orang lalu per indikator (alasan benar-benar milik orang itu)."""
    from .flags import NEXT_STEP

    flags = all_review_flags() if flags is None else flags
    rank = {"high": 0, "medium": 1, "low": 2}
    names = {p["id"]: p["name"] for p in people_options()}
    by_person: dict[int, dict[str, Any]] = {}
    for f in flags:
        if f["kind"] == "perkembangan_positif":
            continue
        item = by_person.setdefault(f["person_id"], {"person_id": f["person_id"], "name": names.get(f["person_id"], "-"), "severity": "low", "reasons": {}})
        if rank[f["severity"]] < rank[item["severity"]]:
            item["severity"] = f["severity"]
        # satu alasan per (indikator, jenis): flag gap per periode digabung agar tidak berulang
        if f["kind"] == "informasi_terbatas" and "umpan balik" in f["reason"].lower():
            key = ("(semua indikator)", "umpan_balik_kosong")  # satu catatan per orang, bukan per indikator
            f = {**f, "indicator": "Umpan balik tertulis"}
        else:
            key = (f["indicator"], "gap_persisten" if f["kind"] in ("gap", "gap_persisten") else f["kind"])
        current = item["reasons"].get(key)
        if current is None or f["kind"] == "gap_persisten" or (rank[f["severity"]] < rank[current["severity"]]):
            item["reasons"][key] = {**f, "step": NEXT_STEP[f["kind"]]}
    out = []
    for item in by_person.values():
        reasons = sorted(item["reasons"].values(), key=lambda r: (rank[r["severity"]], r["indicator"]))
        out.append({**item, "reasons": reasons})
    return sorted(out, key=lambda i: (rank[i["severity"]], -len(i["reasons"]), i["name"]))


def review_queue() -> dict[str, Any]:
    """Antrean review: alert terbuka + flag yang menjelaskan tiap alert (layar 4)."""
    flags = all_review_flags()
    alerts = query(
        """
        select a.*, t.label as theme_label, t.kind as theme_kind, c.label as cycle_label
        from alerts a
        join themes t on t.id = a.theme_id
        join cycles c on c.id = a.cycle_id
        where a.status = 'open'
        order by case a.severity when 'high' then 0 when 'medium' then 1 else 2 end, a.created_at desc
        """
    )
    for alert in alerts:
        affected = query(
            """
            select distinct p.id, p.name
            from evidence e
            join people p on p.id = e.person_id
            where e.theme_id = %s and e.cycle_id = %s
            order by p.name
            """,
            (alert["theme_id"], alert["cycle_id"]),
        )
        alert["people"] = affected
        alert["flags"] = [
            f for f in flags if f["person_id"] in {p["id"] for p in affected} and f["kind"] != "perkembangan_positif"
        ][:3]
    people_count = one("select count(*) as n from people")["n"]
    from collections import Counter

    top = Counter(f["kind"] for f in flags).most_common(1)
    return {
        "alerts": alerts,
        "people_items": review_people(flags),
        "flags": flags,
        "needs_review": len({f["person_id"] for f in flags if f["kind"] != "perkembangan_positif"}),
        "people_count": people_count,
        "top_flag_kind": top[0][0] if top else None,
        "top_flag_count": top[0][1] if top else 0,
    }


def programs_list() -> list[dict[str, Any]]:
    return query(
        """
        select pr.*, c.label as cycle_label,
               (select count(*) from program_participants pp where pp.program_id = pr.id) as participants,
               (select count(*) from plans p where p.program_id = pr.id) as activities
        from programs pr
        left join cycles c on c.id = pr.cycle_id
        order by pr.created_at desc
        """
    )


def program_detail(program_id: int) -> dict[str, Any] | None:
    from .progress import activity_progress

    program = one(
        """
        select pr.*, c.label as cycle_label
        from programs pr
        left join cycles c on c.id = pr.cycle_id
        where pr.id = %s
        """,
        (program_id,),
    )
    if program is None:
        return None
    participants = query(
        """
        select p.id, p.name, r.name as role_name
        from program_participants pp
        join people p on p.id = pp.person_id
        join roles r on r.id = p.role_id
        where pp.program_id = %s order by p.name
        """,
        (program_id,),
    )
    activities = query(
        """
        select p.*, pe.name as person_name, i.name as indicator_name, c.label as cycle_label
        from plans p
        join people pe on pe.id = p.person_id
        join cycles c on c.id = p.cycle_id
        left join indicators i on i.id = p.indicator_id
        where p.program_id = %s
        order by p.due_on nulls last, p.id
        """,
        (program_id,),
    )
    for a in activities:
        a["evidence_notes"] = query(
            "select * from plan_activity_evidence where plan_id = %s order by created_at", (a["id"],)
        )
    progress = activity_progress([{"status": a["activity_status"]} for a in activities])
    return {"program": program, "participants": participants, "activities": activities, "progress": progress}


def person_plan_detail(person_id: int) -> dict[str, Any] | None:
    """Rencana pengembangan satu orang (layar 1): program + aktivitasnya."""
    from .progress import activity_progress

    person = one(
        "select p.*, r.name as role_name from people p join roles r on r.id = p.role_id where p.id = %s",
        (person_id,),
    )
    if person is None:
        return None
    acts = plans(person_id)
    for a in acts:
        a["evidence_notes"] = query(
            "select * from plan_activity_evidence where plan_id = %s order by created_at", (a["id"],)
        )
    linked_programs = query(
        """
        select distinct pr.*, c.label as cycle_label
        from programs pr
        left join cycles c on c.id = pr.cycle_id
        join program_participants pp on pp.program_id = pr.id
        where pp.person_id = %s
        """,
        (person_id,),
    )
    for pr in linked_programs:
        rows = query(
            "select activity_status from plans where program_id = %s", (pr["id"],)
        )
        pr["progress"] = activity_progress([{"status": r["activity_status"]} for r in rows])
        pr["activity_count"] = len(rows)
    all_programs = programs_list()
    return {
        "person": person,
        "activities": acts,
        "progress": activity_progress([{"status": a["activity_status"]} for a in acts]),
        "programs": linked_programs,
        "all_programs": all_programs,
        "people_options": people_options(),
        "cycles": _cycles(),
    }


def monitoring() -> dict[str, Any]:
    """Monitoring pengembangan level organisasi (layar 5)."""
    from .progress import team_progress

    avgs = org_averages()
    acts = query("select id, activity_status, verified_at from plans")
    programs = programs_list()
    for pr in programs:
        pr["participants_list"] = query(
            """
            select p.name from program_participants pp
            join people p on p.id = pp.person_id
            where pp.program_id = %s order by p.name
            """,
            (pr["id"],),
        )
    changes = []
    for row in avgs["table"]:
        pts = row["points"]
        measured = [(lab, v) for lab, v in pts if v is not None]
        change = round(measured[-1][1] - measured[0][1], 2) if len(measured) >= 2 else None
        changes.append({"indicator": row["indicator"], "target": row["target"], "first": measured[0] if measured else (None, None), "latest": measured[-1] if measured else (None, None), "change": change})

    # kk_team_development_v1

    activity_rows = query(
        """
        select pl.id, pl.person_id,
               pl.activity_status,
               p.name as person_name,
               r.name as role_name
        from plans pl
        join people p on p.id = pl.person_id
        join roles r on r.id = p.role_id
        order by p.name, pl.id
        """
    )

    status_items = [
        ("belum dimulai", "Belum dimulai", "#A9C6BB"),
        ("berjalan", "Sedang berjalan", "#D5A34C"),
        ("selesai menunggu verifikasi",
         "Menunggu verifikasi", "#80A9D2"),
        ("selesai terverifikasi",
         "Selesai terverifikasi", "#08785E"),
        ("dibatalkan", "Dibatalkan", "#B8B8B8")
    ]

    distribution = [
        {
            "status": status,
            "label": label,
            "color": color,
            "count": sum(
                1 for a in activity_rows
                if a["activity_status"] == status
            )
        }
        for status, label, color in status_items
    ]

    known = {item[0] for item in status_items}

    other = sum(
        1 for a in activity_rows
        if a["activity_status"] not in known
    )

    if other:
        distribution.append({
            "status": "other",
            "label": "Status belum diketahui",
            "color": "#94A3B8",
            "count": other
        })

    groups = {}

    for a in activity_rows:

        g = groups.setdefault(
            a["person_id"],
            {
                "id": a["person_id"],
                "name": a["person_name"],
                "role": a["role_name"],
                "activities": []
            }
        )

        g["activities"].append({
            "id": a["id"],
            "status": a["activity_status"]
        })

    employee_progress = []

    for g in groups.values():

        activities = g["activities"]

        active = [
            a for a in activities
            if a["status"] != "dibatalkan"
        ]

        verified = sum(
            1 for a in active
            if a["status"] == "selesai terverifikasi"
        )

        g["total"] = len(active)
        g["verified"] = verified
        g["progress"] = team_progress(activities)

        employee_progress.append(g)

    employee_progress.sort(
        key=lambda g: g["name"].lower()
    )

    program_summary = {
        "total": len(programs),
        "approved": sum(
            1 for pr in programs
            if pr["status"] == "disetujui"
        ),
        "completed": sum(
            1 for pr in programs
            if pr["status"] == "selesai"
        )
    }

    return {
        "activity_distribution": distribution,
        "activity_total": len(activity_rows),
        "employee_progress": employee_progress,
        "program_summary": program_summary,
        "cycles": avgs["cycles"],
        "trend_spec": vega.trend_line(avgs["series"]),
        "changes": changes,
        "programs": programs,
        "team_progress": team_progress([{"id": a["id"], "status": a["activity_status"]} for a in acts]),
        "team_denominator": len([a for a in acts if a["activity_status"] != "dibatalkan"]),
        "team_verified": len([a for a in acts if a["activity_status"] == "selesai terverifikasi"]),
    }


def report_overview() -> dict[str, Any]:
    """Gambaran organisasi untuk Pusat Laporan (layar 6)."""
    from .flags import agreed_average

    avgs = org_averages()
    flags = all_review_flags()
    people_count = one("select count(*) as n from people")["n"]
    needs_review = len({f["person_id"] for f in flags if f["kind"] != "perkembangan_positif"})
    # Distribusi kinerja 5 pita dari rata-rata sepakat terakhir per orang.
    bands = {"< 2": 0, "2–< 3": 0, "3–< 3,5": 0, "3,5–< 4": 0, "≥ 4": 0}
    cycles = _cycles(with_data=True)
    latest = cycles[-1] if cycles else None
    if latest:
        assessments = _assessments()
        for p in query("select id, role_id from people"):
            vals = {}
            for ind in _indicators(p["role_id"]):
                role_values = {}
                for a in assessments:
                    if a["person_id"] == p["id"] and a["cycle_id"] == latest["id"]:
                        ratings = a.get("ratings") or {}
                        if ind["name"] in ratings and ratings[ind["name"]] is not None:
                            role_values[a["assessor_role"]] = float(ratings[ind["name"]])
                avg = agreed_average(role_values, float(ind["scale_max"]) - float(ind["scale_min"]))
                if avg is not None:
                    vals[ind["name"]] = avg / float(ind["scale_max"]) * 5  # setara skala 1-5 untuk pita
            if vals:
                mean = sum(vals.values()) / len(vals)
                if mean < 2:
                    bands["< 2"] += 1
                elif mean < 3:
                    bands["2–< 3"] += 1
                elif mean < 3.5:
                    bands["3–< 3,5"] += 1
                elif mean < 4:
                    bands["3,5–< 4"] += 1
                else:
                    bands["≥ 4"] += 1
    sum(bands.values()) or 1
    return {
        "people_count": people_count,
        "needs_review": needs_review,
        "bands": bands,
        "bands_spec": vega.distribution(bands),
        "radar_spec": vega.radar(avgs["table"], avgs["cycles"]),
        "trend_spec": vega.trend_line(avgs["series"]),
        "trend_table": avgs["table"],
        "cycles": avgs["cycles"],
        "flags": flags,
    }


def report_outputs() -> dict[str, Any]:
    """Pilihan output: 5 jenis laporan dengan pratinjau (layar 7)."""
    queue = review_queue()
    mon = monitoring()
    people = employees()
    return {
        "people": people,
        "queue": queue,
        "monitoring": mon,
        "programs": programs_list(),
        "report_types": [
            {"key": "individual", "title": "Laporan profil karyawan", "desc": "Nilai, standar, kekuatan, dan area pengembangan satu karyawan, untuk bahan diskusi dengan atasan."},
            {"key": "priority", "title": "Laporan prioritas pengembangan", "desc": "Siapa yang perlu ditinjau lebih dulu, lengkap dengan alasannya."},
            {"key": "idp", "title": "Rencana pengembangan karyawan", "desc": "Draf aktivitas pengembangan satu karyawan untuk disetujui bersama atasan."},
            {"key": "progress", "title": "Laporan perkembangan", "desc": "Kemajuan aktivitas dan perubahan nilai dari periode ke periode."},
            {"key": "org", "title": "Laporan gambaran tim", "desc": "Ringkasan seluruh tim: pola, tema, dan sebaran nilai, tanpa membuka identitas penilai."},
        ],
    }


def team_plan() -> dict[str, Any]:
    """Lampiran rencana pengembangan tim (layar 9)."""
    from .progress import monthly_cumulative

    acts = query(
        "select id, activity_status, verified_at from plans order by verified_at nulls last"
    )
    verified_dates = [a["verified_at"].date() for a in acts if a["activity_status"] == "selesai terverifikasi" and a["verified_at"]]
    baseline = len([a for a in acts if a["activity_status"] != "dibatalkan"])

    # kk_team_plan_v2

    from datetime import date, datetime
    from zoneinfo import ZoneInfo

    today = datetime.now(
        ZoneInfo("Asia/Jakarta")
    ).date()

    months = []

    for offset in range(5, -1, -1):

        absolute = (
            today.year * 12
            + today.month - 1 - offset
        )

        months.append((
            absolute // 12,
            absolute % 12 + 1
        ))


    themes = query(
        """
        select t.label, count(te.evidence_id) as n
        from themes t
        left join theme_evidence te on te.theme_id = t.id
        group by t.id, t.label order by n desc, t.label
        """
    )
    total_feedback = one("select count(*) as n from evidence")["n"]
    programs = programs_list()
    for pr in programs:
        pr["participants_list"] = query(
            "select p.name from program_participants pp join people p on p.id = pp.person_id where pp.program_id = %s order by p.name",
            (pr["id"],),
        )
    evaluated = query(
        """
        select p.item, pe.name as person_name, p.value_prev, p.value_now, p.status, p.activity_status
        from plans p
        join people pe on pe.id = p.person_id
        where p.value_prev is not null or p.value_now is not null
        order by p.id
        """
    )
    return {
        "monthly": monthly_cumulative(verified_dates, baseline, months),
        "monthly_spec": vega.cumulative(monthly_cumulative(verified_dates, baseline, months)),

        "activity_total": len(acts),

        "verified_total": sum(
            1 for a in acts
            if a["activity_status"]
            == "selesai terverifikasi"
        ),

        "current_month": today.strftime("%Y-%m"),

        "baseline": baseline,
        "themes": themes,
        "total_feedback": total_feedback,
        "programs": programs,
        "evaluated": evaluated,
    }


def audit_log_list(limit: int = 50) -> list[dict[str, Any]]:
    return query("select * from audit_log order by created_at desc limit %s", (limit,))


def log_audit(actor: str, action: str, entity_type: str, entity_id: int | None, detail: dict | None = None) -> None:
    """Tulis satu baris jejak audit. Dipakai jalur tulis (program, aktivitas, prioritas, impor)."""
    from ..db import execute_returning

    execute_returning(
        "insert into audit_log (actor, action, entity_type, entity_id, detail) values (%s, %s, %s, %s, %s::jsonb) returning id",
        (actor, action, entity_type, entity_id, __import__("json").dumps(detail or {}, ensure_ascii=False)),
    )


def progress(person_id: int) -> dict[str, Any] | None:
    person = one(
        "select p.id, p.name, p.role_id, r.name as role_name from people p join roles r on r.id = p.role_id where p.id = %s",
        (person_id,),
    )
    if person is None:
        return None
    scales = {i["name"]: float(i["scale_max"]) for i in _indicators(person["role_id"])}
    averages = query(
        """
        select v.key as indicator, round(avg(v.value::numeric), 2) as avg_rating, count(*) as ratings
        from assessments a, jsonb_each_text(a.ratings) as v(key, value)
        where a.person_id = %s
        group by v.key
        order by v.key
        """,
        (person_id,),
    )
    for row in averages:
        row["scale_max"] = scales.get(row["indicator"], 5.0)
    return {"person": person, "averages": averages, "plans": plans(person_id)}


# kk_priority_profile_v3

def priority_profile_summary(person_id):

    profile = person_profile(person_id) or {}
    rows = profile.get("rows", [])

    below = [
        r for r in rows
        if not r.get("split")
        and r.get("gap") is not None
        and r["gap"] < 0
    ]

    unclear = [
        r for r in rows
        if r.get("split")
        or r.get("gap") is None
    ]

    return {
        "below": below,
        "unclear": unclear,
        "has_data": bool(rows),
        "cycle": profile.get("cycle")
    }


def priority_report_data():
    """Laporan prioritas berbasis karyawan dan indikator."""

    from collections import Counter

    queue = review_queue()

    people = queue["people_items"]

    severity_counts = {
        "high": 0,
        "medium": 0,
        "low": 0
    }

    common_below = Counter()
    common_unclear = Counter()

    names = {
        "high": "Perlu ditinjau segera",
        "medium": "Perlu perhatian",
        "low": "Perlu peninjauan lanjutan"
    }

    for item in people:

        severity = item["severity"]

        severity_counts[severity] += 1

        item["severity_label"] = names[severity]

        profile = person_profile(
            item["person_id"]
        ) or {}

        rows = profile.get("rows", [])

        below = [
            r for r in rows
            if not r.get("split")
            and r.get("gap") is not None
            and r["gap"] < 0
        ]

        unclear = [
            r for r in rows
            if r.get("split")
            or r.get("gap") is None
        ]

        below.sort(
            key=lambda r: r["gap"]
        )

        item["below"] = below
        item["unclear"] = unclear
        item["cycle"] = profile.get("cycle")
        item["has_data"] = bool(rows)

        item["focus"] = list(dict.fromkeys(
            r["indicator"]
            for r in item["reasons"]
        ))

        item["steps"] = list(dict.fromkeys(
            r["step"]
            for r in item["reasons"]
            if r.get("step")
        ))

        common_below.update({
            r["indicator"] for r in below
        })

        common_unclear.update({
            r["indicator"] for r in unclear
        })

    queue["severity_counts"] = severity_counts

    queue["common_below"] = [
        {"indicator": name, "count": count}
        for name, count in common_below.most_common()
    ]

    queue["common_unclear"] = [
        {"indicator": name, "count": count}
        for name, count in common_unclear.most_common()
    ]

    return queue


def idp_report_data(person_id):
    """Dokumen IDP berdasarkan program tersimpan."""

    data = person_plan_detail(person_id)

    if data is None:
        return None

    from .progress import activity_progress

    report_programs = []

    for program in data["programs"]:

        pr = dict(program)

        records = query(
            """
            select action, detail, actor, created_at
            from audit_log
            where entity_type = 'program'
              and entity_id = %s
              and action = 'idp_dari_klarifikasi'
            order by created_at desc, id desc
            limit 1
            """,
            (pr["id"],)
        )

        context = (
            records[0]["detail"] or {}
            if records else {}
        )

        if isinstance(context, str):
            import json
            context = json.loads(context)

        pr["development_context"] = context

        pr["individual_activities"] = [
            a for a in data["activities"]
            if a.get("program_id") == pr["id"]
        ]

        active = [
            a for a in pr["individual_activities"]
            if a["activity_status"] != "dibatalkan"
        ]

        pr["individual_total"] = len(active)

        pr["individual_verified"] = sum(
            1 for a in active
            if a["activity_status"]
            == "selesai terverifikasi"
        )

        pr["individual_progress"] = activity_progress([
            {
                "status": a["activity_status"]
            }
            for a in pr["individual_activities"]
        ])

        report_programs.append(pr)

    data["report_programs"] = report_programs

    data["standalone_activities"] = [
        a for a in data["activities"]
        if not a.get("program_id")
    ]

    return data


def progress_report_data():
    """Laporan pelaksanaan pengembangan."""

    from datetime import datetime
    from zoneinfo import ZoneInfo

    data = monitoring()

    today = datetime.now(
        ZoneInfo("Asia/Jakarta")
    ).date()

    activities = plans()

    overdue = []

    waiting = []

    for a in activities:

        a["evidence_notes"] = query(
            """
            select *
            from plan_activity_evidence
            where plan_id = %s
            order by created_at
            """,
            (a["id"],)
        )

        status = a["activity_status"]

        a["is_overdue"] = bool(
            a.get("due_on")
            and a["due_on"] < today
            and status in (
                "belum dimulai",
                "berjalan"
            )
        )

        if a["is_overdue"]:
            overdue.append(a)

        if status == "selesai menunggu verifikasi":
            waiting.append(a)

    data["report_activities"] = activities
    data["overdue_activities"] = overdue
    data["waiting_activities"] = waiting

    data["report_programs"] = []

    for program in data["programs"]:

        pr = dict(program)

        pr["report_activities"] = [
            a for a in activities
            if a.get("program_id") == pr["id"]
        ]

        records = query(
            """
            select detail, created_at, actor
            from audit_log
            where entity_type = 'program'
              and entity_id = %s
              and action = 'idp_dari_klarifikasi'
            order by created_at desc, id desc
            limit 1
            """,
            (pr["id"],)
        )

        context = (
            records[0]["detail"] or {}
            if records else {}
        )

        if isinstance(context, str):
            import json
            context = json.loads(context)

        pr["development_context"] = context

        data["report_programs"].append(pr)

    data["standalone_activities"] = [
        a for a in activities
        if not a.get("program_id")
    ]

    return data


def organization_report_data():
    """Integrasi laporan pengembangan organisasi."""

    from collections import Counter

    overview = report_overview()
    priority = priority_report_data()
    development = monitoring()
    team = team_plan()

    below = Counter()
    unclear = Counter()
    measured = Counter()

    assessed_people = 0

    for person in people_options():

        profile = person_profile(
            person["id"]
        ) or {}

        rows = profile.get("rows", [])

        if rows:
            assessed_people += 1

        person_below = set()
        person_unclear = set()
        person_measured = set()

        for r in rows:

            name = r["indicator"]

            if r.get("split") or r.get("gap") is None:

                person_unclear.add(name)

            else:

                person_measured.add(name)

                if r["gap"] < 0:

                    person_below.add(name)

        below.update(person_below)
        unclear.update(person_unclear)
        measured.update(person_measured)

    overview["assessed_people"] = assessed_people

    overview["priority_summary"] = priority[
        "severity_counts"
    ]

    overview["shared_gaps"] = [
        {
            "indicator": name,
            "count": count,
            "measured": measured[name],
            "percentage": (
                count / measured[name] * 100
                if measured[name] else None
            )
        }
        for name, count in below.most_common()
    ]

    overview["shared_unclear"] = [
        {
            "indicator": name,
            "count": count
        }
        for name, count in unclear.most_common()
    ]

    overview["development"] = development

    overview["feedback_themes"] = team["themes"]

    overview["total_feedback"] = team[
        "total_feedback"
    ]

    overview["program_count"] = len(
        development["programs"]
    )

    overview["band_count"] = sum(
        overview["bands"].values()
    )

    return overview
