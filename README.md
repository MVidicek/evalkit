# EvalKit

**Test your prompts like you test your code.** Regression testing for LLM applications.

```python
import asyncio
from evalkit import prompt, Dataset, evaluate

@prompt(name="sentiment", version="1.0")
def classify(text: str) -> str:
    return f"Classify as positive/negative/neutral: {text}"

async def main():
    result = await evaluate(
        prompt=classify,
        dataset=Dataset.from_csv("test_data.csv"),
        scorers=["exact_match"],
        models=["gpt-4o", "claude-sonnet-4-20250514"],
    )
    assert result.avg_score > 0.85

asyncio.run(main())
```

## Why EvalKit?

| Feature | EvalKit | Promptfoo | DeepEval |
|---------|---------|-----------|----------|
| Language | Python | TypeScript | Python |
| Config format | Python / YAML | YAML | Python |
| pytest integration | Built-in plugin | No | Yes |
| Dashboard | Included | Included | Cloud |
| Setup | `pip install evalkit` | `npx promptfoo` | `pip install deepeval` |
| Multi-model comparison | Single function call | Config-driven | Manual |

EvalKit is a Python-native evaluation framework that fits into your existing test workflow. Define prompts as decorated functions, load datasets from CSV/JSON, and run evaluations with one function call.

## Install

```bash
pip install evalkit
```

With provider support:

```bash
pip install evalkit[openai]        # OpenAI models
pip install evalkit[anthropic]     # Anthropic models
pip install evalkit[all]           # Everything
```

## Quick Start

### 1. Define a prompt

```python
from evalkit import prompt

@prompt(name="classify", version="1.0")
def classify_sentiment(text: str) -> str:
    return f"""Classify the sentiment as positive, negative, or neutral.
Text: {text}
Sentiment:"""
```

### 2. Create a test dataset

```csv
text,expected
"I love this product!",positive
"Terrible quality.",negative
"It arrived on Tuesday.",neutral
```

### 3. Run an evaluation

```python
import asyncio
from evalkit import Dataset, evaluate

async def main():
    result = await evaluate(
        prompt=classify_sentiment,
        dataset=Dataset.from_csv("data.csv"),
        scorers=["exact_match"],
        models=["gpt-4o"],
    )
    print(result.summary())

asyncio.run(main())
```

### 4. View results

```
EvalResult: classify v1.0
  Models: gpt-4o
  Scorers: exact_match
  Examples: 3
  Avg Score: 0.889
  Min/Max: 0.667 / 1.000
  Pass Rate (>0.5): 100.0%
```

Or start the dashboard:

```bash
evalkit server
```

## pytest Integration

EvalKit registers as a pytest plugin automatically.

```python
import pytest
from evalkit import prompt, Dataset, evaluate

@prompt(name="classify", version="1.0")
def classify(text: str) -> str:
    return f"Classify: {text}"

@pytest.mark.asyncio
async def test_classification():
    result = await evaluate(
        prompt=classify,
        dataset="test_data.csv",
        scorers=["exact_match"],
        models=["gpt-4o"],
    )
    assert result.avg_score > 0.85
```

Run with:

```bash
pytest test_prompts.py -v
```

## CI/CD

Add to your GitHub Actions workflow:

```yaml
- name: Run prompt evaluations
  env:
    OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
  run: pytest tests/test_prompts.py -v
```

Evaluations cache responses by default, so re-running the same (prompt, model, input) combination won't make redundant API calls.

## Scoring Methods

| Scorer | Description | Requires Expected |
|--------|-------------|-------------------|
| `exact_match` | Case-insensitive string equality | Yes |
| `regex` | Regex pattern matching | Yes (pattern) |
| `llm_judge` | LLM evaluates output quality (1-5 scale) | Optional |
| `similarity` | Cosine similarity between embeddings | Yes |
| Custom | Any `Callable[[str, str, dict], float]` | Up to you |

### Custom scorer example

```python
from evalkit.scorers import CustomScorer

def length_scorer(output, expected, input_vars):
    """Score based on output length being close to expected."""
    if expected is None:
        return 0.5
    ratio = len(output) / max(len(expected), 1)
    return max(0, 1 - abs(1 - ratio))

result = await evaluate(
    prompt=my_prompt,
    dataset=my_data,
    scorers=[CustomScorer(length_scorer)],
)
```

## Provider Setup

### OpenAI

```bash
pip install evalkit[openai]
export OPENAI_API_KEY=sk-...
```

Models: `gpt-4o`, `gpt-4o-mini`, `gpt-4-turbo`, `o1`, `o3-mini`

### Anthropic

```bash
pip install evalkit[anthropic]
export ANTHROPIC_API_KEY=sk-ant-...
```

Models: `claude-sonnet-4-20250514`, `claude-3-5-haiku-20241022`, `claude-3-opus-20240229`

### Ollama (local)

```bash
ollama pull llama3
```

EvalKit automatically routes unknown model names to Ollama:

```python
result = await evaluate(
    prompt=my_prompt,
    dataset=data,
    scorers=["exact_match"],
    models=["llama3"],
)
```

## CLI

```bash
# Run evaluation from YAML config
evalkit run config.yaml

# Compare two runs
evalkit compare run1.json run2.json --threshold 0.05

# Start dashboard server
evalkit server --port 8000
```

### YAML Config Format

```yaml
name: sentiment-eval
prompt: "Classify the sentiment of: {text}"
dataset: ./data.csv
models:
  - gpt-4o
  - gpt-4o-mini
scorers:
  - exact_match
  - llm_judge
version: "1.0"
```

## Multi-Model Comparison

Compare models in a single call:

```python
result = await evaluate(
    prompt=my_prompt,
    dataset=data,
    scorers=["exact_match", "llm_judge"],
    models=["gpt-4o", "gpt-4o-mini", "claude-sonnet-4-20250514"],
)

for model, score in result.avg_score_by_model().items():
    print(f"{model}: {score:.3f}")
```

## Alternatives

- **[Promptfoo](https://promptfoo.dev/)** — excellent tool, config-driven, TypeScript-native. Better if your stack is JS/TS or you prefer YAML config over Python code.
- **[DeepEval](https://github.com/confident-ai/deepeval)** — comprehensive Python framework with many built-in metrics. More features, but heavier dependency footprint.

EvalKit aims to be the minimal Python-native option: define prompts as functions, run evals as tests.

## License

Apache 2.0 — see [LICENSE](LICENSE).
