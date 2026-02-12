"""Tests for auth module."""

from __future__ import annotations

import pytest

from chamber_cli.auth import (
    AuthError,
    PermissionError,
    confirm_destructive,
    require_auth,
    require_role,
)
from chamber_cli.config import ChamberConfig, Role


class TestRequireAuth:
    def test_raises_on_empty_key(self, no_auth_config):
        with pytest.raises(AuthError):
            require_auth(no_auth_config)

    def test_passes_with_key(self, mock_config):
        require_auth(mock_config)  # Should not raise


class TestRequireRole:
    def test_observer_can_observe(self, observer_config):
        require_role(Role.observer, observer_config)

    def test_observer_cannot_operate(self, observer_config):
        with pytest.raises(PermissionError):
            require_role(Role.operator, observer_config)

    def test_operator_can_operate(self, mock_config):
        require_role(Role.operator, mock_config)

    def test_operator_cannot_admin(self, mock_config):
        with pytest.raises(PermissionError):
            require_role(Role.admin, mock_config)

    def test_admin_can_admin(self, admin_config):
        require_role(Role.admin, admin_config)


class TestConfirmDestructive:
    def test_yes_skips_prompt(self):
        assert confirm_destructive("test", "target", yes=True) is True
