"""Tests for provider resolution and adapter logic."""

import pytest

from evalkit.providers import (
    AnthropicProvider,
    OllamaProvider,
    OpenAIProvider,
    resolve_provider,
)


class TestResolveProvider:
    def test_known_openai_models(self):
        for model in ("gpt-4o", "gpt-4o-mini", "gpt-4-turbo", "gpt-3.5-turbo"):
            assert isinstance(resolve_provider(model), OpenAIProvider)

    def test_known_anthropic_models(self):
        for model in (
            "claude-3-opus-20240229",
            "claude-sonnet-4-20250514",
            "claude-3-5-haiku-20241022",
        ):
            assert isinstance(resolve_provider(model), AnthropicProvider)

    def test_prefix_openai(self):
        assert isinstance(resolve_provider("gpt-4-20240101"), OpenAIProvider)

    def test_prefix_anthropic(self):
        assert isinstance(resolve_provider("claude-4-future"), AnthropicProvider)

    def test_prefix_o1_with_suffix(self):
        """o1-mini etc. should resolve to OpenAI, not Ollama."""
        assert isinstance(resolve_provider("o1-mini"), OpenAIProvider)

    def test_prefix_o3(self):
        assert isinstance(resolve_provider("o3-mini"), OpenAIProvider)

    def test_bare_o1_known_model(self):
        """'o1' is in the known mapping, should be OpenAI."""
        assert isinstance(resolve_provider("o1"), OpenAIProvider)

    def test_unknown_model_falls_to_ollama(self):
        assert isinstance(resolve_provider("llama3"), OllamaProvider)
        assert isinstance(resolve_provider("mixtral"), OllamaProvider)

    def test_prefix_matching_does_not_false_positive(self):
        """A model like 'omega-7b' should not match o1- or o3- prefixes."""
        assert isinstance(resolve_provider("omega-7b"), OllamaProvider)


class TestTokenUsage:
    def test_total(self):
        from evalkit.providers.base import TokenUsage

        usage = TokenUsage(prompt_tokens=100, completion_tokens=50)
        assert usage.total_tokens == 150

    def test_defaults(self):
        from evalkit.providers.base import TokenUsage

        usage = TokenUsage()
        assert usage.total_tokens == 0


class TestProviderResponse:
    def test_fields(self):
        from evalkit.providers.base import ProviderResponse, TokenUsage

        resp = ProviderResponse(
            text="hello",
            usage=TokenUsage(10, 20),
            latency_ms=100.0,
            model="gpt-4o",
            cost=0.01,
        )
        assert resp.text == "hello"
        assert resp.cost == 0.01
        assert resp.usage.total_tokens == 30
