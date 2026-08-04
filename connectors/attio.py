"""Attio — deal $ is how we justify priority."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

import httpx

from connectors.base import Connector, Record
from config import FIXTURES


class AttioConnector(Connector):
    name = "attio"

    def __init__(self, mode: str = "mock", token: str | None = None):
        self.mode = mode
        self.token = token or ""
        self.fixture = FIXTURES / "attio" / "records.json"

    def fetch(self) -> Iterable[Record]:
        if self.mode == "pull" and self.token:
            try:
                yield from self._pull_live()
                return
            except Exception as exc:  # noqa: BLE001 — don't brick the demo if Attio flakes
                print(f"[attio] live pull failed ({exc}); falling back to fixtures")
        yield from self._from_fixture()

    def _from_fixture(self) -> Iterable[Record]:
        data = json.loads(Path(self.fixture).read_text(encoding="utf-8"))
        for row in data:
            yield Record(
                id=row["id"],
                source="attio",
                title=row["title"],
                body=row["body"],
                timestamp=row["timestamp"],
                actor=row.get("owner", "crm"),
                entities=row.get("entities", []),
                priority=row.get("priority"),
                metadata={
                    "record_type": row.get("record_type"),
                    "deal_value_usd": row.get("deal_value_usd"),
                    "stage": row.get("stage"),
                    "company": row.get("company"),
                },
            )

    def _pull_live(self) -> Iterable[Record]:
        # Attio payloads are messy; flatten what we can
        headers = {"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"}
        with httpx.Client(timeout=30.0) as client:
            resp = client.get("https://api.attio.com/v2/objects/companies/records", headers=headers)
            resp.raise_for_status()
            payload = resp.json()
        for item in payload.get("data", [])[:25]:
            values = item.get("values", {})
            name = _first_value(values.get("name")) or item.get("id", {}).get("record_id", "unknown")
            yield Record(
                id=f"attio-{item.get('id', {}).get('record_id', name)}",
                source="attio",
                title=f"Company: {name}",
                body=json.dumps(values, default=str)[:4000],
                timestamp=item.get("created_at") or "2026-07-01T00:00:00Z",
                actor="attio",
                entities=[str(name), "Attio"],
                metadata={"record_type": "company", "raw_id": item.get("id")},
            )


def _first_value(field) -> str | None:
    if not field:
        return None
    if isinstance(field, list) and field:
        entry = field[0]
        if isinstance(entry, dict):
            return entry.get("value") or entry.get("full_name") or entry.get("domain")
        return str(entry)
    return str(field)
