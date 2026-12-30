# Implementation plan — a site that says what it shows, any season on request, and the next models

**Status: plan, 2026-12-24 22:00.** Owner direction that evening: do what is
quick tonight and write down the scope for the rest. Work in this plan
starts when Perplexity's passing run is committed. Every model item gets a
ledger section before any run. Every site item ships with a data date.

## Done tonight

- **EDGE on the player pages, published 21:48.** One key, `players.json`:
  the live pages plus the EDGE block for 1,016 players, 2021-22 to 2026-27,
  regular season. 1,016 distinct blocks; five spot checks match the raw
  files; every other field is identical to the file that was live.
- **Handed to Perplexity, in `AGENT-COORDINATION.md`:**
  - `pipeline/build_players.py` ranks goals-against average from worst to
    best (a 9.00 average came out "#1") and keeps every rank, so a plain
    rebuild turns "#2 wins" chips into "#702 goals". The live ranks come
    from its staged `patch_rest.py`, not from the committed builder. I
    published the live ranks unchanged.
  - The corrected season tables (its §25) applied to the live path, at the
    owner's request.

## What the site looks like tonight

Measured 2026-12-24 21:50.

- **42 top-level documents.** Five carry a data date (`through`): `meta`,
  `teams`, `stats`, `leaders`, `rankings`. None carries a build time as a
  field.
- **Season selection:** `/leaders`, `/styles`, and the box-score explorer.
  Every other page shows one fixed season.
- **Built on completed or dead data:** `/lines` and linemates (2025-26),
  `/rankings` (through 2026-04-16), `calibration`, `clusters` and
  `toi_projection` (files from 11-20), `gar` (11-24), `odds` and the shots
  index (11-16).
- **Shot values:** goals 82,746 and shots on goal 906,494 carry xG. Missed
  shots, 406,613, are in the table with a location and no value. Blocked
  shots are not in the table.

## 1. Every page says what it shows

Goal: a visitor can tell which games a page covers and when it was built.

1. `through` and `built_at` on every document. One helper in the bake stamps
   both. A builder that cannot know its last game writes `"through": null`
   with a note, never silence.
2. One `DataDate` component in every page header. Three wordings: "games
   through 23 Dec" for the season in progress, "final: 2025-26" for a
   completed season, "closed study, data to 16 Nov" for a dead source.
3. A rule in the nightly: a document for the season in progress whose
   `through` is more than three days behind the league schedule is not
   published, unless the page carries a visible warning. This is the
   "fresh file date, stale data" trap turned into a check.
4. Dead sources: take `/odds` down or label it; say on `/leaders` that the
   league lists stop in November; say on the player page that EDGE is
   regular season and which seasons.

Acceptance: every page prints a data date; a document without `through`
fails the bake.

Size: about a day, mostly per builder.

**Done 2026-12-30.** What it turned out to be:

- 42 documents at the top of the export folder, and 37 had no date. Each
  now carries five keys, `through`, `status`, `season_start`, `caveat` and
  `built_at`, from one helper, `pipeline/docstamp.py`. A builder stamps
  where it writes. The twelve documents whose builders do not run nightly
  were stamped once, every date read from the builder's own inputs and
  printed with its source. The per-game shot maps are covered by their
  index, which lists every game with its date.
- One component, `DataDate`, in all 17 routes. A page built from several
  documents prints each block's own date: standings advance nightly, the
  model boards and the rankings do not.
- The check runs twice, as the nightly's last step before the gate and at
  the top of `r2_sync.py`. Ten copies with one defect each were refused,
  each naming its document; a clean copy passes. Published: 42 documents
  to the bucket, the site deployed, 19 of 19 live addresses carry the
  date.
- Found on the way:
  1. `build_odds` matched the licensed feed's game ids against a table
     whose current-season ids became the league's under §30, so a rerun
     would have found 53 of the study's 66 games and said nothing. It reads
     the feed's own schedule now and reproduces the published figures
     exactly (dictionary hazard 31). The study's last game is 12 Nov 2026.
  2. Box-score season totals include the playoffs. The league lists beside
     them on `/leaders` are regular season only. Both now say so.
     Ruled 30 Dec (7, B): regular season only. Done.
  3. The player page's shot map covers two pilot games of October 2025,
     although the per-game maps of the whole season exist.
     Ruled 30 Dec (8, A): the whole season. Done.
  4. The style pages wrote a season as "2025–26" and every other page as
     "2025-26". One label now.
- Item 4's "say on `/leaders` that the league lists stop in November" no
  longer applied: since §30 they come from the league's files nightly.
- Not yet observed: the new step in a scheduled 06:30 run. The build list
  was run by hand on 12-30.

## 2. Season selection on every stats and model page

Goal: `?season=` everywhere; the default is the season in progress.

1. One `SeasonSelect` component, taken from the one `/leaders` uses.
2. Per-season documents with an index. `box_season_<year>.json` beside
   `box_seasons.json` is the pattern.
3. In order of how far back the data reaches:
   - standings, teams, periods: 1988-89 on;
   - box stats: 2005-06 on;
   - xG boards, RAPM, GAR: their fitted windows;
   - lines and linemates: 2010-11 on;
   - EDGE: 2021-22 on.
