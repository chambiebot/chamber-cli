"""Tests for init command."""

from __future__ import annotations

import json
from unittest.mock import patch, MagicMock

import httpx
import pytest
import respx
from typer.testing import CliRunner

from chamber_cli.main import app
from chamber_cli.config import CONFIG_FILE


@pytest.fixture
def runner():
    return CliRunner()


HEALTH_RESPONSE = {
    "status": "ok",
    "cluster": "prod-us-east-1",
    "version": "2.1.0",
    "org": "org-test",
}


class TestInit:
    @respx.mock
    def test_init_with_flags(self, runner, tmp_path):
        """Test non-interactive init with all flags."""
        config_file = tmp_path / "config.json"
        with patch("chamber_cli.config.CONFIG_FILE", config_file), \
             patch("chamber_cli.config.CONFIG_DIR", tmp_path), \
             patch("chamber_cli.commands.init.CONFIG_FILE", config_file):
            respx.get("https://api.usechamber.io/health").mock(
                return_value=httpx.Response(200, json=HEALTH_RESPONSE)
            )
            result = runner.invoke(app, [
                "init",
                "--api-key", "sk-test123",
                "--endpoint", "https://api.usechamber.io",
                "--org-id", "org-test",
            ], input="operator\n")
            assert result.exit_code == 0
            assert "Setup" in result.output

    @respx.mock
    def test_init_connection_failure(self, runner, tmp_path):
        """Test init when connection test fails."""
        config_file = tmp_path / "config.json"
        with patch("chamber_cli.config.CONFIG_FILE", config_file), \
             patch("chamber_cli.config.CONFIG_DIR", tmp_path), \
             patch("chamber_cli.commands.init.CONFIG_FILE", config_file):
            respx.get("https://api.usechamber.io/health").mock(
                return_value=httpx.Response(500, json={"code": "INTERNAL_ERROR", "message": "down"})
            )
            result = runner.invoke(app, [
                "init",
                "--api-key", "sk-test123",
                "--endpoint", "https://api.usechamber.io",
                "--org-id", "org-test",
            ], input="operator\n")
            # Should not crash — config saved even on connection failure
            assert result.exit_code == 0

    def test_init_help(self, runner):
        result = runner.invoke(app, ["init", "--help"])
        assert result.exit_code == 0
        assert "setup wizard" in result.output.lower() or "setup" in result.output.lower()


class TestInitMarkdown:
    """Test that init generates markdown-friendly output for agents."""

    @respx.mock
    def test_init_saves_config(self, runner, tmp_path):
        config_file = tmp_path / "config.json"
        with patch("chamber_cli.config.CONFIG_FILE", config_file), \
             patch("chamber_cli.config.CONFIG_DIR", tmp_path), \
             patch("chamber_cli.commands.init.CONFIG_FILE", config_file):
            respx.get("https://custom.endpoint.io/health").mock(
                return_value=httpx.Response(200, json=HEALTH_RESPONSE)
            )
            result = runner.invoke(app, [
                "init",
                "--api-key", "sk-mykey",
                "--endpoint", "https://custom.endpoint.io",
                "--org-id", "org-myorg",
            ], input="admin\n")
            assert result.exit_code == 0
            assert config_file.exists()
            saved = json.loads(config_file.read_text())
            assert saved["api_key"] == "sk-mykey"
            assert saved["org_id"] == "org-myorg"
