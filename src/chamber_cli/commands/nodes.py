"""Node management — list, health-check, cordon, drain, uncordon."""

from __future__ import annotations

from typing import Optional

import typer

from chamber_cli.auth import guard, confirm_destructive
from chamber_cli.client import ChamberClient, ChamberAPIError, run_async
from chamber_cli.config import Role
from chamber_cli.formatters import error, output, success

app = typer.Typer(name="nodes", help="Manage cluster nodes")


@app.command("list")
def list_nodes(
    json: bool = typer.Option(False, "--json", help="JSON output"),
    quiet: bool = typer.Option(False, "--quiet", help="Minimal output"),
) -> None:
    """List cluster nodes with health scores."""
    guard(Role.observer)

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.get("/nodes")
        finally:
            await client.close()

    try:
        data = run_async(_run())
        output(
            data.get("nodes", []),
            json_mode=json,
            quiet=quiet,
            title="Cluster Nodes",
            columns=["name", "status", "gpus", "gpu_type", "health_score", "cordoned"],
        )
    except ChamberAPIError as e:
        error(e.code, e.message, json_mode=json)
        raise typer.Exit(1)


@app.command("health-check")
def health_check(
    node: str = typer.Argument(help="Node name"),
    json: bool = typer.Option(False, "--json", help="JSON output"),
) -> None:
    """Run detailed health check on a node."""
    guard(Role.observer)

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.get(f"/nodes/{node}/health")
        finally:
            await client.close()

    try:
        data = run_async(_run())
        output(data, json_mode=json, title=f"Health: {node}")
    except ChamberAPIError as e:
        error(e.code, e.message, json_mode=json)
        raise typer.Exit(1)


@app.command()
def cordon(
    node: str = typer.Argument(help="Node name"),
    reason: str = typer.Option("", help="Reason for cordoning"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Check without cordoning"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation"),
    json: bool = typer.Option(False, "--json", help="JSON output"),
) -> None:
    """Cordon a node (prevent new scheduling)."""
    guard(Role.operator)
    if not dry_run and not confirm_destructive("cordon", node, yes):
        raise typer.Abort()

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.post(f"/nodes/{node}/cordon", data={
                "reason": reason,
                "dry_run": dry_run,
            })
        finally:
            await client.close()

    try:
        data = run_async(_run())
        if dry_run:
            output(data, json_mode=json, title=f"Cordon Dry Run: {node}")
        else:
            success(f"Node {node} cordoned", json_mode=json)
    except ChamberAPIError as e:
        error(e.code, e.message, json_mode=json)
        raise typer.Exit(1)


@app.command()
def drain(
    node: str = typer.Argument(help="Node name"),
    grace_period: int = typer.Option(300, help="Grace period in seconds"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Check without draining"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation"),
    json: bool = typer.Option(False, "--json", help="JSON output"),
) -> None:
    """Drain a node (evict workloads gracefully)."""
    guard(Role.operator)
    if not dry_run and not confirm_destructive("drain", node, yes):
        raise typer.Abort()

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.post(f"/nodes/{node}/drain", data={
                "grace_period": grace_period,
                "dry_run": dry_run,
            })
        finally:
            await client.close()

    try:
        data = run_async(_run())
        if dry_run:
            output(data, json_mode=json, title=f"Drain Dry Run: {node}")
        else:
            success(f"Node {node} draining (grace={grace_period}s)", json_mode=json)
    except ChamberAPIError as e:
        error(e.code, e.message, json_mode=json)
        raise typer.Exit(1)


@app.command()
def uncordon(
    node: str = typer.Argument(help="Node name"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation"),
    json: bool = typer.Option(False, "--json", help="JSON output"),
) -> None:
    """Uncordon a node (re-enable scheduling)."""
    guard(Role.operator)
    if not confirm_destructive("uncordon", node, yes):
        raise typer.Abort()

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.post(f"/nodes/{node}/uncordon")
        finally:
            await client.close()

    try:
        run_async(_run())
        success(f"Node {node} uncordoned", json_mode=json)
    except ChamberAPIError as e:
        error(e.code, e.message, json_mode=json)
        raise typer.Exit(1)
