"""Tests for EvalResult and EvalComparison."""

import json

from evalkit.results import EvalComparison, EvalResult, ExampleResult, ScorerResult


def _make_result(scores: list[float], name: str = "test", version: str = "1.0") -> EvalResult:
    """Helper to build an EvalResult from a flat list of scores."""
    examples = []
    for i, s in enumerate(scores):
        examples.append(
            ExampleResult(
                input={"text": f"example_{i}"},
                expected=f"expected_{i}",
                outputs={"gpt-4o": f"output_{i}"},
                scores={
                    "gpt-4o": {
                        "exact_match": ScorerResult(score=s, scorer_name="exact_match")
                    }
                },
            )
        )
    return EvalResult(
        prompt_name=name,
        prompt_version=version,
        models=["gpt-4o"],
        scorer_names=["exact_match"],
        examples=examples,
    )


class TestScorerResult:
    def test_clamps_score(self):
        sr = ScorerResult(score=1.5)
        assert sr.score == 1.0

        sr2 = ScorerResult(score=-0.5)
        assert sr2.score == 0.0

    def test_normal_score(self):
        sr = ScorerResult(score=0.75, reasoning="good")
        assert sr.score == 0.75
        assert sr.reasoning == "good"


class TestExampleResult:
    def test_avg_score(self):
        ex = ExampleResult(
            input={"x": "1"},
            expected="a",
            outputs={"m1": "a", "m2": "b"},
            scores={
                "m1": {"s1": ScorerResult(score=1.0), "s2": ScorerResult(score=0.5)},
                "m2": {"s1": ScorerResult(score=0.0), "s2": ScorerResult(score=0.5)},
            },
        )
        assert ex.avg_score == 0.5


class TestEvalResult:
    def test_avg_score(self):
        result = _make_result([1.0, 0.0, 0.5])
        assert result.avg_score == 0.5

    def test_min_max_score(self):
        result = _make_result([0.2, 0.8, 0.5])
        assert result.min_score == 0.2
        assert result.max_score == 0.8

    def test_median_score(self):
        result = _make_result([0.2, 0.8, 0.5])
        assert result.median_score == 0.5

    def test_pass_rate(self):
        result = _make_result([1.0, 0.0, 1.0, 0.0])
        assert result.pass_rate(0.5) == 0.5
        assert result.pass_rate(0.0) == 1.0

    def test_empty_result(self):
        result = EvalResult(
            prompt_name="test",
            prompt_version="1.0",
            models=[],
            scorer_names=[],
            examples=[],
        )
        assert result.avg_score == 0.0
        assert result.pass_rate() == 0.0

    def test_avg_score_by_model(self):
        ex = ExampleResult(
            input={"x": "1"},
            expected="a",
            outputs={"m1": "a", "m2": "b"},
            scores={
                "m1": {"s1": ScorerResult(score=1.0)},
                "m2": {"s1": ScorerResult(score=0.0)},
            },
        )
        result = EvalResult(
            prompt_name="test",
            prompt_version="1.0",
            models=["m1", "m2"],
            scorer_names=["s1"],
            examples=[ex],
        )
        by_model = result.avg_score_by_model()
        assert by_model["m1"] == 1.0
        assert by_model["m2"] == 0.0

    def test_summary(self):
        result = _make_result([1.0, 0.5, 0.0])
        summary = result.summary()
        assert "test" in summary
        assert "0.500" in summary

    def test_to_json(self):
        result = _make_result([1.0, 0.5])
        json_str = result.to_json()
        data = json.loads(json_str)
        assert data["prompt_name"] == "test"
        assert data["avg_score"] == 0.75
        assert len(data["examples"]) == 2


class TestEvalComparison:
    def test_improvement(self):
        baseline = _make_result([0.5, 0.5], version="1.0")
        current = _make_result([0.8, 0.8], version="2.0")
        comp = current.compare(baseline)
        assert comp.score_delta > 0
        assert not comp.is_regression

    def test_regression(self):
        baseline = _make_result([0.8, 0.8], version="1.0")
        current = _make_result([0.5, 0.5], version="2.0")
        comp = current.compare(baseline)
        assert comp.score_delta < 0
        assert comp.is_regression

    def test_no_change(self):
        baseline = _make_result([0.7, 0.7], version="1.0")
        current = _make_result([0.7, 0.7], version="2.0")
        comp = current.compare(baseline)
        assert comp.score_delta == 0.0
        assert not comp.is_regression

    def test_pct_change(self):
        baseline = _make_result([0.5, 0.5], version="1.0")
        current = _make_result([0.75, 0.75], version="2.0")
        comp = current.compare(baseline)
        assert comp.pct_change == 50.0

    def test_summary(self):
        baseline = _make_result([0.8, 0.8], version="1.0")
        current = _make_result([0.6, 0.6], version="2.0")
        comp = current.compare(baseline)
        summary = comp.summary()
        assert "REGRESSION" in summary
