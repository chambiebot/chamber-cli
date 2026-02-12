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
