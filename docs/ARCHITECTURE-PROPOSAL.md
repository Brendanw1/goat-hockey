# Architecture proposal — goat-hockey

**Status: proposal, 2026-12-24.** Written for Brendan's review after three
read-only audits (technical inventory, incident/evidence digest, sibling
GOAT repos). Section 10 weighs the four decisions and section 6 lists the
fixes with their state at 10:00. Everything below is additive unless it
says otherwise: no existing pipeline file is moved or edited.

**Decisions, 2026-12-24 (Brendan):** Makefile, not Dagster (decision 2);
dbt (decision 1); fixes first (decision 4); data out of git, into an R2
backup (decision 3). Carried out so far: decision 3. The data left git on
2026-12-25, when the repository went public; `hockey_mart/r2_data.py`
holds the backup and restore, with a sha256 manifest, and `requirements.txt`
is the first dependency manifest. Nothing else is built.

## 1. Why

The repo works and has produced validated models (xG v2, RAPM, the TOI
projection) with an evidence discipline most projects lack. What it lacks is
an engineering floor, and the record shows the cost. Measured 2026-12-24:

- **No floor.** 37 pipeline scripts, 6,644 lines: zero tests, no lint, no
  type-check, no CI, no dependency manifest. Python runs from another
  repo's venv with Anaconda's packages leaking in.
- **Nothing defined once.** A name normalizer exists 9 times with 3
  behaviours, an mm:ss parser 7 times, `ridge_solve` 4 times; 35 of 37 files
  redefine the repo root; 27 of 37 hard-code a season.
- **Models unversioned.** No report records its data window, row counts, git
  sha or library versions. Pickles cross five scikit-learn minors with a
  warning. Three scripts refit a model inline instead of loading it.
- **Hidden coupling.** Export JSON is both an output and an input to later
  builds: `build_id_map.py` and `build_stats.py` read `players.json` and the
  box-score builder rebuilds the identity map. Five scripts write the same
  `rapm.json`. The standings family (`team_game`, `team_season`, `teams.json`,
  `games.json`, `periods.json`, `era.json`) is rebuilt every night from the
  BDL games spine, which stopped at 11-14: fresh by file date, five weeks
  stale by content.
- **A verified data defect.** `play_by_play_2014..2018.parquet` each hold the
  season after their name. `xg_features_v65` and `component_events` label
  2014-15 to 2018-19 a year early, 2013-14 is missing and 2018-19 is
  counted twice. The published xG v2 trained on it. One identity check
  would have caught it.
- **Incidents in five weeks:** two label leaks, gate bugs (a correlation of
  −1.0 over two players), pulls dying silently three times, a stale site
  unnoticed for nine days, a composite that was two of its six parts, a
  player-page block that showed one skater's data for 869 players, and 29
  league ids linked to another man's page.
- **Repo.** 860 MB of data tracked in 1,704 files and a 1.1 GB `.git`;
  2.8 GiB free on the disk at 09:22.

## 2. How close this is to the current system

It is an evolution, not a replacement. The workflow and the culture stay
exactly as they are: ledger first, then pull, mart, read, bake, publish.

