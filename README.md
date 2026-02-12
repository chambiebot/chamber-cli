# Chamber CLI

Safe GPU infrastructure management CLI for AI agents. Pairs with the Chamber Helm chart agent on customer Kubernetes clusters.

## Install

```bash
pip install .
```

## Configure

```bash
chamber config set-endpoint https://api.usechamber.io
chamber config set-key <your-api-key>
chamber config set-org <your-org-id>
chamber config set-role operator
```

## Commands

| Command Group | Description | Min Role |
|---------------|-------------|----------|
| `chamber jobs` | List, submit, cancel, logs, metrics | observer |
| `chamber gpus` | Status, health, utilization by team | observer |
| `chamber nodes` | List, health-check, cordon, drain, uncordon | observer/operator |
| `chamber costs` | Summary, by-team, by-job, forecast | observer |
| `chamber capacity` | Current, forecast, recommend | observer |
| `chamber templates` | List, render, validate, submit | observer/operator |
| `chamber teams` | List, usage, quotas | observer/admin |
| `chamber config` | CLI configuration | none |

## Agent-Friendly Features

- `--json` flag on every command for machine-readable output
- `--quiet` flag for minimal output
- `--yes` / `-y` to skip destructive action confirmations
- `--dry-run` for submit/cordon/drain operations
- Structured error codes (not stack traces)

## Permission Model

| Role | Access |
|------|--------|
| **Observer** | Read-only: list jobs, view metrics, read logs |
| **Operator** | Submit jobs (from templates), cordon/drain nodes |
| **Admin** | Modify quotas, reservations, configurations |

## Development

```bash
pip install -e ".[dev]"
pytest
```

## Docker

```bash
docker build -t chamber-cli .
docker run chamber-cli jobs list --json
```
