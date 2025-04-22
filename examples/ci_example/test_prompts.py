"""Example pytest tests using EvalKit for CI/CD integration."""

import pytest

from evalkit import Dataset, evaluate, prompt


@prompt(name="classify", version="1.0")
def classify(text: str) -> str:
    return f"Classify the sentiment as positive, negative, or neutral: {text}"


@pytest.mark.asyncio
async def test_classification_accuracy():
    """Verify that the classification prompt meets minimum accuracy."""
    dataset = Dataset.from_records([
        {"input": {"text": "I love this product!"}, "expected": "positive"},
        {"input": {"text": "This is terrible."}, "expected": "negative"},
        {"input": {"text": "It arrived on Tuesday."}, "expected": "neutral"},
    ])

    result = await evaluate(
        prompt=classify,
        dataset=dataset,
        scorers=["exact_match"],
        models=["gpt-4o"],
    )

    assert result.avg_score > 0.85, f"Score dropped to {result.avg_score:.2f}"
