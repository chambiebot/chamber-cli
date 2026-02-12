"""Tests for GPU commands."""

from __future__ import annotations

import httpx
import pytest
import respx
from typer.testing import CliRunner

from chamber_cli.main import app


@pytest.fixture
def runner():
    return CliRunner()


class TestGpuStatus:
    @respx.mock
    def test_status_json(self, runner, patch_config):
        respx.get("https://test.usechamber.io/gpus/status").mock(
            return_value=httpx.Response(200, json={"gpus": [
                {"node": "n1", "gpu_id": "0", "type": "A100", "utilization": "92%",
                 "memory_used": "38GB", "memory_total": "80GB", "status": "active"}
            ]})
        )
        result = runner.invoke(app, ["gpus", "status", "--json"])
        assert result.exit_code == 0
        assert "A100" in result.output

    @respx.mock
    def test_status_table(self, runner, patch_config):
        respx.get("https://test.usechamber.io/gpus/status").mock(
            return_value=httpx.Response(200, json={"gpus": [
                {"node": "n1", "gpu_id": "0", "type": "A100", "utilization": "92%",
                 "memory_used": "38GB", "memory_total": "80GB", "status": "active"}
            ]})
        )
        result = runner.invoke(app, ["gpus", "status"])
        assert result.exit_code == 0
        assert "n1" in result.output


class TestGpuHealth:
    @respx.mock
    def test_health(self, runner, patch_config):
        respx.get("https://test.usechamber.io/gpus/health").mock(
            return_value=httpx.Response(200, json={"checks": [
                {"node": "n1", "gpu_id": "0", "health_score": "98", "issues": "none", "last_check": "5m ago"}
            ]})
        )
        result = runner.invoke(app, ["gpus", "health"])
        assert result.exit_code == 0
        assert "98" in result.output


class TestGpuUtilization:
    @respx.mock
    def test_utilization_by_team(self, runner, patch_config):
        respx.get("https://test.usechamber.io/gpus/utilization").mock(
            return_value=httpx.Response(200, json={"teams": [
                {"team": "nlp", "gpus_allocated": "16", "gpus_used": "14",
                 "utilization_pct": "87%", "cost": "$4,200"}
            ]})
        )
        result = runner.invoke(app, ["gpus", "utilization", "--json"])
        assert result.exit_code == 0
        assert "nlp" in result.output