| Piece | Today | Proposed | Kind of change |
|---|---|---|---|
| Sources and pullers | `nhl_pull.py`, `nhl_direct.py`, receipts sqlite, `.zst` archives | The same, inside the package | Location only |
| Evidence ledger | `RESULTS-HOCKEY.md`, pre-registration, gates | Same file, plus a machine-readable spec per read | Additive |
| Models | xG v2, stint RAPM, TOI projection | The same artifacts, retrained only when a defect requires it | None |
| Bake, R2, Next.js | `hockey_export.py`, `r2_sync.py`, hand-written TS types | Same path; documents validated against schemas; TS types generated | Hardening |
| Ops | Shell scripts, hand-made launchd plists, log files | Makefile, checked-in launchd templates, runs ledger, `status`, alerts | Hardening |
| Raw to tables | 10 single-file parquet marts from 20+ pandas scripts | Typed tables partitioned by season, then dbt SQL models into gold tables | New layer |
| Seasons | Literal years in 27 scripts, two naming conventions | One calendar, `config/seasons.yaml` | New |
| Identity | Name joins across two id spaces | Player and team dimensions with a crosswalk (the id map now matches on birth date) | Extends today's fix |
| Quality | A prose hazard register, manual gates | A check registry run on every build, with expiring waivers | New |
| Environment | The KB's venv | `pyproject.toml` and `uv.lock` | New |
| Tests and CI | None | pytest, ruff, pyright, GitHub Actions | New |
| Data in git | 860 MB tracked | Code and small fixtures in git; raw backed up to R2 with a manifest | Change, on approval |

So roughly: everything you can see from the outside stays. What changes is
what sits underneath it and the rails around it.

## 3. Principles

Each one answers a documented incident.

1. **Defined once, imported everywhere.** `pipeline/rawio.py` already proved
   the pattern; generalise it.
2. **A contract at every boundary:** source to raw, raw to tables, tables to
   export, export to frontend.
3. **Evidence is machine-linked.** No model ships without a ledger verdict;
   every pre-registered read has a status.
4. **Fail loud, prove alive.** Quality gates before publish; one `status`
   command; freshness visible on the site.
5. **Time is a dimension, not a literal.**
6. **Data out of code.** Git holds code and tiny fixtures; raw is backed up
   with a manifest.

## 4. Target shape

```
sources (NHL api-web and stats, BDL, fastRhockey, MoneyPuck, SPL)
   |  pullers: receipts, pacing, backoff, archive        hockey_mart/ (raw, immutable)
   v
RAW      jsonl(.zst) + receipts db  --> contracts/raw: schema fingerprint + drift check
   v
TYPED    silver.*  parquet, partitioned season=YYYY  (player and team identity, season rules)
   v  dbt on DuckDB: SQL models + tests + docs + lineage
GOLD     season stats, lines and pairs, goalie, EDGE, features  -> data/goat.duckdb
   v
READS    section spec -> run -> gates -> verdict -> ledger   (registry + model cards)
   v
SERVE    bake (schema-validated JSON) -> R2 -> Next.js (generated TS types)

across all layers: config/seasons.yaml - quality checks - ops (runs ledger, status)
                   tests - docs (architecture, model cards, decision records)
```

```
goat-hockey/
  README.md  ARCHITECTURE.md  CONTRIBUTING.md  Makefile
  pyproject.toml  uv.lock                 own pinned environment
  .github/workflows/ci.yml                lint, types, tests, contracts; no network
  config/                                 seasons.yaml, sources, quality waivers, name overrides
  src/goathockey/                         the package: new code lives here
    paths.py  seasons.py
    io/         raw reader, table specs, receipts
    contracts/  raw fingerprints, export schemas, TS type generation
    ingest/     pullers (moved here when their pulls are idle)
    stats/      one definition per statistic, each with a test
    reads/      reserve, register, run, verdict; statistics utilities
    models/     registry: spec, metrics, environment, card, loader
    bake/       export documents
    quality/    check registry and report
    ops/        step runner, runs ledger, status, launchd templates
  dbt/                                    the analytics layer
  models/                                 <family>/<name>@<version>/ with spec, metrics, card
  tests/                                  unit, hazard regression, contracts; fixtures/
  notebooks/                              analyst workspace
  docs/                                   decision records, model cards, generated dictionary
  pipeline/  hockey_mart/                 existing scripts: kept, migrated one per phase
  web/                                    unchanged stack, generated types, a chart kit
```

No directory is created empty. Each appears with real content in it.

## 5. What an employer looks for, and the incident each one answers

