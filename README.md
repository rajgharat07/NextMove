# NextMove

> Your agent has the email. The Slack thread. The Linear ticket. It still doesn't know what to do first.

Agents drown in Gmail, Slack, and Linear. They need **what to work on next** — not another search box.

**NextMove** ingests those sources (plus Attio and docs) into HydraDB, links the same people and tickets across them, and answers prioritization questions with multi-hop retrieval, fast vs thinking routing, and a measured eval harness (accuracy, latency, call count, estimated cost).

## Connectors (sources)

Default mode is **mock fixtures** (reproducible seed story). The same connector adapters can switch to live pull when tokens are available.

| Source | Role in the demo story                       |
| ------ | -------------------------------------------- |
| Gmail  | Customer escalations (Globex)                |
| Slack  | `#incidents` thread (BUG-123 / feature flag) |
| Linear | Ticket spine (BUG-123)                       |
| Attio  | Deal / revenue signal ($50k Globex)          |
| Docs   | ~55-page postmortem PDF + priority playbook  |

`CONNECTOR_MODE` options:

| Mode             | Behavior                                                  |
| ---------------- | --------------------------------------------------------- |
| `mock` (default) | Seed fixtures — reproducible, works offline               |
| `pull`           | Hit source APIs when tokens are present (Attio supported) |
| `native`         | Reserved for HydraDB-managed connector sync               |

## Requirements

- Python **3.10+** (3.14 works; 3.9 cannot install `hydradb-sdk`)
- For **live** ingest/query: HydraDB API key + database, plus the [HydraDB CLI](https://github.com/usecortex/hydradb-cli) on `PATH` (recommended)

## Setup

```bash
cd HACK_HYDRA_DB_CONNECTORS
py -3.14 -m venv .venv

# Windows
.venv\Scripts\activate
# macOS/Linux
# source .venv/bin/activate

pip install -r requirements.txt
copy .env.example .env   # Windows; use `cp` on macOS/Linux
```

Fill `.env`:

```env
HYDRADB_API_KEY=...
HYDRADB_DATABASE=...
HYDRADB_COLLECTION=nextmove
CONNECTOR_MODE=mock
```

Optional CLI login (live path):

```bash
pip install https://github.com/usecortex/hydradb-cli/releases/download/v0.2.0/hydradb_cli-0.2.0-py3-none-any.whl
hydradb login --api-key YOUR_KEY --database YOUR_DB --collection nextmove
hydradb doctor
```

## Commands

```bash
python main.py doctor
python main.py gen-pdf
python main.py check-links
python main.py ask "What should I work on next and why?"
python main.py eval
python main.py ingest          # live: needs key + CLI; uploads fixtures + huge PDF
python main.py ingest --no-pdf
python main.py submission-prep
```

Without `HYDRADB_API_KEY`, `ask` / `eval` / `check-links` still run offline against fixtures.

## Architecture

```
connectors (mock|pull|native)
  → Record(source_id, entities, priority, body)
  → ingest as knowledge (+ optional huge PDF file upload)
HydraDB
  → retrieval router (fast vs thinking)
  → PrioritizeAgent (decompose → N queries → synthesize answer + evidence)
  → eval/golden.yaml harness
```

Answer synthesis is deterministic over the seed story so eval stays reproducible. Retrieval hops still run against HydraDB (or the offline fixture index) and surface evidence for each answer.

## Eval results

**Live** HydraDB run (after ingest, `offline=False`):

| Metric              | Result           |
| ------------------- | ---------------- |
| Accuracy            | **100%** (12/12) |
| Fast mode           | **58%** (7/12)   |
| Avg latency         | ~**10933 ms**    |
| Total HydraDB calls | 42               |
| Est. cost           | ~$0.0435         |

Offline fixture-only runs are much faster (local stub search) and are useful for iteration without an API key. Re-run `python main.py eval` and check `eval/results/` (gitignored) for expected vs actual dumps.

## Project layout

```
HACK_HYDRA_DB_CONNECTORS/
  agent/           # multi-hop prioritization loop
  connectors/      # gmail, slack, linear, attio, docs
  ingest/          # batch ingest + huge PDF
  retrieval/       # fast vs thinking router
  eval/            # golden.yaml + run_eval.py
  data/fixtures/   # shared Priya / Globex / BUG-123 story
  scripts/         # generate_huge_pdf, check_entity_links, submission_prep
  main.py          # CLI
```

## Resources

- HydraDB docs: https://docs.hydradb.com
- MCP: https://github.com/usecortex/hydradb-mcp
- CLI: https://github.com/usecortex/hydradb-cli
