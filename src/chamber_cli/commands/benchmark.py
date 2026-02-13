"""Benchmark command — run quick GPU benchmarks and compare to baselines."""

from __future__ import annotations

from typing import Optional

import typer

from chamber_cli.auth import guard
from chamber_cli.client import ChamberClient, ChamberAPIError, run_async
from chamber_cli.config import Role
from chamber_cli.formatters import (
    console, error_envelope, output_envelope, bar_chart, pct_color,
)


def benchmark(
    gpu_type: str = typer.Argument(help="GPU type to benchmark (e.g., A100, H100, L40S)"),
    node: Optional[str] = typer.Option(None, "--node", help="Run on a specific node"),
    tests: Optional[list[str]] = typer.Option(
        None, "--test", "-t",
        help="Specific tests to run (gemm, membw, nvlink). Default: all",
    ),
    json: bool = typer.Option(False, "--json", help="JSON output"),
) -> None:
    """Run quick GPU benchmark (GEMM, memory bandwidth, NVLink) and compare to baselines."""
    guard(Role.operator)

    all_tests = tests or ["gemm", "membw", "nvlink"]

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.post("/benchmark", data={
                "gpu_type": gpu_type,
                "node": node,
                "tests": all_tests,
            })
        finally:
            await client.close()

    try:
        data = run_async(_run())
        if json:
            output_envelope(data, json_mode=True, metadata={"gpu_type": gpu_type, "tests": all_tests})
        else:
            _render_benchmark(data, gpu_type)
    except ChamberAPIError as e:
        error_envelope(e.code, e.message, json_mode=json)
        raise typer.Exit(1)


def _render_benchmark(data: dict, gpu_type: str) -> None:
    """Render benchmark results with comparison to baselines."""
    console.print(f"\n[bold]GPU Benchmark: {gpu_type}[/bold]")
    node = data.get("node", "auto-selected")
    console.print(f"  Node: {node}")

    for result in data.get("results", []):
        test_name = result.get("test", "?")
        measured = result.get("measured", 0)
        baseline = result.get("baseline", 0)
        unit = result.get("unit", "")
        pct_of_baseline = (measured / baseline * 100) if baseline > 0 else 0

        status = "PASS" if pct_of_baseline >= 90 else ("WARN" if pct_of_baseline >= 70 else "FAIL")
        scolor = {"PASS": "green", "WARN": "yellow", "FAIL": "red"}[status]

        console.print(f"\n  [{scolor}]{status}[/{scolor}] {test_name}")
        console.print(f"    Measured:  {measured:,.1f} {unit}")
        console.print(f"    Baseline:  {baseline:,.1f} {unit}")
        console.print(f"    % of base: {bar_chart(pct_of_baseline, 100)} {pct_of_baseline:.1f}%")

    summary = data.get("summary", {})
    if summary:
        overall = summary.get("status", "unknown")
        scolor = {"pass": "green", "warn": "yellow", "fail": "red"}.get(overall, "white")
        console.print(f"\n  Overall: [{scolor}]{overall.upper()}[/{scolor}]")
        if summary.get("message"):
            console.print(f"  {summary['message']}")
