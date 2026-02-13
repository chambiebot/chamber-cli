"""Export command — export utilization/cost reports as PDF."""

from __future__ import annotations

import os
from typing import Optional

import typer

from chamber_cli.auth import guard
from chamber_cli.client import ChamberClient, ChamberAPIError, run_async
from chamber_cli.config import Role
from chamber_cli.formatters import error, success, console

app = typer.Typer(name="export", help="Export reports")


@app.callback(invoke_without_command=True)
def export(
    format: str = typer.Option("pdf", "--format", "-f", help="Output format: pdf, csv, html"),
    range: str = typer.Option("30d", "--range", "-r", help="Time range: 7d, 30d, 90d, 6m, 1y"),
    team: Optional[str] = typer.Option(None, "--team", help="Filter by team"),
    output_path: Optional[str] = typer.Option(None, "--output", "-o", help="Output file path"),
    include_costs: bool = typer.Option(True, "--costs/--no-costs", help="Include cost data"),
    include_recommendations: bool = typer.Option(True, "--recommendations/--no-recommendations", help="Include recommendations"),
    json: bool = typer.Option(False, "--json", help="JSON output (returns download URL)"),
) -> None:
    """Export a complete utilization and cost report.

    Generates a downloadable report with GPU utilization, cost breakdown,
    team usage, and optimization recommendations.

    Examples:
        chamber export --format pdf --range 30d
        chamber export --format csv --range 90d --team ml-research
        chamber export -f pdf -r 7d -o report.pdf
        chamber export --format html --range 6m --no-recommendations
    """
    guard(Role.observer)

    valid_formats = ("pdf", "csv", "html")
    if format not in valid_formats:
        error("VALIDATION_ERROR", f"Invalid format: {format}. Must be one of: {', '.join(valid_formats)}")
        raise typer.Exit(1)

    valid_ranges = ("7d", "30d", "90d", "6m", "1y")
    if range not in valid_ranges:
        error("VALIDATION_ERROR", f"Invalid range: {range}. Must be one of: {', '.join(valid_ranges)}")
        raise typer.Exit(1)

    payload = {
        "format": format,
        "range": range,
        "include_costs": include_costs,
        "include_recommendations": include_recommendations,
    }
    if team:
        payload["team"] = team

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.post("/reports/export", data=payload)
        finally:
            await client.close()

    try:
        data = run_async(_run())

        if json:
            from chamber_cli.formatters import output as fmt_output
            fmt_output(data, json_mode=True)
            return

        download_url = data.get("download_url", "")
        file_size = data.get("file_size", "N/A")
        report_id = data.get("report_id", "N/A")

        if output_path:
            # Download the file
            async def _download() -> bytes:
                import httpx
                async with httpx.AsyncClient(timeout=60.0) as http:
                    resp = await http.get(download_url)
                    resp.raise_for_status()
                    return resp.content

            content = run_async(_download())
            with open(output_path, "wb") as f:
                f.write(content)
            success(f"Report exported to {output_path} ({file_size})")
        else:
            default_name = f"chamber-report-{range}.{format}"
            console.print(f"\n[bold]Report Generated[/bold]")
            console.print(f"  Report ID:  {report_id}")
            console.print(f"  Format:     {format.upper()}")
            console.print(f"  Range:      {range}")
            console.print(f"  Size:       {file_size}")
            console.print(f"  Download:   {download_url}")
            console.print(f"\n  Save with: chamber export -f {format} -r {range} -o {default_name}")

    except ChamberAPIError as e:
        error(e.code, e.message, json_mode=json)
        raise typer.Exit(1)
