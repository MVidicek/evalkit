"""Exact match scorer — case-insensitive string equality."""

from __future__ import annotations

from typing import Any

from evalkit.results import ScorerResult
from evalkit.scorers.base import Scorer


class ExactMatchScorer(Scorer):
    """Scores 1.0 if the output exactly matches the expected value (case-insensitive).

    Leading/trailing whitespace is stripped before comparison.
    """

    name = "exact_match"

    def __init__(self, case_sensitive: bool = False, strip: bool = True) -> None:
        self.case_sensitive = case_sensitive
        self.strip = strip

    async def score(
        self,
        output: str,
        expected: str | None,
        input: dict[str, Any],
    ) -> ScorerResult:
        if expected is None:
            return ScorerResult(
                score=0.0,
                reasoning="No expected value provided for exact match comparison",
                scorer_name=self.name,
            )

        out = output.strip() if self.strip else output
        exp = expected.strip() if self.strip else expected

        if not self.case_sensitive:
            out = out.lower()
            exp = exp.lower()

        matched = out == exp
        return ScorerResult(
            score=1.0 if matched else 0.0,
            reasoning=f"Output {'matches' if matched else 'does not match'} expected value",
            scorer_name=self.name,
        )
