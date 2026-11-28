"""Penyimpanan percakapan asisten (H3-1, H3-7)."""
from __future__ import annotations

import json
from typing import Any

from psycopg.types.json import Jsonb

from ..db import execute, execute_returning, one, query


def create_conversation(email: str) -> str:
    row = execute_returning(
        "insert into conversations (user_email) values (%s) returning id", (email,)
    )
    return str(row["id"])


def get_conversation(conversation_id: str) -> dict[str, Any] | None:
    return one("select * from conversations where id = %s", (conversation_id,))


def append_message(
    conversation_id: str,
    role: str,
    content: dict[str, Any],
    source: str | None = None,
    usage: dict[str, int] | None = None,
) -> int:
    usage = usage or {}
    row = execute_returning(
        """
        insert into messages (conversation_id, role, content, source, prompt_tokens, completion_tokens)
        values (%s, %s, %s, %s, %s, %s)
        returning id
        """,
        (
            conversation_id,
            role,
            Jsonb(content, dumps=lambda obj: json.dumps(obj, default=str)),
            source,
            usage.get("prompt_tokens"),
            usage.get("completion_tokens"),
        ),
    )
    execute("update conversations set last_message_at = now() where id = %s", (conversation_id,))
    return int(row["id"])


def list_messages(conversation_id: str) -> list[dict[str, Any]]:
    return query(
        "select id, role, content, source, prompt_tokens, completion_tokens, created_at "
        "from messages where conversation_id = %s order by id",
        (conversation_id,),
    )


def count_turns_today(email: str) -> int:
    row = one(
        """
        select count(*) as n
        from messages m
        join conversations c on c.id = m.conversation_id
        where c.user_email = %s and m.role = 'user'
          and m.created_at >= date_trunc('day', now() at time zone 'utc') at time zone 'utc'
        """,
        (email,),
    )
    return int(row["n"])


def purge_older_than(days: int) -> int:
    return len(
        query(
            "delete from conversations where created_at < now() - make_interval(days => %s) returning id",
            (days,),
        )
    )