4. A completed season is labelled final; the season in progress says so.

Depends on: section 6, because a selector over mislabeled seasons would
offer 2015-16 under the name 2014-15.

Size: two to three days.

## 3. Current-season pairs and lines

Tonight `/lines` is 2025-26, and the live shift table has no 2026-27 shifts.

1. Apply Perplexity's 2026-27 shift file (276 empty charts were filled from
   the league's HTML reports).
2. `build_lines_mart.py` and `build_linemates.py` take a season; the page
   defaults to the season in progress.
3. The minimum shared minutes follows the stage of the season.
4. Verify against its per-second count (§25, Part D).

Depends on: Perplexity's shift work being committed.

Size: half a day after that.

## 4. Chance quality on missed and blocked shots

Owner request. A missed or blocked shot cannot be a goal, so one number is
the wrong shape. Two numbers fit:

- **On-net probability:** how often an attempt from that spot, of that type,
  in that situation reaches the net.
- **Chance quality:** how often it becomes a goal. That is on-net
  probability times finishing, and finishing is today's xG.

Work:

1. A ledger section before any fit (xG v3).
2. Add blocked shots to the shot table. They are in the play-by-play. Their
   coordinates are thinner than for shots and have to be checked first.
3. Fit on every attempt. Handle the 2023-24 recording change. Train through
   2024-25 and test on games no version has seen (after 2026-12-22, the §31
   rule).
