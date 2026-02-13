"""Tests for benchmark command."""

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


BENCHMARK_RESPONSE = {
    "node": "gpu-node-3",
    "results": [
        {"test": "gemm_fp16", "measured": 312.5, "baseline": 320.0, "unit": "TFLOPS"},
        {"test": "membw_hbm", "measured": 1950.0, "baseline": 2039.0, "unit": "GB/s"},
        {"test": "nvlink_bw", "measured": 450.0, "baseline": 600.0, "unit": "GB/s"},
    ],
    "summary": {
        "status": "warn",
        "message": "NVLink bandwidth below expected baseline",
    },
}


class TestBenchmark:
    @respx.mock
    def test_benchmark_json(self, runner, patch_config):
        respx.post("https://test.usechamber.io/benchmark").mock(
            return_value=httpx.Response(200, json=BENCHMARK_RESPONSE)
        )
        result = runner.invoke(app, ["benchmark", "H100", "--json"])
        assert result.exit_code == 0
        parsed = json.loads(result.output)
        assert parsed["status"] == "ok"
        assert "results" in parsed["data"]

    @respx.mock
    def test_benchmark_table(self, runner, patch_config):
        respx.post("https://test.usechamber.io/benchmark").mock(
            return_value=httpx.Response(200, json=BENCHMARK_RESPONSE)
        )
        result = runner.invoke(app, ["benchmark", "H100"])
        assert result.exit_code == 0
        assert "GPU Benchmark" in result.output
        assert "TFLOPS" in result.output

    @respx.mock
    def test_benchmark_with_node(self, runner, patch_config):
        respx.post("https://test.usechamber.io/benchmark").mock(
            return_value=httpx.Response(200, json=BENCHMARK_RESPONSE)
        )
        result = runner.invoke(app, ["benchmark", "A100", "--node", "gpu-node-3", "--json"])
        assert result.exit_code == 0

    @respx.mock
    def test_benchmark_specific_tests(self, runner, patch_config):
        respx.post("https://test.usechamber.io/benchmark").mock(
            return_value=httpx.Response(200, json=BENCHMARK_RESPONSE)
        )
        result = runner.invoke(app, ["benchmark", "H100", "--test", "gemm", "--test", "membw"])
        assert result.exit_code == 0

    @respx.mock
    def test_benchmark_api_error(self, runner, patch_config):
        respx.post("https://test.usechamber.io/benchmark").mock(
            return_value=httpx.Response(400, json={"code": "INVALID_GPU", "message": "Unknown GPU type"})
        )
        result = runner.invoke(app, ["benchmark", "FAKE_GPU", "--json"])
        assert result.exit_code == 1

    def test_benchmark_observer_denied(self, runner, patch_observer_config):
        result = runner.invoke(app, ["benchmark", "A100"])
        assert result.exit_code != 0

    def test_benchmark_no_auth(self, runner, patch_no_auth):
        result = runner.invoke(app, ["benchmark", "A100"])
        assert result.exit_code != 0

    @respx.mock
    def test_benchmark_pass_result(self, runner, patch_config):
        pass_resp = {
            "node": "gpu-node-1",
            "results": [
                {"test": "gemm_fp16", "measured": 315.0, "baseline": 320.0, "unit": "TFLOPS"},
            ],
            "summary": {"status": "pass", "message": "All benchmarks within expected range"},
        }
        respx.post("https://test.usechamber.io/benchmark").mock(
            return_value=httpx.Response(200, json=pass_resp)
        )
        result = runner.invoke(app, ["benchmark", "A100"])
        assert result.exit_code == 0
        assert "PASS" in result.output

    @respx.mock
    def test_benchmark_json_envelope_structure(self, runner, patch_config):
        respx.post("https://test.usechamber.io/benchmark").mock(
            return_value=httpx.Response(200, json=BENCHMARK_RESPONSE)
        )
        result = runner.invoke(app, ["benchmark", "H100", "--json"])
        assert result.exit_code == 0
        parsed = json.loads(result.output)
        assert parsed["status"] == "ok"
        assert parsed["errors"] == []
        assert "gpu_type" in parsed["metadata"]