| Consideration | Mechanism | Would have prevented |
|---|---|---|
| Schema drift on an undocumented API | Raw contract fingerprints, diffed on every pull | The manual format check of 12-23 |
| Identity resolution | Player and team dimensions, crosswalk, overrides file | 404 player links; 29 ids on another man's page |
| Time-aware modelling | Season calendar; a split helper that refuses random splits | Two season conventions; the xG v1 test set one year off |
| Data quality | Check registry, severities, expiring waivers | The season-label defect |
| ML hygiene | Registry with data window and gates; a loader that checks versions | Pickles across five sklearn versions; inline refits |
| Reproducibility | `uv.lock`; git sha and input hashes on every table and run | A model column with no committed producer |
| Observability | Runs ledger, `status` with pull ETA and freshness, failure alerts | Nine stale days; three silent pull deaths |
| Testing | Unit, property, hazard regression, contract and dbt unit tests in CI | Zero tests today |
| Collaboration | A worktree per agent, staged reviews, read-number reservation | The §24 collision |
| Cost and limits | Request budgets, ETA and disk in `status` | 2.8 GiB free, unknown |

## 6. What has to change, in order

**Fix first.** State at 10:00 on 2026-12-24. None of these needs the new
structure.

| # | Defect | Owner | State |
|---|---|---|---|
| 1 | Pair minutes inflated 1.85 to 2.43 times; RAPM on one team's on-net shots | Perplexity, §24 | Fixed, published, committed `505dd18` |
| 2 | Player links to another man's page | Perplexity | Fixed: match on surname and birth date. Published, committed `6e3e813` |
| 3 | One skater's EDGE block on every player page | ZCode | Code fixed in `5171b2d`. Perplexity rebuilt `players.json` without EDGE, so the live site is clean. The export is rebuilt when the pull lands (tiers 1 to 3 about 12:30) |
| 4 | Season labels for 2014-15 to 2018-19 | Perplexity, §25 | **Built, not applied.** The corrected feature table passes its gates (D1, D2b). The live table and `component_events` still carry the fault. Decision needed, below |
| 5 | Standings frozen at 11-14 across the site | Nobody | Not started. A source swap with a gate. Spec below |
| 6 | `xg_v1` has no committed producer | Closes with §25 | The scoring function is committed (`build_rapm_diag.response_v1`). Perplexity's staged `run_features.py` is the only script that writes the column; it should move into `pipeline/` with the corrected table |
| 7 | A script that ran `git add -A` and pushed | ZCode | Retired 12-24 (`hockey_mart/retired/`) |
| 8 | Nightly refresh killed at 07:00 by a stale agent | ZCode | Fixed 12-23. The next run is 06:30 |
| 9 | Missed shots carry no xG | Research plan, step 1 | Model work, not a quick fix. It becomes a registered read |

**Item 4 needs a decision.** Applying the corrected table changes the
features under every model. The xG v2 refit on corrected seasons passed its
own gates (X1) and failed "not worse than the live model" (X2: AUC 0.7322
against 0.7482, Brier 0.08307 against 0.08197, on 60,788 rows), so the live
model, which trained on mislabeled seasons, stays. The stint RAPM was fitted
on the corrected seasons and passes. The choice is between applying the
corrected table and keeping the live xG v2 until a refit beats it under the
§12 gates, or leaving the live table as it is and recording the fault. The
first keeps the data honest and treats the model as a separate, gated
question. That is the one I would take.

**Spec for item 5.** The standings are frozen at the source. `build_games_mart.py`
reads the BDL games spine, last pulled on 11-15, so `team_game.parquet` and
`team_season.parquet` end on 2026-11-14 with 325 games of the season. The
nightly rebuilds everything downstream from that input: `teams.json`,
`games.json`, `periods.json`, `era.json`. `stats.json`, `leaders.json` and
`odds.json` are older still, because `build_stats.py` is in no schedule.
`meta.json` carries the build time, so its `asof` advances every night while
the data does not. The hub, `/teams`, `/periods`, `/eras`, `/stats`,
`/leaders` and `/odds` show it. Only box-score-backed surfaces follow the
season.

