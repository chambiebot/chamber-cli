"""Init command — first-time setup wizard."""

from __future__ import annotations

import typer

from chamber_cli.client import ChamberClient, ChamberAPIError, run_async
from chamber_cli.config import ChamberConfig, Role, CONFIG_FILE
from chamber_cli.formatters import console, error_envelope, success


def init(
    api_key: str | None = typer.Option(None, "--api-key", help="API key (skips interactive prompt)"),
    endpoint: str | None = typer.Option(None, "--endpoint", help="API endpoint URL"),
    org_id: str | None = typer.Option(None, "--org-id", help="Organization ID"),
    json: bool = typer.Option(False, "--json", help="JSON output"),
) -> None:
    """First-time setup wizard for Chamber CLI.

    Walks through API key, endpoint, and org configuration, then
    tests the connection to verify everything works.

    Examples:
        chamber init
        chamber init --api-key sk-abc123 --org-id org-myteam
        chamber init --endpoint https://chamber.internal.corp.io
    """
    console.print("\n[bold]Chamber CLI Setup[/bold]\n")

    if CONFIG_FILE.exists() and not api_key and not endpoint and not org_id:
        overwrite = typer.confirm("Config already exists. Overwrite?", default=False)
        if not overwrite:
            console.print("[dim]Setup cancelled.[/dim]")
            raise typer.Exit(0)

    # Collect configuration
    if api_key is None:
        api_key = typer.prompt("API Key", hide_input=True)
    if endpoint is None:
        endpoint = typer.prompt("API Endpoint", default="https://api.usechamber.io")
    if org_id is None:
        org_id = typer.prompt("Organization ID")

    role_str = typer.prompt("Default role (observer/operator/admin)", default="operator")
    try:
        role = Role(role_str)
    except ValueError:
        console.print(f"[yellow]Unknown role '{role_str}', defaulting to observer[/yellow]")
        role = Role.observer

    # Save config
    config = ChamberConfig(
        api_endpoint=endpoint,
        api_key=api_key,
        org_id=org_id,
        role=role,
    )
    config.save()
    console.print("[green]Config saved.[/green]\n")

    # Test connection
    console.print("Testing connection...", end=" ")

    async def _test() -> dict:
        client = ChamberClient(config=config)
        try:
            return await client.get("/health")
        finally:
            await client.close()

    try:
        health = run_async(_test())
        status = health.get("status", "unknown")
        if status == "ok":
            console.print("[bold green]Connected![/bold green]")
            console.print(f"  Cluster:  {health.get('cluster', 'N/A')}")
            console.print(f"  Version:  {health.get('version', 'N/A')}")
            console.print(f"  Org:      {health.get('org', org_id)}")
            success("\nSetup complete. Run 'chamber doctor' to check cluster health.")
        else:
            console.print(f"[yellow]Connected but status={status}[/yellow]")
            console.print("Config saved. Check your endpoint and credentials.")
    except ChamberAPIError as e:
        console.print(f"[red]Failed[/red]")
        error_envelope(e.code, f"Connection test failed: {e.message}", json_mode=json)
        console.print("\n[dim]Config saved anyway. Fix credentials and retry with: chamber init[/dim]")
    except Exception as e:
        console.print(f"[red]Failed[/red]")
        console.print(f"[dim]Could not reach endpoint: {e}[/dim]")
        console.print("[dim]Config saved. Check your endpoint and try again.[/dim]")
    console.print()
