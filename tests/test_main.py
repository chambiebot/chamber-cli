"""Tests for main CLI entrypoint."""

from __future__ import annotations

import pytest
from typer.testing import CliRunner

from chamber_cli.main import app


@pytest.fixture
def runner():
    return CliRunner()


class TestMainCLI:
    def test_help(self, runner):
        result = runner.invoke(app, ["--help"])
        assert result.exit_code == 0
        assert "chamber" in result.output.lower()

    def test_version(self, runner):
        result = runner.invoke(app, ["version"])
        assert result.exit_code == 0
        assert "0.3.0" in result.output

    def test_no_args_shows_help(self, runner):
        result = runner.invoke(app, [])
        # Typer returns exit code 0 or 2 for no_args_is_help depending on version
        assert "jobs" in result.output
        assert "gpus" in result.output
        assert "nodes" in result.output
        assert "diagnose" in result.output
        assert "benchmark" in result.output
        assert "migrate" in result.output
        assert "audit" in result.output

    def test_config_show(self, runner, patch_config):
        result = runner.invoke(app, ["config", "show"])
        assert result.exit_code == 0
        assert "test-key" in result.output

    def test_config_show_json(self, runner, patch_config):
        result = runner.invoke(app, ["config", "show", "--json"])
        assert result.exit_code == 0
