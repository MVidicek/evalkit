"""Tests for CLI command parsing."""

import json

import pytest
from click.testing import CliRunner

from evalkit.cli.commands import cli


class TestCLI:
    @pytest.fixture
    def runner(self):
        return CliRunner()

    def test_version(self, runner):
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert "1.0.0" in result.output

    def test_help(self, runner):
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "EvalKit" in result.output

    def test_run_help(self, runner):
        result = runner.invoke(cli, ["run", "--help"])
        assert result.exit_code == 0
        assert "config" in result.output.lower() or "CONFIG_PATH" in result.output

    def test_compare_help(self, runner):
        result = runner.invoke(cli, ["compare", "--help"])
        assert result.exit_code == 0
        assert "threshold" in result.output.lower()

    def test_server_help(self, runner):
        result = runner.invoke(cli, ["server", "--help"])
        assert result.exit_code == 0
        assert "host" in result.output.lower()

    def test_run_missing_config(self, runner):
        result = runner.invoke(cli, ["run", "nonexistent.yaml"])
        assert result.exit_code != 0

    def test_compare_with_json_files(self, runner, tmp_path):
        """Test compare command with actual JSON result files."""
        result1 = {
            "prompt_name": "test",
            "prompt_version": "1.0",
            "models": ["gpt-4o"],
            "scorer_names": ["exact_match"],
            "avg_score": 0.8,
            "examples": [
                {
                    "input": {"text": "hello"},
                    "expected": "world",
                    "outputs": {"gpt-4o": "world"},
                    "scores": {"gpt-4o": {"exact_match": {"score": 0.8, "reasoning": ""}}},
                    "latencies_ms": {"gpt-4o": 100},
                }
            ],
        }
        result2 = {**result1, "prompt_version": "2.0", "avg_score": 0.9}
        result2["examples"] = [
            {
                "input": {"text": "hello"},
                "expected": "world",
                "outputs": {"gpt-4o": "world"},
                "scores": {"gpt-4o": {"exact_match": {"score": 0.9, "reasoning": ""}}},
                "latencies_ms": {"gpt-4o": 95},
            }
        ]

        file1 = tmp_path / "run1.json"
        file2 = tmp_path / "run2.json"
        file1.write_text(json.dumps(result1))
        file2.write_text(json.dumps(result2))

        result = runner.invoke(cli, ["compare", str(file1), str(file2)])
        assert result.exit_code == 0
        assert "PASS" in result.output or "improvement" in result.output
