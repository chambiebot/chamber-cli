"""Tests for node commands."""

from __future__ import annotations

import httpx
import pytest
import respx
from typer.testing import CliRunner

from chamber_cli.main import app


@pytest.fixture
def runner():
    return CliRunner()


class TestNodesList:
    @respx.mock
    def test_list_json(self, runner, patch_config):
        respx.get("https://test.usechamber.io/nodes").mock(
            return_value=httpx.Response(200, json={"nodes": [
                {"name": "gpu-node-1", "status": "Ready", "gpus": "8", "gpu_type": "A100",
                 "health_score": "95", "cordoned": "false"}
            ]})
        )
        result = runner.invoke(app, ["nodes", "list", "--json"])
        assert result.exit_code == 0
        assert "gpu-node-1" in result.output


class TestNodesHealthCheck:
    @respx.mock
    def test_health_check(self, runner, patch_config):
        respx.get("https://test.usechamber.io/nodes/gpu-node-1/health").mock(
            return_value=httpx.Response(200, json={"node": "gpu-node-1", "score": 95, "checks": []})
        )
        result = runner.invoke(app, ["nodes", "health-check", "gpu-node-1", "--json"])
        assert result.exit_code == 0


class TestNodesCordon:
    @respx.mock
    def test_cordon_with_yes(self, runner, patch_config):
        respx.post("https://test.usechamber.io/nodes/gpu-node-1/cordon").mock(
            return_value=httpx.Response(200, json={"status": "cordoned"})
        )
        result = runner.invoke(app, ["nodes", "cordon", "gpu-node-1", "--yes", "--reason", "bad GPU"])
        assert result.exit_code == 0
        assert "cordoned" in result.output

    @respx.mock
    def test_cordon_dry_run(self, runner, patch_config):
        respx.post("https://test.usechamber.io/nodes/gpu-node-1/cordon").mock(
            return_value=httpx.Response(200, json={"would_affect": 3})
        )
        result = runner.invoke(app, ["nodes", "cordon", "gpu-node-1", "--dry-run"])
        assert result.exit_code == 0

    def test_cordon_observer_denied(self, runner, patch_observer_config):
        result = runner.invoke(app, ["nodes", "cordon", "gpu-node-1", "--yes"])
        assert result.exit_code != 0


class TestNodesDrain:
    @respx.mock
    def test_drain_with_yes(self, runner, patch_config):
        respx.post("https://test.usechamber.io/nodes/gpu-node-1/drain").mock(
            return_value=httpx.Response(200, json={"status": "draining"})
        )
        result = runner.invoke(app, ["nodes", "drain", "gpu-node-1", "--yes"])
        assert result.exit_code == 0
        assert "draining" in result.output


class TestNodesUncordon:
    @respx.mock
    def test_uncordon_with_yes(self, runner, patch_config):
        respx.post("https://test.usechamber.io/nodes/gpu-node-1/uncordon").mock(
            return_value=httpx.Response(200, json={"status": "uncordoned"})
        )
        result = runner.invoke(app, ["nodes", "uncordon", "gpu-node-1", "--yes"])
        assert result.exit_code == 0
