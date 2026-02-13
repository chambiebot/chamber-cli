"""Tests for compare command."""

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


COMPARE_RESPONSE = {
    "job_a": {
        "name": "llama-ft-v1",
        "status": "completed",
        "duration": "4h 32m",
        "gpu_count": 8,
        "gpu_type": "A100-80GB",
        "avg_gpu_utilization": 78,
        "peak_gpu_utilization": 94,
        "avg_memory_utilization": 72,
        "throughput": "1200 tokens/s",
        "gpu_hours": 36.3,
        "cost": "$54.40",
        "samples_per_sec": 320,
        "final_loss": 0.42,
    },
    "job_b": {
        "name": "llama-ft-v2",
        "status": "completed",
        "duration": "3h 48m",
        "gpu_count": 8,
        "gpu_type": "A100-80GB",
        "avg_gpu_utilization": 85,
        "peak_gpu_utilization": 96,
        "avg_memory_utilization": 68,
        "throughput": "1450 tokens/s",
        "gpu_hours": 30.4,
        "cost": "$45.60",
        "samples_per_sec": 390,
        "final_loss": 0.38,
    },
    "differences": [
        "Job B completed 16% faster",
        "Job B achieved 20% higher throughput",
        "Job B reduced cost by 16%",
    ],
    "job_a_gpus": [
        {"gpu_id": 0, "utilization": 80},
        {"gpu_id": 1, "utilization": 76},
    ],
    "job_b_gpus": [
        {"gpu_id": 0, "utilization": 87},
        {"gpu_id": 1, "utilization": 83},
    ],
}


class TestCompare:
    @respx.mock
    def test_compare_json(self, runner, patch_config):
        respx.post("https://test.usechamber.io/jobs/compare").mock(
            return_value=httpx.Response(200, json=COMPARE_RESPONSE)
        )
        result = runner.invoke(app, ["compare", "job-a", "job-b", "--json"])
        assert result.exit_code == 0
        parsed = json.loads(result.output)
        assert parsed["status"] == "ok"
        assert "job_a" in parsed["data"]
        assert "job_b" in parsed["data"]

    @respx.mock
    def test_compare_table(self, runner, patch_config):
        respx.post("https://test.usechamber.io/jobs/compare").mock(
            return_value=httpx.Response(200, json=COMPARE_RESPONSE)
        )
        result = runner.invoke(app, ["compare", "job-a", "job-b"])
        assert result.exit_code == 0
        assert "Training Run Comparison" in result.output
        assert "job-a" in result.output
        assert "job-b" in result.output
        assert "Duration" in result.output
        assert "Cost" in result.output

    @respx.mock
    def test_compare_verbose(self, runner, patch_config):
        respx.post("https://test.usechamber.io/jobs/compare").mock(
            return_value=httpx.Response(200, json=COMPARE_RESPONSE)
        )
        result = runner.invoke(app, ["compare", "job-a", "job-b", "--verbose"])
        assert result.exit_code == 0
        assert "Per-GPU Breakdown" in result.output

    @respx.mock
    def test_compare_differences(self, runner, patch_config):
        respx.post("https://test.usechamber.io/jobs/compare").mock(
            return_value=httpx.Response(200, json=COMPARE_RESPONSE)
        )
        result = runner.invoke(app, ["compare", "job-a", "job-b"])
        assert result.exit_code == 0
        assert "Key Differences" in result.output
        assert "16% faster" in result.output

    @respx.mock
    def test_compare_api_error(self, runner, patch_config):
        respx.post("https://test.usechamber.io/jobs/compare").mock(
            return_value=httpx.Response(404, json={"code": "NOT_FOUND", "message": "Job not found"})
        )
        result = runner.invoke(app, ["compare", "job-a", "job-b"])
        assert result.exit_code == 1

    def test_compare_no_auth(self, runner, patch_no_auth):
        result = runner.invoke(app, ["compare", "job-a", "job-b"])
        assert result.exit_code != 0

    @respx.mock
    def test_compare_json_metadata(self, runner, patch_config):
        respx.post("https://test.usechamber.io/jobs/compare").mock(
            return_value=httpx.Response(200, json=COMPARE_RESPONSE)
        )
        result = runner.invoke(app, ["compare", "job-a", "job-b", "--json"])
        assert result.exit_code == 0
        parsed = json.loads(result.output)
        assert parsed["metadata"]["jobs"] == ["job-a", "job-b"]