1. Build team games for the season in progress from the league's club
   schedule, already pulled every night, with the result, goals and the
   regulation, overtime and shootout flags the spine carries.
2. Gate before switching: rebuild 2025-26 from the league data and match the
   frozen spine exactly on games, W, L, OTL, points, GF and GA for all 32
   teams. That is the §1 gate run on a new source. Register it in the
   ledger first.
3. Finished seasons stay on the spine. It is final and was validated.
4. Goals by period need a linescore pull (about 1,400 requests a season,
   after EDGE), or the period splits come off the page.
5. Give each document a data date (the last game it covers) next to the
   build time, and print it on the page.
6. Label the league leaders with their cut-off and the odds page as a
   closed study.

About a day, including the gate.

**Then scaffold, in order of payoff.**

1. Pinned environment, tests, lint, CI. The safety net comes before any
   move.
2. Season calendar and identity tables. The two largest sources of bugs.
3. Quality checks and `status`, so breakage is visible the day it happens.
4. dbt for new tables, starting with EDGE.
5. Model registry, so v5, v6 and v7 stop being separate scripts.
6. Export contracts and generated TypeScript types.
7. Untrack data and back it up with a manifest, on approval. Decision 3
   says why this one should not wait for its turn. **Done 2026-12-25:**
   `hockey_mart/r2_data.py`, private R2 prefix `hockey-data/`.

## 7. Scaffold 1 (the first build)

Each step ends in a commit and leaves the repo working.

- **a. Coordination and safety.** A note in `AGENT-COORDINATION.md` (done
  12-23). `edge_bake_when_done.sh` retired (done 12-24).
- **b. Floor.** `pyproject.toml`, `uv.lock`, `Makefile`, ruff, pyright,
  pytest, a CI workflow, pre-commit with a large-file guard. About 0.6 GB
  through uv clones on APFS.
- **c. Package core** (`src/goathockey/`), each module with tests:
  - `paths.py`; `seasons.py` and `config/seasons.yaml`.
  - `io/`: the raw reader moved (the old path kept as a shim), table specs
    with write and validate, a receipts module.
  - `contracts/`: raw fingerprints and drift; export JSON schemas; TS type
    generation.
  - `ops/`: a step runner writing a runs ledger; `status`; a macOS
    notification on failure.
  - `quality/`: the check registry. First checks, each from a real incident:
    season label equals game id; EDGE block distinct per player; export
    documents match their schemas; freshness per document; every mart column
    has a producer; no raw reads outside `io/`; no literal seasons in
    `src/`; no commit or push inside a script.
  - `reads/`: `reserve` allocates the next ledger section; gate to verdict;
    `bootstrap_ci`, `yoy_stability` (refuses n below 30), `split_half`,
    `temporal_split`.
  - `models/`: the registry and a card generator. Existing models get specs
    and cards pointing at their current artifacts. Nothing is retrained.
  - `stats/`: the statistics the EDGE slice needs, with tests; a generated
    `STATS.md`.
- **d. Tests and fixtures.** `make fixtures` extracts small real samples
  into git. One regression test per automatable entry in the hazard
  register.
- **e. Analytics layer.** `dbt/` into `data/goat.duckdb`. EDGE staging and
  season models with tests, column docs, one dbt unit test, and the site
  pages as exposures. A half-hour spike on each dbt version first
  (section 10.1).
- **f. First vertical slice.** EDGE end to end: raw, contract, dbt, quality,
  the reads §18 to §23, verdicts, registry, a validated `edge.json`.
- **g. Docs.** README, `ARCHITECTURE.md`, `CONTRIBUTING.md`, decision
  records, `AGENTS.md` pointed at the new layout.

## 8. Scaffold 2 (needs a go, or a quiet moment)

