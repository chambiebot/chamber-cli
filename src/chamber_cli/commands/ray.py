"""Ray cluster commands — status, jobs, actors, GPU mapping."""

from __future__ import annotations

from typing import Optional

import typer

from chamber_cli.auth import guard
from chamber_cli.client import ChamberClient, ChamberAPIError, run_async
from chamber_cli.config import Role
from chamber_cli.formatters import bar_chart, console, error, output, sparkline


app = typer.Typer(name="ray", help="Ray cluster management")


@app.command()
def status(
    json: bool = typer.Option(False, "--json", help="JSON output"),
) -> None:
    """Show Ray cluster info — head node, workers, GPU mapping."""
    guard(Role.observer)

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.get("/ray/status")
        finally:
            await client.close()

    try:
        data = run_async(_run())
        if json:
            output(data, json_mode=True)
        else:
            _render_ray_status(data)
    except ChamberAPIError as e:
        error(e.code, e.message, json_mode=json)
        raise typer.Exit(1)


def _render_ray_status(data: dict) -> None:
    """Pretty-print Ray cluster status."""
    console.print("\n[bold]Ray Cluster Status[/bold]")
    console.print(f"  Head node:  {data.get('head_node', 'N/A')}")
    console.print(f"  Version:    {data.get('ray_version', 'N/A')}")
    console.print(f"  Workers:    {data.get('num_workers', 0)}")
    console.print(f"  Total GPUs: {data.get('total_gpus', 0)}")
    console.print(f"  Used GPUs:  {data.get('used_gpus', 0)}")
    total = data.get("total_gpus", 0)
    used = data.get("used_gpus", 0)
    if total > 0:
        console.print(f"  Utilization: {bar_chart(used, total)} {used}/{total}")

    actors = data.get("actors", [])
    if actors:
        console.print(f"\n  [bold]Actors ({len(actors)}):[/bold]")
        for a in actors:
            console.print(f"    {a.get('name', '?'):30s} gpus={a.get('gpus', 0)}  state={a.get('state', '?')}")

    gpu_map = data.get("gpu_mapping", [])
    if gpu_map:
        console.print("\n  [bold]GPU Mapping:[/bold]")
        for g in gpu_map:
            console.print(f"    {g.get('node', '?')}:{g.get('gpu_id', '?')} -> {g.get('actor', 'idle')}")


@app.command("jobs")
def ray_jobs(
    status_filter: Optional[str] = typer.Option(None, "--status", help="Filter by status"),
    json: bool = typer.Option(False, "--json", help="JSON output"),
    quiet: bool = typer.Option(False, "--quiet", help="Minimal output"),
) -> None:
    """List Ray Train jobs with progress."""
    guard(Role.observer)
    params: dict[str, str] = {}
    if status_filter:
        params["status"] = status_filter

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.get("/ray/jobs", params=params)
        finally:
            await client.close()

    try:
        data = run_async(_run())
        if json:
            output(data.get("jobs", []), json_mode=True)
        elif quiet:
            pass
        else:
            _render_ray_jobs(data.get("jobs", []))
    except ChamberAPIError as e:
        error(e.code, e.message, json_mode=json)
        raise typer.Exit(1)


def _render_ray_jobs(jobs: list[dict]) -> None:
    """Pretty-print Ray Train jobs with progress bars."""
    if not jobs:
        console.print("[dim]No Ray jobs found[/dim]")
        return
    console.print("\n[bold]Ray Train Jobs[/bold]")
    for j in jobs:
        pct = j.get("progress_pct", 0)
        name = j.get("name", j.get("id", "?"))
        status_str = j.get("status", "?")
        epoch_info = ""
        if "current_epoch" in j:
            epoch_info = f" epoch {j['current_epoch']}/{j.get('total_epochs', '?')}"
        history = j.get("loss_history", [])
        spark = f"  loss: {sparkline(history)}" if history else ""
        console.print(f"  {name:30s} [{status_str}] {bar_chart(pct, 100)} {pct}%{epoch_info}{spark}")
