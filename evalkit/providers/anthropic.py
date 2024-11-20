"""Anthropic provider adapter (Claude models)."""

from __future__ import annotations

import time
from typing import Any

from evalkit.providers.base import Provider, ProviderResponse, TokenUsage

_PRICING: dict[str, tuple[float, float]] = {
    "claude-3-opus-20240229": (15.00, 75.00),
    "claude-3-sonnet-20240229": (3.00, 15.00),
    "claude-3-haiku-20240307": (0.25, 1.25),
    "claude-sonnet-4-20250514": (3.00, 15.00),
    "claude-3-5-sonnet-20241022": (3.00, 15.00),
    "claude-3-5-haiku-20241022": (0.80, 4.00),
}


class AnthropicProvider(Provider):
    """Adapter for the Anthropic Messages API.

    Requires the ``anthropic`` package and an ``ANTHROPIC_API_KEY`` environment variable.
    """

    name = "anthropic"

    def __init__(
        self,
        default_model: str = "claude-sonnet-4-20250514",
        max_tokens: int = 1024,
        **client_kwargs: Any,
    ) -> None:
        self.default_model = default_model
        self.max_tokens = max_tokens
        self._client_kwargs = client_kwargs
        self._client = None

    def _get_client(self):
        if self._client is None:
            try:
                import anthropic
            except ImportError:
                raise ImportError(
                    "The 'anthropic' package is required for AnthropicProvider. "
                    "Install it with: pip install evalkit[anthropic]"
                )
            self._client = anthropic.AsyncAnthropic(**self._client_kwargs)
        return self._client

    async def complete(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        **kwargs,
    ) -> ProviderResponse:
        client = self._get_client()
        model = model or self.default_model

        # Extract system message if present
        system_msg = None
        chat_messages = []
        for msg in messages:
            if msg["role"] == "system":
                system_msg = msg["content"]
            else:
                chat_messages.append(msg)

        # Ensure at least one user message
        if not chat_messages:
            chat_messages = [{"role": "user", "content": ""}]

        api_kwargs: dict[str, Any] = {
            "model": model,
            "max_tokens": kwargs.pop("max_tokens", self.max_tokens),
            "messages": chat_messages,
            **kwargs,
        }
        if system_msg:
            api_kwargs["system"] = system_msg

        start = time.perf_counter()
        response = await client.messages.create(**api_kwargs)
        latency_ms = (time.perf_counter() - start) * 1000

        text = ""
        for block in response.content:
            if hasattr(block, "text"):
                text += block.text

        usage = TokenUsage(
            prompt_tokens=response.usage.input_tokens,
            completion_tokens=response.usage.output_tokens,
        )

        cost = self._estimate_cost(model, usage)

        return ProviderResponse(
            text=text,
            usage=usage,
            latency_ms=latency_ms,
            model=model,
            cost=cost,
        )

    @staticmethod
    def _estimate_cost(model: str, usage: TokenUsage) -> float:
        pricing = _PRICING.get(model)
        if pricing is None:
            return 0.0
        input_cost_per_m, output_cost_per_m = pricing
        cost = (
            (usage.prompt_tokens / 1_000_000) * input_cost_per_m
            + (usage.completion_tokens / 1_000_000) * output_cost_per_m
        )
        return round(cost, 6)
