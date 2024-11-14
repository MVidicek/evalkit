"""Tests for built-in scorers."""

import pytest

from evalkit.scorers.exact_match import ExactMatchScorer
from evalkit.scorers.regex import RegexScorer
from evalkit.scorers.custom import CustomScorer
from evalkit.scorers.similarity import SimilarityScorer, _cosine_similarity
from evalkit.results import ScorerResult


class TestExactMatchScorer:
    @pytest.mark.asyncio
    async def test_exact_match(self):
        scorer = ExactMatchScorer()
        result = await scorer.score("positive", "positive", {})
        assert result.score == 1.0

    @pytest.mark.asyncio
    async def test_case_insensitive(self):
        scorer = ExactMatchScorer()
        result = await scorer.score("Positive", "positive", {})
        assert result.score == 1.0

    @pytest.mark.asyncio
    async def test_no_match(self):
        scorer = ExactMatchScorer()
        result = await scorer.score("negative", "positive", {})
        assert result.score == 0.0

    @pytest.mark.asyncio
    async def test_strips_whitespace(self):
        scorer = ExactMatchScorer()
        result = await scorer.score("  positive  ", "positive", {})
        assert result.score == 1.0

    @pytest.mark.asyncio
    async def test_case_sensitive_mode(self):
        scorer = ExactMatchScorer(case_sensitive=True)
        result = await scorer.score("Positive", "positive", {})
        assert result.score == 0.0

    @pytest.mark.asyncio
    async def test_no_expected(self):
        scorer = ExactMatchScorer()
        result = await scorer.score("anything", None, {})
        assert result.score == 0.0
        assert "No expected" in result.reasoning


class TestRegexScorer:
    @pytest.mark.asyncio
    async def test_pattern_match(self):
        scorer = RegexScorer(pattern=r"positive|negative|neutral")
        result = await scorer.score("positive", None, {})
        assert result.score == 1.0

    @pytest.mark.asyncio
    async def test_pattern_no_match(self):
        scorer = RegexScorer(pattern=r"^(positive|negative|neutral)$")
        result = await scorer.score("maybe positive", None, {})
        assert result.score == 0.0  # search will find it, but fullmatch won't

    @pytest.mark.asyncio
    async def test_fullmatch(self):
        scorer = RegexScorer(pattern=r"positive|negative|neutral", fullmatch=True)
        result = await scorer.score("maybe positive", None, {})
        assert result.score == 0.0

    @pytest.mark.asyncio
    async def test_fullmatch_success(self):
        scorer = RegexScorer(pattern=r"positive|negative|neutral", fullmatch=True)
        result = await scorer.score("positive", None, {})
        assert result.score == 1.0

    @pytest.mark.asyncio
    async def test_expected_as_pattern(self):
        scorer = RegexScorer()
        result = await scorer.score("The answer is 42.", r"\d+", {})
        assert result.score == 1.0

    @pytest.mark.asyncio
    async def test_no_pattern(self):
        scorer = RegexScorer()
        result = await scorer.score("test", None, {})
        assert result.score == 0.0

    @pytest.mark.asyncio
    async def test_invalid_regex(self):
        scorer = RegexScorer()
        result = await scorer.score("test", "[invalid(", {})
        assert result.score == 0.0
        assert "Invalid regex" in result.reasoning


class TestCustomScorer:
    @pytest.mark.asyncio
    async def test_sync_function(self):
        def my_scorer(output: str, expected, input_vars):
            return 1.0 if "good" in output.lower() else 0.0

        scorer = CustomScorer(my_scorer)
        result = await scorer.score("This is good!", None, {})
        assert result.score == 1.0

    @pytest.mark.asyncio
    async def test_async_function(self):
        async def my_scorer(output: str, expected, input_vars):
            return 0.75

        scorer = CustomScorer(my_scorer)
        result = await scorer.score("anything", None, {})
        assert result.score == 0.75

    @pytest.mark.asyncio
    async def test_returns_scorer_result(self):
        def my_scorer(output: str, expected, input_vars):
            return ScorerResult(score=0.9, reasoning="looks good")

        scorer = CustomScorer(my_scorer)
        result = await scorer.score("test", None, {})
        assert result.score == 0.9
        assert result.reasoning == "looks good"

    @pytest.mark.asyncio
    async def test_exception_handling(self):
        def bad_scorer(output, expected, input_vars):
            raise ValueError("broke")

        scorer = CustomScorer(bad_scorer)
        result = await scorer.score("test", None, {})
        assert result.score == 0.0
        assert "exception" in result.reasoning.lower()

    @pytest.mark.asyncio
    async def test_custom_name(self):
        scorer = CustomScorer(lambda o, e, i: 1.0, name="my_scorer")
        assert scorer.name == "my_scorer"


class TestCosineSimilarity:
    def test_identical_vectors(self):
        assert _cosine_similarity([1, 2, 3], [1, 2, 3]) == pytest.approx(1.0)

    def test_orthogonal_vectors(self):
        assert _cosine_similarity([1, 0], [0, 1]) == pytest.approx(0.0)

    def test_opposite_vectors(self):
        assert _cosine_similarity([1, 0], [-1, 0]) == pytest.approx(-1.0)

    def test_zero_vector(self):
        assert _cosine_similarity([0, 0], [1, 2]) == 0.0


class TestSimilarityScorer:
    @pytest.mark.asyncio
    async def test_identical_strings(self):
        scorer = SimilarityScorer(backend="auto")
        result = await scorer.score("hello world", "hello world", {})
        assert result.score == pytest.approx(1.0)

    @pytest.mark.asyncio
    async def test_different_strings(self):
        scorer = SimilarityScorer(backend="auto")
        result = await scorer.score("hello world", "goodbye moon", {})
        assert 0.0 <= result.score <= 1.0

    @pytest.mark.asyncio
    async def test_no_expected(self):
        scorer = SimilarityScorer()
        result = await scorer.score("anything", None, {})
        assert result.score == 0.0
