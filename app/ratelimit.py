"""In-memory login throttle keyed by client IP (stdlib only)."""
from __future__ import annotations

import os
import time

_failures: dict[str, tuple[int, float]] = {}


def _limits() -> tuple[int, float]:
    return (
        int(os.environ.get("LOGIN_THROTTLE_MAX", "5")),
        float(os.environ.get("LOGIN_THROTTLE_WINDOW", "60")),
    )


def check(key: str) -> None:
    """Raise RuntimeError when the IP is over the failure budget."""
    max_attempts, window = _limits()
    record = _failures.get(key)
    if record is None:
        return
    count, started = record
    if time.monotonic() - started >= window:
        _failures.pop(key, None)
        return
    if count >= max_attempts:
        raise RuntimeError("Terlalu banyak percobaan. Coba lagi nanti.")


def fail(key: str) -> None:
    max_attempts, window = _limits()
    count, started = _failures.get(key, (0, time.monotonic()))
    if time.monotonic() - started >= window:
        count, started = 0, time.monotonic()
    _failures[key] = (count + 1, started)


def reset(key: str | None = None) -> None:
    """Reset one key, or every key when called without arguments."""
    if key is None:
        _failures.clear()
    else:
        _failures.pop(key, None)

