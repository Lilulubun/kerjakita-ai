"""Kontrak H3-1: migrasi percakapan, urutan pesan, cookie HMAC, route /assistant."""
from __future__ import annotations

import uuid

from conftest import csrf_token, db_one


def _rows(sql: str, params: tuple = ()):
    from app.db import query

    return query(sql, params)


def test_migrate_is_idempotent():
    from migrations import migrate

    migrate.main()
    migrate.main()
    assert db_one("select to_regclass('public.messages') as t")["t"] == "messages"


def test_messages_read_in_insert_order():
    from app.services import conversations

    cid = conversations.create_conversation("urutan@test.local")
    conversations.append_message(cid, "user", {"text": "satu"})
    conversations.append_message(cid, "assistant", {"text": "dua"}, source="fallback")
    rows = conversations.list_messages(cid)
    assert [r["role"] for r in rows] == ["user", "assistant"]
    assert [r["content"]["text"] for r in rows] == ["satu", "dua"]


def test_cookie_roundtrip_and_tamper():
    from app.conversations import read_conversation, sign_conversation

    cid = str(uuid.uuid4())
    value = sign_conversation(cid)
    assert read_conversation(value) == cid
    assert read_conversation(value[:-1] + ("0" if value[-1] != "0" else "1")) is None
    assert read_conversation("bukan-cookie") is None
    assert read_conversation(None) is None


def test_route_starts_conversation_and_continues(hr_client):
    token = csrf_token(hr_client, "/assistant")
    first = hr_client.post("/assistant/ask", data={"question": "kualitas kode", "csrf_token": token})
    assert first.status_code == 200, first.text
    cookie = first.cookies.get("kk_conversation")
    assert cookie, "cookie kk_conversation harus diset"

    from app.conversations import read_conversation

    cid = read_conversation(cookie)
    assert cid
    assert len(_rows("select id from messages where conversation_id = %s", (cid,))) == 2

    second = hr_client.post("/assistant/ask", data={"question": "dokumentasi", "csrf_token": token})
    assert second.status_code == 200, second.text
    assert read_conversation(second.cookies.get("kk_conversation")) == cid
    assert len(_rows("select id from messages where conversation_id = %s", (cid,))) == 4


def test_route_fake_cookie_starts_new_conversation(hr_client):
    hr_client.cookies.set("kk_conversation", "palsu.tanda-tangan")
    token = csrf_token(hr_client, "/assistant")
    response = hr_client.post("/assistant/ask", data={"question": "kualitas kode", "csrf_token": token})
    assert response.status_code == 200, response.text

    from app.conversations import read_conversation

    cid = read_conversation(response.cookies.get("kk_conversation"))
    assert cid
    assert len(_rows("select id from messages where conversation_id = %s", (cid,))) == 2
    hr_client.cookies.clear()
