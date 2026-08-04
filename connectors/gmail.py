"""Gmail — fixtures by default; live pull not wired yet."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

from connectors.base import Connector, Record
from config import FIXTURES


class GmailConnector(Connector):
    name = "gmail"

    def __init__(self, mode: str = "mock", credentials_path: str | None = None):
        self.mode = mode
        self.credentials_path = credentials_path
        self.fixture = FIXTURES / "gmail" / "messages.json"

    def fetch(self) -> Iterable[Record]:
        if self.mode in ("mock", "native") or not self.credentials_path:
            # native still uses fixtures until real HydraDB connector sync exists
            yield from self._from_fixture()
            return
        yield from self._pull_live()

    def _from_fixture(self) -> Iterable[Record]:
        data = json.loads(Path(self.fixture).read_text(encoding="utf-8"))
        for row in data:
            yield Record(
                id=row["id"],
                source="gmail",
                title=row["subject"],
                body=row["body"],
                timestamp=row["timestamp"],
                actor=row["from"],
                entities=row.get("entities", []),
                priority=row.get("priority"),
                metadata={
                    "to": row.get("to"),
                    "thread_id": row.get("thread_id"),
                    "labels": row.get("labels", []),
                },
            )

    def _pull_live(self) -> Iterable[Record]:
        # TODO: google-api client when we get Gmail creds
        raise NotImplementedError(
            "Live Gmail pull needs GMAIL_CREDENTIALS_PATH — use CONNECTOR_MODE=mock for now"
        )
