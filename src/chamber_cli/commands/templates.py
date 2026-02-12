"""Template commands — list, render, validate, submit."""

from __future__ import annotations

from typing import Optional

import typer

from chamber_cli.auth import guard, confirm_destructive
from chamber_cli.client import ChamberClient, ChamberAPIError, run_async
from chamber_cli.config import Role
from chamber_cli.formatters import error, output, success

app = typer.Typer(name="templates", help="Job templates")


@app.command("list")
def list_templates(
    json: bool = typer.Option(False, "--json", help="JSON output"),
    quiet: bool = typer.Option(False, "--quiet", help="Minimal output"),
) -> None:
    """List approved job templates."""
    guard(Role.observer)

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.get("/templates")
        finally:
            await client.close()

    try:
        data = run_async(_run())
        output(
            data.get("templates", []),
            json_mode=json,
            quiet=quiet,
            title="Job Templates",
            columns=["id", "name", "description", "gpu_type", "default_gpus"],
        )
    except ChamberAPIError as e:
        error(e.code, e.message, json_mode=json)
        raise typer.Exit(1)


@app.command()
def render(
    template_id: str = typer.Argument(help="Template ID"),
    params: Optional[list[str]] = typer.Option(None, "--param", "-p", help="key=value parameters"),
    json: bool = typer.Option(False, "--json", help="JSON output"),
) -> None:
    """Render a template with parameters."""
    guard(Role.observer)
    parsed: dict[str, str] = {}
    for p in (params or []):
        if "=" not in p:
            error("INVALID_PARAM", f"Parameter must be key=value: {p}", json_mode=json)
            raise typer.Exit(1)
        k, v = p.split("=", 1)
        parsed[k] = v

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.post(f"/templates/{template_id}/render", data={"parameters": parsed})
        finally:
            await client.close()

    try:
        data = run_async(_run())
        output(data, json_mode=json, title=f"Rendered: {template_id}")
    except ChamberAPIError as e:
        error(e.code, e.message, json_mode=json)
        raise typer.Exit(1)


@app.command()
def validate(
    template_id: str = typer.Argument(help="Template ID"),
    params: Optional[list[str]] = typer.Option(None, "--param", "-p", help="key=value parameters"),
    json: bool = typer.Option(False, "--json", help="JSON output"),
) -> None:
    """Validate template parameters before submit."""
    guard(Role.observer)
    parsed: dict[str, str] = {}
    for p in (params or []):
        if "=" not in p:
            error("INVALID_PARAM", f"Parameter must be key=value: {p}", json_mode=json)
            raise typer.Exit(1)
        k, v = p.split("=", 1)
        parsed[k] = v

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.post(f"/templates/{template_id}/validate", data={"parameters": parsed})
        finally:
            await client.close()

    try:
        data = run_async(_run())
        if data.get("valid"):
            success("Template validation passed", json_mode=json)
        else:
            error("VALIDATION_FAILED", str(data.get("errors", [])), json_mode=json)
            raise typer.Exit(1)
    except ChamberAPIError as e:
        error(e.code, e.message, json_mode=json)
        raise typer.Exit(1)


@app.command()
def submit(
    template_id: str = typer.Argument(help="Template ID"),
    params: Optional[list[str]] = typer.Option(None, "--param", "-p", help="key=value parameters"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Validate without submitting"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation"),
    json: bool = typer.Option(False, "--json", help="JSON output"),
) -> None:
    """Submit a job from template (validates + submits)."""
    guard(Role.operator)
    parsed: dict[str, str] = {}
    for p in (params or []):
        if "=" not in p:
            error("INVALID_PARAM", f"Parameter must be key=value: {p}", json_mode=json)
            raise typer.Exit(1)
        k, v = p.split("=", 1)
        parsed[k] = v

    if not dry_run and not confirm_destructive("submit job", f"template={template_id}", yes):
        raise typer.Abort()

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.post(f"/templates/{template_id}/submit", data={
                "parameters": parsed,
                "dry_run": dry_run,
            })
        finally:
            await client.close()

    try:
        data = run_async(_run())
        if dry_run:
            output(data, json_mode=json, title="Dry Run Result")
        else:
            success(f"Job {data.get('job_id', '?')} submitted from template {template_id}", json_mode=json)
    except ChamberAPIError as e:
        error(e.code, e.message, json_mode=json)
        raise typer.Exit(1)
