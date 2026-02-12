"""Interactive shell — REPL for agents to run multiple commands."""

from __future__ import annotations

import shlex

import typer
from rich.console import Console

from chamber_cli.formatters import console

app = typer.Typer(name="shell", help="Interactive Chamber shell")


def _get_main_app():
    """Lazy import to avoid circular deps."""
    from chamber_cli.main import app
    return app


@app.command("start")
def start() -> None:
    """Start an interactive Chamber REPL."""
    console.print("[bold]Chamber Shell v2[/bold] — type 'help' for commands, 'exit' to quit\n")
    main_app = _get_main_app()
    runner = typer.testing.CliRunner()

    while True:
        try:
            line = input("chamber> ").strip()
        except (EOFError, KeyboardInterrupt):
            console.print("\n[dim]Bye[/dim]")
            break

        if not line:
            continue
        if line in ("exit", "quit", "q"):
            console.print("[dim]Bye[/dim]")
            break
        if line == "help":
            result = runner.invoke(main_app, ["--help"])
            console.print(result.output)
            continue

        try:
            args = shlex.split(line)
        except ValueError as e:
            console.print(f"[red]Parse error: {e}[/red]")
            continue

        result = runner.invoke(main_app, args)
        if result.output:
            console.print(result.output, end="")
        if result.exit_code != 0:
            console.print(f"[dim](exit code {result.exit_code})[/dim]")
