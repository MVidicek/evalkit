"""Evaluation result containers and comparison logic."""

from __future__ import annotations

import json
import statistics
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class ScorerResult:
    """The output of a single scorer for a single example."""

    score: float
    reasoning: str | None = None
    scorer_name: str = ""

    def __post_init__(self) -> None:
        self.score = max(0.0, min(1.0, float(self.score)))


@dataclass
class ExampleResult:
    """Full result for one example across all models and scorers."""

    input: dict[str, Any]
    expected: str | None
    outputs: dict[str, str]  # model_name -> generated text
    scores: dict[str, dict[str, ScorerResult]]  # model_name -> {scorer_name: ScorerResult}
    latencies_ms: dict[str, float] = field(default_factory=dict)  # model_name -> ms
    cost: float = 0.0

    @property
    def avg_score(self) -> float:
        """Average score across all models and scorers for this example."""
        all_scores: list[float] = []
        for model_scores in self.scores.values():
            for sr in model_scores.values():
                all_scores.append(sr.score)
        return statistics.mean(all_scores) if all_scores else 0.0


@dataclass
class EvalResult:
    """Aggregated results from an evaluation run."""

    prompt_name: str
    prompt_version: str
    models: list[str]
    scorer_names: list[str]
    examples: list[ExampleResult]
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    duration_ms: float = 0.0
    total_cost: float = 0.0
    run_id: str = ""

    # ------------------------------------------------------------------
    # Aggregate properties
    # ------------------------------------------------------------------

    @property
    def all_scores(self) -> list[float]:
        """Flat list of every individual score."""
        scores: list[float] = []
        for ex in self.examples:
            for model_scores in ex.scores.values():
                for sr in model_scores.values():
                    scores.append(sr.score)
        return scores

    @property
    def avg_score(self) -> float:
        s = self.all_scores
        return statistics.mean(s) if s else 0.0

    @property
    def min_score(self) -> float:
        s = self.all_scores
        return min(s) if s else 0.0

    @property
    def max_score(self) -> float:
        s = self.all_scores
        return max(s) if s else 0.0

    @property
    def median_score(self) -> float:
        s = self.all_scores
        return statistics.median(s) if s else 0.0

    def pass_rate(self, threshold: float = 0.5) -> float:
        """Fraction of individual scores at or above the threshold."""
        s = self.all_scores
        if not s:
            return 0.0
        return sum(1 for x in s if x >= threshold) / len(s)

    # ------------------------------------------------------------------
    # Per-model aggregates
    # ------------------------------------------------------------------

    def avg_score_by_model(self) -> dict[str, float]:
        """Return average score per model."""
        model_scores: dict[str, list[float]] = {m: [] for m in self.models}
        for ex in self.examples:
            for model, scorer_results in ex.scores.items():
                for sr in scorer_results.values():
                    model_scores[model].append(sr.score)
        return {
            m: statistics.mean(scores) if scores else 0.0
            for m, scores in model_scores.items()
        }

    def avg_score_by_scorer(self) -> dict[str, float]:
        """Return average score per scorer."""
        scorer_scores: dict[str, list[float]] = {s: [] for s in self.scorer_names}
        for ex in self.examples:
            for model_scores in ex.scores.values():
                for scorer_name, sr in model_scores.items():
                    scorer_scores.setdefault(scorer_name, []).append(sr.score)
        return {
            s: statistics.mean(scores) if scores else 0.0
            for s, scores in scorer_scores.items()
        }

    # ------------------------------------------------------------------
    # Comparison
    # ------------------------------------------------------------------

    def compare(self, other: EvalResult) -> EvalComparison:
        """Compare this result against another (e.g., a baseline)."""
        return EvalComparison(baseline=other, current=self)

    # ------------------------------------------------------------------
    # Serialization
    # ------------------------------------------------------------------

    def summary(self) -> str:
        """Return a human-readable text summary of the evaluation."""
        lines = [
            f"EvalResult: {self.prompt_name} v{self.prompt_version}",
            f"  Models: {', '.join(self.models)}",
            f"  Scorers: {', '.join(self.scorer_names)}",
            f"  Examples: {len(self.examples)}",
            f"  Avg Score: {self.avg_score:.3f}",
            f"  Min/Max: {self.min_score:.3f} / {self.max_score:.3f}",
            f"  Pass Rate (>0.5): {self.pass_rate(0.5):.1%}",
        ]
        by_model = self.avg_score_by_model()
        if len(by_model) > 1:
            lines.append("  Per-model:")
            for model, score in by_model.items():
                lines.append(f"    {model}: {score:.3f}")
        if self.duration_ms:
            lines.append(f"  Duration: {self.duration_ms:.0f}ms")
        return "\n".join(lines)

    def to_json(self) -> str:
        """Serialize the result to a JSON string."""
        return json.dumps(self._to_dict(), indent=2, default=str)

    def _to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "prompt_name": self.prompt_name,
            "prompt_version": self.prompt_version,
            "models": self.models,
            "scorer_names": self.scorer_names,
            "avg_score": self.avg_score,
            "min_score": self.min_score,
            "max_score": self.max_score,
            "pass_rate": self.pass_rate(),
            "num_examples": len(self.examples),
            "duration_ms": self.duration_ms,
            "total_cost": self.total_cost,
            "created_at": self.created_at.isoformat(),
            "examples": [
                {
                    "input": ex.input,
                    "expected": ex.expected,
                    "outputs": ex.outputs,
                    "scores": {
                        model: {
                            sname: {"score": sr.score, "reasoning": sr.reasoning}
                            for sname, sr in sscores.items()
                        }
                        for model, sscores in ex.scores.items()
                    },
                    "latencies_ms": ex.latencies_ms,
                    "cost": ex.cost,
                }
                for ex in self.examples
            ],
        }

    def to_dataframe(self) -> Any:
        """Convert results to a pandas DataFrame (requires pandas)."""
        try:
            import pandas as pd
        except ImportError:
            raise ImportError("pandas is required for to_dataframe(). pip install pandas")

        rows: list[dict[str, Any]] = []
        for ex in self.examples:
            for model, scorer_results in ex.scores.items():
                for scorer_name, sr in scorer_results.items():
                    rows.append({
                        "input": json.dumps(ex.input),
                        "expected": ex.expected,
                        "model": model,
                        "output": ex.outputs.get(model, ""),
                        "scorer": scorer_name,
                        "score": sr.score,
                        "reasoning": sr.reasoning,
                        "latency_ms": ex.latencies_ms.get(model, 0),
                    })
        return pd.DataFrame(rows)


@dataclass
class EvalComparison:
    """Side-by-side comparison of a baseline and current evaluation run."""

    baseline: EvalResult
    current: EvalResult

    @property
    def score_delta(self) -> float:
        """Difference in average score (current - baseline). Positive = improvement."""
        return self.current.avg_score - self.baseline.avg_score

    @property
    def is_regression(self) -> bool:
        """True if the current run scored lower than the baseline."""
        return self.score_delta < 0

    @property
    def pct_change(self) -> float:
        """Percentage change in average score."""
        if self.baseline.avg_score == 0:
            return 0.0
        return (self.score_delta / self.baseline.avg_score) * 100

    def summary(self) -> str:
        direction = "improvement" if self.score_delta >= 0 else "REGRESSION"
        return (
            f"Comparison: {self.baseline.prompt_name}\n"
            f"  Baseline: v{self.baseline.prompt_version} — {self.baseline.avg_score:.3f}\n"
            f"  Current:  v{self.current.prompt_version} — {self.current.avg_score:.3f}\n"
            f"  Delta: {self.score_delta:+.3f} ({self.pct_change:+.1f}%) — {direction}"
        )
