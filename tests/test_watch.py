"""Tests for --watch flag on jobs list and gpus status."""

from __future__ import annotations

import time
from unittest.mock import patch, MagicMock

import httpx
import pytest
import respx
from typer.testing import CliRunner

from chamber_cli.main import app
from chamber_cli.commands.jobs import _watch_loop as jobs_watch_loop
from chamber_cli.commands.gpus import _watch_loop as gpus_watch_loop


@pytest.fixture
def runner():
    return CliRunner()


JOBS_RESPONSE = {"jobs": [
    {"id": "j1", "name": "train-bert", "status": "running", "team": "nlp", "gpu_type": "A100", "gpus": "4", "runtime": "2h"},
]}

GPU_RESPONSE = {"gpus": [
    {"node": "node-1", "gpu_id": "0", "type": "H100", "utilization": "87%", "memory_used": "70GB", "memory_total": "80GB", "status": "active"},
]}


class TestJobsWatch:
    def test_watch_loop_calls_fn(self):
        """Watch loop calls function and stops on KeyboardInterrupt."""
        call_count = 0

        def fake_fn():
            nonlocal call_count
            call_count += 1
            if call_count >= 2:
                raise KeyboardInterrupt

        with patch("chamber_cli.commands.jobs.time.sleep"):
            jobs_watch_loop(fake_fn, interval=1)

        assert call_count == 2

    @respx.mock
    def test_jobs_list_no_watch(self, runner, patch_config):
        """Without --watch, jobs list works normally."""
        respx.get("https://test.usechamber.io/jobs").mock(
            return_value=httpx.Response(200, json=JOBS_RESPONSE)
        )
        result = runner.invoke(app, ["jobs", "list"])
        assert result.exit_code == 0
        assert "train-bert" in result.output

    @respx.mock
    def test_jobs_list_watch_flag_exists(self, runner, patch_config):
        """--watch flag is accepted by the CLI."""
        # Patch time.sleep to immediately raise KeyboardInterrupt
        call_count = 0

        def interrupt_sleep(n):
            nonlocal call_count
            call_count += 1
            raise KeyboardInterrupt

        respx.get("https://test.usechamber.io/jobs").mock(
            return_value=httpx.Response(200, json=JOBS_RESPONSE)
        )
        with patch("chamber_cli.commands.jobs.time.sleep", side_effect=interrupt_sleep):
            result = runner.invoke(app, ["jobs", "list", "--watch"])
        assert result.exit_code == 0

    def test_jobs_list_watch_with_interval(self, runner, patch_config):
        """--interval flag is accepted."""
        result = runner.invoke(app, ["jobs", "list", "--help"])
        assert "--watch" in result.output
        assert "--interval" in result.output


class TestGpusWatch:
    def test_watch_loop_calls_fn(self):
        """Watch loop calls function and stops on KeyboardInterrupt."""
        call_count = 0

        def fake_fn():
            nonlocal call_count
            call_count += 1
            if call_count >= 3:
                raise KeyboardInterrupt

        with patch("chamber_cli.commands.gpus.time.sleep"):
            gpus_watch_loop(fake_fn, interval=1)

        assert call_count == 3

    @respx.mock
    def test_gpus_status_no_watch(self, runner, patch_config):
        """Without --watch, gpus status works normally."""
        respx.get("https://test.usechamber.io/gpus/status").mock(
            return_value=httpx.Response(200, json=GPU_RESPONSE)
        )
        result = runner.invoke(app, ["gpus", "status"])
        assert result.exit_code == 0
        assert "H100" in result.output

    @respx.mock
    def test_gpus_status_watch_flag_exists(self, runner, patch_config):
        """--watch flag is accepted by the CLI."""
        respx.get("https://test.usechamber.io/gpus/status").mock(
            return_value=httpx.Response(200, json=GPU_RESPONSE)
        )
        with patch("chamber_cli.commands.gpus.time.sleep", side_effect=KeyboardInterrupt):
            result = runner.invoke(app, ["gpus", "status", "--watch"])
        assert result.exit_code == 0

    def test_gpus_status_watch_with_interval(self, runner, patch_config):
        """--interval flag is accepted."""
        result = runner.invoke(app, ["gpus", "status", "--help"])
        assert "--watch" in result.output
        assert "--interval" in result.output
