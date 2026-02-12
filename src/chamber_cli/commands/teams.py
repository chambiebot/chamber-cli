"""Team commands — list, usage, quotas."""

from __future__ import annotations

from typing import Optional

import typer

from chamber_cli.auth import guard
from chamber_cli.client import ChamberClient, ChamberAPIError, run_async
from chamber_cli.config import Role
from chamber_cli.formatters import error, output

app = typer.Typer(name="teams", help="Team management")


@app.command("list")
def list_teams(
    json: bool = typer.Option(False, "--json", help="JSON output"),
    quiet: bool = typer.Option(False, "--quiet", help="Minimal output"),
) -> None:
    """List teams in the org."""
    guard(Role.observer)

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.get("/teams")
        finally:
            await client.close()

    try:
        data = run_async(_run())
        output(
            data.get("teams", []),
            json_mode=json,
            quiet=quiet,
            title="Teams",
            columns=["id", "name", "members", "gpu_quota", "gpu_used"],
        )
    except ChamberAPIError as e:
        error(e.code, e.message, json_mode=json)
        raise typer.Exit(1)


@app.command()
def usage(
    team: str = typer.Argument(help="Team name or ID"),
    period: str = typer.Option("month", help="Period: day, week, month"),
    json: bool = typer.Option(False, "--json", help="JSON output"),
    quiet: bool = typer.Option(False, "--quiet", help="Minimal output"),
) -> None:
    """Show team GPU usage."""
    guard(Role.observer)

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.get(f"/teams/{team}/usage", params={"period": period})
        finally:
            await client.close()

    try:
        data = run_async(_run())
        output(data, json_mode=json, quiet=quiet, title=f"Usage: {team}")
    except ChamberAPIError as e:
        error(e.code, e.message, json_mode=json)
        raise typer.Exit(1)


@app.command()
def quotas(
    team: str = typer.Argument(help="Team name or ID"),
    set_gpu: Optional[int] = typer.Option(None, "--set-gpu", help="Set GPU quota"),
    json: bool = typer.Option(False, "--json", help="JSON output"),
    quiet: bool = typer.Option(False, "--quiet", help="Minimal output"),
) -> None:
    """View or modify team quotas (admin only for writes)."""
    if set_gpu is not None:
        guard(Role.admin)

        async def _set() -> dict:
            client = ChamberClient()
            try:
                return await client.post(f"/teams/{team}/quotas", data={"gpu_quota": set_gpu})
            finally:
                await client.close()

        try:
            data = run_async(_set())
            output(data, json_mode=json, quiet=quiet, title=f"Updated Quotas: {team}")
        except ChamberAPIError as e:
            error(e.code, e.message, json_mode=json)
            raise typer.Exit(1)
    else:
        guard(Role.admin)

        async def _get() -> dict:
            client = ChamberClient()
            try:
                return await client.get(f"/teams/{team}/quotas")
            finally:
                await client.close()

        try:
            data = run_async(_get())
            output(data, json_mode=json, quiet=quiet, title=f"Quotas: {team}")
        except ChamberAPIError as e:
            error(e.code, e.message, json_mode=json)
            raise typer.Exit(1)
