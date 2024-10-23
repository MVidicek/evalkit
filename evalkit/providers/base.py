"""Abstract base class for LLM providers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class TokenUsage:
    """Token usage statistics from an LLM call."""

    prompt_tokens: int = 0
    completion_tokens: int = 0

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens


@dataclass
class ProviderResponse:
    """Response from an LLM provider."""

    text: str
    usage: TokenUsage
    latency_ms: float
    model: str = ""
    cost: float = 0.0


class Provider(ABC):
    """Base class for LLM provider adapters.

    Each provider wraps a specific LLM API and exposes a uniform
    ``complete`` method that returns a ``ProviderResponse``.
    """

    name: str = "base"

    @abstractmethod
    async def complete(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        **kwargs,
    ) -> ProviderResponse:
        """Send a chat completion request to the LLM.

        Args:
            messages: List of message dicts with 'role' and 'content' keys.
            model: Model name override (provider-specific).
            **kwargs: Additional provider-specific parameters.

        Returns:
            A ProviderResponse with the generated text, usage stats, and latency.
        """
        ...
