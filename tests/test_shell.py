"""Tests for interactive shell."""

from __future__ import annotations

from unittest.mock import patch

import pytest
from typer.testing import CliRunner

from chamber_cli.main import app


@pytest.fixture
def runner():
    return CliRunner()


class TestShell:
    def test_shell_exit(self, runner):
        """Shell exits cleanly on 'exit' input."""
        result = runner.invoke(app, ["shell", "start"], input="exit\n")
        assert result.exit_code == 0
        assert "Chamber Shell" in result.output
        assert "Bye" in result.output

    def test_shell_quit(self, runner):
        result = runner.invoke(app, ["shell", "start"], input="quit\n")
        assert result.exit_code == 0
        assert "Bye" in result.output

    def test_shell_help(self, runner):
        result = runner.invoke(app, ["shell", "start"], input="help\nexit\n")
        assert result.exit_code == 0
        assert "jobs" in result.output

    def test_shell_version(self, runner):
        result = runner.invoke(app, ["shell", "start"], input="version\nexit\n")
        assert result.exit_code == 0
        assert "0.4.0" in result.output

    def test_shell_empty_line(self, runner):
        """Empty lines should be skipped."""
        result = runner.invoke(app, ["shell", "start"], input="\nexit\n")
        assert result.exit_code == 0

    def test_shell_eof(self, runner):
        """EOF (Ctrl-D) exits cleanly."""
        result = runner.invoke(app, ["shell", "start"], input="")
        assert result.exit_code == 0
        assert "Bye" in result.output
