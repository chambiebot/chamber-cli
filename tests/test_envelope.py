"""Tests for consistent JSON envelope output."""

from __future__ import annotations

import json

from chamber_cli.formatters import json_envelope, error_envelope, success_envelope


class TestJsonEnvelope:
    def test_default_envelope(self):
        result = json_envelope()
        assert result == {"status": "ok", "data": None, "errors": [], "metadata": {}}

    def test_envelope_with_data(self):
        result = json_envelope(data={"jobs": [1, 2, 3]})
        assert result["status"] == "ok"
        assert result["data"] == {"jobs": [1, 2, 3]}
        assert result["errors"] == []

    def test_error_envelope(self):
        result = json_envelope(status="error", errors=[{"code": "NOT_FOUND", "message": "nope"}])
        assert result["status"] == "error"
        assert len(result["errors"]) == 1
        assert result["data"] is None

    def test_envelope_with_metadata(self):
        result = json_envelope(data=[], metadata={"total": 42, "page": 1})
        assert result["metadata"]["total"] == 42
        assert result["metadata"]["page"] == 1

    def test_envelope_full(self):
        result = json_envelope(
            status="ok",
            data=[{"id": "j1"}],
            errors=[],
            metadata={"count": 1},
        )
        assert result["status"] == "ok"
        assert len(result["data"]) == 1
        assert result["metadata"]["count"] == 1


class TestCompletionScript:
    def test_completion_script_exists(self):
        from pathlib import Path
        script = Path(__file__).parent.parent / "completion.sh"
        assert script.exists()
        content = script.read_text()
        assert "_chamber_completions" in content
        assert "diagnose" in content
        assert "benchmark" in content
        assert "migrate" in content
        assert "audit" in content
        assert "complete -F _chamber_completions chamber" in content

    def test_completion_script_has_subcommands(self):
        from pathlib import Path
        content = (Path(__file__).parent.parent / "completion.sh").read_text()
        # Check all command groups are present
        for cmd in ["jobs", "gpus", "nodes", "costs", "capacity", "templates", "teams", "ray", "shell", "audit", "config"]:
            assert cmd in content
