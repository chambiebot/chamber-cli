"""Job management commands — list, submit, cancel, logs, metrics."""

from __future__ import annotations

import time
from typing import Optional

import typer

from chamber_cli.auth import guard, confirm_destructive
from chamber_cli.client import ChamberClient, ChamberAPIError, run_async
from chamber_cli.config import Role
from chamber_cli.formatters import error, output, success, bar_chart, console

app = typer.Typer(name="jobs", help="Manage training jobs")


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


@app.command("list")
def list_jobs(
    team: Optional[str] = typer.Option(None, help="Filter by team"),
    status: Optional[str] = typer.Option(None, help="Filter by status"),
    gpu_type: Optional[str] = typer.Option(None, "--gpu-type", help="Filter by GPU type"),
    json: bool = typer.Option(False, "--json", help="JSON output"),
    quiet: bool = typer.Option(False, "--quiet", help="Minimal output"),
    watch: bool = typer.Option(False, "--watch", "-w", help="Live-updating dashboard (refresh every 5s)"),
    interval: int = typer.Option(5, "--interval", help="Watch refresh interval in seconds"),
) -> None:
    """List training jobs.

    Use --watch for a live-updating terminal dashboard.
    """
    guard(Role.observer)
    params: dict[str, str] = {}
    if team:
        params["team"] = team
    if status:
        params["status"] = status
    if gpu_type:
        params["gpu_type"] = gpu_type

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.get("/jobs", params=params)
        finally:
            await client.close()

    def _fetch_and_display() -> None:
        data = run_async(_run())
        output(
            data.get("jobs", []),
            json_mode=json,
            quiet=quiet,
            title="Training Jobs",
            columns=["id", "name", "status", "team", "gpu_type", "gpus", "runtime"],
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
def submit(
    template: str = typer.Argument(help="Template ID to submit"),
    params: Optional[list[str]] = typer.Option(None, "--param", "-p", help="key=value parameters"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Validate without submitting"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation"),
    json: bool = typer.Option(False, "--json", help="JSON output"),
) -> None:
    """Submit a job from an approved template."""
    guard(Role.operator)
    parsed: dict[str, str] = {}
    for p in (params or []):
        if "=" not in p:
            error("INVALID_PARAM", f"Parameter must be key=value: {p}", json_mode=json)
            raise typer.Exit(1)
        k, v = p.split("=", 1)
        parsed[k] = v

    if not dry_run and not confirm_destructive("submit job", f"template={template}", yes):
        raise typer.Abort()

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.post("/jobs", data={
                "template_id": template,
                "parameters": parsed,
                "dry_run": dry_run,
            })
        finally:
            await client.close()

    try:
        data = run_async(_run())
        if dry_run:
            output(data, json_mode=json, title="Dry Run Result")
        else:
            success(f"Job {data.get('id', '?')} submitted", json_mode=json)
    except ChamberAPIError as e:
        error(e.code, e.message, json_mode=json)
        raise typer.Exit(1)


@app.command()
def cancel(
    job_id: str = typer.Argument(help="Job ID to cancel"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation"),
    json: bool = typer.Option(False, "--json", help="JSON output"),
) -> None:
    """Cancel a running job."""
    guard(Role.operator)
    if not confirm_destructive("cancel job", job_id, yes):
        raise typer.Abort()

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.delete(f"/jobs/{job_id}")
        finally:
            await client.close()

    try:
        run_async(_run())
        success(f"Job {job_id} cancelled", json_mode=json)
    except ChamberAPIError as e:
        error(e.code, e.message, json_mode=json)
        raise typer.Exit(1)


@app.command()
def logs(
    job_id: str = typer.Argument(help="Job ID"),
    tail: int = typer.Option(100, help="Number of lines"),
    json: bool = typer.Option(False, "--json", help="JSON output"),
) -> None:
    """View job logs."""
    guard(Role.observer)

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.get(f"/jobs/{job_id}/logs", params={"tail": tail})
        finally:
            await client.close()

    try:
        data = run_async(_run())
        if json:
            output(data, json_mode=True)
        else:
            for line in data.get("lines", []):
                typer.echo(line)
    except ChamberAPIError as e:
        error(e.code, e.message, json_mode=json)
        raise typer.Exit(1)


@app.command()
def metrics(
    job_id: str = typer.Argument(help="Job ID"),
    json: bool = typer.Option(False, "--json", help="JSON output"),
    quiet: bool = typer.Option(False, "--quiet", help="Minimal output"),
) -> None:
    """View job GPU metrics."""
    guard(Role.observer)

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.get(f"/jobs/{job_id}/metrics")
        finally:
            await client.close()

    try:
        data = run_async(_run())
        output(data, json_mode=json, quiet=quiet, title=f"Metrics: {job_id}")
    except ChamberAPIError as e:
        error(e.code, e.message, json_mode=json)
        raise typer.Exit(1)


@app.command()
def predict(
    job_id: str = typer.Argument(help="Job ID"),
    json: bool = typer.Option(False, "--json", help="JSON output"),
) -> None:
    """Predict job duration / ETA using the duration prediction API."""
    guard(Role.observer)

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.get(f"/jobs/{job_id}/predict")
        finally:
            await client.close()

    try:
        data = run_async(_run())
        if json:
            output(data, json_mode=True)
        else:
            pct = data.get("progress_pct", 0)
            console.print(f"\n[bold]Job Duration Prediction: {job_id}[/bold]")
            console.print(f"  Progress:       {bar_chart(pct, 100)} {pct}%")
            console.print(f"  Elapsed:        {data.get('elapsed', 'N/A')}")
            console.print(f"  Predicted ETA:  [bold cyan]{data.get('eta', 'N/A')}[/bold cyan]")
            console.print(f"  Total estimate: {data.get('predicted_total', 'N/A')}")
            console.print(f"  Confidence:     {data.get('confidence', 'N/A')}")
    except ChamberAPIError as e:
        error(e.code, e.message, json_mode=json)
        raise typer.Exit(1)


@app.command()
def profile(
    job_id: str = typer.Argument(help="Job ID"),
    json: bool = typer.Option(False, "--json", help="JSON output"),
) -> None:
    """Trigger a profiling session and return bottleneck analysis."""
    guard(Role.operator)

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.post(f"/jobs/{job_id}/profile")
        finally:
            await client.close()

    try:
        data = run_async(_run())
        if json:
            output(data, json_mode=True)
        else:
            console.print(f"\n[bold]Profiling Report: {job_id}[/bold]")
            console.print(f"  Status:     {data.get('status', 'N/A')}")
            console.print(f"  Duration:   {data.get('profile_duration', 'N/A')}")
            for b in data.get("bottlenecks", []):
                severity = b.get("severity", "info")
                color = {"critical": "red", "warning": "yellow"}.get(severity, "white")
                console.print(f"  [{color}]{severity.upper()}[/{color}] {b.get('component', '?')}: {b.get('detail', '')}")
            if data.get("suggestions"):
                console.print("\n[bold yellow]Suggestions:[/bold yellow]")
                for s in data["suggestions"]:
                    console.print(f"  - {s}")
    except ChamberAPIError as e:
        error(e.code, e.message, json_mode=json)
        raise typer.Exit(1)
