"""Shared Record shape + Connector base. Everything normalizes to this."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Any, Iterable, Literal


SourceName = Literal["gmail", "slack", "linear", "attio", "docs"]


@dataclass
class Record:
    id: str
    source: SourceName
    title: str
    body: str
    timestamp: str  # ISO-8601
    actor: str
    entities: list[str] = field(default_factory=list)
    priority: str | None = None  # urgent | high | medium | low
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_knowledge_text(self) -> str:
        """Text blob we shove into HydraDB ingest."""
        entity_line = ", ".join(self.entities) if self.entities else "(none)"
        meta_bits = " | ".join(f"{k}={v}" for k, v in self.metadata.items())
        return (
            f"Source: {self.source}\n"
            f"ID: {self.id}\n"
            f"Title: {self.title}\n"
            f"Actor: {self.actor}\n"
            f"Timestamp: {self.timestamp}\n"
            f"Priority: {self.priority or 'n/a'}\n"
            f"Entities: {entity_line}\n"
            f"Metadata: {meta_bits}\n"
            f"---\n"
            f"{self.body}"
        )

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


class Connector(ABC):
    """Fetch records. Subclass picks mock vs pull."""

    name: SourceName

    @abstractmethod
    def fetch(self) -> Iterable[Record]:
        ...


def iso_now() -> str:
    return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"
