"""Exercise the actual ASGI app through HTTP without starting any external providers."""

from __future__ import annotations

import base64
import json
from collections.abc import Iterator
from typing import Any
from unittest.mock import AsyncMock

import pytest
from setup_agent import local_models, server
from starlette.testclient import TestClient

import mcp_dubai

PUBLIC = "https://judges.example"
LOCAL = "http://127.0.0.1:8765"
WEB = {"x-setup-client": "web"}
LOCAL_WEB = {**WEB, "Origin": LOCAL}
REQUEST = "SaaS with two visas and AED 25,000"
BRIEF = {
    "activity": "Software as a service",
    "industry": "saas",
    "budget_aed": 25000,
    "visa_count": 2,
    "budget_scope": "licence",
    "needs_local_trade": False,
    "needs_physical_office": False,
}


@pytest.fixture
def public() -> Iterator[TestClient]:
    with TestClient(server.create_app(), base_url=PUBLIC) as client:
        yield client


@pytest.fixture
def local() -> Iterator[TestClient]:
    with TestClient(
        server.create_app(local=True), base_url=LOCAL, client=("127.0.0.1", 50312)
    ) as client:
        yield client


def test_health_and_headers(public: TestClient, local: TestClient) -> None:
    for client, expected in ((public, False), (local, True)):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["ok"]
        assert response.json()["local"] is expected
        assert response.json()["mcp_dubai"]
        assert "connect-src 'self'" in response.headers["content-security-policy"]
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.headers["referrer-policy"] == "no-referrer"


def test_builtin_web_workflow(public: TestClient) -> None:
    headers = {**WEB, "Origin": PUBLIC}
    result = public.post("/api/interpret", json={"text": REQUEST}, headers=headers)
    assert result.status_code == 200
    assert result.headers["cache-control"] == "no-store"
    assert result.json() == {
        key: BRIEF[key] for key in ("activity", "industry", "budget_aed", "visa_count")
    }
    plan = public.post("/api/plan", json=BRIEF, headers=headers)
    assert plan.status_code == 200
    assert plan.json()["brief"] == BRIEF
    assert [m["price"] for m in plan.json()["matches"]] == [16200, 18000]
    assert plan.json()["quote_en"] and plan.json()["quote_ar"]


