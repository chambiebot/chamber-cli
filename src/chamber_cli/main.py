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
from chamber_cli.commands import (
    jobs, gpus, nodes, costs, capacity, templates, teams,
    ray, shell, diagnose, benchmark, migrate, audit,
    doctor, report, compare, init, optimize, simulate, export,
)

app = typer.Typer(
    name="chamber",
    help=(
        "Chamber CLI — safe GPU infrastructure management for AI agents.\n\n"
        "Manage training jobs, monitor GPU utilization, control cluster nodes,\n"
        "track costs, and optimize infrastructure — all from the command line.\n\n"
        "Get started:  chamber init\n"
        "Check health: chamber doctor\n"
        "View GPUs:    chamber gpus status"
    ),
    no_args_is_help=True,
    rich_markup_mode="rich",
)

# Register sub-commands — grouped by function
app.add_typer(jobs.app, name="jobs", help="Manage training jobs — list, submit, cancel, logs, metrics, predict, profile")
app.add_typer(gpus.app, name="gpus", help="GPU status, health checks, and utilization breakdown")
app.add_typer(nodes.app, name="nodes", help="Cluster node management — list, health-check, cordon, drain")
app.add_typer(costs.app, name="costs", help="Cost tracking — summary, by-team, by-job, forecast")
app.add_typer(capacity.app, name="capacity", help="Capacity planning and resource availability")
app.add_typer(templates.app, name="templates", help="Job templates — list, get, create, validate")
app.add_typer(teams.app, name="teams", help="Team management and quotas")
app.add_typer(ray.app, name="ray", help="Ray cluster management")
app.add_typer(shell.app, name="shell", help="Interactive GPU shell sessions")
app.add_typer(audit.app, name="audit", help="Audit log — who did what, when")
app.add_typer(report.app, name="report", help="Generate utilization reports (weekly/monthly)")

# Top-level commands
app.command("doctor")(doctor.doctor)
app.command("diagnose")(diagnose.diagnose)
app.command("benchmark")(benchmark.benchmark)
app.command("migrate")(migrate.migrate)
app.command("compare")(compare.compare)
app.command("init")(init.init)
app.command("optimize")(optimize.optimize)
app.command("simulate")(simulate.simulate)
app.add_typer(export.app, name="export", help="Export reports as PDF, CSV, or HTML")


# Config commands
config_app = typer.Typer(name="config", help="CLI configuration — API key, endpoint, org, role")
app.add_typer(config_app, name="config")


@config_app.command("set-key")
def config_set_key(key: str = typer.Argument(help="API key")) -> None:
    """Set the API key for authentication.

    Examples:
        chamber config set-key sk-abc123def456
    """
    cfg = get_config()
    cfg.api_key = key
    cfg.save()
    success("API key saved")


@config_app.command("set-endpoint")
def config_set_endpoint(endpoint: str = typer.Argument(help="API endpoint URL")) -> None:
    """Set the API endpoint URL.

    Examples:
        chamber config set-endpoint https://chamber.internal.corp.io
    """
    cfg = get_config()
    cfg.api_endpoint = endpoint
    cfg.save()
    success(f"Endpoint set to {endpoint}")


@config_app.command("set-org")
def config_set_org(org_id: str = typer.Argument(help="Organization ID")) -> None:
    """Set the organization ID for multi-tenant environments.

    Examples:
        chamber config set-org org-ml-team
    """
    cfg = get_config()
    cfg.org_id = org_id
    cfg.save()
    success(f"Org ID set to {org_id}")


@config_app.command("set-role")
def config_set_role(role: Role = typer.Argument(help="Role: observer, operator, admin")) -> None:
    """Set the default permission role.

    Roles control what actions you can perform:
      observer  — read-only access to metrics and status
      operator  — submit/cancel jobs, cordon/drain nodes
      admin     — full access including team and template management

    Examples:
        chamber config set-role operator
    """
    cfg = get_config()
    cfg.role = role
    cfg.save()
    success(f"Role set to {role.value}")


@config_app.command("show")
def config_show(json: bool = typer.Option(False, "--json", help="JSON output")) -> None:
    """Show current configuration (API key is masked).

    Examples:
        chamber config show
        chamber config show --json
    """
    cfg = get_config()
    data = cfg.model_dump()
    # Mask API key
    if data.get("api_key"):
        data["api_key"] = data["api_key"][:8] + "..." if len(data["api_key"]) > 8 else "***"
    from chamber_cli.formatters import output
    output(data, json_mode=json, title="Chamber Config")


@app.command("version")
def version() -> None:
    """Show CLI version.

    Examples:
        chamber version
    """
    typer.echo(f"chamber-cli {__version__}")


@app.callback()
def main_callback() -> None:
    """Chamber CLI — safe GPU infrastructure management for AI agents."""
    pass


# --- Error codes ---
# Exit codes:
#   0  — success
#   1  — API error (see error code in output)
#   2  — authentication error (missing or invalid API key)
#   3  — permission denied (insufficient role)
#   99 — internal/unexpected error
#
# Error codes in output:
#   AUTH_ERROR        — not authenticated, run: chamber init
#   PERMISSION_DENIED — role too low for this action
#   CONNECTION_ERROR  — cannot reach API endpoint
#   TIMEOUT           — request timed out (try again or check endpoint)
#   NOT_FOUND         — resource does not exist
#   VALIDATION_ERROR  — invalid input parameters
#   RATE_LIMITED      — too many requests, retry after backoff
#   INTERNAL_ERROR    — unexpected server error (report to support)
#   HTTP_<code>       — unexpected HTTP status code

def _handle_exception(e: Exception) -> None:
    """Global exception handler for structured error codes."""
    if isinstance(e, AuthError):
        fmt_error("AUTH_ERROR", f"{e}. Run: chamber init")
        raise typer.Exit(2)
    elif isinstance(e, ChamberPermError):
        fmt_error("PERMISSION_DENIED", f"{e}. Check your role with: chamber config show")
        raise typer.Exit(3)
    elif isinstance(e, ChamberAPIError):
        hint = _error_hint(e.code)
        msg = f"{e.message}{hint}"
        fmt_error(e.code, msg)
        raise typer.Exit(1)
    else:
        fmt_error("INTERNAL_ERROR", f"{e}. This is a bug — please report at github.com/chambiebot/chamber-cli/issues")
        raise typer.Exit(99)


def _error_hint(code: str) -> str:
    """Return a helpful hint for common error codes."""
    hints = {
        "CONNECTION_ERROR": ". Check your endpoint: chamber config show",
        "TIMEOUT": ". Try again or increase timeout",
        "NOT_FOUND": ". Verify the resource ID is correct",
        "RATE_LIMITED": ". Wait a moment and retry",
        "VALIDATION_ERROR": ". Check command arguments with --help",
    }
    return hints.get(code, "")


if __name__ == "__main__":
    app()
