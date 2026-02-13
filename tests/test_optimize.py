"""Tests for optimize command."""

from __future__ import annotations

import json

import httpx
import pytest
import respx
from typer.testing import CliRunner

from chamber_cli.main import app


@pytest.fixture
def runner():
    return CliRunner()


OPTIMIZE_RESPONSE = {
    "current_config": {
        "batch_size": 32,
        "num_workers": 4,
        "gpu_type": "A100",
        "parallelism": "dp",
    },
    "bottlenecks": [
        {
            "component": "data_loading",
            "severity": "critical",
            "detail": "Data pipeline is 3x slower than GPU compute",
            "impact_pct": 40,
        },
        {
            "component": "gpu_memory",
            "severity": "warning",
            "detail": "Only 60% of GPU memory utilized",
            "impact_pct": 15,
        },
    ],
    "recommendations": [
        {
            "parameter": "num_workers",
            "current_value": "4",
            "suggested_value": "12",
            "reason": "CPU cores available for data loading are underutilized",
            "estimated_speedup": "1.4x",
        },
        {
            "parameter": "batch_size",
            "current_value": "32",
            "suggested_value": "64",
            "reason": "GPU memory can accommodate larger batch size",
            "estimated_speedup": "1.2x",
        },
        {
            "parameter": "gpu_type",
            "current_value": "A100",
            "suggested_value": "H100",
            "reason": "Job is compute-bound; H100 provides 2x FP16 throughput",
            "estimated_speedup": "1.8x",
        },
    ],
    "total_estimated_speedup": "2.5x",
}


class TestOptimize:
    @respx.mock
    def test_optimize_json(self, runner, patch_config):
        respx.post("https://test.usechamber.io/jobs/j1/optimize").mock(
            return_value=httpx.Response(200, json=OPTIMIZE_RESPONSE)
        )
        result = runner.invoke(app, ["optimize", "j1", "--json"])
        assert result.exit_code == 0
        parsed = json.loads(result.output)
        assert parsed["total_estimated_speedup"] == "2.5x"
        assert len(parsed["recommendations"]) == 3

    @respx.mock
    def test_optimize_table(self, runner, patch_config):
        respx.post("https://test.usechamber.io/jobs/j1/optimize").mock(
            return_value=httpx.Response(200, json=OPTIMIZE_RESPONSE)
        )
        result = runner.invoke(app, ["optimize", "j1"])
        assert result.exit_code == 0
        assert "Optimization Report" in result.output
        assert "data_loading" in result.output
        assert "num_workers" in result.output
        assert "batch_size" in result.output
        assert "2.5x" in result.output

    @respx.mock
    def test_optimize_bottlenecks(self, runner, patch_config):
        respx.post("https://test.usechamber.io/jobs/j1/optimize").mock(
            return_value=httpx.Response(200, json=OPTIMIZE_RESPONSE)
        )
        result = runner.invoke(app, ["optimize", "j1"])
        assert result.exit_code == 0
        assert "CRITICAL" in result.output
        assert "WARNING" in result.output
        assert "40%" in result.output

    @respx.mock
    def test_optimize_recommendations_detail(self, runner, patch_config):
        respx.post("https://test.usechamber.io/jobs/j1/optimize").mock(
            return_value=httpx.Response(200, json=OPTIMIZE_RESPONSE)
        )
        result = runner.invoke(app, ["optimize", "j1"])
        assert result.exit_code == 0
        assert "Current: 4" in result.output
        assert "Suggested: 12" in result.output
        assert "1.4x" in result.output

    @respx.mock
    def test_optimize_api_error(self, runner, patch_config):
        respx.post("https://test.usechamber.io/jobs/j1/optimize").mock(
            return_value=httpx.Response(404, json={"code": "NOT_FOUND", "message": "Job not found"})
        )
        result = runner.invoke(app, ["optimize", "j1"])
        assert result.exit_code == 1

    def test_optimize_no_auth(self, runner, patch_no_auth):
        result = runner.invoke(app, ["optimize", "j1"])
        assert result.exit_code != 0

    def test_optimize_observer_denied(self, runner, patch_observer_config):
        result = runner.invoke(app, ["optimize", "j1"])
        assert result.exit_code != 0

    @respx.mock
    def test_optimize_empty_bottlenecks(self, runner, patch_config):
        minimal = {
            "current_config": {"batch_size": 64},
            "bottlenecks": [],
            "recommendations": [],
            "total_estimated_speedup": "1.0x",
        }
        respx.post("https://test.usechamber.io/jobs/j1/optimize").mock(
            return_value=httpx.Response(200, json=minimal)
        )
        result = runner.invoke(app, ["optimize", "j1"])
        assert result.exit_code == 0
        assert "1.0x" in result.output
