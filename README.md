# goat-hockey

The GOAT program's hockey repo — sibling of [goat-pro](../vt_baseball)
(baseball) and [goat-hoops](../goat-hoops) (basketball). Created 2026-11-15
at the owner's direction: one private repo per sport, unlike the hoops
split (app repo separate from a mart that stayed behind in vt_baseball) —
hockey keeps its data layer **inside** the program repo from day one.

## Layout

- **`hockey_mart/`** — the BDL NHL data layer: `nhl_pull.py` (puller:
  receipts, cursor checkpoints, 429 backoff, parquet+zstd conversion),
  `harvest_nhl_trial.sh` (the 7-day trial chain), `data/raw/*.jsonl.zst`
  checkpoints, `data/parquet/*.parquet`. Reads its key from
  `hockey_mart/.env` (never committed), falling back to
  `~/Projects/vt_baseball/hoops_mart/.env`.
- **`pipeline/`** — derived tables + the pre-registered-reads evidence
  ledger (`RESULTS-HOCKEY.md`), goat-hoops culture.
- **`docs/`** — metric definitions, explorations.

Research lives in the knowledge base (`~/Projects/LLM_knowledgeBase`,
notes tagged `sport: hockey` — stats foundation, ML landscape, data plan).
This repo holds facts and code; the KB holds arguments.

## Data provenance

All data from balldontlie.io NHL v1 under the owner's account/trial.
Republication rule in force: BDL-derived data surfaces publicly only while
the subscription is active — one reason this repo is private.
