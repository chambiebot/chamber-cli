"""Tests for migrate command."""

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


MIGRATE_RESPONSE = {
    "status": "in_progress",
    "migration_id": "mig-abc123",
    "checkpoint_path": "s3://checkpoints/j1/step-5000",
}

DRY_RUN_RESPONSE = {
    "feasible": True,
    "estimated_downtime": "45s",
    "checkpoint_size": "2.3 GB",
    "issues": [],
}


class TestMigrate:
    @respx.mock
    def test_migrate_with_yes(self, runner, patch_config):
        respx.post("https://test.usechamber.io/jobs/j1/migrate").mock(
            return_value=httpx.Response(200, json=MIGRATE_RESPONSE)
        )
        result = runner.invoke(app, ["migrate", "j1", "--to", "gpu-node-5", "--yes"])
        assert result.exit_code == 0
        assert "Migration Started" in result.output
        assert "mig-abc123" in result.output

    @respx.mock
    def test_migrate_json(self, runner, patch_config):
        respx.post("https://test.usechamber.io/jobs/j1/migrate").mock(
            return_value=httpx.Response(200, json=MIGRATE_RESPONSE)
        )
        result = runner.invoke(app, ["migrate", "j1", "--to", "gpu-node-5", "--yes", "--json"])
        assert result.exit_code == 0
        parsed = json.loads(result.output)
        assert parsed["status"] == "ok"
        assert parsed["data"]["migration_id"] == "mig-abc123"

    @respx.mock
    def test_migrate_dry_run(self, runner, patch_config):
        respx.post("https://test.usechamber.io/jobs/j1/migrate").mock(
            return_value=httpx.Response(200, json=DRY_RUN_RESPONSE)
        )
        result = runner.invoke(app, ["migrate", "j1", "--to", "gpu-node-5", "--dry-run"])
        assert result.exit_code == 0
        assert "Dry Run" in result.output
        assert "45s" in result.output

    @respx.mock
    def test_migrate_dry_run_with_issues(self, runner, patch_config):
        resp = {
            "feasible": False,
            "estimated_downtime": "N/A",
            "checkpoint_size": "2.3 GB",
            "issues": ["Target node has insufficient GPU memory", "Target node is cordoned"],
        }
        respx.post("https://test.usechamber.io/jobs/j1/migrate").mock(
            return_value=httpx.Response(200, json=resp)
        )
        result = runner.invoke(app, ["migrate", "j1", "--to", "gpu-node-5", "--dry-run"])
        assert result.exit_code == 0
        assert "insufficient" in result.output

    @respx.mock
    def test_migrate_api_error(self, runner, patch_config):
        respx.post("https://test.usechamber.io/jobs/j1/migrate").mock(
            return_value=httpx.Response(409, json={"code": "CONFLICT", "message": "Job not running"})
        )
        result = runner.invoke(app, ["migrate", "j1", "--to", "gpu-node-5", "--yes", "--json"])
        assert result.exit_code == 1

    def test_migrate_observer_denied(self, runner, patch_observer_config):
        result = runner.invoke(app, ["migrate", "j1", "--to", "gpu-node-5", "--yes"])
        assert result.exit_code != 0

    def test_migrate_no_auth(self, runner, patch_no_auth):
        result = runner.invoke(app, ["migrate", "j1", "--to", "gpu-node-5", "--yes"])
        assert result.exit_code != 0

    @respx.mock
    def test_migrate_no_checkpoint(self, runner, patch_config):
        respx.post("https://test.usechamber.io/jobs/j1/migrate").mock(
            return_value=httpx.Response(200, json=MIGRATE_RESPONSE)
        )
        result = runner.invoke(app, ["migrate", "j1", "--to", "gpu-node-5", "--no-checkpoint", "--yes"])
        assert result.exit_code == 0

    @respx.mock
    def test_migrate_json_envelope_structure(self, runner, patch_config):
        respx.post("https://test.usechamber.io/jobs/j1/migrate").mock(
            return_value=httpx.Response(200, json=MIGRATE_RESPONSE)
        )
        result = runner.invoke(app, ["migrate", "j1", "--to", "gpu-node-5", "--yes", "--json"])
        assert result.exit_code == 0
        parsed = json.loads(result.output)
        assert "status" in parsed
        assert "data" in parsed
        assert "errors" in parsed
        assert "metadata" in parsed
        assert parsed["metadata"]["job_id"] == "j1"
        assert parsed["metadata"]["target_node"] == "gpu-node-5"
