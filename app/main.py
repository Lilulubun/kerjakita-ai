from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from .config import SESSION_SECRET
from .mcp_server import mcp_app
from .views import assistant, auth, dashboard, decisions, evidence, imports, mockup, people, setup, themes

BASE_DIR = Path(__file__).resolve().parent.parent


def create_app() -> FastAPI:
    app = FastAPI(title="KerjaKitaAI")
    app.add_middleware(SessionMiddleware, secret_key=SESSION_SECRET(), same_site="lax")
    app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
    app.mount("/mcp/v1", mcp_app(), name="mcp")

    for module in (auth, dashboard, people, themes, evidence, imports, assistant, mockup, setup, decisions):
        app.include_router(module.router)

    @app.get("/healthz")
    def healthz() -> dict[str, bool]:
        return {"ok": True}

    return app


app = create_app()
