"""Tests for export command."""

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


EXPORT_RESPONSE = {
    "report_id": "rpt-abc123",
    "download_url": "https://cdn.usechamber.io/reports/rpt-abc123.pdf",
    "file_size": "2.4 MB",
    "format": "pdf",
    "range": "30d",
}


class TestExport:
    @respx.mock
    def test_export_json(self, runner, patch_config):
        respx.post("https://test.usechamber.io/reports/export").mock(
            return_value=httpx.Response(200, json=EXPORT_RESPONSE)
        )
        result = runner.invoke(app, ["export", "--json"])
        assert result.exit_code == 0
        parsed = json.loads(result.output)
        assert parsed["report_id"] == "rpt-abc123"

    @respx.mock
    def test_export_display(self, runner, patch_config):
        respx.post("https://test.usechamber.io/reports/export").mock(
            return_value=httpx.Response(200, json=EXPORT_RESPONSE)
        )
        result = runner.invoke(app, ["export"])
        assert result.exit_code == 0
        assert "Report Generated" in result.output
        assert "rpt-abc123" in result.output
        assert "2.4 MB" in result.output

    @respx.mock
    def test_export_with_format(self, runner, patch_config):
        route = respx.post("https://test.usechamber.io/reports/export").mock(
            return_value=httpx.Response(200, json=EXPORT_RESPONSE)
        )
        result = runner.invoke(app, ["export", "--format", "csv", "--range", "90d"])
        assert result.exit_code == 0
        body = json.loads(route.calls[0].request.content)
        assert body["format"] == "csv"
        assert body["range"] == "90d"

    @respx.mock
    def test_export_with_team(self, runner, patch_config):
        route = respx.post("https://test.usechamber.io/reports/export").mock(
            return_value=httpx.Response(200, json=EXPORT_RESPONSE)
        )
        result = runner.invoke(app, ["export", "--team", "ml-research"])
        assert result.exit_code == 0
        body = json.loads(route.calls[0].request.content)
        assert body["team"] == "ml-research"

    @respx.mock
    def test_export_no_costs(self, runner, patch_config):
        route = respx.post("https://test.usechamber.io/reports/export").mock(
            return_value=httpx.Response(200, json=EXPORT_RESPONSE)
        )
        result = runner.invoke(app, ["export", "--no-costs"])
        assert result.exit_code == 0
        body = json.loads(route.calls[0].request.content)
        assert body["include_costs"] is False

    def test_export_invalid_format(self, runner, patch_config):
        result = runner.invoke(app, ["export", "--format", "xlsx"])
        assert result.exit_code == 1

    def test_export_invalid_range(self, runner, patch_config):
        result = runner.invoke(app, ["export", "--range", "999d"])
        assert result.exit_code == 1

    @respx.mock
    def test_export_api_error(self, runner, patch_config):
        respx.post("https://test.usechamber.io/reports/export").mock(
            return_value=httpx.Response(500, json={"code": "INTERNAL_ERROR", "message": "Generation failed"})
        )
        result = runner.invoke(app, ["export"])
        assert result.exit_code == 1

    def test_export_no_auth(self, runner, patch_no_auth):
        result = runner.invoke(app, ["export"])
        assert result.exit_code != 0

    @respx.mock
    def test_export_html_format(self, runner, patch_config):
        route = respx.post("https://test.usechamber.io/reports/export").mock(
            return_value=httpx.Response(200, json=EXPORT_RESPONSE)
        )
        result = runner.invoke(app, ["export", "--format", "html", "--range", "7d"])
        assert result.exit_code == 0
        body = json.loads(route.calls[0].request.content)
        assert body["format"] == "html"
        assert body["range"] == "7d"

    @respx.mock
    def test_export_all_valid_ranges(self, runner, patch_config):
        for r in ("7d", "30d", "90d", "6m", "1y"):
            respx.post("https://test.usechamber.io/reports/export").mock(
                return_value=httpx.Response(200, json=EXPORT_RESPONSE)
            )
            result = runner.invoke(app, ["export", "--range", r])
            assert result.exit_code == 0, f"Failed for range {r}"
