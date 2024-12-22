"""Pytest plugin for EvalKit — provides fixtures and better assertion output."""

from __future__ import annotations

import pytest

from evalkit.evaluate import EvalRunner
from evalkit.results import EvalResult


def pytest_configure(config: pytest.Config) -> None:
    """Register custom markers."""
    config.addinivalue_line(
        "markers",
        "eval: mark a test as an LLM evaluation test",
    )


@pytest.fixture
def evalkit() -> EvalRunner:
    """Provide a configured EvalRunner instance for tests.

    Usage::

        @pytest.mark.asyncio
        async def test_my_prompt(evalkit):
            result = await evalkit.run(
                prompt=my_prompt,
                dataset="tests/data.csv",
                scorers=["exact_match"],
                models=["gpt-4o"],
            )
            assert result.avg_score > 0.85
    """
    return EvalRunner(max_concurrent=3, cache=True)


@pytest.fixture
def eval_runner() -> EvalRunner:
    """Alias for the evalkit fixture."""
    return EvalRunner(max_concurrent=3, cache=True)


def pytest_assertrepr_compare(
    op: str,
    left: object,
    right: object,
) -> list[str] | None:
    """Provide detailed assertion failure messages for EvalResult comparisons.

    When a test does ``assert result.avg_score > 0.85``, this hook produces
    a readable breakdown on failure.
    """
    if isinstance(left, float) and isinstance(right, float):
        # We can't distinguish EvalResult scores from other floats here,
        # but we can provide a nicer message for comparison failures
        if op in (">", ">=", "<", "<="):
            return [
                f"Score comparison failed: {left:.4f} {op} {right:.4f}",
                f"  Actual: {left:.4f}",
                f"  Expected: {op} {right:.4f}",
                f"  Delta: {left - right:+.4f}",
            ]
    return None
