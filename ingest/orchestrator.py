"""Batch ingest connectors (+ optional huge PDF) into HydraDB."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path

from connectors import build_connectors
from connectors.docs import DocsConnector
from config import get_settings
from hydra_client import HydraClient, IngestResult


@dataclass
class IngestReport:
    results: list[IngestResult] = field(default_factory=list)
    pdf_results: list[IngestResult] = field(default_factory=list)
    elapsed_s: float = 0.0

    @property
    def ok_count(self) -> int:
        return sum(1 for r in self.results + self.pdf_results if r.ok)

    @property
    def total(self) -> int:
        return len(self.results) + len(self.pdf_results)


def ingest_all(
    client: HydraClient | None = None,
    *,
    include_pdf: bool = True,
    infer: bool = True,
    verify: bool = True,
) -> IngestReport:
    client = client or HydraClient()
    settings = get_settings()
    report = IngestReport()
    t0 = time.perf_counter()

    source_ids: list[str] = []
    for conn in build_connectors(settings):
        for rec in conn.fetch():
            # prefix with source so demos can cite where a hit came from
            sid = f"{rec.source}:{rec.id}"
            text = rec.to_knowledge_text()
            result = client.ingest_text(
                text,
                title=rec.title[:120],
                source_id=sid,
                infer=infer,
            )
            report.results.append(result)
            if result.ok:
                source_ids.append(sid)
            print(f"  [{rec.source}] {sid} -> {'ok' if result.ok else 'FAIL'} ({result.detail[:80]})")

    if include_pdf:
        docs = DocsConnector(mode=settings.connector_mode)
        for pdf in docs.pdf_paths():
            # form asks "Did you try ingesting huge PDFs?" — this is that path
            size_mb = pdf.stat().st_size / (1024 * 1024)
            print(f"  [docs] uploading huge PDF {pdf.name} ({size_mb:.2f} MB)")
            result = client.ingest_file(pdf, source_id=f"docs:pdf:{pdf.stem}")
            report.pdf_results.append(result)
            if result.ok:
                source_ids.append(result.source_id)

    if verify and source_ids and client.online:
        # indexing lags; short wait then verify
        time.sleep(2)
        status = client.verify(source_ids[:20])
        print(f"  verify: {status}")

    report.elapsed_s = time.perf_counter() - t0
    print(f"Ingest done: {report.ok_count}/{report.total} ok in {report.elapsed_s:.1f}s")
    return report


def ensure_huge_pdf() -> Path:
    from scripts.generate_huge_pdf import build_pdf

    return build_pdf()


if __name__ == "__main__":
    print("Ensuring huge PDF exists...")
    ensure_huge_pdf()
    print("Ingesting connectors + docs...")
    ingest_all()
