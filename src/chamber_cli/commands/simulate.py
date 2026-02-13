"""Simulate command — estimate training run duration, cost, and memory without running."""

from __future__ import annotations

from typing import Optional

import typer

from chamber_cli.auth import guard
from chamber_cli.client import ChamberClient, ChamberAPIError, run_async
from chamber_cli.config import Role
from chamber_cli.formatters import error, output, console, bar_chart

app = typer.Typer(name="simulate", help="Simulate training runs")


@app.callback(invoke_without_command=True)
def simulate(
    model: str = typer.Option(..., "--model", "-m", help="Model size (e.g. 7b, 13b, 70b, 405b)"),
    gpus: str = typer.Option(..., "--gpus", "-g", help="GPU config (e.g. 8xH100, 4xA100-80GB)"),
    dataset: str = typer.Option("10GB", "--dataset", "-d", help="Dataset size (e.g. 100GB, 1TB)"),
    batch_size: Optional[int] = typer.Option(None, "--batch-size", "-b", help="Per-GPU batch size"),
    sequence_length: Optional[int] = typer.Option(None, "--seq-len", help="Sequence length"),
    precision: str = typer.Option("bf16", "--precision", help="Training precision (fp32, fp16, bf16)"),
    parallelism: str = typer.Option("auto", "--parallelism", help="Strategy: auto, dp, tp, pp, fsdp, deepspeed"),
    json: bool = typer.Option(False, "--json", help="JSON output"),
) -> None:
    """Simulate a training run and estimate duration, cost, and memory.

    Predicts resource requirements without actually launching a job.
    Uses Chamber's performance models calibrated on real cluster data.

    Examples:
        chamber simulate --model 70b --gpus 8xH100 --dataset 100GB
        chamber simulate --model 13b --gpus 4xA100-80GB --dataset 50GB --precision fp16
        chamber simulate --model 405b --gpus 64xH100 --dataset 1TB --parallelism fsdp --json
    """
    guard(Role.observer)

    payload = {
        "model_size": model,
        "gpu_config": gpus,
        "dataset_size": dataset,
        "precision": precision,
        "parallelism_strategy": parallelism,
    }
    if batch_size is not None:
        payload["batch_size"] = batch_size
    if sequence_length is not None:
        payload["sequence_length"] = sequence_length

    async def _run() -> dict:
        client = ChamberClient()
        try:
            return await client.post("/simulate", data=payload)
        finally:
            await client.close()

    try:
        data = run_async(_run())
        if json:
            output(data, json_mode=True)
            return

        console.print(f"\n[bold]Training Simulation Results[/bold]\n")

        # Config summary
        console.print("[bold cyan]Configuration[/bold cyan]")
        console.print(f"  Model:        {data.get('model_size', model)}")
        console.print(f"  Parameters:   {data.get('parameters', 'N/A')}")
        console.print(f"  GPUs:         {data.get('gpu_config', gpus)}")
        console.print(f"  Dataset:      {data.get('dataset_size', dataset)}")
        console.print(f"  Precision:    {data.get('precision', precision)}")
        console.print(f"  Parallelism:  {data.get('parallelism_strategy', parallelism)}")
        console.print()

        # Memory
        mem = data.get("memory", {})
        if mem:
            console.print("[bold cyan]Memory Estimate[/bold cyan]")
            per_gpu = mem.get("per_gpu_gb", 0)
            total_gpu = mem.get("total_gpu_gb", 0)
            available = mem.get("available_per_gpu_gb", 80)
            usage_pct = (per_gpu / available * 100) if available > 0 else 0
            color = "red" if usage_pct > 90 else "yellow" if usage_pct > 70 else "green"
            console.print(f"  Per-GPU:      {per_gpu:.1f} GB / {available} GB  [{color}]{bar_chart(per_gpu, available, 15)}[/{color}]")
            console.print(f"  Total:        {total_gpu:.1f} GB")
            if mem.get("fits", True) is False:
                console.print("  [bold red]WARNING: Model does not fit in GPU memory with this config![/bold red]")
            if batch_size is None and mem.get("recommended_batch_size"):
                console.print(f"  Recommended batch size: {mem['recommended_batch_size']}")
            console.print()

        # Duration
        dur = data.get("duration", {})
        if dur:
            console.print("[bold cyan]Duration Estimate[/bold cyan]")
            console.print(f"  Training time:  [bold]{dur.get('estimated_time', 'N/A')}[/bold]")
            console.print(f"  Tokens/sec:     {dur.get('tokens_per_second', 'N/A')}")
            console.print(f"  Steps:          {dur.get('total_steps', 'N/A')}")
            console.print(f"  Time per step:  {dur.get('time_per_step', 'N/A')}")
            console.print()

        # Cost
        cost = data.get("cost", {})
        if cost:
            console.print("[bold cyan]Cost Estimate[/bold cyan]")
            console.print(f"  GPU cost:       [bold]{cost.get('gpu_cost', 'N/A')}[/bold]")
            console.print(f"  Per GPU-hour:   {cost.get('per_gpu_hour', 'N/A')}")
            console.print(f"  Total GPU-hrs:  {cost.get('total_gpu_hours', 'N/A')}")
            console.print()

        # Warnings
        warnings = data.get("warnings", [])
        if warnings:
            console.print("[bold yellow]Warnings[/bold yellow]")
            for w in warnings:
                console.print(f"  [yellow]![/yellow] {w}")
            console.print()

        # Tips
        tips = data.get("tips", [])
        if tips:
            console.print("[bold green]Optimization Tips[/bold green]")
            for t in tips:
                console.print(f"  - {t}")

    except ChamberAPIError as e:
        error(e.code, e.message, json_mode=json)
        raise typer.Exit(1)
