"""Tests for report command."""

from __future__ import annotations

import json
import os
import tempfile

import httpx
import pytest
import respx
from typer.testing import CliRunner

from chamber_cli.main import app


@pytest.fixture
def runner():
    return CliRunner()


REPORT_RESPONSE = {
    "period": "weekly",
    "start_date": "2026-02-03",
    "end_date": "2026-02-09",
    "summary": {
        "total_gpu_hours": 12480,
        "total_cost": "$18,720",
        "avg_utilization": "73%",
        "idle_gpu_hours": 3370,
        "total_jobs": 142,
    },
    "top_jobs": [
        {"name": "llama-finetune-v3", "team": "ml-research", "gpu_hours": 2400, "cost": "$3,600"},
        {"name": "diffusion-train-xl", "team": "genai", "gpu_hours": 1800, "cost": "$2,700"},
        {"name": "bert-eval-suite", "team": "nlp", "gpu_hours": 960, "cost": "$1,440"},
    ],
    "by_team": [
        {"team": "ml-research", "gpu_hours": 5200, "avg_utilization": 81, "cost": "$7,800"},
        {"team": "genai", "gpu_hours": 4100, "avg_utilization": 68, "cost": "$6,150"},
        {"team": "nlp", "gpu_hours": 3180, "avg_utilization": 72, "cost": "$4,770"},
    ],
    "recommendations": [
        {"priority": "high", "action": "Reduce idle GPUs in genai team", "detail": "18 GPUs idle >4h/day avg"},
        {"priority": "medium", "action": "Right-size bert-eval-suite", "detail": "Using 8 GPUs but only utilizing 4 effectively"},
    ],
}


class TestReportWeekly:
    @respx.mock
    def test_weekly_json(self, runner, patch_config):
        respx.get("https://test.usechamber.io/reports/utilization").mock(
            return_value=httpx.Response(200, json=REPORT_RESPONSE)
        )
        result = runner.invoke(app, ["report", "weekly", "--json"])
        assert result.exit_code == 0
        parsed = json.loads(result.output)
        assert parsed["status"] == "ok"
        assert parsed["data"]["period"] == "weekly"

    @respx.mock
    def test_weekly_markdown(self, runner, patch_config):
        respx.get("https://test.usechamber.io/reports/utilization").mock(
            return_value=httpx.Response(200, json=REPORT_RESPONSE)
        )
        result = runner.invoke(app, ["report", "weekly"])
        assert result.exit_code == 0
        assert "GPU Utilization Report" in result.output
        assert "llama-finetune-v3" in result.output
        assert "Recommendations" in result.output

    @respx.mock
    def test_weekly_to_file(self, runner, patch_config):
        respx.get("https://test.usechamber.io/reports/utilization").mock(
            return_value=httpx.Response(200, json=REPORT_RESPONSE)
        )
        with tempfile.NamedTemporaryFile(suffix=".md", delete=False) as f:
            outpath = f.name
        try:
            result = runner.invoke(app, ["report", "weekly", "--output", outpath])
            assert result.exit_code == 0
            assert "Report written" in result.output
            content = open(outpath).read()
            assert "GPU Utilization Report" in content
        finally:
            os.unlink(outpath)

    @respx.mock
    def test_weekly_html(self, runner, patch_config):
        respx.get("https://test.usechamber.io/reports/utilization").mock(
            return_value=httpx.Response(200, json=REPORT_RESPONSE)
        )
        with tempfile.NamedTemporaryFile(suffix=".html", delete=False) as f:
            outpath = f.name
        try:
            result = runner.invoke(app, ["report", "weekly", "--html", "--output", outpath])
            assert result.exit_code == 0
            content = open(outpath).read()
            assert "<html>" in content
            assert "<table>" in content
        finally:
            os.unlink(outpath)

    @respx.mock
    def test_weekly_with_team_filter(self, runner, patch_config):
        respx.get("https://test.usechamber.io/reports/utilization").mock(
            return_value=httpx.Response(200, json=REPORT_RESPONSE)
        )
        result = runner.invoke(app, ["report", "weekly", "--team", "ml-research"])
        assert result.exit_code == 0

    @respx.mock
    def test_weekly_api_error(self, runner, patch_config):
        respx.get("https://test.usechamber.io/reports/utilization").mock(
            return_value=httpx.Response(500, json={"code": "INTERNAL_ERROR", "message": "Server error"})
        )
        result = runner.invoke(app, ["report", "weekly"])
        assert result.exit_code == 1

    def test_weekly_no_auth(self, runner, patch_no_auth):
        result = runner.invoke(app, ["report", "weekly"])
        assert result.exit_code != 0


class TestReportMonthly:
    @respx.mock
    def test_monthly_json(self, runner, patch_config):
        monthly = dict(REPORT_RESPONSE, period="monthly")
        respx.get("https://test.usechamber.io/reports/utilization").mock(
            return_value=httpx.Response(200, json=monthly)
        )
        result = runner.invoke(app, ["report", "monthly", "--json"])
        assert result.exit_code == 0
        parsed = json.loads(result.output)
        assert parsed["data"]["period"] == "monthly"

    @respx.mock
    def test_monthly_markdown(self, runner, patch_config):
        monthly = dict(REPORT_RESPONSE, period="monthly")
        respx.get("https://test.usechamber.io/reports/utilization").mock(
            return_value=httpx.Response(200, json=monthly)
        )
        result = runner.invoke(app, ["report", "monthly"])
        assert result.exit_code == 0
        assert "GPU Utilization Report" in result.output
