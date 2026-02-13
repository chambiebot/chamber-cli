"""Diagnose command — auto-diagnose a failing/slow job."""

from __future__ import annotations

from typing import Optional

import typer

from chamber_cli.auth import guard
from chamber_cli.client import ChamberClient, ChamberAPIError, run_async
from chamber_cli.config import Role
from chamber_cli.formatters import (
    console, error_envelope, output_envelope,
    bar_chart,
)


def diagnose(
    job_id: str = typer.Argument(help="Job ID to diagnose"),
    checks: Optional[list[str]] = typer.Option(
        None, "--check", "-c",
        help="Specific checks to run (gpu, memory, dataloader, nccl, straggler). Default: all",
    ),
    json: bool = typer.Option(False, "--json", help="JSON output"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show detailed check output"),
) -> None:
    """Auto-diagnose a failing or slow job.

    Checks GPU health, memory pressure, data loading bottlenecks,
    NCCL communication issues, and straggler detection.
    """
    guard(Role.observer)

    all_checks = checks or ["gpu", "memory", "dataloader", "nccl", "straggler"]

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.post(f"/jobs/{job_id}/diagnose", data={
                "checks": all_checks,
                "verbose": verbose,
            })
        finally:
            await client.close()

    try:
        data = run_async(_run())
        if json:
            output_envelope(data, json_mode=True, metadata={"job_id": job_id, "checks": all_checks})
        else:
            _render_diagnosis(data, job_id, verbose)
    except ChamberAPIError as e:
        error_envelope(e.code, e.message, json_mode=json)
        raise typer.Exit(1)


def _render_diagnosis(data: dict, job_id: str, verbose: bool) -> None:
    """Render diagnosis results with severity-colored output."""
    console.print(f"\n[bold]Diagnosis Report: {job_id}[/bold]")
    overall = data.get("overall_status", "unknown")
    color_map = {"healthy": "green", "degraded": "yellow", "critical": "red"}
    color = color_map.get(overall, "white")
    console.print(f"  Overall: [{color}]{overall.upper()}[/{color}]")

    for check in data.get("checks", []):
        name = check.get("name", "?")
        status = check.get("status", "unknown")
        scolor = color_map.get(status, "white")
        score = check.get("score", 0)
        console.print(f"\n  [{scolor}]{status.upper():>10}[/{scolor}] {name}")
        console.print(f"             Score: {bar_chart(score, 100)} {score}/100")

        if check.get("details") and verbose:
            for k, v in check["details"].items():
                console.print(f"             {k}: {v}")

        for finding in check.get("findings", []):
            severity = finding.get("severity", "info")
            fcolor = {"critical": "red", "warning": "yellow", "info": "blue"}.get(severity, "white")
            console.print(f"             [{fcolor}]{severity.upper()}[/{fcolor}] {finding.get('message', '')}")

    recommendations = data.get("recommendations", [])
    if recommendations:
        console.print(f"\n[bold yellow]Recommendations ({len(recommendations)}):[/bold yellow]")
        for i, rec in enumerate(recommendations, 1):
            priority = rec.get("priority", "medium")
            pcolor = {"high": "red", "medium": "yellow", "low": "green"}.get(priority, "white")
            console.print(f"  {i}. [{pcolor}][{priority.upper()}][/{pcolor}] {rec.get('action', '')}")
            if rec.get("detail"):
                console.print(f"     {rec['detail']}")
