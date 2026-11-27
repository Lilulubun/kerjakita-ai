import os

os.environ.setdefault("DATABASE_URL", "postgresql://bubunnn@127.0.0.1:5433/kerjakita")

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.mcp_server import issue_token, revoke_token


def _client():
    return TestClient(app, raise_server_exceptions=False)


def test_mcp_rejects_missing_and_bad_token():
    c = _client()
    body = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}
    assert c.post("/mcp/v1/", json=body).status_code == 401
    assert c.post("/mcp/v1/", headers={"Authorization": "Bearer nope"}, json=body).status_code == 401


def test_mcp_list_tools_via_inprocess_manager():
    # Tool listing is covered at the server level; HTTP path is guarded by Bearer + lifespan,
    # which only run under uvicorn. Verify the list here, auth over HTTP above.
    import asyncio
    from app.mcp_server import server

    tools = asyncio.run(server.list_tools())
    assert len(tools) == 13
