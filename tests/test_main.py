"""Tests for main CLI entrypoint."""

from __future__ import annotations

import pytest
from typer.testing import CliRunner

from chamber_cli.main import app, _handle_exception, _error_hint
from chamber_cli.auth import AuthError, PermissionError
from chamber_cli.client import ChamberAPIError
from chamber_cli.config import Role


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
        assert "0.5.0" in result.output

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
        assert "doctor" in result.output
        assert "compare" in result.output
        assert "init" in result.output
        assert "report" in result.output

    def test_config_show(self, runner, patch_config):
        result = runner.invoke(app, ["config", "show"])
        assert result.exit_code == 0
        assert "test-key" in result.output

    def test_config_show_json(self, runner, patch_config):
        result = runner.invoke(app, ["config", "show", "--json"])
        assert result.exit_code == 0


class TestErrorHints:
    def test_connection_error_hint(self):
        assert "endpoint" in _error_hint("CONNECTION_ERROR")

    def test_timeout_hint(self):
        assert "retry" in _error_hint("TIMEOUT").lower() or "again" in _error_hint("TIMEOUT").lower()

    def test_not_found_hint(self):
        assert "resource" in _error_hint("NOT_FOUND").lower() or "ID" in _error_hint("NOT_FOUND")

    def test_rate_limited_hint(self):
        assert "retry" in _error_hint("RATE_LIMITED").lower() or "wait" in _error_hint("RATE_LIMITED").lower()

    def test_validation_error_hint(self):
        assert "help" in _error_hint("VALIDATION_ERROR").lower()

    def test_unknown_code_no_hint(self):
        assert _error_hint("UNKNOWN_CODE") == ""


class TestExceptionHandler:
    def test_auth_error(self):
        from click.exceptions import Exit
        with pytest.raises(Exit) as exc_info:
            _handle_exception(AuthError())
        assert exc_info.value.exit_code == 2

    def test_permission_error(self):
        from click.exceptions import Exit
        with pytest.raises(Exit) as exc_info:
            _handle_exception(PermissionError(Role.admin, Role.observer))
        assert exc_info.value.exit_code == 3

    def test_api_error(self):
        from click.exceptions import Exit
        with pytest.raises(Exit) as exc_info:
            _handle_exception(ChamberAPIError(404, "NOT_FOUND", "Resource not found"))
        assert exc_info.value.exit_code == 1

    def test_generic_error(self):
        from click.exceptions import Exit
        with pytest.raises(Exit) as exc_info:
            _handle_exception(RuntimeError("something broke"))
        assert exc_info.value.exit_code == 99


class TestHelpText:
    """Verify all commands have detailed help with examples."""

    def test_doctor_help(self, runner):
        result = runner.invoke(app, ["doctor", "--help"])
        assert result.exit_code == 0
        assert "health check" in result.output.lower()

    def test_compare_help(self, runner):
        result = runner.invoke(app, ["compare", "--help"])
        assert result.exit_code == 0
        assert "compare" in result.output.lower()

    def test_init_help(self, runner):
        result = runner.invoke(app, ["init", "--help"])
        assert result.exit_code == 0
        assert "setup" in result.output.lower()

    def test_report_help(self, runner):
        result = runner.invoke(app, ["report", "--help"])
        assert result.exit_code == 0

    def test_config_set_role_help(self, runner):
        result = runner.invoke(app, ["config", "set-role", "--help"])
        assert result.exit_code == 0
        assert "observer" in result.output.lower() or "role" in result.output.lower()

    def test_version_help(self, runner):
        result = runner.invoke(app, ["version", "--help"])
        assert result.exit_code == 0
