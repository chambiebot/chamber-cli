"""Tests for v2 nodes commands — deep health check."""

from __future__ import annotations

import httpx
import pytest
import respx
from typer.testing import CliRunner

from chamber_cli.main import app


@pytest.fixture
def runner():
    return CliRunner()


DEEP_HEALTH_RESPONSE = {
    "node": "gpu-node-1",
    "health_score": 87,
    "checks": [
        {"name": "gpu_ecc_errors", "score": 95, "passed": True},
        {"name": "gpu_temperature", "score": 88, "passed": True},
        {"name": "nccl_bandwidth", "score": 72, "passed": False},
        {"name": "pcie_link_speed", "score": 100, "passed": True},
    ],
    "recommendations": [
        "Check NCCL bandwidth on GPU 3 — running at 60% of expected",
        "Consider firmware update for NIC",
    ],
}


class TestNodesDeepHealthCheck:
    @respx.mock
    def test_deep_health_json(self, runner, patch_config):
        respx.post("https://test.usechamber.io/nodes/gpu-node-1/health/deep").mock(
            return_value=httpx.Response(200, json=DEEP_HEALTH_RESPONSE)
        )
        result = runner.invoke(app, ["nodes", "health-check", "gpu-node-1", "--deep", "--json"])
        assert result.exit_code == 0
        assert "87" in result.output

    @respx.mock
    def test_deep_health_rich(self, runner, patch_config):
        respx.post("https://test.usechamber.io/nodes/gpu-node-1/health/deep").mock(
            return_value=httpx.Response(200, json=DEEP_HEALTH_RESPONSE)
        )
        result = runner.invoke(app, ["nodes", "health-check", "gpu-node-1", "--deep"])
        assert result.exit_code == 0
        assert "Deep Health Report" in result.output
        assert "gpu-node-1" in result.output
        assert "FAIL" in result.output
        assert "NCCL" in result.output

    @respx.mock
    def test_shallow_health_still_works(self, runner, patch_config):
        """Existing shallow health-check should still work."""
        respx.get("https://test.usechamber.io/nodes/gpu-node-1/health").mock(
            return_value=httpx.Response(200, json={"node": "gpu-node-1", "score": 95, "checks": []})
        )
        result = runner.invoke(app, ["nodes", "health-check", "gpu-node-1", "--json"])
        assert result.exit_code == 0
