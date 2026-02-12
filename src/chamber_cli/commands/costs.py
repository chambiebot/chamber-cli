"""Cost commands — summary, by-team, by-job, forecast."""

from __future__ import annotations

from typing import Optional

import typer

from chamber_cli.auth import guard
from chamber_cli.client import ChamberClient, ChamberAPIError, run_async
from chamber_cli.config import Role
from chamber_cli.formatters import error, output

app = typer.Typer(name="costs", help="Cost tracking and forecasting")


@app.command()
def summary(
    period: str = typer.Option("month", help="Period: day, week, month"),
    json: bool = typer.Option(False, "--json", help="JSON output"),
    quiet: bool = typer.Option(False, "--quiet", help="Minimal output"),
) -> None:
    """Org-wide cost summary."""
    guard(Role.observer)

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.get("/costs/summary", params={"period": period})
        finally:
            await client.close()

    try:
        data = run_async(_run())
        output(data, json_mode=json, quiet=quiet, title="Cost Summary")
    except ChamberAPIError as e:
        error(e.code, e.message, json_mode=json)
        raise typer.Exit(1)


@app.command("by-team")
def by_team(
    period: str = typer.Option("month", help="Period: day, week, month"),
    json: bool = typer.Option(False, "--json", help="JSON output"),
    quiet: bool = typer.Option(False, "--quiet", help="Minimal output"),
) -> None:
    """Cost breakdown by team."""
    guard(Role.observer)

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.get("/costs/by-team", params={"period": period})
        finally:
            await client.close()

    try:
        data = run_async(_run())
        output(
            data.get("teams", []),
            json_mode=json,
            quiet=quiet,
            title="Costs by Team",
            columns=["team", "gpu_hours", "cost", "pct_of_total"],
        )
    except ChamberAPIError as e:
        error(e.code, e.message, json_mode=json)
        raise typer.Exit(1)


@app.command("by-job")
def by_job(
    team: Optional[str] = typer.Option(None, help="Filter by team"),
    json: bool = typer.Option(False, "--json", help="JSON output"),
    quiet: bool = typer.Option(False, "--quiet", help="Minimal output"),
) -> None:
    """Cost breakdown by job."""
    guard(Role.observer)
    params: dict[str, str] = {}
    if team:
        params["team"] = team

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.get("/costs/by-job", params=params)
        finally:
            await client.close()

    try:
        data = run_async(_run())
        output(
            data.get("jobs", []),
            json_mode=json,
            quiet=quiet,
            title="Costs by Job",
            columns=["job_id", "name", "team", "gpu_hours", "cost"],
        )
    except ChamberAPIError as e:
        error(e.code, e.message, json_mode=json)
        raise typer.Exit(1)


@app.command()
def forecast(
    days: int = typer.Option(30, help="Forecast horizon in days"),
    json: bool = typer.Option(False, "--json", help="JSON output"),
    quiet: bool = typer.Option(False, "--quiet", help="Minimal output"),
) -> None:
    """Forecast projected spend."""
    guard(Role.observer)

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.get("/costs/forecast", params={"days": days})
        finally:
            await client.close()

    try:
        data = run_async(_run())
        output(data, json_mode=json, quiet=quiet, title="Cost Forecast")
    except ChamberAPIError as e:
        error(e.code, e.message, json_mode=json)
        raise typer.Exit(1)
