"""Tests for simulate command."""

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


SIMULATE_RESPONSE = {
    "model_size": "70b",
    "parameters": "70B",
    "gpu_config": "8xH100",
    "dataset_size": "100GB",
    "precision": "bf16",
    "parallelism_strategy": "fsdp",
    "memory": {
        "per_gpu_gb": 62.4,
        "total_gpu_gb": 499.2,
        "available_per_gpu_gb": 80,
        "fits": True,
        "recommended_batch_size": 8,
    },
    "duration": {
        "estimated_time": "4h 32m",
        "tokens_per_second": 145000,
        "total_steps": 12500,
        "time_per_step": "1.3s",
    },
    "cost": {
        "gpu_cost": "$1,200",
        "per_gpu_hour": "$3.50",
        "total_gpu_hours": 36.3,
    },
    "warnings": [
        "Memory usage is above 75% — consider reducing batch size if OOM occurs",
    ],
    "tips": [
        "Enable gradient checkpointing to reduce memory by ~30%",
        "Consider using flash attention for 2x speedup on attention layers",
    ],
}


class TestSimulate:
    @respx.mock
    def test_simulate_json(self, runner, patch_config):
        respx.post("https://test.usechamber.io/simulate").mock(
            return_value=httpx.Response(200, json=SIMULATE_RESPONSE)
        )
        result = runner.invoke(app, ["simulate", "--model", "70b", "--gpus", "8xH100", "--json"])
        assert result.exit_code == 0
        parsed = json.loads(result.output)
        assert parsed["model_size"] == "70b"
        assert parsed["cost"]["gpu_cost"] == "$1,200"

    @respx.mock
    def test_simulate_table(self, runner, patch_config):
        respx.post("https://test.usechamber.io/simulate").mock(
            return_value=httpx.Response(200, json=SIMULATE_RESPONSE)
        )
        result = runner.invoke(app, ["simulate", "--model", "70b", "--gpus", "8xH100"])
        assert result.exit_code == 0
        assert "Training Simulation Results" in result.output
        assert "70B" in result.output
        assert "4h 32m" in result.output
        assert "$1,200" in result.output

    @respx.mock
    def test_simulate_memory_display(self, runner, patch_config):
        respx.post("https://test.usechamber.io/simulate").mock(
            return_value=httpx.Response(200, json=SIMULATE_RESPONSE)
        )
        result = runner.invoke(app, ["simulate", "--model", "70b", "--gpus", "8xH100"])
        assert result.exit_code == 0
        assert "62.4" in result.output
        assert "80" in result.output

    @respx.mock
    def test_simulate_warnings(self, runner, patch_config):
        respx.post("https://test.usechamber.io/simulate").mock(
            return_value=httpx.Response(200, json=SIMULATE_RESPONSE)
        )
        result = runner.invoke(app, ["simulate", "--model", "70b", "--gpus", "8xH100"])
        assert result.exit_code == 0
        assert "OOM" in result.output
        assert "gradient checkpointing" in result.output

    @respx.mock
    def test_simulate_with_options(self, runner, patch_config):
        route = respx.post("https://test.usechamber.io/simulate").mock(
            return_value=httpx.Response(200, json=SIMULATE_RESPONSE)
        )
        result = runner.invoke(app, [
            "simulate",
            "--model", "13b",
            "--gpus", "4xA100-80GB",
            "--dataset", "50GB",
            "--batch-size", "16",
            "--seq-len", "4096",
            "--precision", "fp16",
            "--parallelism", "tp",
        ])
        assert result.exit_code == 0
        body = json.loads(route.calls[0].request.content)
        assert body["model_size"] == "13b"
        assert body["batch_size"] == 16
        assert body["sequence_length"] == 4096
        assert body["precision"] == "fp16"
        assert body["parallelism_strategy"] == "tp"

    @respx.mock
    def test_simulate_doesnt_fit(self, runner, patch_config):
        no_fit = dict(SIMULATE_RESPONSE)
        no_fit["memory"] = {
            "per_gpu_gb": 95.0,
            "total_gpu_gb": 760.0,
            "available_per_gpu_gb": 80,
            "fits": False,
        }
        respx.post("https://test.usechamber.io/simulate").mock(
            return_value=httpx.Response(200, json=no_fit)
        )
        result = runner.invoke(app, ["simulate", "--model", "405b", "--gpus", "8xH100"])
        assert result.exit_code == 0
        assert "WARNING" in result.output
        assert "does not fit" in result.output

    @respx.mock
    def test_simulate_api_error(self, runner, patch_config):
        respx.post("https://test.usechamber.io/simulate").mock(
            return_value=httpx.Response(400, json={"code": "VALIDATION_ERROR", "message": "Invalid model size"})
        )
        result = runner.invoke(app, ["simulate", "--model", "bad", "--gpus", "8xH100"])
        assert result.exit_code == 1

    def test_simulate_no_auth(self, runner, patch_no_auth):
        result = runner.invoke(app, ["simulate", "--model", "70b", "--gpus", "8xH100"])
        assert result.exit_code != 0

    @respx.mock
    def test_simulate_minimal_response(self, runner, patch_config):
        minimal = {"model_size": "7b", "gpu_config": "1xA100"}
        respx.post("https://test.usechamber.io/simulate").mock(
            return_value=httpx.Response(200, json=minimal)
        )
        result = runner.invoke(app, ["simulate", "--model", "7b", "--gpus", "1xA100"])
        assert result.exit_code == 0
        assert "Training Simulation Results" in result.output
