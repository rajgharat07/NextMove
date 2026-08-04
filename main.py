"""CLI: doctor, ingest, ask, eval."""

from __future__ import annotations

import sys
from pathlib import Path

import typer
from rich.console import Console

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from agent.prioritize import PrioritizeAgent
from config import get_settings
from hydra_client import HydraClient
from ingest.orchestrator import ensure_huge_pdf, ingest_all

app = typer.Typer(add_completion=False, no_args_is_help=True)
console = Console()


@app.command()
def doctor() -> None:
    """Show config + HydraDB reachability."""
    s = get_settings()
    client = HydraClient(s)
    console.print(f"connector_mode={s.connector_mode}")
    console.print(f"hydradb_ready={s.hydradb_ready} database={s.database!r} collection={s.collection!r}")
    console.print(client.doctor())


@app.command("gen-pdf")
def gen_pdf() -> None:
    """Generate the 55-page Globex postmortem PDF."""
    path = ensure_huge_pdf()
    console.print(f"PDF ready: {path}")


@app.command()
def ingest(no_pdf: bool = typer.Option(False, help="Skip huge PDF upload")) -> None:
    """Ingest all connectors (+ huge PDF by default)."""
    if not no_pdf:
        ensure_huge_pdf()
    report = ingest_all(include_pdf=not no_pdf)
    console.print(f"ok={report.ok_count}/{report.total} elapsed={report.elapsed_s:.1f}s")


@app.command()
def ask(question: str, mode: str = typer.Option(None, help="force fast|thinking")) -> None:
    """Ask the prioritization agent a question."""
    agent = PrioritizeAgent()
    result = agent.ask(question, force_mode=mode)
    console.print(f"[bold]mode[/bold]={result.mode} ({result.route_reason})")
    console.print(
        f"calls={result.hydradb_calls} latency_ms={result.latency_ms:.0f} "
        f"cost=${result.estimated_cost_usd:.4f} offline={result.offline}"
    )
    console.print(result.answer)
    console.print("hops:", result.hops)


@app.command()
def eval(mode: str = typer.Option(None, help="force fast|thinking for all")) -> None:
    """Run golden eval harness."""
    from eval.run_eval import main as eval_main

    # typer + run_eval share argv awkwardly
    sys.argv = ["run_eval.py"] + ([mode] if mode else [])
    eval_main()


@app.command("check-links")
def check_links() -> None:
    """Verify Priya/Globex/BUG-123 appear across ≥3 sources."""
    from scripts.check_entity_links import main as links_main

    links_main()


@app.command("submission-prep")
def submission_prep() -> None:
    """Run public-tree pre-push checklist (secrets, PDF, required files)."""
    from scripts.submission_prep import main as prep_main

    raise SystemExit(prep_main())


if __name__ == "__main__":
    app()
