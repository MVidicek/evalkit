"""Tests for the LLM judge scorer."""

import pytest

from evalkit.scorers.llm_judge import LLMJudgeScorer


class TestParseResponse:
    """Test JSON parsing without hitting a real LLM."""

    def setup_method(self):
        self.scorer = LLMJudgeScorer()

    def test_clean_json(self):
        result = self.scorer._parse_response('{"score": 4, "reasoning": "good"}')
        assert result.score == pytest.approx(0.75)  # (4-1)/4
        assert result.reasoning == "good"

    def test_json_with_surrounding_text(self):
        text = 'Here is my evaluation:\n{"score": 5, "reasoning": "excellent"}\nDone.'
        result = self.scorer._parse_response(text)
        assert result.score == pytest.approx(1.0)

    def test_multiline_json(self):
        text = """{
    "score": 3,
    "reasoning": "average quality output"
}"""
        result = self.scorer._parse_response(text)
        assert result.score == pytest.approx(0.5)

    def test_score_1_maps_to_zero(self):
        result = self.scorer._parse_response('{"score": 1, "reasoning": "bad"}')
        assert result.score == pytest.approx(0.0)

    def test_bare_number_fallback(self):
        result = self.scorer._parse_response("I would rate this a 4 out of 5.")
        assert result.score == pytest.approx(0.75)

    def test_unparseable_response(self):
        result = self.scorer._parse_response("This is not a valid response at all.")
        assert result.score == 0.0
        assert "Could not parse" in result.reasoning

    def test_invalid_json_falls_through(self):
        result = self.scorer._parse_response("{score: not_valid}")
        # Can't parse JSON, falls to bare number search — no 1-5 digit found
        assert result.score == 0.0

    def test_json_missing_score_key(self):
        result = self.scorer._parse_response('{"reasoning": "no score given"}')
        assert result.score == 0.0  # data.get("score", 0) -> 0, (0-1)/4 clamped to 0

    def test_nested_braces(self):
        text = '{"score": 4, "reasoning": "the output {correctly} used braces"}'
        result = self.scorer._parse_response(text)
        assert result.score == pytest.approx(0.75)
