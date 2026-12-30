from __future__ import annotations

import httpx
import pytest

from rag.adapters.ollama import OllamaLLMClient
from rag.config import AppSettings
from rag.ports import LLMError

BASE = "http://localhost:11434"


def _client(handler: httpx.MockTransport) -> OllamaLLMClient:
    return OllamaLLMClient(httpx.Client(transport=handler), BASE, "test-model", 30)


def test_success_with_tokens() -> None:
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["body"] = request.read()
        return httpx.Response(
            200, json={"response": "hi", "prompt_eval_count": 5, "eval_count": 7}
        )

    result = _client(httpx.MockTransport(handler)).generate("hello")
    assert result.text == "hi"
    assert result.model == "test-model"
    assert result.latency_ms >= 0
    assert (result.prompt_tokens, result.completion_tokens) == (5, 7)
    assert seen["url"] == f"{BASE}/api/generate"
    assert b'"stream":false' in seen["body"]  # type: ignore[operator]
    assert b'"think":false' in seen["body"]  # type: ignore[operator]


def test_success_without_tokens() -> None:
    transport = httpx.MockTransport(lambda r: httpx.Response(200, json={"response": "hi"}))
    result = _client(transport).generate("hello")
    assert result.prompt_tokens is None
    assert result.completion_tokens is None


def test_connection_refused() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused")

    with pytest.raises(LLMError, match="localhost:11434"):
        _client(httpx.MockTransport(handler)).generate("x")


def test_timeout() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow")

    with pytest.raises(LLMError, match="timed out"):
        _client(httpx.MockTransport(handler)).generate("x")


def test_model_not_pulled() -> None:
    transport = httpx.MockTransport(lambda r: httpx.Response(404, json={"error": "nope"}))
    with pytest.raises(LLMError, match="ollama pull test-model"):
        _client(transport).generate("x")


def test_server_error() -> None:
    transport = httpx.MockTransport(lambda r: httpx.Response(500, text="boom"))
    with pytest.raises(LLMError, match="500"):
        _client(transport).generate("x")


@pytest.mark.parametrize(
    "response",
    [httpx.Response(200, text="not json"), httpx.Response(200, json={"other": 1})],
)
def test_malformed_response(response: httpx.Response) -> None:
    with pytest.raises(LLMError, match="malformed"):
        _client(httpx.MockTransport(lambda r: response)).generate("x")


def test_from_settings() -> None:
    settings = AppSettings.model_validate(
        {
            "ollama": {"base_url": "http://example:1234", "timeout_seconds": 5},
            "llm": {"model": "m"},
            "embedder": {"model": "e"},
        }
    )
    client = OllamaLLMClient.from_settings(settings)
    assert client._base_url == "http://example:1234"
    assert client._model == "m"


def test_think_flag_is_sent_when_enabled() -> None:
    seen: dict[str, bytes] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["body"] = request.read()
        return httpx.Response(200, json={"response": "hi"})

    client = OllamaLLMClient(httpx.Client(transport=httpx.MockTransport(handler)), BASE, "m", 30, think=True)
    client.generate("x")
    assert b'"think":true' in seen["body"]
