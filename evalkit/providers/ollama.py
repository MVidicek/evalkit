"""Ollama provider adapter for local models."""

from __future__ import annotations

import time
from typing import Any

from evalkit.providers.base import Provider, ProviderResponse, TokenUsage


class OllamaProvider(Provider):
    """Adapter for the Ollama local inference server.

    Connects to a running Ollama instance via its HTTP API. Supports any
    model that Ollama has pulled locally (llama3, mistral, codellama, etc.).
    """

    name = "ollama"

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        default_model: str = "llama3",
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.default_model = default_model
        self._client = None

    async def _get_client(self):
        """Lazily create and reuse the HTTP client."""
        if self._client is None:
            import httpx
            self._client = httpx.AsyncClient(timeout=120.0)
        return self._client

    async def complete(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        **kwargs,
    ) -> ProviderResponse:
        model = model or self.default_model
        url = f"{self.base_url}/api/chat"

        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "stream": False,
            **kwargs,
        }

        start = time.perf_counter()
        client = await self._get_client()
        response = await client.post(url, json=payload)
        response.raise_for_status()
        latency_ms = (time.perf_counter() - start) * 1000

        data = response.json()
        text = data.get("message", {}).get("content", "")

        prompt_tokens = data.get("prompt_eval_count", 0)
        completion_tokens = data.get("eval_count", 0)

        return ProviderResponse(
            text=text,
            usage=TokenUsage(
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
            ),
            latency_ms=latency_ms,
            model=model,
            cost=0.0,  # Local models have no API cost
        )