Untrack data and run the R2 backup (sooner, see decision 3). Move the
launchd jobs onto the pinned environment. Identity crosswalk and typed
tables for box scores, shifts and plays. The linescore pull for period
splits. The nightly refresh on the runner. The xG refit that can beat
the live model. The web chart kit, a model-cards page and a stale-data
banner. Offering the generic core to goat-hoops and goat-pro.

## 9. How work flows afterwards

- **A statistic.** One function in `stats/` with a test; it appears in
  `STATS.md`. Or a dbt model with tests.
- **A model or read.** `goathockey reads reserve`, then spec, run, verdict,
  card. `goathockey audit` lists any shipped model without a verdict.
- **A visual.** A gold table or a registry export, a schema-validated
  document, a generated type, a page component.
- **Research.** Items from a KB note become specs, from `idea` to
  `registered`, linked by the note's search key.

## 10. The four decisions, as trade-offs

Each one is weighed as a data engineer would for this repo: one owner, a
laptop that sleeps, two agents in one working tree, and a reader who may be
an employer. Costs to adopt are estimates for this repo. Facts about the
tools were checked on 2026-12-24.

### 10.1 Where transformations live: dbt, plain SQL, or pandas

**What the layer must do.** Turn typed tables into season, pair, line,
goalie, EDGE and feature tables; rebuild one season without touching the
others; refuse a table whose keys or types are wrong; and let a reader see
where each column came from. The tables in the research plan (5v5 stints,
pair-season, adjusted zone time) are SQL-shaped: joins, group-bys, window
functions. The models (xG, RAPM, ridge) stay in Python in every option.

| | dbt on DuckDB | Plain SQL files and a small runner | Pandas, as today |
|---|---|---|---|
| Cost to adopt | About a day | About half a day | None |
| New dependency | dbt and a DuckDB adapter | None: DuckDB CLI 1.5.5 and Python 1.5.3 are installed | None |
| Dependency graph | Automatic from `ref()`, drawn as lineage | A header each model declares, parsed by the runner | Implicit in script order |
| Rebuild one season | `incremental` materialisation | Delete-and-insert written by hand in each model | Re-run the whole script |
| Tests | Built in: unique, not null, relationships, accepted values, unit tests | One `SELECT` per check, written and wired by hand | pytest, if written |
| Column contracts | Enforced; a type change fails the build | Only if built | Only if built |
| Documentation | Generated column docs and lineage | Prose in the dictionary | None |
| Debugging | `dbt compile`; templated SQL is not paste-able as is | Paste into the DuckDB CLI | Step through in Python |
| DuckDB specifics | One process per database file; Parquet outputs are not incremental | Same | No shared file |

**dbt, for.** The check that would have caught the season-label defect is
one line in the file that owns the table, not an extra someone must
remember. Lineage and column docs are the two things a reviewer can open
without reading code. Incremental models solve "rebuild 2014-15 only", which
is otherwise hand-written in every script. Models, sources, tests,
incremental and exposures are the vocabulary employers screen for.

**dbt, against.** It is a framework to keep current. dbt v2, on the Fusion
engine since 2026-09-14, ships its own DuckDB adapter; dbt Core 1.x with
`dbt-duckdb` is the older pair I tested. The v2 adapter still lacks some
`dbt-duckdb` features and ships a pinned DuckDB version that may differ from
the pipeline's 1.5.3. Part of v2 is not open source (there is a `dbt-oss`
distribution and a proprietary one). Templating makes SQL harder to read as
SQL. Under about 15 models it is more ceremony than help.

**Plain SQL, for.** Nothing to install, learn or keep current. Every model
is a file you can run. The whole transformation is visible.

**Plain SQL, against.** Every guard is optional. The runner that starts at a
hundred lines grows dependencies, incremental logic, tests and a docs page
until it is a worse dbt. Nothing draws the graph.

**Pandas.** Right for model code. Wrong for set logic: the same join is
longer, slower and hidden in loops, which is how the one-skater EDGE block
happened.

