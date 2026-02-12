"""Tests for team commands."""

from __future__ import annotations

import httpx
import pytest
import respx
from typer.testing import CliRunner

from chamber_cli.main import app


@pytest.fixture
def runner():
    return CliRunner()


class TestTeamsList:
    @respx.mock
    def test_list(self, runner, patch_config):
        respx.get("https://test.usechamber.io/teams").mock(
            return_value=httpx.Response(200, json={"teams": [
                {"id": "t1", "name": "NLP", "members": "12", "gpu_quota": "32", "gpu_used": "28"}
            ]})
        )
        result = runner.invoke(app, ["teams", "list", "--json"])
        assert result.exit_code == 0
        assert "NLP" in result.output


class TestTeamsUsage:
    @respx.mock
    def test_usage(self, runner, patch_config):
        respx.get("https://test.usechamber.io/teams/nlp/usage").mock(
            return_value=httpx.Response(200, json={"team": "nlp", "gpu_hours": 5000, "jobs": 42})
        )
        result = runner.invoke(app, ["teams", "usage", "nlp", "--json"])
        assert result.exit_code == 0
        assert "5000" in result.output


class TestTeamsQuotas:
    @respx.mock
    def test_view_quotas(self, runner, patch_admin_config):
        respx.get("https://test.usechamber.io/teams/nlp/quotas").mock(
            return_value=httpx.Response(200, json={"team": "nlp", "gpu_quota": 32})
        )
        result = runner.invoke(app, ["teams", "quotas", "nlp", "--json"])
        assert result.exit_code == 0

    @respx.mock
    def test_set_quotas(self, runner, patch_admin_config):
        respx.post("https://test.usechamber.io/teams/nlp/quotas").mock(
            return_value=httpx.Response(200, json={"team": "nlp", "gpu_quota": 48})
        )
        result = runner.invoke(app, ["teams", "quotas", "nlp", "--set-gpu", "48", "--json"])
        assert result.exit_code == 0
        assert "48" in result.output

    def test_set_quotas_operator_denied(self, runner, patch_config):
        result = runner.invoke(app, ["teams", "quotas", "nlp", "--set-gpu", "48"])
        assert result.exit_code != 0

    def test_set_quotas_observer_denied(self, runner, patch_observer_config):
        result = runner.invoke(app, ["teams", "quotas", "nlp", "--set-gpu", "48"])
        assert result.exit_code != 0
