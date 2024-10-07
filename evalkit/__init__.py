"""EvalKit — Test your prompts like you test your code."""

from evalkit.prompt import prompt, PromptTemplate
from evalkit.dataset import Dataset
from evalkit.evaluate import evaluate, EvalRunner
from evalkit.results import EvalResult, EvalComparison, ScorerResult
from evalkit.scorers.base import Scorer

__version__ = "1.0.0"
__all__ = [
    "prompt",
    "PromptTemplate",
    "Dataset",
    "evaluate",
    "EvalRunner",
    "EvalResult",
    "EvalComparison",
    "ScorerResult",
    "Scorer",
]
