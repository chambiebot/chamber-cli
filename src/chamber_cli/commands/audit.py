"""Audit command — view recent agent actions with who/what/when."""

from __future__ import annotations

from typing import Optional

import typer

from chamber_cli.auth import guard
from chamber_cli.client import ChamberClient, ChamberAPIError, run_async
from chamber_cli.config import Role
from chamber_cli.formatters import (
    console, error_envelope, output_envelope, output_table,
)

app = typer.Typer(name="audit", help="Audit trail for agent actions")


@app.command("list")
def list_actions(
    actor: Optional[str] = typer.Option(None, "--actor", help="Filter by actor (user/agent ID)"),
    action: Optional[str] = typer.Option(None, "--action", help="Filter by action type"),
    resource: Optional[str] = typer.Option(None, "--resource", help="Filter by resource type"),
    since: Optional[str] = typer.Option(None, "--since", help="Show actions since (e.g., 1h, 24h, 7d)"),
    limit: int = typer.Option(50, "--limit", "-n", help="Max number of entries"),
    json: bool = typer.Option(False, "--json", help="JSON output"),
) -> None:
    """Show recent agent actions with who/what/when."""
    guard(Role.observer)

    params: dict[str, str] = {"limit": str(limit)}
    if actor:
        params["actor"] = actor
    if action:
        params["action"] = action
    if resource:
        params["resource"] = resource
    if since:
        params["since"] = since

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.get("/audit/actions", params=params)
        finally:
            await client.close()

    try:
        data = run_async(_run())
        if json:
            output_envelope(
                data.get("actions", []),
                json_mode=True,
                metadata={"total": data.get("total", 0), "filters": params},
            )
        else:
            _render_audit(data)
    except ChamberAPIError as e:
        error_envelope(e.code, e.message, json_mode=json)
        raise typer.Exit(1)


def _render_audit(data: dict) -> None:
    """Render audit trail as a table."""
    actions = data.get("actions", [])
    if not actions:
        console.print("[dim]No actions found.[/dim]")
        return

    output_table(
        title=f"Audit Trail ({data.get('total', len(actions))} total)",
        columns=["Timestamp", "Actor", "Action", "Resource", "Detail", "Status"],
        rows=[
            [
                a.get("timestamp", ""),
                a.get("actor", ""),
                a.get("action", ""),
                a.get("resource", ""),
                a.get("detail", ""),
                a.get("status", ""),
            ]
            for a in actions
        ],
        styles=["dim", "cyan", "bold", "green", "white", "yellow"],
    )


@app.command("show")
def show_action(
    action_id: str = typer.Argument(help="Action ID to inspect"),
    json: bool = typer.Option(False, "--json", help="JSON output"),
) -> None:
    """Show details of a specific audit action."""
    guard(Role.observer)

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.get(f"/audit/actions/{action_id}")
        finally:
            await client.close()

    try:
        data = run_async(_run())
        output_envelope(data, json_mode=json, title=f"Audit Action: {action_id}")
    except ChamberAPIError as e:
        error_envelope(e.code, e.message, json_mode=json)
        raise typer.Exit(1)
