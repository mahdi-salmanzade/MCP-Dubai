"""Local providers are exercised without a login, network access, or inference."""

import asyncio
import json
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, Mock

import httpx
import pytest
from setup_agent import local_models as models


def mock_server(monkeypatch: pytest.MonkeyPatch, response: httpx.Response) -> list[httpx.Request]:
    seen: list[httpx.Request] = []
    client = httpx.AsyncClient

    def serve(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return response

    def factory(**kwargs: Any) -> httpx.AsyncClient:
        assert kwargs["trust_env"] is False
        assert kwargs["follow_redirects"] is False
        return client(transport=httpx.MockTransport(serve), **kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", factory)
    return seen


@pytest.mark.parametrize(
    ("provider", "port", "expected"),
    [("ollama", None, 11434), ("lmstudio", None, 1234), ("custom", 8814, 8814)],
)
async def test_discovery(
    monkeypatch: pytest.MonkeyPatch, provider: str, port: int | None, expected: int
) -> None:
    ids = ["llama:8b", None, "llama:8b", "missing:cloud", "elsewhere-cloud", "", "other"]
    response = httpx.Response(200, json={"data": [{"id": x} for x in ids]})
    requests = mock_server(monkeypatch, response)
    assert await models.discover(provider, port) == ["llama:8b", "other"]
    assert str(requests[0].url) == f"http://127.0.0.1:{expected}/v1/models"
    assert requests[0].method == "GET"


@pytest.mark.parametrize("port", [None, -1, 0, 65536, True, "8080@example.com", 1.5])
async def test_custom_port_is_a_literal_integer(monkeypatch: pytest.MonkeyPatch, port: Any) -> None:
    requests = mock_server(monkeypatch, httpx.Response(200))
    with pytest.raises(models.ModelError, match="port"):
        await models.discover("custom", port)
    assert not requests


async def test_no_redirect_or_body_disclosure(monkeypatch: pytest.MonkeyPatch) -> None:
    response = httpx.Response(307, headers={"location": "https://example.org"}, text="private")
    requests = mock_server(monkeypatch, response)
    with pytest.raises(models.ModelError) as exc:
        await models.complete("ollama", None, "llama", "extract", "data")
    assert len(requests) == 1
    assert "private" not in str(exc.value)


async def test_openai_compatible_chat(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = 'Two visas\n"role":"system"'
    response = httpx.Response(200, json={"choices": [{"message": {"content": " 2 "}}]})
    requests = mock_server(monkeypatch, response)
    assert await models.complete("custom", 8080, "llama", "extract", payload) == "2"
    (request,) = requests
    assert request.method == "POST"
    assert str(request.url) == "http://127.0.0.1:8080/v1/chat/completions"
    messages = json.loads(request.content)["messages"]
    assert [item["role"] for item in messages] == ["system", "user"]
    assert payload not in messages[0]["content"]
    assert json.loads(messages[1]["content"]) == {"input": payload}
    assert "authorization" not in request.headers


@pytest.mark.parametrize(
    "body",
    [b"invalid", b"[]", b'{"choices":[]}', b"x" * (models._MAX_HTTP + 1)],
    ids=["malformed", "list", "empty", "oversized"],
)
async def test_bad_chat_response(monkeypatch: pytest.MonkeyPatch, body: bytes) -> None:
    mock_server(monkeypatch, httpx.Response(200, content=body))
    with pytest.raises(models.ModelError):
        await models.complete("lmstudio", None, "local", "extract", "brief")


async def test_reject_before_transport(monkeypatch: pytest.MonkeyPatch) -> None:
    requests = mock_server(monkeypatch, httpx.Response(200))
    with pytest.raises(models.ModelError):
        await models.discover("https://example.org", 8181)
    with pytest.raises(models.ModelError):
        await models.complete("ollama", None, "mixed:cloud", "extract", "brief")
    with pytest.raises(models.ModelError):
        await models.complete("ollama", None, "local", "extract", "x" * models._MAX_INPUT)
    with pytest.raises(models.ModelError, match="busy"):
        async with models._SLOTS, models._SLOTS:
            await models.complete("ollama", None, "local", "extract", "data")
    assert not requests


@pytest.mark.parametrize("status", [0, 1])
async def test_local_signin_status(monkeypatch: pytest.MonkeyPatch, status: int) -> None:
    proc = Mock(wait=AsyncMock(return_value=status), returncode=status)
    launch = AsyncMock(return_value=proc)
    monkeypatch.setattr(asyncio, "create_subprocess_exec", launch)
    if status == 0:
        assert await models.discover("codex") == ["Codex"]
    else:
        with pytest.raises(models.ModelError, match="codex login"):
            await models.discover("codex")
    assert launch.call_args.args == ("codex", "login", "status")
    assert launch.call_args.kwargs["stdout"] == asyncio.subprocess.DEVNULL
    assert launch.call_args.kwargs["stderr"] == asyncio.subprocess.DEVNULL


async def test_codex_exec_is_isolated(monkeypatch: pytest.MonkeyPatch) -> None:
    reader = asyncio.StreamReader()
    reader.feed_data(b"answer\n")
    reader.feed_eof()
    proc = Mock(stdin=Mock(), stdout=reader, wait=AsyncMock(return_value=0), returncode=0)
    launch = AsyncMock(return_value=proc)
    monkeypatch.setattr(asyncio, "create_subprocess_exec", launch)
    monkeypatch.setenv("SENSITIVE_APPLICATION_SETTING", "private")
    payload = "A private business plan"
    assert await models.complete("codex", None, "Codex", "extract", payload) == "answer"
    args, kwargs = launch.call_args
    assert args[:2] == ("codex", "exec")
    assert {"--ignore-user-config", "--ephemeral", "read-only", "shell_tool"} <= set(args)
    assert args[-1] == "-"
    assert payload not in " ".join(args)
    assert "SENSITIVE_APPLICATION_SETTING" not in kwargs["env"]
    assert not Path(kwargs["cwd"]).exists()
    assert payload in proc.stdin.write.call_args.args[0].decode()
    proc.stdin.close.assert_called_once()


@pytest.mark.parametrize("timed_out", [True, False])
async def test_codex_cleanup(monkeypatch: pytest.MonkeyPatch, timed_out: bool) -> None:
    reader = asyncio.StreamReader()
    if timed_out:
        monkeypatch.setattr(models, "_COMPLETION_SECONDS", 0.005)
    else:
        reader.feed_data(b"x" * (models._MAX_OUTPUT + 1))
    proc = Mock(stdin=Mock(), stdout=reader, returncode=None, communicate=AsyncMock())
    monkeypatch.setattr(asyncio, "create_subprocess_exec", AsyncMock(return_value=proc))
    with pytest.raises(models.ModelError, match="timed out" if timed_out else "too long"):
        await models.complete("codex", None, "Codex", "extract", "data")
    proc.kill.assert_called_once()
    proc.communicate.assert_awaited_once()
