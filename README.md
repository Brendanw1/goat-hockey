# GOAT Hockey

**NHL analytics where every model has to pass a test written before its
result is read.**

Live site: **[web-sepia-mu-21.vercel.app](https://web-sepia-mu-21.vercel.app)**
Siblings: [GOAT-Pro](https://github.com/Brendanw1/goat-pro) (baseball) and
[GOAT-Pro Hoops](https://github.com/Brendanw1/goat-hoops) (basketball).

GOAT Hockey is a full pipeline around the NHL's public game feeds: scheduled
pulls, derived tables, fitted models and a site rebuilt every morning. What
sets it apart is its evidence rule. Every model behind the site was registered
in an [evidence ledger](pipeline/RESULTS-HOCKEY.md) before anything ran, with
a baseline to beat and a bar to clear. The verdict is recorded whichever way
it goes: a model that fails its gate is not published as a finding, and the
failures stay in the ledger beside the passes.

There is one exception, and it is labelled as one wherever it appears. The
passing ranking (§32) missed one of its five tests, a count check, and is
published on the owner's ruling of 29 December 2026. Its page says which test
missed and by how much, and so does the table below.

The repository holds the code, the evidence and the write-ups. It holds no
data (see [Data](#data)).

## What's on the site

| Page | What it shows |
|---|---|
| Hub | Standings and the model boards: individual expected goals per hour, finishing, the best duos |
| Stats | Team statistics with home, away, back-to-back, rest and last-ten splits, rebuilt from the league's own game files |
| Eras, Periods | 38 seasons of scoring and home ice; the shape of a game period by period, with the measured cost of back-to-backs |
| Teams | Team pages with schedule and splits |
| Players | Usage, leaderboard ranks, chances for and against with him on the ice, even-strength expected-goals rates, the RAPM line, frequent linemates, shots, and NHL EDGE skating from 2021-22 on |
| Leaders, Rankings, Compare | Season leaderboards; skaters ranked by position and age on chances created (own expected goals plus expected first assists); players side by side |
| Lines | Forward lines and defense pairs by shared minutes, with expected goals for and against |
| RAPM | Stint-level regularized adjusted plus-minus, offense and defense |
| Shots, Games | Rink-accurate shot maps and ice tilt, league-wide and for each game |
| Styles | Team and coach style pages |
| Methods | The ledger on the site: every read, its gate and its verdict |
| Odds | A closed study of opening-moneyline calibration, kept with its FAIL |

## The models and the tests they face

Section numbers refer to the ledger.

| Model or read | Verdict | The test |
|---|---|---|
| Expected goals v2: gradient boosting on shot location, angle, type and situation, then isotonic calibration (§12) | PASS | Test AUC 0.7493, calibration slope 0.955, league total within 0.2%. On 600 games of 2026-27, which no version had seen: AUC 0.7485 (§31) |
| Expected goals v1: logistic model on distance and angle splines (§10) | PASS, superseded | Test AUC 0.7423, slope 0.993 |
| Time-on-ice projection, ridge regression (§13) | PASS | Mean error 1.95 minutes, Spearman 0.854, against 2.00 and 0.845 for a last-five-games baseline |
| Stint RAPM: both teams and both goalies in every stint (§24) | PASS | All six stability gates, S0 to S5, on the original seasons and again on corrected ones |
| Shared minutes for pairs and lines (§24) | PASS | A bug in the overlap count had inflated them 1.85 to 2.43 times; the fix matches a per-second count |
| Standings rebuilt from the league's game files (§30) | PASS | 0 of 288 cells differ from the league's own table; all 32 teams exact |
| Home ice (§3d) | PASS | Pooled home points share 0.5502 ± 0.0024 |
| Team and coach style pages (§28) | 2 of 3 PASS | P3 fails, so there is no "similar teams" list |
| Blue-line crossings inferred from play-by-play (§24) | 1 of 2 PASS | Zone time passes, entry counts fail; not published as zone entries |
| Rush goals, found from the league's goal tracking (§29) | 5 of 6 PASS | 36.2% of five-on-five goals are rushes (a published count says 35%). A team's rush share does not repeat (r = 0.17), so it stays off the site |
| Passing in the rankings: own xG plus expected first assists per 60 even-strength minutes (§32) | 4 of 5 PASS, published on a ruling | Predicts next season's goals plus first assists better than own xG alone (gain 0.085 to 0.150) and his team's goals with him on the ice (0.085 to 0.153). The count check P1 missed: assists equal the box scores for 99.1% of 1,773 player-seasons against 99.5% required, because the league changed the assists on 9 goals after the pull. Published 2026-12-29 by the owner's ruling |
| Power play in the rankings, and a passer model (§33 to §35) | FAIL | The power-play goal count misses its bar (98.98% of players against 99%). The passer model fails both stability tests, M4 and M5. Neither is on the site; the ranking uses the simpler share |
| A rush input for expected goals (§27) | FAIL | The live model stays |
| RAPM v1 to v6, on one team's shots on goal (§9, §11) | FAIL | Split-half stability 0.527 against a 0.75 bar. The failure is what led to the stint design |
| Opening moneyline calibration (§5) | FAIL | Underpowered: odds cover about 4% of games (66 of about 2,700) |
| NHL EDGE reads: which metrics are traits, skating aging, skating in a projection, goalie danger splits, zone time, shot speed (§18 to §23) | registered | Not yet run. The data pull finished on 2026-12-25 |

## How the evidence works

- **The test comes first.** A read is written into the ledger before anything
  runs: the hypothesis, the data window, the baseline and the bar. Each
  registration is dated, and git history shows when it was committed.
- **Held-out seasons.** Models are chosen on earlier seasons and judged on
  later ones, not by a random split over the same games. A test may be looked
  at again only under a written amendment.
- **The verdict is recorded either way.** A read is judged against its gate
  and marked PASS or FAIL. A FAIL is kept, with what it taught.
- **Corrections are new sections.** Nothing in the ledger is edited after a
  verdict. When a gate was wrong or a result was misread, the correction is
  added below it and says so.
- **The gate can stop its own authors.** One expected-goals run was voided
  and restarted when a leak check caught a label from the future in the
  training set; two more targets were voided after a rerun.
- **Fixes are checked by recount.** Each repair is measured against an
  independent count, a published figure or the league's own table.

## How it is built

This is agentic development, set up deliberately. Most of the code in this
repository was written by AI coding agents, working from Brendan Waterval's
direction. Brendan makes the analytics decisions: which questions are asked,
which models are built, what each gate must be, what counts as a fix and what
ships. The agents pull the data, write the code, run the registered tests and
record the verdicts.

Three things keep that honest:

1. the pre-registered ledger above, which fixes the test before an agent can
   see a result;
2. a coordination log, [`AGENT-COORDINATION.md`](AGENT-COORDINATION.md), in
   which the two agents (ZCode and Perplexity) state what they hold, what they
   release and what they found;
3. a data dictionary of proven traps,
   [`docs/DATA-DICTIONARY.md`](docs/DATA-DICTIONARY.md), which records the
   mistakes as well as the fixes: five seasons filed under the wrong year, 29
   player links pointing at another man's page, one skater's data repeated on
   869 pages.

The limits, stated plainly:

- The pre-registration is enforced by workflow, not by tooling. Nothing in the
  repository stops an agent from editing the ledger after a run. What makes an
  edit visible is that registrations are dated, the recent ones are committed
  as their own commit before the run, and corrections are appended as new
  dated sections.
- Not every gate in the ledger is a model gate. Early sections record
  exploratory reads beside the pre-registered ones.
- There are no automated tests or CI. Lint runs.

### Data engineering

- **Receipted pulls.** Every request is recorded in a small SQLite database
  with its status, so a pull that stops, for any reason, continues from the
  next unanswered request.
- **One puller at a time.** The job scripts check for a running puller before
  they start, so two pulls never compete for the same rate limit.
- **All-or-nothing publishing.** The nightly job builds every document before
  it publishes any. If one step fails, the site keeps the last complete set.
- **A data date on every page.** A standings table once froze for over a week
  while its file carried a fresh build time. Every document now records the
  last game it covers and when it was built, every page prints it, and two
  gates refuse a document that is silent, or that is for the season in
  progress and more than three days behind the league without a printed
  caveat: the nightly's last step before publishing, and the publisher itself.
- **Backups with a manifest.** The data is mirrored to private object storage
  with a sha256 for every file, and the tool verifies every upload before it
  writes the manifest.

## Data

The repository holds no data. Raw pulls and derived tables live on the
owner's machine and in a private backup. The site reads baked JSON documents
from a private Cloudflare R2 bucket and carries no data at build time.

| Source | What it provides | Coverage |
|---|---|---|
| NHL game feeds (`api-web.nhle.com`): gamecenter box scores, club schedules, NHL EDGE | Box scores and per-game stats; EDGE skating, shot speed, shot location and zone time | Box scores 2010-11 on; EDGE 2021-22 on |
| NHL stats API (`api.nhle.com`): shift charts | Every shift of every game | 2010-11 on |
| fastRhockey play-by-play, scraped from the same league feed | Every event with coordinates, and an independent expected-goals value | 2010-11 on |
| balldontlie, a licensed trial that ended 2026-11-21 | The schedule back to 1988-89, period stats, odds, leaders, the player registry | Frozen at the trial's end; not redistributed |
| MoneyPuck | An independent expected-goals value, used as a check | Samples |

NHL data arrives through the league's public endpoints and remains subject to
the league's terms. The licensed data is not redistributed. Model outputs and
verdicts are in the repository; the inputs are not.

## How it runs

```
NHL feeds  ->  hockey_mart/ pullers (receipted, resumable)  ->  raw files
          ->  pipeline/ builders (pandas, scikit-learn, LightGBM)  ->  tables
          ->  registered reads  ->  gates  ->  verdicts in the ledger
          ->  JSON documents  ->  private R2 bucket  ->  Next.js site on Vercel
```

- **Nightly.** A scheduled job at 06:30 pulls the season in progress,
  rebuilds the tables, bakes the documents and publishes.
- **Long pulls.** A pull of tens of thousands of requests runs under its own
  job with one receipt per request.
- **The site.** Next.js 16 on Vercel. Every read from R2 is a signed request.

## Repository layout

- `hockey_mart/` — pullers, scheduled jobs, the publisher (`r2_sync.py`) and
  the backup tool (`r2_data.py`). The data folder beside them is not tracked.
- `pipeline/` — table builders, model fits, judges, and the evidence ledger.
- `web/` — the Next.js site.
- `docs/` — the data dictionary, the model inventory, plans, and research
  write-ups with their registrations.
- `staged/` — the code and outputs behind each ledger section.

## Running it

The site needs its documents, which are not public, so a fresh clone cannot
render pages on its own. The pipeline runs on Python 3.12 with
`pip install -r requirements.txt`.

- **Site.** `cd web && npm ci`, then `npm run dev`. It reads from R2 when the
  variables at the top of `web/lib/r2.ts` are set, or from a local export
  folder when `USE_LOCAL_DATA=true`.
- **Pull from the league.** `python hockey_mart/nhl_direct.py --club-schedule 2026`
  and `--boxscores 2026` pull the season in progress; `--edge` pulls every NHL
  EDGE season.
- **Restore the owner's data.** `python hockey_mart/r2_data.py pull` brings the
  raw pulls, tables and models back from the private backup. It needs the
  owner's credentials, which are not published.

## Known gaps

Stated here because the ledger is the point of the project.

- Builders write straight into the export folder. The gates stop a bad bake
  from being published; they do not stop one from sitting on disk.
- A season selector exists on the leaderboards and style pages only.
- Lines cover the completed 2025-26 season. The rankings cover 2025-26 and
  2026-27 through 22 December, and do not advance nightly.
- The player pages name each player's closest style group from the §15
  clusters, which were built on a rush input that later failed its gate (§27).
  A registered rerun (§36) found that the defense groups do not survive a data
  refresh. The live file is unchanged, and the label is shown under its caveat.
- The shot maps are the completed 2025-26 season and do not advance nightly.
  GOAT xG v2 is on 58% of attempts, the even-strength shots on goal, misses
  and goals. A blocked shot, a power play, a shorthanded attempt, a shot with
  an extra attacker on the ice and a shot at an empty net carry none. A
  player's page shows his own map of the season.
- No automated tests or CI. Lint runs.

The plan for all of the above is in
[`docs/PLAN-SITE-AND-MODELS.md`](docs/PLAN-SITE-AND-MODELS.md).

## Written reports

- [Players, teams and coaches in public NHL data](docs/research/2026-12-report/report.md):
  what public data exists, and what the models can and cannot see.
- [Before and after the December 2026 repair](docs/research/2026-12-before-after/report.md):
  every defect found in one month, how each was caught, and what it changed.
- [Player models and defense pairs](docs/research/2026-12-player-models/report.md):
  where the research frontier is, and what to build next.

## Licence

[MIT](LICENSE) applies to the code. Data is not included and keeps its own
terms.
