"""Optimize command — one-command job optimization with bottleneck analysis."""

from __future__ import annotations

from typing import Optional

import typer

from chamber_cli.auth import guard
from chamber_cli.client import ChamberClient, ChamberAPIError, run_async
from chamber_cli.config import Role
from chamber_cli.formatters import error, output, console, bar_chart, pct_color

app = typer.Typer(name="optimize", help="Optimize training jobs")


@app.callback(invoke_without_command=True)
def optimize(
    job_id: str = typer.Argument(help="Job ID to optimize"),
    apply: bool = typer.Option(False, "--apply", help="Apply suggested changes automatically"),
    json: bool = typer.Option(False, "--json", help="JSON output"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation"),
) -> None:
    """Profile a job, analyze bottlenecks, and suggest config changes.

    Runs a full optimization pass: profiles GPU/CPU/IO, identifies
    bottlenecks, and recommends specific config changes with estimated speedup.

    Examples:
        chamber optimize job-abc123
        chamber optimize job-abc123 --apply --yes
        chamber optimize job-abc123 --json
    """
    guard(Role.operator)

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.post(f"/jobs/{job_id}/optimize")
        finally:
            await client.close()

    try:
        data = run_async(_run())
        if json:
            output(data, json_mode=True)
            return

        console.print(f"\n[bold]Optimization Report: {job_id}[/bold]\n")

        # Current config
        current = data.get("current_config", {})
        if current:
            console.print("[bold cyan]Current Configuration[/bold cyan]")
            for k, v in current.items():
                console.print(f"  {k}: {v}")
            console.print()

        # Bottlenecks
        bottlenecks = data.get("bottlenecks", [])
        if bottlenecks:
            console.print("[bold yellow]Bottlenecks Detected[/bold yellow]")
            for b in bottlenecks:
                severity = b.get("severity", "info")
                color = {"critical": "red", "warning": "yellow", "info": "blue"}.get(severity, "white")
                impact = b.get("impact_pct", 0)
                console.print(
                    f"  [{color}]{severity.upper():>8}[/{color}] "
                    f"{b.get('component', '?')}: {b.get('detail', '')} "
                    f"(impact: {impact}%)"
                )
            console.print()

        # Recommendations
        recommendations = data.get("recommendations", [])
        if recommendations:
            console.print("[bold green]Recommended Changes[/bold green]")
            for i, rec in enumerate(recommendations, 1):
                speedup = rec.get("estimated_speedup", "N/A")
                console.print(f"  {i}. [bold]{rec.get('parameter', '?')}[/bold]")
                console.print(f"     Current: {rec.get('current_value', '?')}")
                console.print(f"     Suggested: [bold cyan]{rec.get('suggested_value', '?')}[/bold cyan]")
                console.print(f"     Reason: {rec.get('reason', '')}")
                console.print(f"     Est. speedup: [bold green]{speedup}[/bold green]")
            console.print()

        # Overall estimate
        total_speedup = data.get("total_estimated_speedup", "N/A")
        console.print(f"[bold]Total estimated speedup: [bold green]{total_speedup}[/bold green][/bold]")

        if apply and recommendations:
            if yes or typer.confirm("Apply these changes?"):
                async def _apply() -> dict:
                    client = ChamberClient()
                    try:
                        changes = {r["parameter"]: r["suggested_value"] for r in recommendations if "parameter" in r and "suggested_value" in r}
                        return await client.post(f"/jobs/{job_id}/optimize/apply", data={"changes": changes})
                    finally:
                        await client.close()

                result = run_async(_apply())
                console.print(f"\n[bold green]Changes applied successfully.[/bold green]")
                if result.get("restart_required"):
                    console.print("[yellow]Note: Job restart required for changes to take effect.[/yellow]")

    except ChamberAPIError as e:
        error(e.code, e.message, json_mode=json)
        raise typer.Exit(1)
