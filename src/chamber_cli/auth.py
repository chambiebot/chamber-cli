"""API key management and permission scoping."""

from __future__ import annotations

import sys

import typer

from chamber_cli.config import ChamberConfig, Role, get_config


class PermissionError(Exception):
    def __init__(self, required: Role, actual: Role):
        self.required = required
        self.actual = actual
        super().__init__(
            f"Permission denied: requires {required.value}, you have {actual.value}"
        )


class AuthError(Exception):
    def __init__(self, msg: str = "Not authenticated. Run: chamber config set-key <key>"):
        super().__init__(msg)


def require_auth(config: ChamberConfig) -> None:
    if not config.api_key:
        raise AuthError()


def require_role(required: Role, config: ChamberConfig) -> None:
    require_auth(config)
    if not config.role.can(required):
        raise PermissionError(required, config.role)


def guard(required: Role) -> None:
    """Check permission inline. Call at the top of any command."""
    config = get_config()
    require_role(required, config)


def confirm_destructive(action: str, target: str, yes: bool = False) -> bool:
    if yes:
        return True
    return typer.confirm(f"Confirm {action} on {target}?")
