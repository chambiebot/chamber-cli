"""Migrate command — safely migrate a training job to a different node."""

from __future__ import annotations

from typing import Optional

import typer

from chamber_cli.auth import guard, confirm_destructive
from chamber_cli.client import ChamberClient, ChamberAPIError, run_async
from chamber_cli.config import Role
from chamber_cli.formatters import (
    console, error_envelope, output_envelope,
)


def migrate(
    job_id: str = typer.Argument(help="Job ID to migrate"),
    to: str = typer.Option(..., "--to", help="Target node name"),
    checkpoint: bool = typer.Option(True, "--checkpoint/--no-checkpoint", help="Checkpoint before migration"),
    grace_period: int = typer.Option(120, "--grace-period", help="Grace period in seconds"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Validate without migrating"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation"),
    json: bool = typer.Option(False, "--json", help="JSON output"),
) -> None:
    """Safely migrate a training job to a different node.

    Steps: checkpoint current state -> stop on source -> restart on target node.
    """
    guard(Role.operator)

    if not dry_run and not confirm_destructive("migrate job", f"{job_id} -> {to}", yes):
        raise typer.Abort()

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.post(f"/jobs/{job_id}/migrate", data={
                "target_node": to,
                "checkpoint": checkpoint,
                "grace_period": grace_period,
                "dry_run": dry_run,
            })
        finally:
            await client.close()

    try:
        data = run_async(_run())
        if json:
            output_envelope(data, json_mode=True, metadata={"job_id": job_id, "target_node": to})
        elif dry_run:
            _render_dry_run(data, job_id, to)
        else:
            _render_migration(data, job_id, to)
    except ChamberAPIError as e:
        error_envelope(e.code, e.message, json_mode=json)
        raise typer.Exit(1)


def _render_dry_run(data: dict, job_id: str, target: str) -> None:
    """Render dry-run migration check."""
    console.print(f"\n[bold]Migration Dry Run: {job_id} -> {target}[/bold]")
    feasible = data.get("feasible", False)
    color = "green" if feasible else "red"
    console.print(f"  Feasible: [{color}]{feasible}[/{color}]")
    if data.get("estimated_downtime"):
        console.print(f"  Est. downtime: {data['estimated_downtime']}")
    if data.get("checkpoint_size"):
        console.print(f"  Checkpoint size: {data['checkpoint_size']}")
    for issue in data.get("issues", []):
        console.print(f"  [yellow]WARNING[/yellow] {issue}")


def _render_migration(data: dict, job_id: str, target: str) -> None:
    """Render migration progress."""
    console.print(f"\n[bold]Migration Started: {job_id} -> {target}[/bold]")
    status = data.get("status", "unknown")
    color = {"in_progress": "yellow", "completed": "green", "failed": "red"}.get(status, "white")
    console.print(f"  Status: [{color}]{status}[/{color}]")
    if data.get("migration_id"):
        console.print(f"  Migration ID: {data['migration_id']}")
    if data.get("checkpoint_path"):
        console.print(f"  Checkpoint: {data['checkpoint_path']}")
    console.print(f"\n  Track with: chamber jobs logs {job_id}")
