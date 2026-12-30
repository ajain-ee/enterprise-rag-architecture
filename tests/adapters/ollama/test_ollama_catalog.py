from __future__ import annotations

import httpx
import pytest

from rag.adapters.ollama import OllamaModelCatalog
from rag.ports import CatalogError

BASE = "http://localhost:11434"


def _catalog(transport: httpx.MockTransport) -> OllamaModelCatalog:
    return OllamaModelCatalog(httpx.Client(transport=transport), BASE, 30)


def test_lists_models() -> None:
    seen: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["method"] = request.method
        return httpx.Response(200, json={"models": [{"name": "a:latest"}, {"name": "b:4b"}]})

    assert _catalog(httpx.MockTransport(handler)).list_models() == ["a:latest", "b:4b"]
    assert seen == {"url": f"{BASE}/api/tags", "method": "GET"}


def test_connection_refused() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused")

    with pytest.raises(CatalogError, match="localhost:11434"):
        _catalog(httpx.MockTransport(handler)).list_models()


def test_timeout() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow")

    with pytest.raises(CatalogError, match="timed out"):
        _catalog(httpx.MockTransport(handler)).list_models()


def test_server_error() -> None:
    transport = httpx.MockTransport(lambda r: httpx.Response(500, text="boom"))
    with pytest.raises(CatalogError, match="500"):
        _catalog(transport).list_models()


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(200, text="nope"),
        httpx.Response(200, json={"other": []}),
        httpx.Response(200, json={"models": [{"id": "x"}]}),
    ],
)
def test_malformed(response: httpx.Response) -> None:
    with pytest.raises(CatalogError, match="malformed"):
        _catalog(httpx.MockTransport(lambda r: response)).list_models()