4. Gates: calibrated within each season; on on-net shots not worse than the
   live model (§31's Y2); missed and blocked shots each calibrated.
5. Site: the shot map colors every attempt by chance quality, as a toggle
   beside today's xG. The boards stay on today's xG until a verdict says
   otherwise.

Depends on: section 6. Passing features are an input if §34 passes.

Size: two to three days.

## 5. The EDGE reads, §18 to §23

Pre-registered 2026-12-24. All seven tiers land about 01:35 on 12-25.

1. Build the EDGE tables: skater, goalie and team by season, plus the
   seventeen-area tables.
2. Run the six reads and record the verdicts.
3. Only then decide what goes on the site: an EDGE boards page, skating
   aging.

Size: one to two days.

## 6. Corrected season tables, applied

Tonight the live `xg_features_v65` and `component_events` still label about
a third of their rows with the wrong season.

1. Replace the play-by-play files with the corrected set.
2. Rebuild both tables with `season = game_id // 1_000_000`.
3. Keep the live xG. It passed on unseen 2026-27 games in §31, and two
   refits on corrected seasons did not beat it.
4. Rerun what reads season labels: component GAR by season, and the §15
   clusters, which need a rerun in any case.

Check: no row whose label disagrees with its game id; 16 seasons; 2013-14
present; no season twice.

Size: half a day, mostly verification. Owner's direction, 2026-12-24: apply.

**Done 2026-12-29** (ledger, §25 application). Both live tables are rebuilt
from the corrected files and pass the check. The clusters were rerun under
§36 and failed for publication, so `clusters.json` is as it was. `gar.json`
was not rerun: no page reads it, and it has its own recorded defect (the
§14 correction).

## 7. Small cleanups

**Done 2026-12-29.** Each item says what it turned out to be.

- `build_players.py`: the leaderboard chips come from `leaders.json`, the
  same boards the nightly writes onto the player pages (each category's own
  direction and floor, top 50). A staged run matched the live chips on all
  1,122 shared players over 20 boards, so there was nothing new to publish.
- `/odds`: kept and labelled as a closed study; deployed. The notice gives
  the feed's end date, the build date, the coverage, and that the test
  failed on coverage, not calibration.
- `npm run lint`: exits 0. The `FlatCompat` crash went with the Next.js
  16.4.5 update (`6d6922c`); nothing was left to fix.
- `hockey_mart/pause_window.sh`: retired to `hockey_mart/retired/` on
  2026-12-24 at 21:55. Nothing loaded it; it held `pkill -f "nhl_direct.py"`.
- ~~Move the `xg_v1` builder from `staged/` into `pipeline/`.~~ Done
  2026-12-29: `hockey_features.py` writes the column when run as the builder.
- `shots_index.json` and the per-game maps: rebuilt from the corrected
  play-by-play and published (ledger, §2 follow-through). The file dates
  looked current because the nightly's tooltip fill rewrites them; the
  content was the 11-16 build. It held the first 1,260 of 1,312
  regular-season games, not 1,394, which counted 82 playoff games; 511
  shootout attempts, because the filter tested a period type that never
  occurs; and no empty-net goals to speak of, because the 105-foot cap
  dropped them. Now 1,312 games, 152,832 attempts, 8,086 goals that equal
  the box score team by team; a blocked shot is credited to the team the
  shooter dressed for and carries his own strength; and no scraped xG is
  shown under our model's name.

Found in this step. The first three were done the same evening, on the
owner's word:

- Strength and the empty net come from the league play-by-play now, on every
  attempt. The scraped code had been blank on 60% of attempts (not 57%, as
  written at first), and it counted a sixth attacker as a power play.
- The on-ice counts on the player pages are rebuilt from the corrected folder
  for the whole season. The older folder listed the skaters on the ice for only
  61% of attempts, so every CF, CA, GF and GA on those pages had been about 39%
  short.
- The shot-map legend and its comments say what the map shows.
- Still open: 42% of attempts (63,828) carry no xG. The model scores only
  attempts with the same number of skaters on each side and a goalie in each
  net. Without a value: every blocked shot (40,741); 16,208 on the power play;
  2,535 shorthanded; 928 at an empty net; and 3,416 labelled even strength, of
  which 2,341 have a sixth attacker on, which the maps call even strength and
  no board counts, and 1,041 are missing from the model's table for no cause
  found (dictionary hazard 30). It shows on 2,462 of the 8,086 goal rings and
  on every blocked mark. An external value would need its own field and label.

Was estimated at half a day together; took most of a day, nearly all of it
on the shot maps.

Also that evening, on the owner's word "Publish the passing rankings": the
§32 ranking is on `/rankings` (skaters by chances created, ledger §32
application). It missed one of its five registered tests, a count check, and
the page and the README say so. The power-play version (§33) stays
unpublished.

## 8. Then the scaffold

Makefile and dbt, decided 2026-12-24, on its own branch in a second
worktree. Data leaves git before the next data commit. Steps as in
`ARCHITECTURE-PROPOSAL.md`, section 7.

## Order

| Step | Section | Waits for |
|---|---|---|
| 1 | 6. Corrected season tables | Perplexity's passing run |
| 2 | 7. Small cleanups | nothing |
| 3 | 1. Data date on every page | nothing |
| 4 | 3. Current-season pairs | a 2026-27 shift pull of our own; nobody else is building it |
| 5 | 5. EDGE reads | nothing: the pull landed on 25 Dec |
| 6 | 4. Chance quality on every attempt | step 1, and §34 if passing is used |
| 7 | 2. Season selection | steps 1 and 4 |
| 8 | 8. Scaffold | the owner's go |
| after 4 and 5 | The §33 power-play rankings, again | a re-pull of the play-by-play and a fresh registration (ruling 4, C) |

Steps 1 to 3 were done on 2026-12-29 and 2026-12-30. Steps 4 and 5 are next,
in one plan.

## Decisions for the owner

Ruled on 2026-12-30 unless a line says so. A closed question is struck
through, and its ruling follows it.

0. Player pages: each one names the player's "closest style group" from
   `clusters.json`. The §36 rerun (2026-12-29) found that the defense groups
   do not survive a data refresh (fewer than half of the defensemen keep
   their group). ~~Keep the label with its caveat, or take it off until a
   design passes?~~ Kept, with its caveat (ruling 2, A).
1. ~~`/odds`: take the page down, or keep it as a labelled closed study?~~
   Kept and labelled, 2026-12-29. Say if you would rather it came down.
2. Shot maps: chance quality as a toggle beside xG, or as the default color?
   Ruled (3): all three as options, once chance quality exists. A toggle
   with xG the default, a chance-quality colour, and both numbers on the
   card. Nothing to build before step 6.
3. Which pages get the season selector first: standings, or the model boards?
   Not asked yet. It is step 7.
4. Shot tooltips: 42% of attempts show no xG, because the model scores
   equal-strength attempts only. ~~Show the scraped external model's value on
   the rest under its own label, or leave them empty as now?~~ Ruled (1, C):
   leave them empty, and wait for the chance-quality model of step 6, which
   is to score those attempts.
5. The Vercel production alias is `www.hockey-goatpro.dev`, which has no DNS
   records and loads nowhere. The repo and README use the `vercel.app`
   address, which works. ~~Set the domain up, or drop the alias?~~ Ruled (5,
   B): dropped on 2026-12-30. The site stays on the `vercel.app` address.
   The attachment came off Vercel; the registration, wherever the domain was
   bought, was not touched.
6. A sixth attacker on the ice with the shooter's own goalie off: the shot maps
   call it even strength (the rule of 29 December: only a penalty makes a power
   play), and every board's even strength leaves it out. ~~Give it its own label
   on the maps (2,341 attempts), or keep one word for both?~~ Ruled (6, A) and
   done 2026-12-30: its own label, `6v5` or `5v6`. The whole of it is 4,594
   attempts of 2025-26, not 2,341 (ledger §2 fourth note).
7. Box-score season totals on `/leaders` include the playoffs; the league lists
   beside them are regular season only. Both say so since 30 December. ~~Keep
   both as they are, or count the box totals over the regular season only?~~
   Ruled (7, B) and done 2026-12-30: regular season only (ledger §17 note).
8. The player page's shot map covers two pilot games of October 2025. The
   per-game maps of the whole 2025-26 season exist. ~~Put them on the player
   page?~~ Ruled (8, A) and done 2026-12-30: 949 per-player files, one
   player's whole season.
9. The §33 power-play rankings failed their first test on coverage. Ruled
   (4, C): pull the play-by-play again, register the test afresh, and publish
   only if it passes. Queued after steps 4 and 5.
