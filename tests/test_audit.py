"""Tests for audit command."""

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


AUDIT_RESPONSE = {
    "total": 3,
    "actions": [
        {
            "id": "act-1",
            "timestamp": "2025-01-15T10:30:00Z",
            "actor": "agent-gpu-optimizer",
            "action": "cordon",
            "resource": "node/gpu-node-2",
            "detail": "Bad GPU detected (ECC errors)",
            "status": "completed",
        },
        {
            "id": "act-2",
            "timestamp": "2025-01-15T10:25:00Z",
            "actor": "user:alice",
            "action": "submit_job",
            "resource": "job/j42",
            "detail": "Template: train-llm-v3",
            "status": "completed",
        },
        {
            "id": "act-3",
            "timestamp": "2025-01-15T10:20:00Z",
            "actor": "agent-scaler",
            "action": "scale_up",
            "resource": "cluster",
            "detail": "Added 2 H100 nodes",
            "status": "completed",
        },
    ],
}

ACTION_DETAIL = {
    "id": "act-1",
    "timestamp": "2025-01-15T10:30:00Z",
    "actor": "agent-gpu-optimizer",
    "action": "cordon",
    "resource": "node/gpu-node-2",
    "detail": "Bad GPU detected (ECC errors)",
    "status": "completed",
    "metadata": {"reason": "ecc_uncorrectable", "gpu_index": 3},
}


class TestAuditList:
    @respx.mock
    def test_list_json(self, runner, patch_config):
        respx.get("https://test.usechamber.io/audit/actions").mock(
            return_value=httpx.Response(200, json=AUDIT_RESPONSE)
        )
        result = runner.invoke(app, ["audit", "list", "--json"])
        assert result.exit_code == 0
        parsed = json.loads(result.output)
        assert parsed["status"] == "ok"
        assert len(parsed["data"]) == 3

    @respx.mock
    def test_list_table(self, runner, patch_config):
        respx.get("https://test.usechamber.io/audit/actions").mock(
            return_value=httpx.Response(200, json=AUDIT_RESPONSE)
        )
        result = runner.invoke(app, ["audit", "list"])
        assert result.exit_code == 0
        assert "Audit Trail" in result.output
        assert "agent-gpu" in result.output

    @respx.mock
    def test_list_with_filters(self, runner, patch_config):
        route = respx.get("https://test.usechamber.io/audit/actions").mock(
            return_value=httpx.Response(200, json={"total": 0, "actions": []})
        )
        result = runner.invoke(app, ["audit", "list", "--actor", "agent-scaler", "--since", "24h"])
        assert result.exit_code == 0
        url_str = str(route.calls[0].request.url)
        assert "actor=agent-scaler" in url_str
        assert "since=24h" in url_str

    @respx.mock
    def test_list_with_limit(self, runner, patch_config):
        route = respx.get("https://test.usechamber.io/audit/actions").mock(
            return_value=httpx.Response(200, json={"total": 0, "actions": []})
        )
        result = runner.invoke(app, ["audit", "list", "--limit", "10"])
        assert result.exit_code == 0
        assert "limit=10" in str(route.calls[0].request.url)

    @respx.mock
    def test_list_empty(self, runner, patch_config):
        respx.get("https://test.usechamber.io/audit/actions").mock(
            return_value=httpx.Response(200, json={"total": 0, "actions": []})
        )
        result = runner.invoke(app, ["audit", "list"])
        assert result.exit_code == 0
        assert "No actions found" in result.output

    @respx.mock
    def test_list_api_error(self, runner, patch_config):
        respx.get("https://test.usechamber.io/audit/actions").mock(
            return_value=httpx.Response(500, json={"code": "INTERNAL", "message": "server error"})
        )
        result = runner.invoke(app, ["audit", "list", "--json"])
        assert result.exit_code == 1

    def test_list_no_auth(self, runner, patch_no_auth):
        result = runner.invoke(app, ["audit", "list"])
        assert result.exit_code != 0

    @respx.mock
    def test_list_json_envelope_structure(self, runner, patch_config):
        respx.get("https://test.usechamber.io/audit/actions").mock(
            return_value=httpx.Response(200, json=AUDIT_RESPONSE)
        )
        result = runner.invoke(app, ["audit", "list", "--json"])
        assert result.exit_code == 0
        parsed = json.loads(result.output)
        assert "status" in parsed
        assert "data" in parsed
        assert "errors" in parsed
        assert "metadata" in parsed
        assert parsed["metadata"]["total"] == 3


class TestAuditShow:
    @respx.mock
    def test_show_json(self, runner, patch_config):
        respx.get("https://test.usechamber.io/audit/actions/act-1").mock(
            return_value=httpx.Response(200, json=ACTION_DETAIL)
        )
        result = runner.invoke(app, ["audit", "show", "act-1", "--json"])
        assert result.exit_code == 0
        parsed = json.loads(result.output)
        assert parsed["status"] == "ok"
        assert parsed["data"]["id"] == "act-1"

    @respx.mock
    def test_show_table(self, runner, patch_config):
        respx.get("https://test.usechamber.io/audit/actions/act-1").mock(
            return_value=httpx.Response(200, json=ACTION_DETAIL)
        )
        result = runner.invoke(app, ["audit", "show", "act-1"])
        assert result.exit_code == 0
        assert "act-1" in result.output

    @respx.mock
    def test_show_not_found(self, runner, patch_config):
        respx.get("https://test.usechamber.io/audit/actions/act-999").mock(
            return_value=httpx.Response(404, json={"code": "NOT_FOUND", "message": "Action not found"})
        )
        result = runner.invoke(app, ["audit", "show", "act-999", "--json"])
        assert result.exit_code == 1
