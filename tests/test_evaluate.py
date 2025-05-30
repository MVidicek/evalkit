"""Tests for the core evaluation engine."""

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from evalkit.dataset import Dataset, Example
from evalkit.evaluate import EvalRunner, evaluate
from evalkit.prompt import PromptTemplate, prompt
from evalkit.providers.base import Provider, ProviderResponse, TokenUsage
from evalkit.results import ScorerResult


class FakeProvider(Provider):
    """Deterministic provider for tests — returns the input back."""

    name = "fake"

    def __init__(self, response_text: str = "positive"):
        self._response_text = response_text

    async def complete(self, messages, model=None, **kwargs):
        return ProviderResponse(
            text=self._response_text,
            usage=TokenUsage(prompt_tokens=10, completion_tokens=5),
            latency_ms=50.0,
            model=model or "fake",
            cost=0.001,
        )


@prompt(name="test_classify", version="1.0")
def classify(text: str) -> str:
    return f"Classify: {text}"


@pytest.fixture
def dataset():
    return Dataset(
        examples=[
            Example(input={"text": "I love it"}, expected="positive"),
            Example(input={"text": "I hate it"}, expected="negative"),
            Example(input={"text": "It arrived"}, expected="neutral"),
        ]
    )


class TestEvalRunner:
    @pytest.mark.asyncio
    async def test_basic_run(self, dataset):
        runner = EvalRunner(
            cache=False,
            providers={"fake-model": FakeProvider("positive")},
        )
        result = await runner.run(
            prompt=classify,
            dataset=dataset,
            scorers=["exact_match"],
            models=["fake-model"],
        )

        assert result.prompt_name == "test_classify"
        assert result.prompt_version == "1.0"
        assert len(result.examples) == 3
        assert result.models == ["fake-model"]
        assert result.run_id  # non-empty

    @pytest.mark.asyncio
    async def test_cost_accumulation(self, dataset):
        runner = EvalRunner(
            cache=False,
            providers={"m": FakeProvider()},
        )
        result = await runner.run(
            prompt=classify,
            dataset=dataset,
            scorers=["exact_match"],
            models=["m"],
        )
        # Each example costs 0.001
        assert result.total_cost == pytest.approx(0.003)
        for ex in result.examples:
            assert ex.cost == pytest.approx(0.001)

    @pytest.mark.asyncio
    async def test_multi_model(self, dataset):
        runner = EvalRunner(
            cache=False,
            providers={
                "m1": FakeProvider("positive"),
                "m2": FakeProvider("negative"),
            },
        )
        result = await runner.run(
            prompt=classify,
            dataset=dataset,
            scorers=["exact_match"],
            models=["m1", "m2"],
        )
        assert set(result.models) == {"m1", "m2"}
        for ex in result.examples:
            assert "m1" in ex.outputs
            assert "m2" in ex.outputs
            assert ex.cost == pytest.approx(0.002)

    @pytest.mark.asyncio
    async def test_default_models(self):
        """When models is None, defaults to ['gpt-4o']."""
        runner = EvalRunner(cache=False, providers={"gpt-4o": FakeProvider()})
        ds = Dataset(examples=[Example(input={"text": "hi"}, expected="positive")])
        result = await runner.run(
            prompt=classify,
            dataset=ds,
            scorers=["exact_match"],
            models=None,
        )
        assert result.models == ["gpt-4o"]

    @pytest.mark.asyncio
    async def test_callable_prompt(self, dataset):
        def my_prompt(text: str) -> str:
            return f"Classify: {text}"

        runner = EvalRunner(cache=False, providers={"m": FakeProvider()})
        result = await runner.run(
            prompt=my_prompt,
            dataset=dataset,
            scorers=["exact_match"],
            models=["m"],
        )
        assert result.prompt_name == "callable"
        assert len(result.examples) == 3

    @pytest.mark.asyncio
    async def test_dataset_from_path(self, tmp_path):
        csv = tmp_path / "data.csv"
        csv.write_text("text,expected\nhello,positive\n")

        runner = EvalRunner(cache=False, providers={"m": FakeProvider("positive")})
        result = await runner.run(
            prompt=classify,
            dataset=str(csv),
            scorers=["exact_match"],
            models=["m"],
        )
        assert len(result.examples) == 1
        assert result.avg_score == 1.0

    @pytest.mark.asyncio
    async def test_multiple_scorers(self, dataset):
        runner = EvalRunner(cache=False, providers={"m": FakeProvider("positive")})
        result = await runner.run(
            prompt=classify,
            dataset=dataset,
            scorers=["exact_match", "regex"],
            models=["m"],
        )
        assert "exact_match" in result.scorer_names
        assert "regex" in result.scorer_names


class TestEvaluateFunction:
    @pytest.mark.asyncio
    async def test_evaluate_shorthand(self, dataset):
        """The top-level evaluate() creates a runner internally."""
        with patch("evalkit.evaluate.EvalRunner.run", new_callable=AsyncMock) as mock_run:
            mock_run.return_value = MagicMock(avg_score=0.9)
            result = await evaluate(
                prompt=classify,
                dataset=dataset,
                scorers=["exact_match"],
                models=["gpt-4o"],
                cache=False,
            )
            mock_run.assert_called_once()
            assert result.avg_score == 0.9
