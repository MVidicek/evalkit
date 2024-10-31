"""Tests for Dataset loading and validation."""

import json
import tempfile
from pathlib import Path

import pytest

from evalkit.dataset import Dataset, Example


class TestExample:
    def test_basic_creation(self):
        ex = Example(input={"text": "hello"}, expected="world")
        assert ex.input == {"text": "hello"}
        assert ex.expected == "world"

    def test_no_expected(self):
        ex = Example(input={"text": "hello"})
        assert ex.expected is None

    def test_invalid_input_type(self):
        with pytest.raises(TypeError):
            Example(input="not a dict")


class TestDatasetCSV:
    def test_load_csv(self, tmp_path):
        csv_content = "text,expected\nhello,world\nfoo,bar\n"
        csv_file = tmp_path / "test.csv"
        csv_file.write_text(csv_content)

        ds = Dataset.from_csv(csv_file)
        assert len(ds) == 2
        assert ds[0].input == {"text": "hello"}
        assert ds[0].expected == "world"
        assert ds[1].input == {"text": "foo"}
        assert ds[1].expected == "bar"

    def test_csv_no_expected(self, tmp_path):
        csv_content = "text,category\nhello,greeting\nbye,farewell\n"
        csv_file = tmp_path / "test.csv"
        csv_file.write_text(csv_content)

        ds = Dataset.from_csv(csv_file)
        assert len(ds) == 2
        assert ds[0].expected is None
        assert ds[0].input == {"text": "hello", "category": "greeting"}

    def test_csv_multiple_input_columns(self, tmp_path):
        csv_content = "text,lang,expected\nhello,en,hi\nbonjour,fr,salut\n"
        csv_file = tmp_path / "test.csv"
        csv_file.write_text(csv_content)

        ds = Dataset.from_csv(csv_file)
        assert ds[0].input == {"text": "hello", "lang": "en"}
        assert ds[0].expected == "hi"

    def test_csv_name(self, tmp_path):
        csv_file = tmp_path / "sentiment.csv"
        csv_file.write_text("text,expected\nhello,positive\n")

        ds = Dataset.from_csv(csv_file)
        assert ds.name == "sentiment"


class TestDatasetJSON:
    def test_load_json_with_input_key(self, tmp_path):
        data = [
            {"input": {"text": "hello"}, "expected": "world"},
            {"input": {"text": "foo"}, "expected": "bar"},
        ]
        json_file = tmp_path / "test.json"
        json_file.write_text(json.dumps(data))

        ds = Dataset.from_json(json_file)
        assert len(ds) == 2
        assert ds[0].input == {"text": "hello"}
        assert ds[0].expected == "world"

    def test_load_json_flat(self, tmp_path):
        data = [
            {"text": "hello", "expected": "world"},
            {"text": "foo", "expected": "bar"},
        ]
        json_file = tmp_path / "test.json"
        json_file.write_text(json.dumps(data))

        ds = Dataset.from_json(json_file)
        assert len(ds) == 2
        assert ds[0].input == {"text": "hello"}
        assert ds[0].expected == "world"


class TestDatasetJSONL:
    def test_load_jsonl(self, tmp_path):
        lines = [
            '{"input": {"text": "hello"}, "expected": "world"}',
            '{"input": {"text": "foo"}, "expected": "bar"}',
        ]
        jsonl_file = tmp_path / "test.jsonl"
        jsonl_file.write_text("\n".join(lines))

        ds = Dataset.from_jsonl(jsonl_file)
        assert len(ds) == 2

    def test_jsonl_skips_blank_lines(self, tmp_path):
        lines = ['{"text": "hello", "expected": "world"}', "", '{"text": "foo", "expected": "bar"}']
        jsonl_file = tmp_path / "test.jsonl"
        jsonl_file.write_text("\n".join(lines))

        ds = Dataset.from_jsonl(jsonl_file)
        assert len(ds) == 2


class TestDatasetFromRecords:
    def test_from_records(self):
        records = [
            {"input": {"text": "hello"}, "expected": "world"},
            {"input": {"text": "foo"}},
        ]
        ds = Dataset.from_records(records)
        assert len(ds) == 2
        assert ds[1].expected is None

    def test_empty_dataset_raises(self):
        with pytest.raises(ValueError, match="at least one"):
            Dataset([])


class TestDatasetIteration:
    def test_len(self):
        ds = Dataset.from_records([{"input": {"x": "1"}, "expected": "a"}])
        assert len(ds) == 1

    def test_iter(self):
        ds = Dataset.from_records([
            {"input": {"x": "1"}, "expected": "a"},
            {"input": {"x": "2"}, "expected": "b"},
        ])
        items = list(ds)
        assert len(items) == 2

    def test_getitem(self):
        ds = Dataset.from_records([
            {"input": {"x": "1"}, "expected": "a"},
            {"input": {"x": "2"}, "expected": "b"},
        ])
        assert ds[1].expected == "b"


class TestDatasetValidation:
    def test_validate_passes(self):
        ds = Dataset.from_records([{"input": {"text": "hello"}, "expected": "world"}])
        errors = ds.validate(required_fields=["text"])
        assert errors == []

    def test_validate_fails(self):
        ds = Dataset.from_records([{"input": {"text": "hello"}, "expected": "world"}])
        errors = ds.validate(required_fields=["text", "missing_field"])
        assert len(errors) == 1
        assert "missing_field" in errors[0]
