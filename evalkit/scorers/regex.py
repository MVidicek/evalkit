"""Regex pattern scorer — check if output matches a regular expression."""

from __future__ import annotations

import re
from typing import Any

from evalkit.results import ScorerResult
from evalkit.scorers.base import Scorer


class RegexScorer(Scorer):
    """Scores 1.0 if the output matches the given regex pattern.

    The pattern can come from:
    - The ``pattern`` constructor argument (static pattern), or
    - The ``expected`` field of each example (dynamic per-example pattern).

    When ``fullmatch=True``, the entire output must match. Otherwise a
    partial ``search`` is performed.
    """

    name = "regex"

    def __init__(
        self,
        pattern: str | None = None,
        fullmatch: bool = False,
        flags: int = re.IGNORECASE,
    ) -> None:
        self.pattern = pattern
        self.fullmatch = fullmatch
        self.flags = flags

    async def score(
        self,
        output: str,
        expected: str | None,
        input: dict[str, Any],
    ) -> ScorerResult:
        pattern = self.pattern or expected
        if pattern is None:
            return ScorerResult(
                score=0.0,
                reasoning="No regex pattern provided (set pattern in constructor or expected field)",
                scorer_name=self.name,
            )

        try:
            compiled = re.compile(pattern, self.flags)
        except re.error as exc:
            return ScorerResult(
                score=0.0,
                reasoning=f"Invalid regex pattern: {exc}",
                scorer_name=self.name,
            )

        if self.fullmatch:
            matched = compiled.fullmatch(output.strip()) is not None
        else:
            matched = compiled.search(output.strip()) is not None

        return ScorerResult(
            score=1.0 if matched else 0.0,
            reasoning=f"Pattern {'matched' if matched else 'did not match'}: {pattern}",
            scorer_name=self.name,
        )
