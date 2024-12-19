"""CI/CD helpers — regression detection and exit code management."""

from __future__ import annotations

import sys
from typing import TextIO

from evalkit.results import EvalComparison, EvalResult


class RegressionError(Exception):
    """Raised when an evaluation shows a score regression beyond the threshold."""

    def __init__(self, message: str, comparison: EvalComparison) -> None:
        super().__init__(message)
        self.comparison = comparison


def assert_no_regression(
    current: EvalResult,
    baseline: EvalResult,
    threshold: float = 0.05,
) -> EvalComparison:
    """Assert that the current run hasn't regressed beyond the threshold.

    Args:
        current: The evaluation result from the current run.
        baseline: The baseline evaluation result to compare against.
        threshold: Maximum allowed drop in average score (default 5%).

    Returns:
        An EvalComparison object if the assertion passes.

    Raises:
        RegressionError: If the score dropped by more than the threshold.
    """
    comparison = current.compare(baseline)
    if comparison.score_delta < -threshold:
        raise RegressionError(
            f"Regression detected: score dropped by {abs(comparison.score_delta):.3f} "
            f"(threshold: {threshold:.3f})\n{comparison.summary()}",
            comparison=comparison,
        )
    return comparison


def assert_min_score(
    result: EvalResult,
    min_score: float = 0.8,
) -> None:
    """Assert that the average score meets a minimum threshold.

    Args:
        result: The evaluation result to check.
        min_score: Minimum required average score.

    Raises:
        AssertionError: If the average score is below the threshold.
    """
    if result.avg_score < min_score:
        raise AssertionError(
            f"Average score {result.avg_score:.3f} is below minimum {min_score:.3f}\n"
            f"{result.summary()}"
        )


def exit_on_regression(
    current: EvalResult,
    baseline: EvalResult,
    threshold: float = 0.05,
    output: TextIO = sys.stderr,
) -> int:
    """Check for regression and return an appropriate exit code.

    Returns 0 if no regression, 1 if regression detected.
    Prints a summary to the given output stream.
    """
    try:
        comparison = assert_no_regression(current, baseline, threshold)
        output.write(f"PASS: {comparison.summary()}\n")
        return 0
    except RegressionError as exc:
        output.write(f"FAIL: {exc}\n")
        return 1


def exit_on_min_score(
    result: EvalResult,
    min_score: float = 0.8,
    output: TextIO = sys.stderr,
) -> int:
    """Check minimum score and return an appropriate exit code."""
    try:
        assert_min_score(result, min_score)
        output.write(f"PASS: avg_score={result.avg_score:.3f} >= {min_score:.3f}\n")
        return 0
    except AssertionError as exc:
        output.write(f"FAIL: {exc}\n")
        return 1
