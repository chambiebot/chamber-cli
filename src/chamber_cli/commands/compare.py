"""Compare command — compare two training runs side by side."""

from __future__ import annotations

import typer

from chamber_cli.auth import guard
from chamber_cli.client import ChamberClient, ChamberAPIError, run_async
from chamber_cli.config import Role
from chamber_cli.formatters import (
    console,
    error_envelope,
    output_envelope,
    bar_chart,
)


def compare(
    job1: str = typer.Argument(help="First job ID"),
    job2: str = typer.Argument(help="Second job ID"),
    json: bool = typer.Option(False, "--json", help="JSON output"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show per-GPU breakdown"),
) -> None:
    """Compare two training runs side by side.

    Shows duration, GPU utilization, cost, throughput, and highlights
    which run performed better on each metric.

    Examples:
        chamber compare job-abc123 job-def456
        chamber compare job-abc123 job-def456 --json
        chamber compare job-abc123 job-def456 --verbose
    """
    guard(Role.observer)

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.post("/jobs/compare", data={
                "job_ids": [job1, job2],
                "verbose": verbose,
            })
        finally:
            await client.close()

    try:
        data = run_async(_run())
        if json:
            output_envelope(data, json_mode=True, metadata={"jobs": [job1, job2]})
        else:
            _render_comparison(data, job1, job2, verbose)
    except ChamberAPIError as e:
        error_envelope(e.code, e.message, json_mode=json)
        raise typer.Exit(1)


def _render_comparison(data: dict, job1: str, job2: str, verbose: bool) -> None:
    """Render side-by-side comparison of two jobs."""
    console.print(f"\n[bold]Training Run Comparison[/bold]")
    console.print(f"  Job A: [cyan]{job1}[/cyan]")
    console.print(f"  Job B: [cyan]{job2}[/cyan]\n")

    a = data.get("job_a", {})
    b = data.get("job_b", {})

    metrics = [
        ("Name", "name", None),
        ("Status", "status", None),
        ("Duration", "duration", "lower"),
        ("GPU Count", "gpu_count", None),
        ("GPU Type", "gpu_type", None),
        ("Avg GPU Util %", "avg_gpu_utilization", "higher"),
        ("Peak GPU Util %", "peak_gpu_utilization", "higher"),
        ("Avg Memory %", "avg_memory_utilization", "lower"),
        ("Throughput", "throughput", "higher"),
        ("Total GPU Hours", "gpu_hours", "lower"),
        ("Cost", "cost", "lower"),
        ("Samples/sec", "samples_per_sec", "higher"),
        ("Final Loss", "final_loss", "lower"),
    ]

    header = f"  {'Metric':<20} {'Job A':>18} {'Job B':>18}  {'Winner':>8}"
    console.print(header)
    console.print(f"  {'─' * 20} {'─' * 18} {'─' * 18}  {'─' * 8}")

    for label, key, better in metrics:
        val_a = a.get(key, "N/A")
        val_b = b.get(key, "N/A")
        winner = ""
        if better and val_a != "N/A" and val_b != "N/A":
            try:
                fa, fb = float(val_a), float(val_b)
                if better == "higher":
                    winner = "[green]A[/green]" if fa > fb else "[green]B[/green]" if fb > fa else "="
                else:
                    winner = "[green]A[/green]" if fa < fb else "[green]B[/green]" if fb < fa else "="
            except (ValueError, TypeError):
                pass
        console.print(f"  {label:<20} {str(val_a):>18} {str(val_b):>18}  {winner:>8}")

    diffs = data.get("differences", [])
    if diffs:
        console.print(f"\n[bold yellow]Key Differences:[/bold yellow]")
        for d in diffs:
            console.print(f"  - {d}")

    if verbose:
        for job_key, job_id in [("job_a_gpus", job1), ("job_b_gpus", job2)]:
            gpu_data = data.get(job_key, [])
            if gpu_data:
                console.print(f"\n[bold]Per-GPU Breakdown: {job_id}[/bold]")
                for g in gpu_data:
                    util = g.get("utilization", 0)
                    console.print(
                        f"  GPU {g.get('gpu_id', '?')}: "
                        f"{bar_chart(util, 100)} {util}%"
                    )

    console.print()
