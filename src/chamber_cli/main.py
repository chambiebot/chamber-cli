"""Chamber CLI — safe GPU infrastructure management for AI agents."""

from __future__ import annotations

import sys
from typing import Optional

import typer
from rich.console import Console

from chamber_cli import __version__
from chamber_cli.auth import AuthError, PermissionError as ChamberPermError
from chamber_cli.client import ChamberAPIError
from chamber_cli.config import ChamberConfig, Role, get_config
from chamber_cli.formatters import error as fmt_error, success
from chamber_cli.commands import jobs, gpus, nodes, costs, capacity, templates, teams, ray, shell, diagnose, benchmark, migrate, audit

app = typer.Typer(
    name="chamber",
    help="Chamber CLI — safe GPU infrastructure management for AI agents",
    no_args_is_help=True,
)

# Register sub-commands
app.add_typer(jobs.app, name="jobs")
app.add_typer(gpus.app, name="gpus")
app.add_typer(nodes.app, name="nodes")
app.add_typer(costs.app, name="costs")
app.add_typer(capacity.app, name="capacity")
app.add_typer(templates.app, name="templates")
app.add_typer(teams.app, name="teams")
app.add_typer(ray.app, name="ray")
app.add_typer(shell.app, name="shell")
app.command("diagnose")(diagnose.diagnose)
app.command("benchmark")(benchmark.benchmark)
app.command("migrate")(migrate.migrate)
app.add_typer(audit.app, name="audit")


# Config commands
config_app = typer.Typer(name="config", help="CLI configuration")
app.add_typer(config_app, name="config")


@config_app.command("set-key")
def config_set_key(key: str = typer.Argument(help="API key")) -> None:
    """Set the API key."""
    cfg = get_config()
    cfg.api_key = key
    cfg.save()
    success("API key saved")


@config_app.command("set-endpoint")
def config_set_endpoint(endpoint: str = typer.Argument(help="API endpoint URL")) -> None:
    """Set the API endpoint."""
    cfg = get_config()
    cfg.api_endpoint = endpoint
    cfg.save()
    success(f"Endpoint set to {endpoint}")


@config_app.command("set-org")
def config_set_org(org_id: str = typer.Argument(help="Organization ID")) -> None:
    """Set the organization ID."""
    cfg = get_config()
    cfg.org_id = org_id
    cfg.save()
    success(f"Org ID set to {org_id}")


@config_app.command("set-role")
def config_set_role(role: Role = typer.Argument(help="Role: observer, operator, admin")) -> None:
    """Set the permission role."""
    cfg = get_config()
    cfg.role = role
    cfg.save()
    success(f"Role set to {role.value}")


@config_app.command("show")
def config_show(json: bool = typer.Option(False, "--json", help="JSON output")) -> None:
    """Show current configuration."""
    cfg = get_config()
    data = cfg.model_dump()
    # Mask API key
    if data.get("api_key"):
        data["api_key"] = data["api_key"][:8] + "..." if len(data["api_key"]) > 8 else "***"
    from chamber_cli.formatters import output
    output(data, json_mode=json, title="Chamber Config")


@app.command("version")
def version() -> None:
    """Show CLI version."""
    typer.echo(f"chamber-cli {__version__}")


@app.callback()
def main_callback() -> None:
    """Chamber CLI — safe GPU infrastructure management for AI agents."""
    pass


def _handle_exception(e: Exception) -> None:
    """Global exception handler for structured error codes."""
    if isinstance(e, AuthError):
        fmt_error("AUTH_ERROR", str(e))
        raise typer.Exit(2)
    elif isinstance(e, ChamberPermError):
        fmt_error("PERMISSION_DENIED", str(e))
        raise typer.Exit(3)
    elif isinstance(e, ChamberAPIError):
        fmt_error(e.code, e.message)
        raise typer.Exit(1)
    else:
        fmt_error("INTERNAL_ERROR", str(e))
        raise typer.Exit(99)


if __name__ == "__main__":
    app()
