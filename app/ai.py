from __future__ import annotations

import json
from typing import Any

from openai import OpenAI

from . import config


class AIMissingKey(RuntimeError):
    pass


def _client() -> OpenAI:
    key = config.OPENAI_API_KEY()
    if not key:
        raise AIMissingKey("OPENAI_API_KEY kosong; jalankan tanpa AI (fallback) atau isi env")
    return OpenAI(base_url=config.OPENAI_BASE_URL(), api_key=key, timeout=30, max_retries=1)


def chat(messages: list[dict[str, str]], schema: dict[str, Any] | None = None) -> str:
    """Call model via OpenAI SDK. role system. No reasoning_effort. Ignore reasoning_content."""
    client = _client()
    kwargs: dict[str, Any] = {"model": config.AI_MODEL(), "messages": messages}
    if schema is not None:
        kwargs["response_format"] = {"type": "json_schema", "json_schema": {"name": "res", "schema": schema, "strict": True}}
    resp = client.chat.completions.create(**kwargs)
    msg = resp.choices[0].message
    # reasoning_content diabaikan: jangan dipakai/di-fed-back
    return msg.content or ""


def chat_json(messages: list[dict[str, str]], schema: dict[str, Any]) -> Any:
    return json.loads(chat(messages, schema=schema))
