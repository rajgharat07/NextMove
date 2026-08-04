"""Sanity-check that Priya / Globex / BUG-123 show up across sources."""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from connectors import build_connectors
from hydra_client import HydraClient
from rich.console import Console
from rich.table import Table

console = Console()


def local_entity_index() -> dict[str, list[str]]:
    index: dict[str, list[str]] = defaultdict(list)
    for conn in build_connectors():
        for rec in conn.fetch():
            for ent in rec.entities:
                index[ent].append(f"{rec.source}:{rec.id}")
    return dict(index)


def main() -> None:
    index = local_entity_index()
    targets = ["Priya Sharma", "Globex", "BUG-123"]

    table = Table(title="Cross-source entity appearance (fixture graph)")
    table.add_column("Entity")
    table.add_column("Sources")
    table.add_column("#")
    for ent in targets:
        refs = index.get(ent, [])
        table.add_row(ent, ", ".join(refs), str(len(refs)))
    console.print(table)

    # need each entity in >=3 sources or the cross-source story is fake
    ok = True
    for ent in targets:
        sources = {r.split(":")[0] for r in index.get(ent, [])}
        if len(sources) < 3:
            console.print(f"[red]FAIL[/red] {ent} only in {sources}")
            ok = False
        else:
            console.print(f"[green]OK[/green] {ent} linked across {sorted(sources)}")

    client = HydraClient()
    console.print(f"\nHydraDB online={client.online}")
    for ent in targets:
        rel = client.relations(f"entity:{ent.replace(' ', '-').lower()}")
        console.print(f"relations({ent}): {json.dumps(rel)[:300]}...")

    if not ok:
        sys.exit(1)
    console.print("\nEntity-linking check passed.")


if __name__ == "__main__":
    main()
