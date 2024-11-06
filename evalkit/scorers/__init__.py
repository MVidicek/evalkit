"""Built-in scorers for evaluation runs."""

from evalkit.scorers.base import Scorer
from evalkit.scorers.exact_match import ExactMatchScorer
from evalkit.scorers.regex import RegexScorer
from evalkit.scorers.llm_judge import LLMJudgeScorer
from evalkit.scorers.similarity import SimilarityScorer
from evalkit.scorers.custom import CustomScorer

BUILTIN_SCORERS: dict[str, type[Scorer]] = {
    "exact_match": ExactMatchScorer,
    "regex": RegexScorer,
    "llm_judge": LLMJudgeScorer,
    "similarity": SimilarityScorer,
}


def resolve_scorer(scorer: str | Scorer) -> Scorer:
    """Convert a scorer name string or Scorer instance into a ready-to-use Scorer."""
    if isinstance(scorer, Scorer):
        return scorer
    if scorer in BUILTIN_SCORERS:
        return BUILTIN_SCORERS[scorer]()
    raise ValueError(
        f"Unknown scorer: {scorer!r}. "
        f"Available: {', '.join(BUILTIN_SCORERS.keys())}"
    )


__all__ = [
    "Scorer",
    "ExactMatchScorer",
    "RegexScorer",
    "LLMJudgeScorer",
    "SimilarityScorer",
    "CustomScorer",
    "resolve_scorer",
]
