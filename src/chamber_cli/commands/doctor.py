"""Doctor command — full cluster health check in one command."""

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

COMPONENTS = ["nodes", "gpus", "network", "storage", "kubernetes"]

STATUS_ICON = {"green": "[green]✓[/green]", "yellow": "[yellow]![/yellow]", "red": "[red]✗[/red]"}
STATUS_LABEL = {"green": "[green]HEALTHY[/green]", "yellow": "[yellow]WARNING[/yellow]", "red": "[red]CRITICAL[/red]"}


def doctor(
    components: list[str] | None = typer.Option(
        None, "--component", "-c",
        help="Check specific components (nodes, gpus, network, storage, kubernetes). Default: all.",
    ),
    json: bool = typer.Option(False, "--json", help="JSON output"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show detailed findings per component"),
) -> None:
    """Full cluster health check — nodes, GPUs, network, storage, K8s.

    Runs diagnostics across all cluster components and reports green/yellow/red
    status for each. Use --component to check specific subsystems.

    Examples:
        chamber doctor
        chamber doctor --component gpus --component network
        chamber doctor --verbose --json
    """
    guard(Role.observer)

    check_list = components or COMPONENTS

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.post("/cluster/doctor", data={
                "components": check_list,
                "verbose": verbose,
            })
        finally:
            await client.close()

    try:
        data = run_async(_run())
        if json:
            output_envelope(data, json_mode=True, metadata={"components": check_list})
        else:
            _render_doctor(data, verbose)
    except ChamberAPIError as e:
        error_envelope(e.code, e.message, json_mode=json)
        raise typer.Exit(1)


def _render_doctor(data: dict, verbose: bool) -> None:
    """Render doctor results with green/yellow/red per component."""
    console.print("\n[bold]Cluster Health Report[/bold]")
    overall = data.get("overall", "unknown")
    icon = STATUS_ICON.get(overall, "?")
    label = STATUS_LABEL.get(overall, overall.upper())
    console.print(f"  Overall: {icon} {label}\n")

    for comp in data.get("components", []):
        name = comp.get("name", "unknown")
        status = comp.get("status", "unknown")
        s_icon = STATUS_ICON.get(status, "?")
        s_label = STATUS_LABEL.get(status, status.upper())
        score = comp.get("score", 0)

        console.print(f"  {s_icon} {name:<14} {s_label}  {bar_chart(score, 100)} {score}/100")

        for issue in comp.get("issues", []):
            severity = issue.get("severity", "info")
            color = {"critical": "red", "warning": "yellow", "info": "blue"}.get(severity, "white")
            console.print(f"      [{color}]{severity.upper():>8}[/{color}] {issue.get('message', '')}")

        if verbose:
            for k, v in comp.get("details", {}).items():
                console.print(f"      {k}: {v}")

    recs = data.get("recommendations", [])
    if recs:
        console.print(f"\n[bold yellow]Recommendations ({len(recs)}):[/bold yellow]")
        for i, rec in enumerate(recs, 1):
            priority = rec.get("priority", "medium")
            pcolor = {"high": "red", "medium": "yellow", "low": "green"}.get(priority, "white")
            console.print(f"  {i}. [{pcolor}][{priority.upper()}][/{pcolor}] {rec.get('action', '')}")
            if rec.get("detail"):
                console.print(f"     {rec['detail']}")

    console.print()
