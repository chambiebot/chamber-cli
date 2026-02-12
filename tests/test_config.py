"""Tests for config module."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from chamber_cli.config import ChamberConfig, Role


class TestRole:
    def test_role_levels(self):
        assert Role.observer.level == 0
        assert Role.operator.level == 1
        assert Role.admin.level == 2

    def test_role_can(self):
        assert Role.admin.can(Role.observer)
        assert Role.admin.can(Role.operator)
        assert Role.admin.can(Role.admin)
        assert Role.operator.can(Role.observer)
        assert Role.operator.can(Role.operator)
        assert not Role.operator.can(Role.admin)
        assert Role.observer.can(Role.observer)
        assert not Role.observer.can(Role.operator)
        assert not Role.observer.can(Role.admin)


class TestChamberConfig:
    def test_defaults(self):
        cfg = ChamberConfig()
        assert cfg.api_endpoint == "https://api.usechamber.io"
        assert cfg.api_key == ""
        assert cfg.org_id == ""
        assert cfg.role == Role.observer

    def test_save_and_load(self, tmp_path):
        config_file = tmp_path / "config.json"
        with patch("chamber_cli.config.CONFIG_DIR", tmp_path), \
             patch("chamber_cli.config.CONFIG_FILE", config_file):
            cfg = ChamberConfig(
                api_endpoint="https://test.io",
                api_key="key123",
                org_id="org1",
                role=Role.admin,
            )
            cfg.save()
            assert config_file.exists()

            loaded = ChamberConfig.load()
            assert loaded.api_endpoint == "https://test.io"
            assert loaded.api_key == "key123"
            assert loaded.org_id == "org1"
            assert loaded.role == Role.admin

    def test_load_missing_file(self, tmp_path):
        config_file = tmp_path / "nonexistent.json"
        with patch("chamber_cli.config.CONFIG_FILE", config_file):
            cfg = ChamberConfig.load()
            assert cfg.api_key == ""
