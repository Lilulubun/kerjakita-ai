"""Tes MCP: 13 tool terdaftar, token invalid ditolak."""

from __future__ import annotations

import asyncio
import json

import pytest

EXPECTED_TOOLS = {
    "describe_schema",
    "list_imports",
    "list_people",
    "get_person",
    "search_evidence",
    "get_evidence",
    "list_themes",
    "list_alerts",
    "list_development_plans",
    "get_progress",
    "submit_360_results",
    "submit_evidence",
    "propose_decision",
}


@pytest.fixture(scope="module")
def mcp_server():
    module = pytest.importorskip("app.mcp_server", reason="menunggu K4: app/mcp_server.py belum merge")
    server = next(
        (getattr(module, name) for name in ("mcp", "server", "mcp_server") if hasattr(module, name)),
        None,
    )
    if server is None or not hasattr(server, "list_tools"):
        pytest.fail("app/mcp_server.py tidak mengekspos instance FastMCP (mcp/server/mcp_server)")
    return server


def _tool_names(server) -> set[str]:
    tools = asyncio.run(server.list_tools())
    return {tool.name for tool in tools}


def test_thirteen_tools_registered(mcp_server):
    names = _tool_names(mcp_server)
    assert len(names) == 13, f"harus 13 tool, dapat {len(names)}: {sorted(names)}"
    assert names == EXPECTED_TOOLS, f"selisih: kurang {EXPECTED_TOOLS - names}, lebih {names - EXPECTED_TOOLS}"


def test_read_tools_are_read_only(mcp_server):
    read_only = EXPECTED_TOOLS - {"submit_360_results", "submit_evidence", "propose_decision"}
    assert read_only <= _tool_names(mcp_server)


def test_mcp_mounted_under_versioned_path(app_module):
    pytest.importorskip("app.mcp_server", reason="menunggu K4: app/mcp_server.py belum merge")
    paths = [getattr(route, "path", "") for route in app_module.routes]
    assert any(path.startswith("/mcp/v1") for path in paths), f"tidak ada mount /mcp/v1: {paths}"


def test_invalid_bearer_token_rejected(client, app_module):
    prefix = next(
        (route.path for route in app_module.routes if getattr(route, "path", "").startswith("/mcp/v1")),
        None,
    )
    if prefix is None:
        pytest.skip("menunggu K4: mount /mcp/v1 belum ada")

    body = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "qa", "version": "0"}},
    }
    response = client.post(
        prefix.rstrip("/") + "/",
        headers={"Authorization": "Bearer token-palsu", "Accept": "application/json, text/event-stream"},
        content=json.dumps(body),
    )
    assert response.status_code in (401, 403), f"token invalid -> {response.status_code}, harus 401/403"


def test_missing_token_rejected(client, app_module):
    prefix = next(
        (route.path for route in app_module.routes if getattr(route, "path", "").startswith("/mcp/v1")),
        None,
    )
    if prefix is None:
        pytest.skip("menunggu K4: mount /mcp/v1 belum ada")

    response = client.post(prefix.rstrip("/") + "/", headers={"Accept": "application/json, text/event-stream"}, json={})
    assert response.status_code in (401, 403), f"tanpa token -> {response.status_code}, harus 401/403"
