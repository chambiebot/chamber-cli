"""Tests for jobs commands."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import httpx
import pytest
import respx
from typer.testing import CliRunner

from chamber_cli.main import app


@pytest.fixture
def runner():
    return CliRunner()


JOBS_RESPONSE = {"jobs": [
    {"id": "j1", "name": "train-bert", "status": "running", "team": "nlp", "gpu_type": "A100", "gpus": "4", "runtime": "2h"},
    {"id": "j2", "name": "finetune-llm", "status": "pending", "team": "ml", "gpu_type": "H100", "gpus": "8", "runtime": "0m"},
]}


class TestJobsList:
    @respx.mock
    def test_list_json(self, runner, patch_config):
        respx.get("https://test.usechamber.io/jobs").mock(
            return_value=httpx.Response(200, json=JOBS_RESPONSE)
        )
        result = runner.invoke(app, ["jobs", "list", "--json"])
        assert result.exit_code == 0
        assert "j1" in result.output

    @respx.mock
    def test_list_table(self, runner, patch_config):
        respx.get("https://test.usechamber.io/jobs").mock(
            return_value=httpx.Response(200, json=JOBS_RESPONSE)
        )
        result = runner.invoke(app, ["jobs", "list"])
        assert result.exit_code == 0
        assert "train-bert" in result.output

    @respx.mock
    def test_list_with_filters(self, runner, patch_config):
        route = respx.get("https://test.usechamber.io/jobs").mock(
            return_value=httpx.Response(200, json={"jobs": []})
        )
        result = runner.invoke(app, ["jobs", "list", "--team", "nlp", "--status", "running"])
        assert result.exit_code == 0
        assert "team=nlp" in str(route.calls[0].request.url)

    @respx.mock
    def test_list_api_error(self, runner, patch_config):
        respx.get("https://test.usechamber.io/jobs").mock(
            return_value=httpx.Response(500, json={"code": "INTERNAL", "message": "fail"})
        )
        result = runner.invoke(app, ["jobs", "list", "--json"])
        assert result.exit_code == 1

    def test_list_no_auth(self, runner, patch_no_auth):
        result = runner.invoke(app, ["jobs", "list"])
        assert result.exit_code != 0


class TestJobsSubmit:
    @respx.mock
    def test_submit_with_yes(self, runner, patch_config):
        respx.post("https://test.usechamber.io/jobs").mock(
            return_value=httpx.Response(200, json={"id": "j3", "status": "submitted"})
        )
        result = runner.invoke(app, ["jobs", "submit", "tmpl-1", "--yes"])
        assert result.exit_code == 0
        assert "j3" in result.output

    @respx.mock
    def test_submit_dry_run(self, runner, patch_config):
        respx.post("https://test.usechamber.io/jobs").mock(
            return_value=httpx.Response(200, json={"valid": True, "estimated_cost": "$12"})
        )
        result = runner.invoke(app, ["jobs", "submit", "tmpl-1", "--dry-run"])
        assert result.exit_code == 0

    def test_submit_observer_denied(self, runner, patch_observer_config):
        result = runner.invoke(app, ["jobs", "submit", "tmpl-1", "--yes"])
        assert result.exit_code != 0


class TestJobsCancel:
    @respx.mock
    def test_cancel_with_yes(self, runner, patch_config):
        respx.delete("https://test.usechamber.io/jobs/j1").mock(
            return_value=httpx.Response(204)
        )
        result = runner.invoke(app, ["jobs", "cancel", "j1", "--yes"])
        assert result.exit_code == 0
        assert "cancelled" in result.output


class TestJobsLogs:
    @respx.mock
    def test_logs(self, runner, patch_config):
        respx.get("https://test.usechamber.io/jobs/j1/logs").mock(
            return_value=httpx.Response(200, json={"lines": ["line1", "line2"]})
        )
        result = runner.invoke(app, ["jobs", "logs", "j1"])
        assert result.exit_code == 0
        assert "line1" in result.output


class TestJobsMetrics:
    @respx.mock
    def test_metrics_json(self, runner, patch_config):
        respx.get("https://test.usechamber.io/jobs/j1/metrics").mock(
            return_value=httpx.Response(200, json={"gpu_util": "87%", "progress": "45%"})
        )
        result = runner.invoke(app, ["jobs", "metrics", "j1", "--json"])
        assert result.exit_code == 0
        assert "87%" in result.output
