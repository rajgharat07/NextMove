"""Slack — threads matter for multi-hop."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

from connectors.base import Connector, Record
from config import FIXTURES


class SlackConnector(Connector):
    name = "slack"

    def __init__(self, mode: str = "mock", bot_token: str | None = None):
        self.mode = mode
        self.bot_token = bot_token
        self.fixture = FIXTURES / "slack" / "messages.json"

    def fetch(self) -> Iterable[Record]:
        if self.mode in ("mock", "native") or not self.bot_token:
            yield from self._from_fixture()
            return
        yield from self._pull_live()

    def _from_fixture(self) -> Iterable[Record]:
        data = json.loads(Path(self.fixture).read_text(encoding="utf-8"))
        for row in data:
            yield Record(
                id=row["id"],
                source="slack",
                title=f"#{row['channel']}: {row.get('thread_topic', 'message')}",
                body=row["text"],
                timestamp=row["timestamp"],
                actor=row["user"],
                entities=row.get("entities", []),
                priority=row.get("priority"),
                metadata={
                    "channel": row["channel"],
                    "thread_ts": row.get("thread_ts"),
                    "reply_count": row.get("reply_count", 0),
                },
            )

    def _pull_live(self) -> Iterable[Record]:
        raise NotImplementedError(
            "Live Slack pull needs SLACK_BOT_TOKEN — use CONNECTOR_MODE=mock for now"
        )
