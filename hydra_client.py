"""HydraDB client: SDK if it works, else CLI, else offline fixture search."""

from __future__ import annotations

import json
import shutil
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from config import Settings, get_settings


@dataclass
class QueryResult:
    mode: str
    query: str
    latency_ms: float
    chunks: list[dict[str, Any]] = field(default_factory=list)
    raw: Any = None
    offline: bool = False


@dataclass
class IngestResult:
    source_id: str
    ok: bool
    detail: str = ""
    offline: bool = False


class HydraClient:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()
        self._sdk = None
        self.call_count = 0
        self.fast_calls = 0
        self.thinking_calls = 0

        if self.settings.hydradb_ready:
            self._sdk = self._try_sdk()

    def _try_sdk(self):
        try:
            # PyPI name != import path, and it keeps moving — try both.
            try:
                from hydra_db import HydraDB  # type: ignore

                return HydraDB(token=self.settings.api_key)
            except ImportError:
                from hydradb import HydraDB  # type: ignore

                return HydraDB(token=self.settings.api_key)
        except Exception as exc:  # noqa: BLE001
            print(f"[hydra] SDK init failed ({exc}); will try CLI / offline")
            return None

    @property
    def online(self) -> bool:
        return self.settings.hydradb_ready

    def reset_counters(self) -> None:
        self.call_count = 0
        self.fast_calls = 0
        self.thinking_calls = 0

    def ingest_text(
        self,
        text: str,
        *,
        title: str,
        source_id: str,
        infer: bool = True,
    ) -> IngestResult:
        self.call_count += 1
        if not self.online:
            return IngestResult(source_id=source_id, ok=True, detail="offline-stub", offline=True)

        if self._sdk is not None:
            try:
                # SDK method names differ by version
                if hasattr(self._sdk, "ingestion"):
                    self._sdk.ingestion.upload_knowledge(  # type: ignore[attr-defined]
                        tenant_id=self.settings.database,
                        sub_tenant_id=self.settings.collection,
                        text=text,
                        title=title,
                        source_id=source_id,
                    )
                elif hasattr(self._sdk, "add_memory"):
                    self._sdk.add_memory(text=text, title=title)  # type: ignore[attr-defined]
                else:
                    return self._cli_ingest_text(text, title=title, source_id=source_id, infer=infer)
                return IngestResult(source_id=source_id, ok=True, detail="sdk")
            except Exception as exc:  # noqa: BLE001
                return IngestResult(source_id=source_id, ok=False, detail=str(exc))

        return self._cli_ingest_text(text, title=title, source_id=source_id, infer=infer)

    def ingest_file(self, path: Path, *, source_id: str | None = None) -> IngestResult:
        self.call_count += 1
        sid = source_id or f"file-{path.stem}"
        if not self.online:
            return IngestResult(source_id=sid, ok=True, detail=f"offline-stub:{path.name}", offline=True)

        if shutil.which("hydradb"):
            cmd = [
                "hydradb",
                "-o",
                "json",
                "ingest",
                str(path),
                "--database",
                self.settings.database,
                "--collection",
                self.settings.collection,
            ]
            try:
                proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
                ok = proc.returncode == 0
                return IngestResult(source_id=sid, ok=ok, detail=proc.stdout or proc.stderr)
            except Exception as exc:  # noqa: BLE001
                return IngestResult(source_id=sid, ok=False, detail=str(exc))

        if self._sdk is not None and hasattr(self._sdk, "ingestion"):
            try:
                with path.open("rb") as fh:
                    self._sdk.ingestion.upload_knowledge(  # type: ignore[attr-defined]
                        tenant_id=self.settings.database,
                        sub_tenant_id=self.settings.collection,
                        file=fh,
                    )
                return IngestResult(source_id=sid, ok=True, detail="sdk-file")
            except Exception as exc:  # noqa: BLE001
                return IngestResult(source_id=sid, ok=False, detail=str(exc))

        return IngestResult(source_id=sid, ok=False, detail="no CLI/SDK file path available")

    def query(
        self,
        query: str,
        *,
        mode: str = "fast",
        max_results: int = 10,
        graph_context: bool = True,
        recency_bias: float | None = None,
        alpha: float | None = None,
        kind: str | None = "knowledge",
    ) -> QueryResult:
        self.call_count += 1
        if mode == "thinking":
            self.thinking_calls += 1
        else:
            self.fast_calls += 1

        t0 = time.perf_counter()
        if not self.online:
            chunks = _offline_search(query)
            return QueryResult(
                mode=mode,
                query=query,
                latency_ms=(time.perf_counter() - t0) * 1000,
                chunks=chunks,
                offline=True,
            )

        if shutil.which("hydradb"):
            cmd = [
                "hydradb",
                "-o",
                "json",
                "query",
                query,
                "--mode",
                mode,
                "--max-results",
                str(max_results),
                "--database",
                self.settings.database,
                "--collection",
                self.settings.collection,
            ]
            if kind:
                cmd.extend(["--kind", kind])
            if graph_context:
                cmd.append("--graph-context")
            else:
                cmd.append("--no-graph-context")
            if recency_bias is not None:
                cmd.extend(["--recency-bias", str(recency_bias)])
            if alpha is not None:
                cmd.extend(["--alpha", str(alpha)])
            proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
            latency = (time.perf_counter() - t0) * 1000
            chunks: list[dict[str, Any]] = []
            raw: Any = proc.stdout
            if proc.returncode == 0 and proc.stdout.strip():
                try:
                    raw = json.loads(proc.stdout)
                    if isinstance(raw, dict):
                        chunks = raw.get("chunks") or raw.get("results") or raw.get("data") or []
                    elif isinstance(raw, list):
                        chunks = raw
                except json.JSONDecodeError:
                    chunks = [{"chunk_content": proc.stdout[:2000]}]
            return QueryResult(mode=mode, query=query, latency_ms=latency, chunks=chunks, raw=raw)

        if self._sdk is not None:
            try:
                recall = getattr(self._sdk, "recall", None)
                if recall and hasattr(recall, "full_recall"):
                    raw = recall.full_recall(
                        tenant_id=self.settings.database,
                        query=query,
                        mode=mode,
                    )
                else:
                    raw = {"error": "SDK missing recall.full_recall"}
                latency = (time.perf_counter() - t0) * 1000
                chunks = []
                if isinstance(raw, dict):
                    chunks = raw.get("chunks") or raw.get("results") or []
                return QueryResult(mode=mode, query=query, latency_ms=latency, chunks=chunks, raw=raw)
            except Exception as exc:  # noqa: BLE001
                latency = (time.perf_counter() - t0) * 1000
                return QueryResult(
                    mode=mode,
                    query=query,
                    latency_ms=latency,
                    chunks=[{"chunk_content": f"error: {exc}"}],
                    raw=str(exc),
                )

        latency = (time.perf_counter() - t0) * 1000
        return QueryResult(mode=mode, query=query, latency_ms=latency, chunks=[], offline=True)

    def relations(self, source_id: str) -> dict[str, Any]:
        self.call_count += 1
        if not self.online:
            return {"source_id": source_id, "offline": True, "relations": _offline_relations(source_id)}
        if shutil.which("hydradb"):
            proc = subprocess.run(
                [
                    "hydradb",
                    "-o",
                    "json",
                    "relations",
                    source_id,
                    "--database",
                    self.settings.database,
                    "--collection",
                    self.settings.collection,
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                try:
                    return json.loads(proc.stdout)
                except json.JSONDecodeError:
                    return {"raw": proc.stdout}
            return {"error": proc.stderr or proc.stdout, "source_id": source_id}
        return {"source_id": source_id, "error": "relations requires hydradb CLI"}

    def verify(self, source_ids: list[str]) -> dict[str, Any]:
        if not self.online or not shutil.which("hydradb"):
            return {"offline": True, "ids": source_ids, "status": "skipped"}
        proc = subprocess.run(
            ["hydradb", "-o", "json", "verify", *source_ids, "--database", self.settings.database],
            capture_output=True,
            text=True,
            check=False,
        )
        try:
            return json.loads(proc.stdout) if proc.stdout.strip() else {"raw": proc.stderr}
        except json.JSONDecodeError:
            return {"raw": proc.stdout or proc.stderr}

    def doctor(self) -> str:
        if shutil.which("hydradb"):
            proc = subprocess.run(["hydradb", "doctor"], capture_output=True, text=True, check=False)
            return proc.stdout or proc.stderr
        return (
            f"online={self.online} sdk={self._sdk is not None} "
            f"database={self.settings.database!r} collection={self.settings.collection!r}"
        )

    def _cli_ingest_text(self, text: str, *, title: str, source_id: str, infer: bool) -> IngestResult:
        if not shutil.which("hydradb"):
            return IngestResult(source_id=source_id, ok=False, detail="hydradb CLI not found")
        cmd = [
            "hydradb",
            "-o",
            "json",
            "ingest",
            "--kind",
            "knowledge",
            "--text",
            text,
            "--title",
            title,
            "--source-id",
            source_id,
            "--database",
            self.settings.database,
            "--collection",
            self.settings.collection,
        ]
        cmd.append("--infer" if infer else "--no-infer")
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        return IngestResult(
            source_id=source_id,
            ok=proc.returncode == 0,
            detail=proc.stdout or proc.stderr,
        )


def _offline_search(query: str) -> list[dict[str, Any]]:
    """Offline fallback: keyword hit over local fixtures."""
    from connectors import build_connectors

    q = query.lower()
    hits: list[dict[str, Any]] = []
    for conn in build_connectors():
        for rec in conn.fetch():
            blob = (rec.title + "\n" + rec.body).lower()
            score = sum(1 for tok in q.replace("?", "").split() if tok and tok in blob)
            if score:
                hits.append(
                    {
                        "chunk_content": rec.to_knowledge_text()[:1500],
                        "source_id": rec.id,
                        "source": rec.source,
                        "score": score,
                        "entities": rec.entities,
                    }
                )
    hits.sort(key=lambda h: h["score"], reverse=True)
    return hits[:10]


def _offline_relations(source_id: str) -> list[dict[str, str]]:
    # Fake graph edges for offline check-links (seed story).
    shared = [
        {"subject": "Priya Sharma", "predicate": "assignee_of", "object": "BUG-123"},
        {"subject": "Priya Sharma", "predicate": "mentioned_in", "object": "slack:#incidents"},
        {"subject": "Priya Sharma", "predicate": "emailed", "object": "ops@globex.com"},
        {"subject": "Globex", "predicate": "has_deal", "object": "$50000"},
        {"subject": "Globex", "predicate": "blocked_by", "object": "BUG-123"},
        {"subject": "BUG-123", "predicate": "project", "object": "Payments Reliability"},
    ]
    return [r for r in shared if source_id.lower() in json.dumps(r).lower() or True]
