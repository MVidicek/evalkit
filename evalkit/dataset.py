"""Dataset loading and management for evaluation runs."""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator


@dataclass
class Example:
    """A single evaluation example with input variables and optional expected output."""

    input: dict[str, Any]
    expected: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.input, dict):
            raise TypeError(f"Example input must be a dict, got {type(self.input).__name__}")


class Dataset:
    """A collection of evaluation examples loaded from CSV, JSON, or JSONL files.

    Each example has an ``input`` dict (template variables) and an optional
    ``expected`` string (the ground-truth output for scoring).
    """

    def __init__(self, examples: list[Example], name: str = "unnamed") -> None:
        if not examples:
            raise ValueError("Dataset must contain at least one example")
        self._examples = examples
        self.name = name

    # ------------------------------------------------------------------
    # Factory methods
    # ------------------------------------------------------------------

    @classmethod
    def from_csv(cls, path: str | Path, name: str | None = None) -> Dataset:
        """Load a dataset from a CSV file.

        The CSV must have a header row. Any column named ``expected`` is
        treated as the ground-truth output. All other columns become the
        ``input`` dict for each example.
        """
        path = Path(path)
        examples: list[Example] = []
        with open(path, newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            if reader.fieldnames is None:
                raise ValueError(f"CSV file has no header row: {path}")
            for row in reader:
                expected = row.pop("expected", None)
                # Strip whitespace from keys and values, handle None values
                input_dict = {
                    k.strip(): (v.strip() if v is not None else "")
                    for k, v in row.items()
                }
                examples.append(
                    Example(
                        input=input_dict,
                        expected=expected.strip() if expected else None,
                    )
                )
        return cls(examples, name=name or path.stem)

    @classmethod
    def from_json(cls, path: str | Path, name: str | None = None) -> Dataset:
        """Load a dataset from a JSON file.

        Expected format: a JSON array of objects, each with at least an
        ``input`` key (dict) and an optional ``expected`` key (str).
        """
        path = Path(path)
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, list):
            raise ValueError("JSON dataset must be a top-level array of objects")
        return cls._from_records(data, name=name or path.stem)

    @classmethod
    def from_jsonl(cls, path: str | Path, name: str | None = None) -> Dataset:
        """Load a dataset from a JSON Lines file (one JSON object per line)."""
        path = Path(path)
        records: list[dict[str, Any]] = []
        with open(path, encoding="utf-8") as fh:
            for line_no, line in enumerate(fh, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError as exc:
                    raise ValueError(
                        f"Invalid JSON on line {line_no} of {path}: {exc}"
                    ) from exc
        return cls._from_records(records, name=name or path.stem)

    @classmethod
    def from_records(cls, records: list[dict[str, Any]], name: str = "inline") -> Dataset:
        """Create a dataset from a list of dicts in memory."""
        return cls._from_records(records, name=name)

    @classmethod
    def _from_records(cls, records: list[dict[str, Any]], name: str) -> Dataset:
        """Internal helper to convert raw dicts into Example objects.

        Supports two formats:
        1. ``{"input": {...}, "expected": "..."}`` — explicit input/expected
        2. Flat dict — all keys except ``expected`` become input
        """
        examples: list[Example] = []
        for i, rec in enumerate(records):
            if not isinstance(rec, dict):
                raise ValueError(f"Record {i} is not a dict: {type(rec).__name__}")

            if "input" in rec and isinstance(rec["input"], dict):
                examples.append(
                    Example(
                        input=rec["input"],
                        expected=rec.get("expected"),
                    )
                )
            else:
                # Make a shallow copy to avoid mutating the caller's data
                rec = dict(rec)
                expected = rec.pop("expected", None)
                examples.append(Example(input=rec, expected=expected))
        return cls(examples, name=name)

    # ------------------------------------------------------------------
    # Collection interface
    # ------------------------------------------------------------------

    def __len__(self) -> int:
        return len(self._examples)

    def __iter__(self) -> Iterator[Example]:
        return iter(self._examples)

    def __getitem__(self, index: int) -> Example:
        return self._examples[index]

    def validate(self, required_fields: list[str] | None = None) -> list[str]:
        """Check that every example contains the required input fields.

        Returns a list of error messages (empty means valid).
        """
        errors: list[str] = []
        if required_fields is None:
            return errors
        for i, ex in enumerate(self._examples):
            missing = set(required_fields) - set(ex.input.keys())
            if missing:
                errors.append(f"Example {i}: missing fields {missing}")
        return errors

    def __repr__(self) -> str:
        return f"Dataset(name={self.name!r}, examples={len(self._examples)})"
