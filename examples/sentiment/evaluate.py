"""Sentiment classification evaluation example."""

import asyncio
from pathlib import Path

from evalkit import Dataset, evaluate, prompt


@prompt(name="sentiment", version="1.0")
def classify_sentiment(text: str) -> str:
    return f"""Classify the sentiment of the following text as exactly one of: positive, negative, neutral.

Text: {text}

Sentiment:"""


async def main() -> None:
    dataset = Dataset.from_csv(Path(__file__).parent / "dataset.csv")

    result = await evaluate(
        prompt=classify_sentiment,
        dataset=dataset,
        scorers=["exact_match"],
        models=["gpt-4o"],
    )

    print(result.summary())
    print(f"\nPass rate (>0.8): {result.pass_rate(0.8):.1%}")

    # Optionally assert a minimum score
    assert result.avg_score > 0.6, f"Score too low: {result.avg_score:.2f}"


if __name__ == "__main__":
    asyncio.run(main())
