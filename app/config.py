import os


def env(name: str, default: str | None = None) -> str:
    value = os.environ.get(name, default)
    if value is None:
        raise RuntimeError(f"Missing env {name}")
    return value


DATABASE_URL = lambda: env("DATABASE_URL", "postgresql://bubunnn@127.0.0.1:5433/kerjakita")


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
HR_EMAIL = lambda: env("HR_EMAIL", "hr@kerjakita.local")
HR_PASSWORD = lambda: env("HR_PASSWORD", "kerjakita-demo")
OPENAI_BASE_URL = lambda: env("OPENAI_BASE_URL", "https://router.bubunnn.studio/v1")
OPENAI_API_KEY = lambda: env("OPENAI_API_KEY", "")
AI_MODEL = lambda: env("AI_MODEL", "push")
