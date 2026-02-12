"""Shared fixtures for Chamber CLI tests."""

from __future__ import annotations

from contextlib import contextmanager
from unittest.mock import patch

import pytest
from typer.testing import CliRunner

from chamber_cli.config import ChamberConfig, Role
from chamber_cli.auth import AuthError, PermissionError


@pytest.fixture
def runner():
    return CliRunner()


@pytest.fixture
def mock_config():
    return ChamberConfig(
        api_endpoint="https://test.usechamber.io",
        api_key="test-key-12345678",
        org_id="org-test",
        role=Role.operator,
    )


@pytest.fixture
def admin_config():
    return ChamberConfig(
        api_endpoint="https://test.usechamber.io",
        api_key="test-key-12345678",
        org_id="org-test",
        role=Role.admin,
    )


@pytest.fixture
def observer_config():
    return ChamberConfig(
        api_endpoint="https://test.usechamber.io",
        api_key="test-key-12345678",
        org_id="org-test",
        role=Role.observer,
    )


@pytest.fixture
def no_auth_config():
    return ChamberConfig(
        api_endpoint="https://test.usechamber.io",
        api_key="",
        org_id="org-test",
        role=Role.observer,
    )


@contextmanager
def _patch_all_config(config: ChamberConfig):
    """Patch get_config in all modules that import it."""
    with patch("chamber_cli.auth.get_config", return_value=config):
        with patch("chamber_cli.client.get_config", return_value=config):
            with patch("chamber_cli.config.get_config", return_value=config):
                with patch("chamber_cli.main.get_config", return_value=config):
                    yield config


@pytest.fixture
def patch_config(mock_config):
    with _patch_all_config(mock_config) as c:
        yield c


@pytest.fixture
def patch_admin_config(admin_config):
    with _patch_all_config(admin_config) as c:
        yield c


@pytest.fixture
def patch_observer_config(observer_config):
    with _patch_all_config(observer_config) as c:
        yield c


@pytest.fixture
def patch_no_auth(no_auth_config):
    with _patch_all_config(no_auth_config) as c:
        yield c
