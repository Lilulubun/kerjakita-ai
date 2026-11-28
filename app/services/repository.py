from __future__ import annotations

from typing import Any

from ..db import one, query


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
    return {"alerts": alerts, "themes": themes, "actions": actions}


def employees() -> list[dict[str, Any]]:
    return query(
        """
        select p.*, r.name as role_name,
               (select round(avg(v.value::numeric), 2)
                  from assessments a, jsonb_each_text(a.ratings) as v(key, value)
                 where a.person_id = p.id) as avg_rating,
               (select count(distinct al.id)
                  from alerts al
                  join evidence e on e.theme_id = al.theme_id
                 where e.person_id = p.id and al.status = 'open') as open_alerts,
               (select count(*) from plans pl where pl.person_id = p.id and pl.status <> 'closed') as open_plans
        from people p
        join roles r on r.id = p.role_id
        order by p.name
        """
    )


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
    return {"person": person, "assessments": assessments, "plans": plans, "themes": themes, "evidence": evidence}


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


def search(term: str) -> dict[str, list[dict[str, Any]]]:
    like = f"%{term}%"
    return {
        "people": query("select id, name from people where name ilike %s order by name limit 10", (like,)),
        "evidence": query(
            "select e.id, e.quote, e.assessor_role, p.name as person_name, t.label as theme_label from evidence e left join people p on p.id = e.person_id left join themes t on t.id = e.theme_id where e.quote ilike %s order by e.id desc limit 10",
            (like,),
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
        clauses.append("(" + " or ".join(["e.quote ilike %s"] * len(tokens)) + ")")
        params.extend(f"%{t}%" for t in tokens)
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
               p.status, p.value_prev, p.value_now, p.due_on, c.label as cycle_label
        from plans p
        join people pe on pe.id = p.person_id
        join cycles c on c.id = p.cycle_id
        left join indicators i on i.id = p.indicator_id
        {where}
        order by p.due_on nulls last, p.id
        """,
        params,
    )


def progress(person_id: int) -> dict[str, Any] | None:
    person = one(
        "select p.id, p.name, r.name as role_name from people p join roles r on r.id = p.role_id where p.id = %s",
        (person_id,),
    )
    if person is None:
        return None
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
    return {"person": person, "averages": averages, "plans": plans(person_id)}
