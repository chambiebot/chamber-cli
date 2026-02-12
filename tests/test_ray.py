"""Tests for Ray cluster commands."""

from __future__ import annotations

import httpx
import pytest
import respx
from typer.testing import CliRunner

from chamber_cli.main import app


@pytest.fixture
def runner():
    return CliRunner()


RAY_STATUS_RESPONSE = {
    "head_node": "ray-head-0",
    "ray_version": "2.9.0",
    "num_workers": 4,
    "total_gpus": 16,
    "used_gpus": 12,
    "actors": [
        {"name": "TorchTrainer", "gpus": 4, "state": "ALIVE"},
        {"name": "PPOTrainer", "gpus": 8, "state": "ALIVE"},
    ],
    "gpu_mapping": [
        {"node": "worker-0", "gpu_id": "0", "actor": "TorchTrainer"},
        {"node": "worker-1", "gpu_id": "0", "actor": "PPOTrainer"},
    ],
}

RAY_JOBS_RESPONSE = {
    "jobs": [
        {
            "id": "rj1",
            "name": "bert-finetune",
            "status": "RUNNING",
            "progress_pct": 65,
            "current_epoch": 3,
            "total_epochs": 5,
            "loss_history": [2.1, 1.8, 1.4, 1.1, 0.9],
        },
        {
            "id": "rj2",
            "name": "llm-pretrain",
            "status": "PENDING",
            "progress_pct": 0,
        },
    ]
}


class TestRayStatus:
    @respx.mock
    def test_status_json(self, runner, patch_config):
        respx.get("https://test.usechamber.io/ray/status").mock(
            return_value=httpx.Response(200, json=RAY_STATUS_RESPONSE)
        )
        result = runner.invoke(app, ["ray", "status", "--json"])
        assert result.exit_code == 0
        assert "ray-head-0" in result.output

    @respx.mock
    def test_status_rich(self, runner, patch_config):
        respx.get("https://test.usechamber.io/ray/status").mock(
            return_value=httpx.Response(200, json=RAY_STATUS_RESPONSE)
        )
        result = runner.invoke(app, ["ray", "status"])
        assert result.exit_code == 0
        assert "Ray Cluster Status" in result.output
        assert "TorchTrainer" in result.output

    @respx.mock
    def test_status_api_error(self, runner, patch_config):
        respx.get("https://test.usechamber.io/ray/status").mock(
            return_value=httpx.Response(503, json={"code": "RAY_UNAVAILABLE", "message": "Ray not running"})
        )
        result = runner.invoke(app, ["ray", "status"])
        assert result.exit_code == 1

    def test_status_no_auth(self, runner, patch_no_auth):
        result = runner.invoke(app, ["ray", "status"])
        assert result.exit_code != 0


class TestRayJobs:
    @respx.mock
    def test_jobs_json(self, runner, patch_config):
        respx.get("https://test.usechamber.io/ray/jobs").mock(
            return_value=httpx.Response(200, json=RAY_JOBS_RESPONSE)
        )
        result = runner.invoke(app, ["ray", "jobs", "--json"])
        assert result.exit_code == 0
        assert "bert-finetune" in result.output

    @respx.mock
    def test_jobs_rich(self, runner, patch_config):
        respx.get("https://test.usechamber.io/ray/jobs").mock(
            return_value=httpx.Response(200, json=RAY_JOBS_RESPONSE)
        )
        result = runner.invoke(app, ["ray", "jobs"])
        assert result.exit_code == 0
        assert "bert-finetune" in result.output
        assert "65%" in result.output

    @respx.mock
    def test_jobs_with_status_filter(self, runner, patch_config):
        route = respx.get("https://test.usechamber.io/ray/jobs").mock(
            return_value=httpx.Response(200, json={"jobs": []})
        )
        result = runner.invoke(app, ["ray", "jobs", "--status", "RUNNING"])
        assert result.exit_code == 0
        assert "status=RUNNING" in str(route.calls[0].request.url)

    @respx.mock
    def test_jobs_empty(self, runner, patch_config):
        respx.get("https://test.usechamber.io/ray/jobs").mock(
            return_value=httpx.Response(200, json={"jobs": []})
        )
        result = runner.invoke(app, ["ray", "jobs"])
        assert result.exit_code == 0
        assert "No Ray jobs" in result.output
