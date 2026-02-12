"""Tests for new v2 jobs commands — predict, profile."""

from __future__ import annotations

import httpx
import pytest
import respx
from typer.testing import CliRunner

from chamber_cli.main import app


@pytest.fixture
def runner():
    return CliRunner()


PREDICT_RESPONSE = {
    "job_id": "j1",
    "progress_pct": 72,
    "elapsed": "1h 23m",
    "eta": "32m",
    "predicted_total": "1h 55m",
    "confidence": "high",
}

PROFILE_RESPONSE = {
    "job_id": "j1",
    "status": "completed",
    "profile_duration": "30s",
    "bottlenecks": [
        {"component": "data_loader", "severity": "critical", "detail": "I/O wait 340ms/batch"},
        {"component": "all_reduce", "severity": "warning", "detail": "NCCL sync 45ms avg"},
    ],
    "suggestions": [
        "Increase num_workers to 8",
        "Use NCCL_ASYNC_ERROR_HANDLING=1",
    ],
}


class TestJobsPredict:
    @respx.mock
    def test_predict_json(self, runner, patch_config):
        respx.get("https://test.usechamber.io/jobs/j1/predict").mock(
            return_value=httpx.Response(200, json=PREDICT_RESPONSE)
        )
        result = runner.invoke(app, ["jobs", "predict", "j1", "--json"])
        assert result.exit_code == 0
        assert "72" in result.output

    @respx.mock
    def test_predict_rich(self, runner, patch_config):
        respx.get("https://test.usechamber.io/jobs/j1/predict").mock(
            return_value=httpx.Response(200, json=PREDICT_RESPONSE)
        )
        result = runner.invoke(app, ["jobs", "predict", "j1"])
        assert result.exit_code == 0
        assert "32m" in result.output
        assert "72%" in result.output

    @respx.mock
    def test_predict_api_error(self, runner, patch_config):
        respx.get("https://test.usechamber.io/jobs/j1/predict").mock(
            return_value=httpx.Response(404, json={"code": "NOT_FOUND", "message": "Job not found"})
        )
        result = runner.invoke(app, ["jobs", "predict", "j1"])
        assert result.exit_code == 1

    def test_predict_no_auth(self, runner, patch_no_auth):
        result = runner.invoke(app, ["jobs", "predict", "j1"])
        assert result.exit_code != 0


class TestJobsProfile:
    @respx.mock
    def test_profile_json(self, runner, patch_config):
        respx.post("https://test.usechamber.io/jobs/j1/profile").mock(
            return_value=httpx.Response(200, json=PROFILE_RESPONSE)
        )
        result = runner.invoke(app, ["jobs", "profile", "j1", "--json"])
        assert result.exit_code == 0
        assert "data_loader" in result.output

    @respx.mock
    def test_profile_rich(self, runner, patch_config):
        respx.post("https://test.usechamber.io/jobs/j1/profile").mock(
            return_value=httpx.Response(200, json=PROFILE_RESPONSE)
        )
        result = runner.invoke(app, ["jobs", "profile", "j1"])
        assert result.exit_code == 0
        assert "Profiling Report" in result.output
        assert "data_loader" in result.output
        assert "Increase num_workers" in result.output

    @respx.mock
    def test_profile_api_error(self, runner, patch_config):
        respx.post("https://test.usechamber.io/jobs/j1/profile").mock(
            return_value=httpx.Response(500, json={"code": "PROFILE_FAILED", "message": "GPU busy"})
        )
        result = runner.invoke(app, ["jobs", "profile", "j1"])
        assert result.exit_code == 1

    def test_profile_observer_denied(self, runner, patch_observer_config):
        result = runner.invoke(app, ["jobs", "profile", "j1"])
        assert result.exit_code != 0
