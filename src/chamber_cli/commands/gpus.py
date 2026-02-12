"""GPU commands — status, health, utilization by team."""

from __future__ import annotations

from typing import Optional

import typer

from chamber_cli.auth import guard
from chamber_cli.client import ChamberClient, ChamberAPIError, run_async
from chamber_cli.config import Role
from chamber_cli.formatters import error, output

app = typer.Typer(name="gpus", help="GPU status and health")


@app.command()
def status(
    json: bool = typer.Option(False, "--json", help="JSON output"),
    quiet: bool = typer.Option(False, "--quiet", help="Minimal output"),
) -> None:
    """Show GPU utilization across the cluster."""
    guard(Role.observer)

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.get("/gpus/status")
        finally:
            await client.close()

    try:
        data = run_async(_run())
        output(
            data.get("gpus", []),
            json_mode=json,
            quiet=quiet,
            title="GPU Status",
            columns=["node", "gpu_id", "type", "utilization", "memory_used", "memory_total", "status"],
        )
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
