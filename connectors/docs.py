"""Docs + huge PDF (form checkbox)."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

from connectors.base import Connector, Record, iso_now
from config import FIXTURES


class DocsConnector(Connector):
    name = "docs"

    def __init__(self, mode: str = "mock"):
        self.mode = mode
        self.docs_dir = FIXTURES / "docs"

    def fetch(self) -> Iterable[Record]:
        # PDF goes up as a file; this md twin keeps entity linking working offline
        companion = self.docs_dir / "globex_incident_postmortem.md"
        pdf = self.docs_dir / "globex_incident_postmortem.pdf"
        body = companion.read_text(encoding="utf-8") if companion.exists() else "(missing companion md)"
        yield Record(
            id="doc-globex-postmortem",
            source="docs",
            title="Globex Incident Postmortem — BUG-123 cascade",
            body=body,
            timestamp="2026-07-28T18:00:00Z",
            actor="Priya Sharma",
            entities=["Priya Sharma", "Globex", "BUG-123", "Acme", "checkout"],
            priority="high",
            metadata={
                "doc_type": "postmortem",
                "pdf_path": str(pdf) if pdf.exists() else None,
                "page_count_target": 55,
                "huge_pdf": True,
            },
        )

        notes = self.docs_dir / "priority_playbook.md"
        if notes.exists():
            yield Record(
                id="doc-priority-playbook",
                source="docs",
                title="Acme Priority Playbook",
                body=notes.read_text(encoding="utf-8"),
                timestamp=iso_now(),
                actor="Engineering",
                entities=["Acme", "Globex", "priority"],
                priority="medium",
                metadata={"doc_type": "playbook"},
            )

    def pdf_paths(self) -> list[Path]:
        return sorted(self.docs_dir.glob("*.pdf"))
