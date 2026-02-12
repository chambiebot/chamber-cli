"""Tests for formatters module."""

from __future__ import annotations

from io import StringIO
from unittest.mock import patch

import pytest

from chamber_cli.formatters import error, output, output_json, success


class TestOutput:
    def test_json_mode(self, capsys):
        output({"key": "val"}, json_mode=True)
        captured = capsys.readouterr()
        assert "key" in captured.out

    def test_quiet_mode(self, capsys):
        output({"key": "val"}, quiet=True)
        captured = capsys.readouterr()
        assert captured.out == ""

    def test_table_output(self, capsys):
        data = [{"name": "job1", "status": "running"}]
        output(data, columns=["name", "status"], title="Jobs")
        captured = capsys.readouterr()
        assert "job1" in captured.out

    def test_kv_output(self, capsys):
        output({"total_cost": "$1234", "period": "month"}, title="Summary")
        captured = capsys.readouterr()
        assert "total_cost" in captured.out


class TestError:
    def test_error_json(self, capsys):
        error("TEST_ERR", "something broke", json_mode=True)
        captured = capsys.readouterr()
        assert "TEST_ERR" in captured.err

    def test_error_text(self, capsys):
        error("TEST_ERR", "something broke", json_mode=False)
        captured = capsys.readouterr()
        assert "TEST_ERR" in captured.err


class TestSuccess:
    def test_success_json(self, capsys):
        success("done", json_mode=True)
        captured = capsys.readouterr()
        assert "ok" in captured.out

    def test_success_text(self, capsys):
        success("done", json_mode=False)
        captured = capsys.readouterr()
        assert "done" in captured.out
