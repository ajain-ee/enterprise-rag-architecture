from __future__ import annotations

import httpx
import pytest

from rag.adapters.ollama import OllamaEmbedder
from rag.config import AppSettings
from rag.ports import EmbedderError

BASE = "http://localhost:11434"


def _embedder(handler: httpx.MockTransport) -> OllamaEmbedder:
    return OllamaEmbedder(httpx.Client(transport=handler), BASE, "bge-test", 30)


def _ok(vectors: list[list[float]]) -> httpx.MockTransport:
    return httpx.MockTransport(
        lambda r: httpx.Response(200, json={"embeddings": vectors, "prompt_eval_count": 4})
    )


def test_single_text() -> None:
    result = _embedder(_ok([[0.1, 0.2, 0.3]])).embed(["hello"])
    assert result.vectors == [[0.1, 0.2, 0.3]]
    assert result.dimension == 3
    assert result.model == "bge-test"
    assert result.latency_ms >= 0
    assert result.prompt_tokens == 4


def test_batch_and_request_shape() -> None:
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["body"] = request.read()
        return httpx.Response(200, json={"embeddings": [[1.0, 2.0], [3.0, 4.0]]})

    result = _embedder(httpx.MockTransport(handler)).embed(["a", "b"])
    assert len(result.vectors) == 2
    assert result.prompt_tokens is None
    assert seen["url"] == f"{BASE}/api/embed"
    assert b'"input":["a","b"]' in seen["body"]  # type: ignore[operator]


def test_empty_input_rejected() -> None:
    with pytest.raises(EmbedderError, match="at least one"):
        _embedder(_ok([])).embed([])


def test_connection_refused() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused")

    with pytest.raises(EmbedderError, match="localhost:11434"):
        _embedder(httpx.MockTransport(handler)).embed(["x"])


def test_timeout() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow")

    with pytest.raises(EmbedderError, match="timed out"):
        _embedder(httpx.MockTransport(handler)).embed(["x"])


def test_model_not_pulled() -> None:
    transport = httpx.MockTransport(lambda r: httpx.Response(404, json={"error": "no"}))
    with pytest.raises(EmbedderError, match="ollama pull bge-test"):
        _embedder(transport).embed(["x"])


def test_vector_count_mismatch() -> None:
    with pytest.raises(EmbedderError, match="1 vectors for 2 texts"):
        _embedder(_ok([[1.0]])).embed(["a", "b"])


def test_vector_length_mismatch() -> None:
    with pytest.raises(EmbedderError, match="differing lengths"):
        _embedder(_ok([[1.0], [1.0, 2.0]])).embed(["a", "b"])


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(200, text="not json"),
        httpx.Response(200, json={"other": 1}),
        httpx.Response(200, json={"embeddings": "nope"}),
        httpx.Response(200, json={"embeddings": [[]]}),
    ],
)
def test_malformed_response(response: httpx.Response) -> None:
    with pytest.raises(EmbedderError, match="malformed"):
        _embedder(httpx.MockTransport(lambda r: response)).embed(["x"])


def test_from_settings() -> None:
    settings = AppSettings.model_validate(
        {
            "ollama": {"base_url": "http://example:1234", "timeout_seconds": 5},
            "llm": {"model": "m"},
            "embedder": {"model": "e"},
        }
    )
    embedder = OllamaEmbedder.from_settings(settings)
    assert embedder._base_url == "http://example:1234"
    assert embedder._model == "e"