**Recommendation: dbt, started on EDGE after the fixes.** The target is
about 40 to 50 models (staging, intermediate, gold, exposures), past the
size where a framework pays. Keep Jinja to two macros so each model still
reads as SQL. Pick the dbt version with a half-hour spike on each at
Scaffold step e. Only one DuckDB version may write `goat.duckdb`, so the
pipeline and dbt exchange Parquet and never the database file. If you would
rather not add a framework, plain SQL is defensible: write the checks first.

### 10.2 Orchestration: Makefile and launchd, or Dagster

**What it must do.** Run about 20 pulls and builds in order each night;
keep one puller per API; resume a 39,000-request pull after a sleep;
rebuild one season; and tell a person the same day that something broke.

| | Makefile, launchd, runs ledger | Dagster |
|---|---|---|
| Cost to adopt | About a day | Two to three days |
| New dependency | None: `make` and launchd are on the Mac | `dagster`, `dagster-webserver` and their dependencies; a daemon; a local port |
| Schedule | launchd, which already runs the pulls and the nightly | Dagster schedules, which need the daemon |
| Retry and backoff | Written in shell, as `edge_pull.sh` does now | Built in |
| Resume a pull | The receipts in `nhl_state.db` | The same receipts; Dagster only restarts the step |
| One season | `make season=2024` | A partition on every asset |
| History and logs | The runs ledger, plus log files | A UI with the asset graph, run history, logs and backfills |
| Failure alerting | A line in `status` and a macOS notification | The UI; alerts by email or chat need more setup or Dagster+ |
| Two agents in one tree | The same targets for both | One daemon and one run store to share |
| When the laptop sleeps | The timer is missed (12-24) | The daemon was asleep too |

**Makefile, for.** It fixes the failure that happened: for a month nobody
could see that the nightly was being killed at 07:00. Nothing has to stay
alive. It is the smallest thing that gives both agents one entry point.

**Makefile, against.** Observability is home-grown and has to be
maintained. No retries. launchd plists are fragile, and the 11-20 incident
was a plist lifecycle bug that nothing checked before loading.

**Dagster, for.** Real answers to retries, backfills, partitioned seasons
and "did it run", with a UI to show. Partitions map one-to-one onto the
season calendar. It is the orchestration name employers recognise most.

**Dagster, against.** A second process to keep alive on a laptop that
sleeps. Two schedulers unless launchd is retired. The pulls are rate-limited
HTTP loops whose resumability already comes from receipts, so Dagster adds
little where the pain is. Prefect announced on 2026-07-13 that it is
acquiring Dagster Labs; it says Dagster and Dagster+ "are here to stay", and
the licence is not stated on that page. Adopting it while a second agent's
work sits in the tree is where it would break.

**Recommendation: Makefile now, as the permanent interface.** Write each
target so it can become one Dagster asset later with no change underneath.
Move when any of these is true: three or more pipelines depend on each
other through gates; season backfills become routine; the pipeline runs
somewhere that stays awake. If the résumé signal matters more than the
week, add Dagster in Scaffold 2 as a thin wrap.

### 10.3 Data in git

**Measured 2026-12-24.** 860 MB tracked in 1,704 files; `.git` is 1.1 GB.

| Where | MB | What |
|---|---|---|
| `data/external` | 561 | Third-party play-by-play, 21 files. The replacement set of the same size is untracked |
| `data/mart` | 197 | Ten parquet tables; the largest is `shifts.parquet` at 75 MB |
| `data/raw` | 40 | BDL pulls, 370 files |
| `data/export/web` | 27.5 | 1,294 JSON documents |
| `data/raw_nhl` | 27 | League archives |
| `models` | 6 | Model artifacts |
| `nhl_state.db` | 5 | The receipts database. It is tracked and rewritten by every pull, so each commit stores another copy |

**Why it matters beyond size.**

