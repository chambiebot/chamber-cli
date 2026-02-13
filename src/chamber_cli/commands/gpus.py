"""GPU commands — status, health, utilization by team."""

from __future__ import annotations

import time
from typing import Optional

import typer

from chamber_cli.auth import guard
from chamber_cli.client import ChamberClient, ChamberAPIError, run_async
from chamber_cli.config import Role
from chamber_cli.formatters import error, output, console

app = typer.Typer(name="gpus", help="GPU status and health")


def _watch_loop(fetch_fn, interval: int = 5) -> None:
    """Run fetch_fn in a loop, clearing screen between refreshes."""
    try:
        while True:
            console.clear()
            console.print(f"[dim]Live dashboard — refreshing every {interval}s (Ctrl+C to stop)[/dim]\n")
            fetch_fn()
            time.sleep(interval)
    except KeyboardInterrupt:
        console.print("\n[dim]Watch stopped.[/dim]")


@app.command()
def status(
    json: bool = typer.Option(False, "--json", help="JSON output"),
    quiet: bool = typer.Option(False, "--quiet", help="Minimal output"),
    watch: bool = typer.Option(False, "--watch", "-w", help="Live-updating dashboard (refresh every 5s)"),
    interval: int = typer.Option(5, "--interval", help="Watch refresh interval in seconds"),
) -> None:
    """Show GPU utilization across the cluster.

    Use --watch for a live-updating terminal dashboard.
    """
    guard(Role.observer)

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.get("/gpus/status")
        finally:
            await client.close()

    def _fetch_and_display() -> None:
        data = run_async(_run())
        output(
            data.get("gpus", []),
            json_mode=json,
            quiet=quiet,
            title="GPU Status",
            columns=["node", "gpu_id", "type", "utilization", "memory_used", "memory_total", "status"],
        )

    try:
        if watch:
            _watch_loop(_fetch_and_display, interval)
        else:
            _fetch_and_display()
    except ChamberAPIError as e:
        error(e.code, e.message, json_mode=json)
        raise typer.Exit(1)


@app.command()
def health(
    json: bool = typer.Option(False, "--json", help="JSON output"),
    quiet: bool = typer.Option(False, "--quiet", help="Minimal output"),
) -> None:
    """Run GPU health checks (bad node detector)."""
    guard(Role.observer)

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.get("/gpus/health")
        finally:
            await client.close()

    try:
        data = run_async(_run())
        output(
            data.get("checks", []),
            json_mode=json,
            quiet=quiet,
            title="GPU Health",
            columns=["node", "gpu_id", "health_score", "issues", "last_check"],
        )
    except ChamberAPIError as e:
        error(e.code, e.message, json_mode=json)
        raise typer.Exit(1)


@app.command()
def utilization(
    team: Optional[str] = typer.Option(None, help="Filter by team"),
    json: bool = typer.Option(False, "--json", help="JSON output"),
    quiet: bool = typer.Option(False, "--quiet", help="Minimal output"),
) -> None:
    """Show GPU utilization by team."""
    guard(Role.observer)
    params: dict[str, str] = {}
    if team:
        params["team"] = team

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.get("/gpus/utilization", params=params)
        finally:
            await client.close()

    try:
        data = run_async(_run())
        output(
            data.get("teams", []),
            json_mode=json,
            quiet=quiet,
            title="GPU Utilization by Team",
            columns=["team", "gpus_allocated", "gpus_used", "utilization_pct", "cost"],
        )
    except ChamberAPIError as e:
        error(e.code, e.message, json_mode=json)
        raise typer.Exit(1)
