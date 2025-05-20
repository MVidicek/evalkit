"""LLM-as-judge scorer — uses a language model to evaluate output quality."""

from __future__ import annotations

import json
import re
from typing import Any

from evalkit.results import ScorerResult
from evalkit.scorers.base import Scorer

DEFAULT_JUDGE_PROMPT = """You are an expert evaluator. Score the following model output on a scale of 1 to 5.

{criteria}

Input: {input}
{expected_section}
Model Output: {output}

Respond with ONLY a JSON object in this exact format:
{{"score": <1-5>, "reasoning": "<brief explanation>"}}"""


class LLMJudgeScorer(Scorer):
    """Uses an LLM to judge the quality of model output.

    The judge model receives the input, expected output (if any), and the
    actual model output, then returns a score on a 1-5 scale which is
    normalized to 0-1.
    """

    name = "llm_judge"

    def __init__(
        self,
        judge_model: str = "gpt-4o-mini",
        criteria: str = "Rate the quality, accuracy, and completeness of the output.",
        judge_prompt: str | None = None,
        provider: Any | None = None,
    ) -> None:
        self.judge_model = judge_model
        self.criteria = criteria
        self.judge_prompt = judge_prompt or DEFAULT_JUDGE_PROMPT
        self._provider = provider

    def _get_provider(self) -> Any:
        """Lazily resolve the provider for the judge model."""
        if self._provider is not None:
            return self._provider

        from evalkit.providers import resolve_provider

        self._provider = resolve_provider(self.judge_model)
        return self._provider

    async def score(
        self,
        output: str,
        expected: str | None,
        input: dict[str, Any],
    ) -> ScorerResult:
        expected_section = (
            f"Expected Output: {expected}" if expected else "No expected output provided."
        )
        input_str = json.dumps(input) if isinstance(input, dict) else str(input)

        judge_prompt = self.judge_prompt.format(
            criteria=self.criteria,
            input=input_str,
            expected_section=expected_section,
            output=output,
        )

        try:
            provider = self._get_provider()
            response = await provider.complete(
                messages=[{"role": "user", "content": judge_prompt}],
                model=self.judge_model,
            )
            return self._parse_response(response.text)
        except Exception as exc:
            return ScorerResult(
                score=0.0,
                reasoning=f"LLM judge failed: {exc}",
                scorer_name=self.name,
            )

    def _parse_response(self, text: str) -> ScorerResult:
        """Parse the judge's JSON response into a ScorerResult."""
        # Try to extract JSON from the response — handle multiline and nested braces
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end > start:
            try:
                data = json.loads(text[start : end + 1])
                raw_score = float(data.get("score", 0))
                # Normalize 1-5 scale to 0-1
                normalized = max(0.0, min(1.0, (raw_score - 1) / 4))
                return ScorerResult(
                    score=normalized,
                    reasoning=data.get("reasoning", ""),
                    scorer_name=self.name,
                )
            except (json.JSONDecodeError, ValueError, KeyError):
                pass

        # Fallback: try to find a bare number
        num_match = re.search(r"\b([1-5])\b", text)
        if num_match:
            raw_score = float(num_match.group(1))
            normalized = max(0.0, min(1.0, (raw_score - 1) / 4))
            return ScorerResult(
                score=normalized,
                reasoning=f"Extracted score from response: {text[:200]}",
                scorer_name=self.name,
            )

        return ScorerResult(
            score=0.0,
            reasoning=f"Could not parse judge response: {text[:200]}",
            scorer_name=self.name,
        )
