"""Linear — tickets are the 'do this next' spine."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

from connectors.base import Connector, Record
from config import FIXTURES


class LinearConnector(Connector):
    name = "linear"

    def __init__(self, mode: str = "mock", api_key: str | None = None):
        self.mode = mode
        self.api_key = api_key
        self.fixture = FIXTURES / "linear" / "issues.json"

    def fetch(self) -> Iterable[Record]:
        if self.mode in ("mock", "native") or not self.api_key:
            yield from self._from_fixture()
            return
        yield from self._pull_live()

    def _from_fixture(self) -> Iterable[Record]:
        data = json.loads(Path(self.fixture).read_text(encoding="utf-8"))
        for row in data:
            yield Record(
                id=row["id"],
                source="linear",
                title=f"{row['id']}: {row['title']}",
                body=row["description"],
                timestamp=row["updated_at"],
                actor=row["assignee"],
                entities=row.get("entities", []),
                priority=row.get("priority"),
                metadata={
                    "status": row.get("status"),
                    "project": row.get("project"),
                    "due_date": row.get("due_date"),
                    "reporter": row.get("reporter"),
                    "labels": row.get("labels", []),
                },
            )

    def _pull_live(self) -> Iterable[Record]:
        raise NotImplementedError(
            "Live Linear pull needs LINEAR_API_KEY — use CONNECTOR_MODE=mock for now"
        )
