from __future__ import annotations

import time
from typing import Any

import httpx


def post_json(
    client: httpx.Client,
    base_url: str,
    path: str,
    payload: dict[str, Any],
    *,
    model: str,
    timeout_seconds: float,
    error_cls: type[Exception],
) -> tuple[dict[str, Any], float]:
    """POST ``payload`` to Ollama and return (json body, latency in ms).

    Every failure is raised as ``error_cls`` so provider exceptions never escape.
    """
    return _request_json(
        client, "POST", base_url, path, payload,
        model=model, timeout_seconds=timeout_seconds, error_cls=error_cls,
    )


def get_json(
    client: httpx.Client,
    base_url: str,
    path: str,
    *,
    timeout_seconds: float,
    error_cls: type[Exception],
) -> tuple[dict[str, Any], float]:
    """GET ``path`` from Ollama and return (json body, latency in ms)."""
    return _request_json(
        client, "GET", base_url, path, None,
        model=None, timeout_seconds=timeout_seconds, error_cls=error_cls,
    )


def _request_json(
    client: httpx.Client,
    method: str,
    base_url: str,
    path: str,
    payload: dict[str, Any] | None,
    *,
    model: str | None,
    timeout_seconds: float,
    error_cls: type[Exception],
) -> tuple[dict[str, Any], float]:
    url = f"{base_url}{path}"
    start = time.perf_counter()
    try:
        response = client.request(method, url, json=payload)
    except httpx.TimeoutException as exc:
        raise error_cls(
            f"request to {base_url} timed out after {timeout_seconds}s; "
            "raise ollama.timeout_seconds in config.yaml"
        ) from exc
    except httpx.HTTPError as exc:
        raise error_cls(
            f"cannot reach Ollama at {base_url}: {exc}. Is `ollama serve` running?"
        ) from exc
    latency_ms = (time.perf_counter() - start) * 1000

    if response.status_code == 404 and model is not None:
        raise error_cls(f"model '{model}' not found; run `ollama pull {model}`")
    if not response.is_success:
        raise error_cls(f"Ollama returned HTTP {response.status_code}: {response.text[:200]}")

    try:
        body = response.json()
    except ValueError as exc:
        raise error_cls("malformed response from Ollama: body is not JSON") from exc
    if not isinstance(body, dict):
        raise error_cls("malformed response from Ollama: body is not a JSON object")
    return body, latency_ms
