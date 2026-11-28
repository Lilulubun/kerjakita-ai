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


# Usage terakhir (H3-7): diisi oleh chat(), dibaca asisten tanpa mengubah signature chat_json.
LAST_USAGE: dict[str, int] = {}


def chat(messages: list[dict[str, str]], schema: dict[str, Any] | None = None) -> str:
    """Call model via OpenAI SDK. role system. No reasoning_effort. Ignore reasoning_content."""
    global LAST_USAGE
    client = _client()
    kwargs: dict[str, Any] = {"model": config.AI_MODEL(), "messages": messages}
    if schema is not None:
        kwargs["response_format"] = {"type": "json_schema", "json_schema": {"name": "res", "schema": schema, "strict": True}}
    resp = client.chat.completions.create(**kwargs)
    msg = resp.choices[0].message
    usage = resp.usage
    LAST_USAGE = {
        "prompt_tokens": getattr(usage, "prompt_tokens", None) or 0,
        "completion_tokens": getattr(usage, "completion_tokens", None) or 0,
    }
    # reasoning_content diabaikan: jangan dipakai/di-fed-back
    return msg.content or ""


def chat_json(messages: list[dict[str, str]], schema: dict[str, Any]) -> Any:
    return json.loads(chat(messages, schema=schema))
