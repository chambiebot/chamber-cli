"""Capacity commands — current, forecast, recommend."""

from __future__ import annotations

import typer

from chamber_cli.auth import guard
from chamber_cli.client import ChamberClient, ChamberAPIError, run_async
from chamber_cli.config import Role
from chamber_cli.formatters import error, output

app = typer.Typer(name="capacity", help="Capacity planning")


@app.command()
def current(
    json: bool = typer.Option(False, "--json", help="JSON output"),
    quiet: bool = typer.Option(False, "--quiet", help="Minimal output"),
) -> None:
    """Show current cluster capacity and utilization."""
    guard(Role.observer)

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.get("/capacity/current")
        finally:
            await client.close()

    try:
        data = run_async(_run())
        output(data, json_mode=json, quiet=quiet, title="Current Capacity")
    except ChamberAPIError as e:
        error(e.code, e.message, json_mode=json)
        raise typer.Exit(1)


@app.command()
def forecast(
    days: int = typer.Option(30, help="Forecast horizon in days"),
    json: bool = typer.Option(False, "--json", help="JSON output"),
    quiet: bool = typer.Option(False, "--quiet", help="Minimal output"),
) -> None:
    """Forecast capacity needs."""
    guard(Role.observer)

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.get("/capacity/forecast", params={"days": days})
        finally:
            await client.close()

    try:
        data = run_async(_run())
        output(data, json_mode=json, quiet=quiet, title="Capacity Forecast")
    except ChamberAPIError as e:
        error(e.code, e.message, json_mode=json)
        raise typer.Exit(1)


@app.command()
def recommend(
    json: bool = typer.Option(False, "--json", help="JSON output"),
    quiet: bool = typer.Option(False, "--quiet", help="Minimal output"),
) -> None:
    """Get capacity recommendations."""
    guard(Role.observer)

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.post("/capacity/recommend")
        finally:
            await client.close()

    try:
        data = run_async(_run())
        output(data, json_mode=json, quiet=quiet, title="Capacity Recommendations")
    except ChamberAPIError as e:
        error(e.code, e.message, json_mode=json)
        raise typer.Exit(1)
