"""Rich tables, progress bars, colored output."""

from __future__ import annotations

import json
import sys
from typing import Any

from rich.console import Console
from rich.table import Table

console = Console()
err_console = Console(stderr=True)


def output_json(data: Any) -> None:
    console.print_json(json.dumps(data))


def output_table(title: str, columns: list[str], rows: list[list[str]], styles: list[str] | None = None) -> None:
    table = Table(title=title)
    styles = styles or ["cyan"] * len(columns)
    for col, style in zip(columns, styles):
        table.add_column(col, style=style)
    for row in rows:
        table.add_row(*row)
    console.print(table)


def output_kv(title: str, data: dict[str, Any]) -> None:
    table = Table(title=title, show_header=False)
    table.add_column("Key", style="bold cyan")
    table.add_column("Value")
    for k, v in data.items():
        table.add_row(k, str(v))
    console.print(table)


def output(data: Any, *, json_mode: bool = False, quiet: bool = False, title: str = "", columns: list[str] | None = None, styles: list[str] | None = None) -> None:
    if json_mode:
        output_json(data)
        return
    if quiet:
        return
    if isinstance(data, list) and columns:
        rows = []
        for item in data:
            row = [str(item.get(c, "")) for c in columns]
            rows.append(row)
        output_table(title, columns, rows, styles)
    elif isinstance(data, dict):
        output_kv(title, data)
    else:
        console.print(data)


def error(code: str, message: str, json_mode: bool = False) -> None:
    if json_mode:
        err_console.print_json(json.dumps({"error": code, "message": message}))
    else:
        err_console.print(f"[bold red]Error[/bold red] [{code}]: {message}")


def success(message: str, json_mode: bool = False) -> None:
    if json_mode:
        console.print_json(json.dumps({"status": "ok", "message": message}))
    else:
        console.print(f"[bold green]{message}[/bold green]")


# --- Visual formatters for GPU utilization ---

_BAR_CHARS = " ▏▎▍▌▋▊▉█"


def bar_chart(value: float, max_value: float, width: int = 20) -> str:
    """ASCII bar chart: ████████░░░░ style."""
    if max_value <= 0:
        return "░" * width
    ratio = min(max(value / max_value, 0.0), 1.0)
    filled = ratio * width
    full_blocks = int(filled)
    remainder = filled - full_blocks
    partial_idx = int(remainder * (len(_BAR_CHARS) - 1))
    bar = "█" * full_blocks
    if full_blocks < width:
        bar += _BAR_CHARS[partial_idx]
        bar += "░" * (width - full_blocks - 1)
    return bar


def sparkline(values: list[float]) -> str:
    """Render a sparkline from a list of values: ▁▂▃▅▇█▆▃▁."""
    if not values:
        return ""
    sparks = "▁▂▃▄▅▆▇█"
    lo = min(values)
    hi = max(values)
    rng = hi - lo if hi != lo else 1.0
    return "".join(sparks[min(int((v - lo) / rng * (len(sparks) - 1)), len(sparks) - 1)] for v in values)


def pct_color(pct: float) -> str:
    """Return a Rich color tag based on percentage thresholds."""
    if pct >= 90:
        return "red"
    elif pct >= 70:
        return "yellow"
    return "green"


# --- Consistent JSON envelope for --json output ---

def json_envelope(
    *,
    status: str = "ok",
    data: Any = None,
    errors: list[dict[str, str]] | None = None,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a consistent JSON envelope: {status, data, errors, metadata}."""
    return {
        "status": status,
        "data": data,
        "errors": errors or [],
        "metadata": metadata or {},
    }


def output_envelope(
    data: Any,
    *,
    json_mode: bool = False,
    quiet: bool = False,
    title: str = "",
    columns: list[str] | None = None,
    styles: list[str] | None = None,
    metadata: dict[str, Any] | None = None,
) -> None:
    """Output using consistent JSON envelope when json_mode=True, else rich table."""
    if json_mode:
        output_json(json_envelope(data=data, metadata=metadata))
        return
    output(data, json_mode=False, quiet=quiet, title=title, columns=columns, styles=styles)


def error_envelope(code: str, message: str, json_mode: bool = False) -> None:
    """Output error using consistent JSON envelope."""
    if json_mode:
        err_console.print_json(json.dumps(json_envelope(
            status="error",
            errors=[{"code": code, "message": message}],
        )))
    else:
        err_console.print(f"[bold red]Error[/bold red] [{code}]: {message}")


def success_envelope(message: str, data: Any = None, json_mode: bool = False, metadata: dict[str, Any] | None = None) -> None:
    """Output success using consistent JSON envelope."""
    if json_mode:
        console.print_json(json.dumps(json_envelope(
            data=data or {"message": message},
            metadata=metadata,
        )))
    else:
        console.print(f"[bold green]{message}[/bold green]")
