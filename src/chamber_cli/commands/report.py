"""Report command — generate weekly/monthly utilization reports."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

import typer

from chamber_cli.auth import guard
from chamber_cli.client import ChamberClient, ChamberAPIError, run_async
from chamber_cli.config import Role
from chamber_cli.formatters import (
    console,
    error_envelope,
    output_envelope,
)

app = typer.Typer(name="report", help="Generate utilization reports")


@app.command("weekly")
def weekly(
    team: Optional[str] = typer.Option(None, "--team", help="Filter by team"),
    output_file: Optional[str] = typer.Option(None, "--output", "-o", help="Write report to file"),
    html: bool = typer.Option(False, "--html", help="Generate HTML report instead of markdown"),
    json_out: bool = typer.Option(False, "--json", help="JSON output"),
) -> None:
    """Generate a weekly utilization report.

    Produces a markdown (or HTML) report with GPU hours, cost breakdown,
    top jobs, idle GPU analysis, and optimization recommendations.

    Examples:
        chamber report weekly
        chamber report weekly --team ml-research --output report.md
        chamber report weekly --html --output report.html
        chamber report weekly --json
    """
    guard(Role.observer)

    params: dict[str, str] = {"period": "weekly"}
    if team:
        params["team"] = team
    if html:
        params["format"] = "html"

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.get("/reports/utilization", params=params)
        finally:
            await client.close()

    try:
        data = run_async(_run())
        if json_out:
            output_envelope(data, json_mode=True, metadata={"period": "weekly", "team": team})
            return

        report_text = _build_markdown(data)
        if html:
            report_text = _build_html(data)

        if output_file:
            with open(output_file, "w") as f:
                f.write(report_text)
            console.print(f"[bold green]Report written to {output_file}[/bold green]")
        else:
            console.print(report_text)
    except ChamberAPIError as e:
        error_envelope(e.code, e.message, json_mode=json_out)
        raise typer.Exit(1)


@app.command("monthly")
def monthly(
    team: Optional[str] = typer.Option(None, "--team", help="Filter by team"),
    output_file: Optional[str] = typer.Option(None, "--output", "-o", help="Write report to file"),
    html: bool = typer.Option(False, "--html", help="Generate HTML report instead of markdown"),
    json_out: bool = typer.Option(False, "--json", help="JSON output"),
) -> None:
    """Generate a monthly utilization report.

    Same format as weekly but covers the full month.

    Examples:
        chamber report monthly
        chamber report monthly --team platform --output monthly.md
    """
    guard(Role.observer)

    params: dict[str, str] = {"period": "monthly"}
    if team:
        params["team"] = team
    if html:
        params["format"] = "html"

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.get("/reports/utilization", params=params)
        finally:
            await client.close()

    try:
        data = run_async(_run())
        if json_out:
            output_envelope(data, json_mode=True, metadata={"period": "monthly", "team": team})
            return

        report_text = _build_markdown(data)
        if html:
            report_text = _build_html(data)

        if output_file:
            with open(output_file, "w") as f:
                f.write(report_text)
            console.print(f"[bold green]Report written to {output_file}[/bold green]")
        else:
            console.print(report_text)
    except ChamberAPIError as e:
        error_envelope(e.code, e.message, json_mode=json_out)
        raise typer.Exit(1)


def _build_markdown(data: dict) -> str:
    """Build a markdown utilization report from API data."""
    period = data.get("period", "weekly")
    start = data.get("start_date", "N/A")
    end = data.get("end_date", "N/A")
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    lines = [
        f"# GPU Utilization Report ({period.title()})",
        f"**Period:** {start} to {end}  ",
        f"**Generated:** {now}",
        "",
        "## Summary",
        "",
        f"| Metric | Value |",
        f"|--------|-------|",
    ]
    summary = data.get("summary", {})
    for key, val in summary.items():
        label = key.replace("_", " ").title()
        lines.append(f"| {label} | {val} |")

    lines += ["", "## Top Jobs by GPU Hours", ""]
    top_jobs = data.get("top_jobs", [])
    if top_jobs:
        lines.append("| Rank | Job | Team | GPU Hours | Cost |")
        lines.append("|------|-----|------|-----------|------|")
        for i, job in enumerate(top_jobs, 1):
            lines.append(
                f"| {i} | {job.get('name', 'N/A')} | {job.get('team', 'N/A')} "
                f"| {job.get('gpu_hours', 'N/A')} | {job.get('cost', 'N/A')} |"
            )
    else:
        lines.append("No jobs in this period.")

    lines += ["", "## Utilization by Team", ""]
    teams = data.get("by_team", [])
    if teams:
        lines.append("| Team | GPU Hours | Avg Util % | Cost |")
        lines.append("|------|-----------|------------|------|")
        for t in teams:
            lines.append(
                f"| {t.get('team', 'N/A')} | {t.get('gpu_hours', 'N/A')} "
                f"| {t.get('avg_utilization', 'N/A')}% | {t.get('cost', 'N/A')} |"
            )

    recs = data.get("recommendations", [])
    if recs:
        lines += ["", "## Recommendations", ""]
        for i, rec in enumerate(recs, 1):
            priority = rec.get("priority", "medium").upper()
            lines.append(f"{i}. **[{priority}]** {rec.get('action', '')}")
            if rec.get("detail"):
                lines.append(f"   {rec['detail']}")

    lines += ["", "---", f"*Generated by Chamber CLI v0.4.0*", ""]
    return "\n".join(lines)


def _build_html(data: dict) -> str:
    """Build a simple HTML utilization report from API data."""
    md = _build_markdown(data)
    # Simple markdown-to-HTML conversion for tables and headers
    html_lines = [
        "<!DOCTYPE html>",
        '<html><head><meta charset="utf-8">',
        "<title>Chamber GPU Utilization Report</title>",
        "<style>",
        "body{font-family:system-ui,sans-serif;max-width:900px;margin:2em auto;padding:0 1em;color:#1a1a1a}",
        "table{border-collapse:collapse;width:100%;margin:1em 0}",
        "th,td{border:1px solid #ddd;padding:8px 12px;text-align:left}",
        "th{background:#f5f5f5;font-weight:600}",
        "tr:nth-child(even){background:#fafafa}",
        "h1{color:#0f172a}h2{color:#334155;border-bottom:1px solid #e2e8f0;padding-bottom:4px}",
        "</style></head><body>",
    ]
    in_table = False
    for line in md.split("\n"):
        if line.startswith("# "):
            html_lines.append(f"<h1>{line[2:]}</h1>")
        elif line.startswith("## "):
            html_lines.append(f"<h2>{line[3:]}</h2>")
        elif line.startswith("|") and "---" in line:
            continue  # skip separator rows
        elif line.startswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if not in_table:
                html_lines.append("<table><thead><tr>")
                html_lines.append("".join(f"<th>{c}</th>" for c in cells))
                html_lines.append("</tr></thead><tbody>")
                in_table = True
            else:
                html_lines.append("<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
        else:
            if in_table:
                html_lines.append("</tbody></table>")
                in_table = False
            if line.startswith("**"):
                html_lines.append(f"<p><strong>{line.strip('*')}</strong></p>")
            elif line.startswith("---"):
                html_lines.append("<hr>")
            elif line.strip():
                html_lines.append(f"<p>{line}</p>")
    if in_table:
        html_lines.append("</tbody></table>")
    html_lines.append("</body></html>")
    return "\n".join(html_lines)
