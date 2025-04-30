# Contributing to EvalKit

Thanks for your interest in contributing. Here's how to get started.

## Development Setup

```bash
git clone https://github.com/MVidicek/evalkit.git
cd evalkit
pip install -e ".[dev]"
```

## Running Tests

```bash
pytest tests/ -v
```

## Code Style

This project uses [ruff](https://docs.astral.sh/ruff/) for linting and formatting.

```bash
ruff check evalkit/ tests/
ruff format evalkit/ tests/
```

## Pull Requests

1. Fork the repository
2. Create a feature branch from `main`
3. Write tests for new functionality
4. Make sure all tests pass
5. Submit a pull request

## Dashboard Development

```bash
cd dashboard
npm install
npm run dev
```

The dashboard dev server runs at `http://localhost:5173` and proxies API
requests to the FastAPI backend at `http://localhost:8000`.

## Reporting Issues

Open an issue on GitHub with:
- A clear description of the problem
- Steps to reproduce
- Expected vs actual behavior
- Python version and OS
