"""OpenAI provider adapter (GPT-4o, GPT-4o-mini, etc.)."""

from __future__ import annotations

import time
from typing import Any

from evalkit.providers.base import Provider, ProviderResponse, TokenUsage

# Approximate cost per 1M tokens (input/output) for common models
_PRICING: dict[str, tuple[float, float]] = {
    "gpt-4o": (2.50, 10.00),
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4-turbo": (10.00, 30.00),
    "gpt-3.5-turbo": (0.50, 1.50),
    "o1": (15.00, 60.00),
    "o1-mini": (3.00, 12.00),
    "o3-mini": (1.10, 4.40),
}


class OpenAIProvider(Provider):
    """Adapter for the OpenAI Chat Completions API.

    Requires the ``openai`` package and an ``OPENAI_API_KEY`` environment variable.
    """

    name = "openai"

    def __init__(self, default_model: str = "gpt-4o", **client_kwargs: Any) -> None:
        self.default_model = default_model
        self._client_kwargs = client_kwargs
        self._client = None

    def _get_client(self):
        if self._client is None:
            try:
                import openai
            except ImportError:
                raise ImportError(
                    "The 'openai' package is required for OpenAIProvider. "
                    "Install it with: pip install evalkit[openai]"
                )
            self._client = openai.AsyncOpenAI(**self._client_kwargs)
        return self._client

    async def complete(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        **kwargs,
    ) -> ProviderResponse:
        client = self._get_client()
        model = model or self.default_model

        start = time.perf_counter()
        response = await client.chat.completions.create(
            model=model,
            messages=messages,
            **kwargs,
        )
        latency_ms = (time.perf_counter() - start) * 1000

        choice = response.choices[0]
        text = choice.message.content or ""

        usage = TokenUsage()
        if response.usage:
            usage = TokenUsage(
                prompt_tokens=response.usage.prompt_tokens,
                completion_tokens=response.usage.completion_tokens,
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
        """Estimate the cost of a completion based on token usage."""
        pricing = _PRICING.get(model)
        if pricing is None:
            return 0.0
        input_cost_per_m, output_cost_per_m = pricing
        cost = (
            (usage.prompt_tokens / 1_000_000) * input_cost_per_m
            + (usage.completion_tokens / 1_000_000) * output_cost_per_m
        )
        return round(cost, 6)
