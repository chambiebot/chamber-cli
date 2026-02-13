"""Tests for diagnose command."""

from __future__ import annotations

import httpx
import pytest
import respx
from typer.testing import CliRunner

from chamber_cli.main import app


@pytest.fixture
def runner():
    return CliRunner()


DIAGNOSE_RESPONSE = {
    "overall_status": "degraded",
    "checks": [
        {
            "name": "gpu_health",
            "status": "healthy",
            "score": 95,
            "details": {"temperature": "72C", "ecc_errors": 0},
            "findings": [],
        },
        {
            "name": "memory_pressure",
            "status": "degraded",
            "score": 60,
            "details": {"gpu_mem_used_pct": 95, "host_mem_used_pct": 88},
            "findings": [
                {"severity": "warning", "message": "GPU memory near limit (95%)"},
            ],
        },
        {
            "name": "dataloader",
            "status": "healthy",
            "score": 85,
            "details": {"workers": 8, "throughput_mbps": 1200},
            "findings": [],
        },
        {
            "name": "nccl",
            "status": "healthy",
            "score": 90,
            "details": {"allreduce_bw_gbps": 180},
            "findings": [],
        },
        {
            "name": "straggler",
            "status": "critical",
            "score": 30,
            "details": {"slowest_rank": 5, "gap_pct": 40},
            "findings": [
                {"severity": "critical", "message": "Rank 5 is 40% slower than median"},
            ],
        },
    ],
    "recommendations": [
        {"priority": "high", "action": "Investigate GPU on rank 5", "detail": "Possible thermal throttling or HW issue"},
        {"priority": "medium", "action": "Reduce batch size to lower memory pressure"},
    ],
}


class TestDiagnose:
    @respx.mock
    def test_diagnose_json(self, runner, patch_config):
        respx.post("https://test.usechamber.io/jobs/j1/diagnose").mock(
            return_value=httpx.Response(200, json=DIAGNOSE_RESPONSE)
        )
        result = runner.invoke(app, ["diagnose", "j1", "--json"])
        assert result.exit_code == 0
        assert "degraded" in result.output
        assert "status" in result.output

    @respx.mock
    def test_diagnose_table(self, runner, patch_config):
        respx.post("https://test.usechamber.io/jobs/j1/diagnose").mock(
            return_value=httpx.Response(200, json=DIAGNOSE_RESPONSE)
        )
        result = runner.invoke(app, ["diagnose", "j1"])
        assert result.exit_code == 0
        assert "Diagnosis Report" in result.output
        assert "DEGRADED" in result.output

    @respx.mock
    def test_diagnose_verbose(self, runner, patch_config):
        respx.post("https://test.usechamber.io/jobs/j1/diagnose").mock(
            return_value=httpx.Response(200, json=DIAGNOSE_RESPONSE)
        )
        result = runner.invoke(app, ["diagnose", "j1", "--verbose"])
        assert result.exit_code == 0
        assert "temperature" in result.output

    @respx.mock
    def test_diagnose_specific_checks(self, runner, patch_config):
        route = respx.post("https://test.usechamber.io/jobs/j1/diagnose").mock(
            return_value=httpx.Response(200, json=DIAGNOSE_RESPONSE)
        )
        result = runner.invoke(app, ["diagnose", "j1", "--check", "gpu", "--check", "nccl", "--json"])
        assert result.exit_code == 0

    @respx.mock
    def test_diagnose_api_error(self, runner, patch_config):
        respx.post("https://test.usechamber.io/jobs/j1/diagnose").mock(
            return_value=httpx.Response(404, json={"code": "NOT_FOUND", "message": "Job not found"})
        )
        result = runner.invoke(app, ["diagnose", "j1", "--json"])
        assert result.exit_code == 1

    def test_diagnose_no_auth(self, runner, patch_no_auth):
        result = runner.invoke(app, ["diagnose", "j1"])
        assert result.exit_code != 0

    @respx.mock
    def test_diagnose_recommendations_rendered(self, runner, patch_config):
        respx.post("https://test.usechamber.io/jobs/j1/diagnose").mock(
            return_value=httpx.Response(200, json=DIAGNOSE_RESPONSE)
        )
        result = runner.invoke(app, ["diagnose", "j1"])
        assert result.exit_code == 0
        assert "Recommendations" in result.output
        assert "Investigate GPU on rank 5" in result.output

    @respx.mock
    def test_diagnose_healthy_job(self, runner, patch_config):
        healthy_resp = {
            "overall_status": "healthy",
            "checks": [
                {"name": "gpu_health", "status": "healthy", "score": 98, "details": {}, "findings": []},
            ],
            "recommendations": [],
        }
        respx.post("https://test.usechamber.io/jobs/j1/diagnose").mock(
            return_value=httpx.Response(200, json=healthy_resp)
        )
        result = runner.invoke(app, ["diagnose", "j1"])
        assert result.exit_code == 0
        assert "HEALTHY" in result.output

    @respx.mock
    def test_diagnose_json_envelope_structure(self, runner, patch_config):
        respx.post("https://test.usechamber.io/jobs/j1/diagnose").mock(
            return_value=httpx.Response(200, json=DIAGNOSE_RESPONSE)
        )
        result = runner.invoke(app, ["diagnose", "j1", "--json"])
        assert result.exit_code == 0
        import json
        parsed = json.loads(result.output)
        assert "status" in parsed
        assert "data" in parsed
        assert "errors" in parsed
        assert "metadata" in parsed
        assert parsed["status"] == "ok"
