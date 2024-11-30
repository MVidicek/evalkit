"""Custom scorer — wraps a user-provided scoring function."""

from __future__ import annotations

import asyncio
import inspect
from typing import Any, Callable

from evalkit.results import ScorerResult
from evalkit.scorers.base import Scorer


class CustomScorer(Scorer):
    """Wraps a user-provided callable as a Scorer.

    The callable should have the signature::

        def my_scorer(output: str, expected: str | None, input: dict) -> float

    It should return a float in [0, 1]. Async callables are also supported.
    """

    def __init__(
        self,
        fn: Callable[..., float | ScorerResult],
        name: str | None = None,
    ) -> None:
        self.name = name or getattr(fn, "__name__", "custom")
        self._fn = fn
        self._is_async = inspect.iscoroutinefunction(fn)

    async def score(
        self,
        output: str,
        expected: str | None,
        input: dict[str, Any],
    ) -> ScorerResult:
        try:
            if self._is_async:
                result = await self._fn(output, expected, input)
            else:
                result = await asyncio.to_thread(self._fn, output, expected, input)
        except Exception as exc:
            return ScorerResult(
                score=0.0,
                reasoning=f"Custom scorer raised an exception: {exc}",
                scorer_name=self.name,
            )

        if isinstance(result, ScorerResult):
            result.scorer_name = self.name
            return result

        return ScorerResult(
            score=float(result),
            reasoning=None,
            scorer_name=self.name,
        )
