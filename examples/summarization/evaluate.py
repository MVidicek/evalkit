"""Summarization evaluation example using LLM judge and similarity scorers."""

import asyncio
from pathlib import Path

from evalkit import Dataset, evaluate, prompt


@prompt(name="summarize", version="1.0")
def summarize(text: str) -> str:
    return f"""Summarize the following text in one concise sentence.

Text: {text}

Summary:"""


async def main() -> None:
    dataset = Dataset.from_json(Path(__file__).parent / "dataset.json")

    result = await evaluate(
        prompt=summarize,
        dataset=dataset,
        scorers=["similarity", "llm_judge"],
        models=["gpt-4o"],
    )

    print(result.summary())
    print()

    # Show per-example details
    for i, ex in enumerate(result.examples):
        print(f"Example {i + 1}:")
        print(f"  Output: {list(ex.outputs.values())[0][:100]}...")
        print(f"  Avg Score: {ex.avg_score:.3f}")
        print()


if __name__ == "__main__":
    asyncio.run(main())
