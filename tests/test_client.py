"""Tests for HTTP client."""

from __future__ import annotations

import pytest
import httpx
import respx

from chamber_cli.client import ChamberAPIError, ChamberClient, run_async
from chamber_cli.config import ChamberConfig, Role


@pytest.fixture
def client():
    cfg = ChamberConfig(
        api_endpoint="https://test.usechamber.io",
        api_key="test-key",
        org_id="org-test",
        role=Role.operator,
    )
    return ChamberClient(config=cfg)


class TestChamberClient:
    def test_headers(self, client):
        h = client.headers
        assert h["Authorization"] == "Bearer test-key"
        assert h["X-Org-ID"] == "org-test"
        assert "chamber-cli" in h["User-Agent"]

    @respx.mock
    def test_get_success(self, client):
        respx.get("https://test.usechamber.io/jobs").mock(
            return_value=httpx.Response(200, json={"jobs": [{"id": "j1"}]})
        )
        result = run_async(client.get("/jobs"))
        assert result == {"jobs": [{"id": "j1"}]}

    @respx.mock
    def test_get_404(self, client):
        respx.get("https://test.usechamber.io/jobs/bad").mock(
            return_value=httpx.Response(404, json={"code": "NOT_FOUND", "message": "Job not found"})
        )
        with pytest.raises(ChamberAPIError) as exc_info:
            run_async(client.get("/jobs/bad"))
        assert exc_info.value.status_code == 404
        assert exc_info.value.code == "NOT_FOUND"

    @respx.mock
    def test_post_success(self, client):
        respx.post("https://test.usechamber.io/jobs").mock(
            return_value=httpx.Response(200, json={"id": "j2", "status": "submitted"})
        )
        result = run_async(client.post("/jobs", data={"template_id": "t1"}))
        assert result["id"] == "j2"

    @respx.mock
    def test_delete_204(self, client):
        respx.delete("https://test.usechamber.io/jobs/j1").mock(
            return_value=httpx.Response(204)
        )
        result = run_async(client.delete("/jobs/j1"))
        assert result == {}

    @respx.mock
    def test_timeout(self, client):
        respx.get("https://test.usechamber.io/slow").mock(
            side_effect=httpx.TimeoutException("timeout")
        )
        with pytest.raises(ChamberAPIError) as exc_info:
            run_async(client.get("/slow"))
        assert exc_info.value.code == "TIMEOUT"

    @respx.mock
    def test_connection_error(self, client):
        respx.get("https://test.usechamber.io/down").mock(
            side_effect=httpx.ConnectError("refused")
        )
        with pytest.raises(ChamberAPIError) as exc_info:
            run_async(client.get("/down"))
        assert exc_info.value.code == "CONNECTION_ERROR"
