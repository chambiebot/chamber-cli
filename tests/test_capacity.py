"""Tests for capacity commands."""

from __future__ import annotations

import httpx
import pytest
import respx
from typer.testing import CliRunner

from chamber_cli.main import app


@pytest.fixture
def runner():
    return CliRunner()


class TestCapacityCurrent:
    @respx.mock
    def test_current(self, runner, patch_config):
        respx.get("https://test.usechamber.io/capacity/current").mock(
            return_value=httpx.Response(200, json={
                "total_gpus": 64, "used_gpus": 52, "utilization": "81%",
                "by_type": {"A100": {"total": 32, "used": 28}, "H100": {"total": 32, "used": 24}}
            })
        )
        result = runner.invoke(app, ["capacity", "current", "--json"])
        assert result.exit_code == 0
        assert "64" in result.output


class TestCapacityForecast:
    @respx.mock
    def test_forecast(self, runner, patch_config):
        respx.get("https://test.usechamber.io/capacity/forecast").mock(
            return_value=httpx.Response(200, json={"forecast": "need 8 more H100s in 2 weeks"})
        )
        result = runner.invoke(app, ["capacity", "forecast", "--json"])
        assert result.exit_code == 0


class TestCapacityRecommend:
    @respx.mock
    def test_recommend(self, runner, patch_config):
        respx.post("https://test.usechamber.io/capacity/recommend").mock(
            return_value=httpx.Response(200, json={
                "recommendations": [
                    {"action": "add_nodes", "count": 2, "type": "H100", "reason": "projected demand"}
                ]
            })
        )
        result = runner.invoke(app, ["capacity", "recommend", "--json"])
        assert result.exit_code == 0
        assert "H100" in result.output
