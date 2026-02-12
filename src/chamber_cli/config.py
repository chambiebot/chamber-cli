"""CLI configuration — API endpoint, API key, org ID."""

from __future__ import annotations

import json
from enum import Enum
from pathlib import Path

from pydantic import BaseModel, Field

CONFIG_DIR = Path.home() / ".chamber"
CONFIG_FILE = CONFIG_DIR / "config.json"


class Role(str, Enum):
    observer = "observer"
    operator = "operator"
    admin = "admin"

    @property
    def level(self) -> int:
        return {"observer": 0, "operator": 1, "admin": 2}[self.value]

    def can(self, required: Role) -> bool:
        return self.level >= required.level


class ChamberConfig(BaseModel):
    api_endpoint: str = Field(default="https://api.usechamber.io")
    api_key: str = Field(default="")
    org_id: str = Field(default="")
    role: Role = Field(default=Role.observer)
    default_format: str = Field(default="table")

    @classmethod
    def load(cls) -> ChamberConfig:
        if CONFIG_FILE.exists():
            data = json.loads(CONFIG_FILE.read_text())
            return cls(**data)
        return cls()

    def save(self) -> None:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        CONFIG_FILE.write_text(self.model_dump_json(indent=2))


def get_config() -> ChamberConfig:
    return ChamberConfig.load()
