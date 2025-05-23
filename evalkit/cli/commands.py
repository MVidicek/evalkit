"""CLI commands for EvalKit — run evaluations from the command line."""

from __future__ import annotations

import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path

import click
import yaml

from evalkit.dataset import Dataset
from evalkit.evaluate import evaluate
from evalkit.prompt import PromptTemplate
from evalkit.results import EvalResult


@click.group()
@click.version_option(package_name="evalkit")
def cli() -> None:
    """EvalKit — Test your prompts like you test your code."""
    pass


@cli.command()
@click.argument("config_path", type=click.Path(exists=True))
@click.option("--model", "-m", multiple=True, help="Override model(s) to evaluate")
@click.option("--scorer", "-s", multiple=True, help="Override scorer(s) to use")
@click.option("--max-concurrent", "-c", default=5, help="Max concurrent LLM calls")
@click.option("--no-cache", is_flag=True, help="Disable response caching")
@click.option("--output", "-o", type=click.Path(), help="Write results to JSON file")
@click.option("--min-score", type=float, help="Fail if avg score is below this")
def run(
    config_path: str,
    model: tuple[str, ...],
    scorer: tuple[str, ...],
    max_concurrent: int,
    no_cache: bool,
    output: str | None,
    min_score: float | None,
) -> None:
    """Run an evaluation from a YAML config file.

    \b
    Config format:
      prompt: "Classify: {text}"
      dataset: ./data.csv
      models: [gpt-4o, claude-sonnet-4-20250514]
      scorers: [exact_match, llm_judge]
    """
    config = _load_config(config_path)

    # Build the prompt template
    prompt_str = config["prompt"]
    pt = PromptTemplate(
        template=prompt_str,
        name=config.get("name", Path(config_path).stem),
        version=config.get("version", "1.0"),
    )

    # Resolve dataset path relative to config file
    config_dir = Path(config_path).parent
    dataset_path = config_dir / config["dataset"]
    dataset = _load_dataset(str(dataset_path))

    models = list(model) if model else config.get("models", ["gpt-4o"])
    scorers = list(scorer) if scorer else config.get("scorers", ["exact_match"])

    click.echo(f"Running evaluation: {pt.name} v{pt.version}")
    click.echo(f"  Models: {', '.join(models)}")
    click.echo(f"  Scorers: {', '.join(str(s) for s in scorers)}")
    click.echo(f"  Examples: {len(dataset)}")
    click.echo()

    result = asyncio.run(
        evaluate(
            prompt=pt,
            dataset=dataset,
            scorers=scorers,
            models=models,
            max_concurrent=max_concurrent,
            cache=not no_cache,
        )
    )

    click.echo(result.summary())

    if output:
        Path(output).write_text(result.to_json(), encoding="utf-8")
        click.echo(f"\nResults written to {output}")

    if min_score is not None and result.avg_score < min_score:
        click.echo(
            f"\nFAIL: avg_score {result.avg_score:.3f} < min_score {min_score:.3f}",
            err=True,
        )
        sys.exit(1)


@cli.command()
@click.argument("run1", type=click.Path(exists=True))
@click.argument("run2", type=click.Path(exists=True))
@click.option("--threshold", "-t", default=0.05, help="Regression threshold (default 0.05)")
def compare(run1: str, run2: str, threshold: float) -> None:
    """Compare two evaluation runs from JSON result files."""
    result1 = _load_result(run1)
    result2 = _load_result(run2)

    comparison = result2.compare(result1)
    click.echo(comparison.summary())

    if comparison.is_regression and abs(comparison.score_delta) > threshold:
        click.echo(f"\nFAIL: Regression exceeds threshold of {threshold:.3f}", err=True)
        sys.exit(1)
    else:
        click.echo("\nPASS: No significant regression detected")


@cli.command()
@click.option("--host", default="127.0.0.1", help="Server host")
@click.option("--port", default=8000, help="Server port")
def server(host: str, port: int) -> None:
    """Start the EvalKit dashboard server."""
    try:
        import uvicorn
    except ImportError:
        click.echo(
            "The server requires additional dependencies. "
            "Install them with: pip install evalkit[server]",
            err=True,
        )
        sys.exit(1)

    click.echo(f"Starting EvalKit server on {host}:{port}")
    uvicorn.run("server.app.main:app", host=host, port=port, reload=True)


def _load_config(path: str) -> dict:
    """Load a YAML config file."""
    with open(path, encoding="utf-8") as f:
        config = yaml.safe_load(f)
    if not isinstance(config, dict):
        raise click.BadParameter(f"Config file must be a YAML mapping: {path}")
    if "prompt" not in config:
        raise click.BadParameter(f"Config file must have a 'prompt' key: {path}")
    if "dataset" not in config:
        raise click.BadParameter(f"Config file must have a 'dataset' key: {path}")
    return config


def _load_dataset(path: str) -> Dataset:
    """Load a dataset from a file path, auto-detecting format."""
    p = Path(path)
    if p.suffix == ".csv":
        return Dataset.from_csv(p)
    elif p.suffix == ".json":
        return Dataset.from_json(p)
    elif p.suffix == ".jsonl":
        return Dataset.from_jsonl(p)
    else:
        raise click.BadParameter(f"Unsupported dataset format: {p.suffix}")


def _load_result(path: str) -> EvalResult:
    """Load an EvalResult from a JSON file."""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    from evalkit.results import ExampleResult, ScorerResult

    examples = []
    for ex_data in data.get("examples", []):
        scores: dict[str, dict[str, ScorerResult]] = {}
        for model, scorer_dict in ex_data.get("scores", {}).items():
            scores[model] = {}
            for scorer_name, sr_data in scorer_dict.items():
                scores[model][scorer_name] = ScorerResult(
                    score=sr_data["score"],
                    reasoning=sr_data.get("reasoning"),
                    scorer_name=scorer_name,
                )
        examples.append(
            ExampleResult(
                input=ex_data["input"],
                expected=ex_data.get("expected"),
                outputs=ex_data.get("outputs", {}),
                scores=scores,
                latencies_ms=ex_data.get("latencies_ms", {}),
                cost=ex_data.get("cost", 0.0),
            )
        )

    # Parse created_at if present
    created_at = None
    if "created_at" in data:
        try:
            created_at = datetime.fromisoformat(data["created_at"])
        except (ValueError, TypeError):
            pass

    kwargs: dict = {
        "prompt_name": data.get("prompt_name", "unknown"),
        "prompt_version": data.get("prompt_version", "0.0"),
        "models": data.get("models", []),
        "scorer_names": data.get("scorer_names", []),
        "examples": examples,
        "duration_ms": data.get("duration_ms", 0),
        "total_cost": data.get("total_cost", 0),
        "run_id": data.get("run_id", ""),
    }
    if created_at is not None:
        kwargs["created_at"] = created_at

    return EvalResult(**kwargs)
