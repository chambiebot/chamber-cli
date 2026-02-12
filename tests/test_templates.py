"""Tests for template commands."""

from __future__ import annotations

import httpx
import pytest
import respx
from typer.testing import CliRunner

from chamber_cli.main import app


@pytest.fixture
def runner():
    return CliRunner()


class TestTemplatesList:
    @respx.mock
    def test_list(self, runner, patch_config):
        respx.get("https://test.usechamber.io/templates").mock(
            return_value=httpx.Response(200, json={"templates": [
                {"id": "t1", "name": "bert-training", "description": "BERT fine-tuning",
                 "gpu_type": "A100", "default_gpus": "4"}
            ]})
        )
        result = runner.invoke(app, ["templates", "list", "--json"])
        assert result.exit_code == 0
        assert "bert-training" in result.output


class TestTemplatesRender:
    @respx.mock
    def test_render(self, runner, patch_config):
        respx.post("https://test.usechamber.io/templates/t1/render").mock(
            return_value=httpx.Response(200, json={"rendered": {"name": "bert-run-1", "gpus": 4}})
        )
        result = runner.invoke(app, ["templates", "render", "t1", "-p", "name=bert-run-1", "--json"])
        assert result.exit_code == 0


class TestTemplatesValidate:
    @respx.mock
    def test_validate_pass(self, runner, patch_config):
        respx.post("https://test.usechamber.io/templates/t1/validate").mock(
            return_value=httpx.Response(200, json={"valid": True})
        )
        result = runner.invoke(app, ["templates", "validate", "t1"])
        assert result.exit_code == 0
        assert "passed" in result.output

    @respx.mock
    def test_validate_fail(self, runner, patch_config):
        respx.post("https://test.usechamber.io/templates/t1/validate").mock(
            return_value=httpx.Response(200, json={"valid": False, "errors": ["missing param: epochs"]})
        )
        result = runner.invoke(app, ["templates", "validate", "t1"])
        assert result.exit_code == 1


class TestTemplatesSubmit:
    @respx.mock
    def test_submit_with_yes(self, runner, patch_config):
        respx.post("https://test.usechamber.io/templates/t1/submit").mock(
            return_value=httpx.Response(200, json={"job_id": "j5"})
        )
        result = runner.invoke(app, ["templates", "submit", "t1", "--yes"])
        assert result.exit_code == 0
        assert "j5" in result.output

    def test_submit_observer_denied(self, runner, patch_observer_config):
        result = runner.invoke(app, ["templates", "submit", "t1", "--yes"])
        assert result.exit_code != 0
