"""Tests for cost commands."""

from __future__ import annotations

import httpx
import pytest
import respx
from typer.testing import CliRunner

from chamber_cli.main import app


@pytest.fixture
def runner():
    return CliRunner()


class TestCostsSummary:
    @respx.mock
    def test_summary_json(self, runner, patch_config):
        respx.get("https://test.usechamber.io/costs/summary").mock(
            return_value=httpx.Response(200, json={"total": "$45,000", "period": "month", "gpu_hours": 12000})
        )
        result = runner.invoke(app, ["costs", "summary", "--json"])
        assert result.exit_code == 0
        assert "45,000" in result.output


class TestCostsByTeam:
    @respx.mock
    def test_by_team(self, runner, patch_config):
        respx.get("https://test.usechamber.io/costs/by-team").mock(
            return_value=httpx.Response(200, json={"teams": [
                {"team": "nlp", "gpu_hours": "5000", "cost": "$18,750", "pct_of_total": "42%"}
            ]})
        )
        result = runner.invoke(app, ["costs", "by-team", "--json"])
        assert result.exit_code == 0
        assert "nlp" in result.output


class TestCostsByJob:
    @respx.mock
    def test_by_job(self, runner, patch_config):
        respx.get("https://test.usechamber.io/costs/by-job").mock(
            return_value=httpx.Response(200, json={"jobs": [
                {"job_id": "j1", "name": "train-bert", "team": "nlp", "gpu_hours": "200", "cost": "$750"}
            ]})
        )
        result = runner.invoke(app, ["costs", "by-job"])
        assert result.exit_code == 0
        assert "train-bert" in result.output


class TestCostsForecast:
    @respx.mock
    def test_forecast(self, runner, patch_config):
        respx.get("https://test.usechamber.io/costs/forecast").mock(
            return_value=httpx.Response(200, json={"forecast_30d": "$52,000", "trend": "up 15%"})
        )
        result = runner.invoke(app, ["costs", "forecast", "--json"])
        assert result.exit_code == 0
        assert "52,000" in result.output
