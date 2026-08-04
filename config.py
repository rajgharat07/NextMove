"""Config from .env. Don't hardcode tokens."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
FIXTURES = ROOT / "data" / "fixtures"

load_dotenv(ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    api_key: str
    database: str
    collection: str
    base_url: str
    connector_mode: str  # mock | pull | native
    attio_token: str
    slack_bot_token: str
    linear_api_key: str
    cost_fast: float
    cost_thinking: float

    @property
    def hydradb_ready(self) -> bool:
        return bool(self.api_key and self.database)


def get_settings() -> Settings:
    return Settings(
        api_key=os.getenv("HYDRADB_API_KEY", "").strip(),
        database=os.getenv("HYDRADB_DATABASE", "").strip(),
        collection=os.getenv("HYDRADB_COLLECTION", "nextmove").strip(),
        base_url=os.getenv("HYDRADB_BASE_URL", "https://api.hydradb.com").strip(),
        connector_mode=os.getenv("CONNECTOR_MODE", "mock").strip().lower(),
        attio_token=os.getenv("ATTIO_ACCESS_TOKEN", "").strip(),
        slack_bot_token=os.getenv("SLACK_BOT_TOKEN", "").strip(),
        linear_api_key=os.getenv("LINEAR_API_KEY", "").strip(),
        cost_fast=float(os.getenv("COST_FAST_PER_CALL_USD", "0.0005")),
        cost_thinking=float(os.getenv("COST_THINKING_PER_CALL_USD", "0.005")),
    )