def test_public_does_not_contact_providers(
    public: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    discover = AsyncMock()
    complete = AsyncMock()
    monkeypatch.setattr(local_models, "discover", discover)
    monkeypatch.setattr(local_models, "complete", complete)
    for provider in ("codex", "ollama", "lmstudio", "custom"):
        connection = {"provider": provider, "port": 8080, "model": "test"}
        assert public.post("/api/models", headers=WEB, json=connection).status_code == 404
        payload = {"text": REQUEST, "connection": connection}
        assert public.post("/api/interpret", headers=WEB, json=payload).status_code == 403
    discover.assert_not_awaited()
    complete.assert_not_awaited()


@pytest.mark.parametrize(
    ("provider", "port", "model"),
    [
        ("codex", None, "Codex"),
        ("ollama", None, "llama"),
        ("lmstudio", 1234, "qwen"),
        ("custom", 8181, "local-model"),
    ],
)
def test_local_provider(
    local: TestClient, monkeypatch: pytest.MonkeyPatch, provider: str, port: int | None, model: str
) -> None:
    discover = AsyncMock(return_value=[model])
    complete = AsyncMock(
        return_value='```json\n{"industry":"saas","budget_aed":25000,"visa_count":2,"needs_local_trade":null}\n```'
    )
    monkeypatch.setattr(local_models, "discover", discover)
    monkeypatch.setattr(local_models, "complete", complete)
    connection = {"provider": provider, "port": port}
    response = local.post("/api/models", headers=LOCAL_WEB, json=connection)
    assert response.status_code == 200
    assert response.json() == {"models": [model]}
    discover.assert_awaited_once_with(provider, port)
    response = local.post(
        "/api/interpret",
        headers=LOCAL_WEB,
        json={
            "connection": {**connection, "model": model},
            "text": REQUEST,
        },
    )
    assert response.status_code == 200
    assert response.json() == {"industry": "saas", "budget_aed": 25000, "visa_count": 2}
    complete.assert_awaited_once_with(provider, port, model, server.INSTRUCTION, REQUEST)


@pytest.mark.parametrize(
    "output", ['{"industry":"other"}', '{"visa_count":101}', '{"unexpected":1}', "No result"]
)
def test_invalid_suggestions_do_not_reach_planner(
    local: TestClient, monkeypatch: pytest.MonkeyPatch, output: str
) -> None:
    planner = AsyncMock()
    monkeypatch.setattr(server, "run", planner)
    monkeypatch.setattr(local_models, "complete", AsyncMock(return_value=output))
    payload = {"text": REQUEST, "connection": {"provider": "codex"}}
    response = local.post("/api/interpret", headers=LOCAL_WEB, json=payload)
    assert response.status_code == 422
    assert response.json()["error"]
    assert output not in response.text
    planner.assert_not_awaited()


def test_connection_error(local: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    error = local_models.ModelError("Start the local server.")
    monkeypatch.setattr(local_models, "discover", AsyncMock(side_effect=error))
    response = local.post("/api/models", headers=LOCAL_WEB, json={"provider": "ollama"})
    assert response.status_code == 422
    assert response.json() == {"error": str(error)}


def test_browser_request_requirements(public: TestClient, local: TestClient) -> None:
    for client in (public, local):
        result = client.post(
            "/api/plan", headers={**WEB, "Origin": "https://unrelated.example"}, json=BRIEF
        )
        assert result.status_code == 403
        assert client.post("/api/plan", json=BRIEF).status_code == 403
        assert client.post("/api/plan", content="{}", headers=WEB).status_code == 403
    assert local.post("/api/plan", headers=WEB, json=BRIEF).status_code == 403
    assert local.post("/api/plan", headers=LOCAL_WEB, json=BRIEF).status_code == 200


def test_companion_requires_local_host_and_peer() -> None:
    with TestClient(
        server.create_app(local=True), base_url=LOCAL, client=("192.0.2.15", 50312)
    ) as remote:
        assert remote.get("/health").status_code == 403
    with TestClient(
        server.create_app(local=True), base_url=PUBLIC, client=("127.0.0.1", 50312)
    ) as other:
        assert other.get("/health").status_code == 403


def test_request_limits_and_errors(public: TestClient) -> None:
    assert public.post("/api/unknown", headers=WEB, json={}).status_code == 404
    assert public.post("/api/plan", headers=WEB, json={}).status_code == 422
    assert public.post("/api/interpret", headers=WEB, json={"text": " "}).status_code == 422
    invalid = public.post(
        "/api/plan", headers={**WEB, "Content-Type": "application/json"}, content=b"{"
    )
    assert invalid.status_code == 422
    body = b"x" * (server.MAX_BODY + 1)
    for path in ("/api/plan", "/mcp"):
        r = public.post(path, headers={**WEB, "Content-Type": "application/json"}, content=body)
        assert r.status_code == 413


def test_tool_failure_is_safe_to_display(
    public: TestClient, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setattr(server, "run", AsyncMock(side_effect=RuntimeError("details from customer")))
    response = public.post("/api/plan", headers=WEB, json=BRIEF)
    assert response.status_code == 503
    assert response.json()["error"]
    assert "details from customer" not in response.text + caplog.text


def _mcp(client: TestClient, method: str, params: dict[str, Any], number: int) -> dict[str, Any]:
    response = client.post(
        "/mcp",
        json={"jsonrpc": "2.0", "id": number, "method": method, "params": params},
        headers={
            "Accept": "application/json, text/event-stream",
            "MCP-Protocol-Version": "2025-11-25",
        },
    )
    assert response.status_code == 200
    packet = response.json()
    assert packet["jsonrpc"] == "2.0" and packet["id"] == number
    result: dict[str, Any] = packet["result"]
    return result


def test_mcp_discovery_and_planning(public: TestClient) -> None:
    hello = _mcp(
        public,
        "initialize",
        {
            "protocolVersion": "2025-11-25",
            "capabilities": {},
            "clientInfo": {"name": "judging-client", "version": "1.0"},
        },
        1,
    )
    assert hello["serverInfo"]["name"] == "Dubai Setup Agent"
    assert hello["serverInfo"]["version"] == mcp_dubai.__version__
    logo = public.get("/logo.svg")
    assert logo.status_code == 200
    assert logo.content == (server.STATIC.parents[1] / "brand/icon.svg").read_bytes()
    prefix, encoded = hello["serverInfo"]["icons"][0]["src"].split(",", 1)
    assert prefix == "data:image/svg+xml;base64"
    assert base64.b64decode(encoded) == logo.content
    assert "tools" in hello["capabilities"]
    response = public.post(
        "/mcp",
        json={"jsonrpc": "2.0", "method": "notifications/initialized"},
        headers={"Accept": "application/json, text/event-stream"},
    )
    assert response.status_code == 202
    tools = _mcp(public, "tools/list", {}, 2)["tools"]
    assert {t["name"] for t in tools} == {"read_setup_request", "plan_dubai_setup"}
    for tool in tools:
        assert tool["annotations"]["readOnlyHint"] is True
        assert tool["annotations"]["destructiveHint"] is False
        assert tool["annotations"]["openWorldHint"] is False

    read = _mcp(
        public, "tools/call", {"name": "read_setup_request", "arguments": {"text": REQUEST}}, 3
    )
    assert not read["isError"]
    result = read["structuredContent"]
    assert set(result["missing"]) == {"budget_scope", "needs_local_trade", "needs_physical_office"}
    brief = {**result["suggested"], **{key: BRIEF[key] for key in result["missing"]}}
    assert brief == BRIEF
    params = {"name": "plan_dubai_setup", "arguments": {"brief": brief}}
    plan = _mcp(public, "tools/call", params, 4)
    assert not plan["isError"]
    assert plan["structuredContent"] == public.post("/api/plan", json=brief, headers=WEB).json()
    assert json.loads(plan["content"][0]["text"]) == plan["structuredContent"]


def test_provider_cannot_invent_trade_and_office(
    local: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    extra = {**BRIEF, "needs_local_trade": True, "needs_physical_office": True}
    monkeypatch.setattr(local_models, "complete", AsyncMock(return_value=json.dumps(extra)))
    for text, expected in [
        ("We need 7 visas instead", {"visa_count": 7}),
        (
            REQUEST,
            {
                k: v
                for k, v in BRIEF.items()
                if k in {"industry", "activity", "visa_count", "budget_aed"}
            },
        ),
    ]:
        result = local.post(
            "/api/interpret",
            headers=LOCAL_WEB,
            json={"text": text, "connection": {"provider": "ollama", "model": "test"}},
        )
        assert result.json() == expected


def test_public_origin_through_proxy(public: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    origin = "https://dubai.mindzone.tech"
    monkeypatch.setenv("SETUP_PUBLIC_ORIGIN", origin)
    assert public.post("/api/plan", headers={**WEB, "Origin": origin}, json=BRIEF).is_success
    assert (
        public.post("/api/plan", headers={**WEB, "Origin": PUBLIC}, json=BRIEF).status_code == 403
    )