1. Git cannot diff parquet: every rebuild stores a new copy forever.
2. A data change is an opaque line in review.
3. `git add -A` commits whatever sits in the tree, which is how the retired
   script worked. On the replacement play-by-play it would add about 0.6 GB.
4. Third-party data (fastRhockey, league responses, BDL) sits on GitHub in
   a private repo. That is tolerable now and a blocker the day the repo is
   public; the research note already flags MoneyPuck's non-commercial terms.
5. GitHub warns at 50 MB per file and blocks at 100 MB. It recommends under
   1 GB per repository.
6. The disk has 2.8 GiB free.

| | A. Keep | B. Stop tracking from now on | C. B, then rewrite history | D. Git LFS | E. DVC |
|---|---|---|---|---|---|
| Cost | None | Half a day | B, plus `git filter-repo`, a force-push, a re-clone for both agents and a mirror kept | An afternoon, then a monthly bill at this size | A day or more, and a cache that needs disk |
| Repository size | Grows with every rebuild | Stops growing; existing clones stay 1.1 GB | A few MB | Depends on the quota | Depends on the remote |
| Code and data tied together | Yes, by the commit | Yes, through a manifest of file hashes | Lost for old commits | Yes | Yes |
| Ledger commits stay valid | Yes | Yes | No, unless the old history is kept under another name | Yes | Yes |
| Third-party data on GitHub | Stays and grows | Stays in history; nothing new is added | Gone | Moved out of git | Moved out of git |
| Main risk | The 100 MB limit; slow clones | A fresh clone has no data until `make restore` | Destructive | GitHub's free allowance is about 1 GB of storage and 1 GB of transfer a month, less than the data today (check the current figure) | Overlaps the Makefile and the runs ledger |

**What stays in git under B.** Code, docs, the ledger, configs, model cards,
launchd templates, test fixtures under 1 MB each, and the small JSON that is
the evidence (metrics, gates, verdicts). Evidence belongs in review.

**What leaves.** Raw pulls and archives, external downloads, marts, model
binaries, export documents over 1 MB, and `nhl_state.db`. The site reads R2
in production and the export folder only with `USE_LOCAL_DATA=true`, so
nothing deployed needs these in git. Two builders read `players.json` as an
input, so the folder must exist on disk; it need not be in git.

**Timing makes this the most urgent of the four.** B should land before the
replacement play-by-play is committed. After that only C can remove it.

**Recommendation: B, before the next data commit.** C only if you decide to
make the repository public: once, at a quiet moment, with a mirror clone and
the old history kept under another name so the ledger's commits stay
resolvable. Not D or E.

### 10.4 Order: fixes first or scaffold first

| | Fixes first | Scaffold first |
|---|---|---|
| Tests and contracts are written against | Known-good data | Data with a known fault; the first tests would certify it |
| First checks in the registry | Each one comes from a real defect | Synthetic, until a defect arrives |
| Two agents in one tree | Fixes land in files already open | The first scaffold steps touch the same files |
| Visible improvement | This week | After the scaffold |
| Cost | The scaffold starts a day or two later. Fixes land in the old layout unless each adds a test and a check | Nothing user-visible improves meanwhile; a larger blast radius |
| Risk | The long tail postpones the scaffold unless "done" is a list | Rework once the fixes arrive |

**Recommendation: fixes first, as you said**, with the nine items in section
6 as the definition of done. Four are closed. Items 3 and 6 close when the
EDGE pull lands and the corrected table is applied. Item 5 is a source
swap with a gate, about a day, and unowned. Item 9 is model work and moves into the scaffold as a
registered read. Then Scaffold 1.

A caveat on "done": the durable fix for two of these is the scaffold
itself. Patching five readers repairs the season labels once; the season
calendar repairs the class. Matching on birth date repairs the id map; the
identity table keeps it repaired when a second Matt Murray arrives. So each
fix should leave behind its check, and the scaffold should not wait for
every symptom.
