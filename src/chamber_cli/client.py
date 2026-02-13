"""Async HTTP client for Chamber API."""

from __future__ import annotations

import asyncio
import sys
from typing import Any

import httpx

from chamber_cli.config import ChamberConfig, get_config


class ChamberAPIError(Exception):
    def __init__(self, status_code: int, code: str, message: str):
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(f"[{code}] {message} (HTTP {status_code})")


class ChamberClient:
    def __init__(self, config: ChamberConfig | None = None):
        self.config = config or get_config()
        self._client: httpx.AsyncClient | None = None

    @property
    def headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.config.api_key}",
            "X-Org-ID": self.config.org_id,
            "Content-Type": "application/json",
            "User-Agent": "chamber-cli/0.3.0",
        }

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.config.api_endpoint,
                headers=self.headers,
                timeout=30.0,
            )
        return self._client

    async def close(self) -> None:
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    async def _request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        client = await self._get_client()
        try:
            resp = await client.request(method, path, **kwargs)
        except httpx.ConnectError:
            raise ChamberAPIError(0, "CONNECTION_ERROR", f"Cannot reach {self.config.api_endpoint}")
        except httpx.TimeoutException:
            raise ChamberAPIError(0, "TIMEOUT", "Request timed out")

        if resp.status_code >= 400:
            body = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}
            raise ChamberAPIError(
                resp.status_code,
                body.get("code", f"HTTP_{resp.status_code}"),
                body.get("message", resp.text),
            )
        if resp.status_code == 204:
            return {}
        return resp.json()

    async def get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        return await self._request("GET", path, params=params)

    async def post(self, path: str, data: dict[str, Any] | None = None) -> dict[str, Any]:
        return await self._request("POST", path, json=data)

    async def delete(self, path: str) -> dict[str, Any]:
        return await self._request("DELETE", path)


def run_async(coro: Any) -> Any:
    """Run an async coroutine from sync Typer commands."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop and loop.is_running():
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor() as pool:
            return pool.submit(asyncio.run, coro).result()
    return asyncio.run(coro)
