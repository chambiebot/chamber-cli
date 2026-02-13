"""Tests for doctor command."""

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


DOCTOR_RESPONSE = {
    "overall": "yellow",
    "components": [
        {
            "name": "nodes",
            "status": "green",
            "score": 95,
            "issues": [],
            "details": {"total": 10, "healthy": 10},
        },
        {
            "name": "gpus",
            "status": "green",
            "score": 92,
            "issues": [],
            "details": {"total": 80, "active": 74},
        },
        {
            "name": "network",
            "status": "yellow",
            "score": 70,
            "issues": [
                {"severity": "warning", "message": "NCCL allreduce latency elevated on rack-3"},
            ],
            "details": {"avg_bw_gbps": 150},
        },
        {
            "name": "storage",
            "status": "green",
            "score": 88,
            "issues": [],
            "details": {"iops": 50000},
        },
        {
            "name": "kubernetes",
            "status": "red",
            "score": 40,
            "issues": [
                {"severity": "critical", "message": "GPU device plugin not running on node-7"},
                {"severity": "warning", "message": "Scheduler queue depth > 100"},
            ],
            "details": {"pending_pods": 12},
        },
    ],
    "recommendations": [
        {"priority": "high", "action": "Restart GPU device plugin on node-7", "detail": "kubectl delete pod -n kube-system nvidia-device-plugin-xxx"},
        {"priority": "medium", "action": "Investigate NCCL latency on rack-3"},
    ],
}


class TestDoctor:
    @respx.mock
    def test_doctor_json(self, runner, patch_config):
        respx.post("https://test.usechamber.io/cluster/doctor").mock(
            return_value=httpx.Response(200, json=DOCTOR_RESPONSE)
        )
        result = runner.invoke(app, ["doctor", "--json"])
        assert result.exit_code == 0
        parsed = json.loads(result.output)
        assert parsed["status"] == "ok"
        assert "data" in parsed
        assert parsed["data"]["overall"] == "yellow"

    @respx.mock
    def test_doctor_table(self, runner, patch_config):
        respx.post("https://test.usechamber.io/cluster/doctor").mock(
            return_value=httpx.Response(200, json=DOCTOR_RESPONSE)
        )
        result = runner.invoke(app, ["doctor"])
        assert result.exit_code == 0
        assert "Cluster Health Report" in result.output
        assert "nodes" in result.output
        assert "gpus" in result.output
        assert "network" in result.output
        assert "kubernetes" in result.output

    @respx.mock
    def test_doctor_verbose(self, runner, patch_config):
        respx.post("https://test.usechamber.io/cluster/doctor").mock(
            return_value=httpx.Response(200, json=DOCTOR_RESPONSE)
        )
        result = runner.invoke(app, ["doctor", "--verbose"])
        assert result.exit_code == 0
        assert "total" in result.output  # details rendered

    @respx.mock
    def test_doctor_specific_components(self, runner, patch_config):
        respx.post("https://test.usechamber.io/cluster/doctor").mock(
            return_value=httpx.Response(200, json=DOCTOR_RESPONSE)
        )
        result = runner.invoke(app, ["doctor", "--component", "gpus", "--component", "network"])
        assert result.exit_code == 0

    @respx.mock
    def test_doctor_api_error(self, runner, patch_config):
        respx.post("https://test.usechamber.io/cluster/doctor").mock(
            return_value=httpx.Response(500, json={"code": "INTERNAL_ERROR", "message": "Server error"})
        )
        result = runner.invoke(app, ["doctor"])
        assert result.exit_code == 1

    def test_doctor_no_auth(self, runner, patch_no_auth):
        result = runner.invoke(app, ["doctor"])
        assert result.exit_code != 0

    @respx.mock
    def test_doctor_recommendations_rendered(self, runner, patch_config):
        respx.post("https://test.usechamber.io/cluster/doctor").mock(
            return_value=httpx.Response(200, json=DOCTOR_RESPONSE)
        )
        result = runner.invoke(app, ["doctor"])
        assert result.exit_code == 0
        assert "Recommendations" in result.output
        assert "Restart GPU device plugin" in result.output

    @respx.mock
    def test_doctor_issues_rendered(self, runner, patch_config):
        respx.post("https://test.usechamber.io/cluster/doctor").mock(
            return_value=httpx.Response(200, json=DOCTOR_RESPONSE)
        )
        result = runner.invoke(app, ["doctor"])
        assert result.exit_code == 0
        assert "GPU device plugin not running" in result.output
        assert "NCCL allreduce latency" in result.output

    @respx.mock
    def test_doctor_all_green(self, runner, patch_config):
        healthy = {
            "overall": "green",
            "components": [
                {"name": "nodes", "status": "green", "score": 99, "issues": [], "details": {}},
                {"name": "gpus", "status": "green", "score": 98, "issues": [], "details": {}},
            ],
            "recommendations": [],
        }
        respx.post("https://test.usechamber.io/cluster/doctor").mock(
            return_value=httpx.Response(200, json=healthy)
        )
        result = runner.invoke(app, ["doctor"])
        assert result.exit_code == 0
        assert "HEALTHY" in result.output
