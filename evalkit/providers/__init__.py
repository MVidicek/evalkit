"""LLM provider adapters."""

from evalkit.providers.base import Provider, ProviderResponse, TokenUsage
from evalkit.providers.openai import OpenAIProvider
from evalkit.providers.anthropic import AnthropicProvider
from evalkit.providers.ollama import OllamaProvider

# Model name -> provider class mapping
MODEL_PROVIDERS: dict[str, type[Provider]] = {}

# OpenAI models
for _m in ("gpt-4o", "gpt-4o-mini", "gpt-4-turbo", "gpt-3.5-turbo", "o1", "o1-mini", "o3-mini"):
    MODEL_PROVIDERS[_m] = OpenAIProvider

# Anthropic models
for _m in (
    "claude-3-opus-20240229",
    "claude-3-sonnet-20240229",
    "claude-3-haiku-20240307",
    "claude-sonnet-4-20250514",
    "claude-3-5-sonnet-20241022",
    "claude-3-5-haiku-20241022",
):
    MODEL_PROVIDERS[_m] = AnthropicProvider


def resolve_provider(model: str) -> Provider:
    """Create a provider instance for the given model name.

    Looks up the model in the known mapping. If not found, tries prefix-based
    matching. Falls back to Ollama for unknown models (assumed local).
    """
    provider_cls = MODEL_PROVIDERS.get(model)
    if provider_cls is not None:
        return provider_cls()

    # Prefix-based matching
    if model.startswith("gpt-") or model.startswith("o1-") or model.startswith("o3-"):
        return OpenAIProvider()
    if model.startswith("claude-"):
        return AnthropicProvider()

    # Default to Ollama for unknown models (assumed local)
    return OllamaProvider()


__all__ = [
    "Provider",
    "ProviderResponse",
    "TokenUsage",
    "OpenAIProvider",
    "AnthropicProvider",
    "OllamaProvider",
    "resolve_provider",
]
