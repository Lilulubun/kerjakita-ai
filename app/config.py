import os


def env(name: str, default: str | None = None) -> str:
    value = os.environ.get(name, default)
    if value is None:
        raise RuntimeError(f"Missing env {name}")
    return value


def DATABASE_URL() -> str:
    return env("DATABASE_URL", "postgresql://bubunnn@127.0.0.1:5433/kerjakita")


def _session_secret() -> str:
    value = os.environ.get("SESSION_SECRET", "").strip()
    if value:
        return value
    if os.environ.get("ENV", "dev").strip().lower() in {"prod", "production"}:
        raise RuntimeError(
            "SESSION_SECRET wajib diisi saat ENV=prod (nilai acak panjang); "
            "tanpa itu aplikasi tidak boleh start"
        )
    return "dev-only-secret"


SESSION_SECRET = _session_secret


def HR_EMAIL() -> str:
    return env("HR_EMAIL", "hr@kerjakita.local")


def HR_PASSWORD() -> str:
    return env("HR_PASSWORD", "kerjakita-demo")


def OPENAI_BASE_URL() -> str:
    return env("OPENAI_BASE_URL", "https://router.bubunnn.studio/v1")


def OPENAI_API_KEY() -> str:
    return env("OPENAI_API_KEY", "")


def AI_MODEL() -> str:
    return env("AI_MODEL", "push")


def AGENT_MAX_TOOL_CALLS_PER_TURN() -> int:
    return int(env("AGENT_MAX_TOOL_CALLS_PER_TURN", "5"))


def AGENT_MAX_REQUESTS_PER_TURN() -> int:
    return int(env("AGENT_MAX_REQUESTS_PER_TURN", "3"))


def AGENT_DAILY_TURNS() -> int:
    return int(env("AGENT_DAILY_TURNS", "60"))
