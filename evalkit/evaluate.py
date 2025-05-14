"""Core evaluation engine — runs prompts against datasets and scores the results."""

from __future__ import annotations

import asyncio
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Sequence

from evalkit.cache import FileCache
from evalkit.dataset import Dataset, Example
from evalkit.prompt import PromptTemplate
from evalkit.providers import resolve_provider
from evalkit.providers.base import Provider, ProviderResponse
from evalkit.results import EvalResult, ExampleResult, ScorerResult
from evalkit.scorers import resolve_scorer
from evalkit.scorers.base import Scorer


class EvalRunner:
    """Configurable evaluation runner.

    Provides fine-grained control over the evaluation process, including
    provider overrides, caching, and concurrency settings.
    """

    def __init__(
        self,
        max_concurrent: int = 5,
        cache: bool = True,
        cache_dir: str = ".evalkit/cache",
        providers: dict[str, Provider] | None = None,
    ) -> None:
        self.max_concurrent = max_concurrent
        self._cache = FileCache(cache_dir) if cache else None
        self._providers = providers or {}

    def _get_provider(self, model: str) -> Provider:
        if model in self._providers:
            return self._providers[model]
        return resolve_provider(model)

    async def run(
        self,
        prompt: PromptTemplate | Callable,
        dataset: Dataset | str,
        scorers: list[str | Scorer],
        models: Sequence[str] | None = None,
    ) -> EvalResult:
        """Execute an evaluation run."""
        if models is None:
            models = ["gpt-4o"]

        # Resolve prompt
        if callable(prompt) and hasattr(prompt, "prompt_template"):
            pt: PromptTemplate = prompt.prompt_template  # type: ignore[union-attr]
        elif callable(prompt) and not isinstance(prompt, PromptTemplate):
            pt = PromptTemplate(template="<dynamic>", name="callable")
        else:
            pt = prompt  # type: ignore[assignment]

        # Resolve dataset
        if isinstance(dataset, str):
            path = Path(dataset)
            if path.suffix == ".csv":
                dataset = Dataset.from_csv(path)
            elif path.suffix == ".json":
                dataset = Dataset.from_json(path)
            elif path.suffix == ".jsonl":
                dataset = Dataset.from_jsonl(path)
            else:
                raise ValueError(f"Unsupported dataset format: {path.suffix}")

        # Resolve scorers
        resolved_scorers = [resolve_scorer(s) for s in scorers]
        scorer_names = [s.name for s in resolved_scorers]

        semaphore = asyncio.Semaphore(self.max_concurrent)
        start_time = time.perf_counter()

        async def process_example(example: Example) -> ExampleResult:
            outputs: dict[str, str] = {}
            scores: dict[str, dict[str, ScorerResult]] = {}
            latencies: dict[str, float] = {}
            example_cost = 0.0

            for model in models:
                # Render the prompt
                if callable(prompt) and not isinstance(prompt, PromptTemplate):
                    rendered = prompt(**example.input)
                elif isinstance(pt, PromptTemplate) and pt.template != "<dynamic>":
                    rendered = pt.render(**example.input)
                else:
                    rendered = prompt(**example.input)  # type: ignore[operator]

                # Check cache
                cache_key = None
                if self._cache:
                    cache_key = self._cache.make_key(rendered, model, example.input)
                    cached = self._cache.get(cache_key)
                    if cached is not None:
                        outputs[model] = cached["text"]
                        latencies[model] = cached.get("latency_ms", 0)
                        example_cost += cached.get("cost", 0)
                        # Score the cached output
                        scores[model] = {}
                        for scorer in resolved_scorers:
                            scores[model][scorer.name] = await scorer.score(
                                outputs[model], example.expected, example.input
                            )
                        continue

                # Call the provider
                async with semaphore:
                    provider = self._get_provider(model)
                    response: ProviderResponse = await provider.complete(
                        messages=[{"role": "user", "content": rendered}],
                        model=model,
                    )

                outputs[model] = response.text
                latencies[model] = response.latency_ms
                example_cost += response.cost

                # Cache the response
                if self._cache and cache_key:
                    self._cache.set(cache_key, {
                        "text": response.text,
                        "latency_ms": response.latency_ms,
                        "cost": response.cost,
                    })

                # Score the output
                scores[model] = {}
                for scorer in resolved_scorers:
                    scores[model][scorer.name] = await scorer.score(
                        response.text, example.expected, example.input
                    )

            return ExampleResult(
                input=example.input,
                expected=example.expected,
                outputs=outputs,
                scores=scores,
                latencies_ms=latencies,
                cost=example_cost,
            )

        # Run all examples concurrently
        tasks = [process_example(ex) for ex in dataset]
        example_results = await asyncio.gather(*tasks)

        duration_ms = (time.perf_counter() - start_time) * 1000
        total_cost = sum(ex.cost for ex in example_results)

        return EvalResult(
            prompt_name=pt.name,
            prompt_version=pt.version,
            models=list(models),
            scorer_names=scorer_names,
            examples=list(example_results),
            duration_ms=duration_ms,
            total_cost=total_cost,
            run_id=uuid.uuid4().hex[:12],
        )


async def evaluate(
    prompt: PromptTemplate | Callable,
    dataset: Dataset | str,
    scorers: list[str | Scorer],
    models: Sequence[str] | None = None,
    max_concurrent: int = 5,
    cache: bool = True,
) -> EvalResult:
    """Run an evaluation — the main entry point for the SDK.

    Args:
        prompt: A PromptTemplate, a @prompt-decorated function, or any callable
                that takes keyword args and returns a prompt string.
        dataset: A Dataset object or path to a CSV/JSON/JSONL file.
        scorers: List of scorer names (e.g., "exact_match") or Scorer instances.
        models: List of model names to evaluate (e.g., ["gpt-4o", "claude-sonnet-4-20250514"]).
        max_concurrent: Maximum concurrent LLM calls.
        cache: Whether to cache LLM responses.

    Returns:
        An EvalResult with per-example scores and aggregate statistics.
    """
    runner = EvalRunner(max_concurrent=max_concurrent, cache=cache)
    return await runner.run(prompt, dataset, scorers, models)
