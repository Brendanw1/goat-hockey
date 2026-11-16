# RESULTS-HOCKEY — pre-registered reads evidence ledger

goat-hoops culture: every model claim gets a numbered section BEFORE the
run — hypothesis, gate, data window — then PASS/FAIL with the measured
number. Never edited after judgment; corrections are new sections.

## §0 — Harvest chain (operational, not a model read)

- 2026-11-15: `harvest_nhl_trial.sh` launched (7-day GOAT trial window).
  Gate: games spine 1988–2026 complete; period stats + lineups + opening
  odds/props 2025–2026 secured before window close; box 2005–2026; plays
  2010–2026. Status: RUNNING. Validate against this file's dates.

## §1 — PRE-REGISTERED (2026-11-15, before any run): standings reconstruction gate

**Hypothesis.** The BDL games spine alone is sufficient to reconstruct the
NHL standings table exactly: per team-season, GP / W / L / OTL / Pts /
GF / GA / GD / RW / ROW computed from game results must equal the API's
`standings` endpoint values.

**Method.** `pipeline/build_games_mart.py` builds `team_game` (one row per
team-game) and a season summary from `data/raw/games_*.pages.jsonl` using
era-correct scoring rules:
- win = 2 pts; RW = win with final `period` == 3; ROW = RW + wins with
  period in (4, 6, 7, 8...) (OT incl. multi-OT); SO win (period == 5) is
  a win but NOT a ROW.
- loss beyond regulation (period > 3) = OTL, 1 pt — for seasons >= 2005.
  For 1999–2004: OTL 1 pt AND tie (period > 3, equal score) = 1 pt each.
  For seasons <= 1998: OT loss = 0 pts, tie = 1 pt each.
**Gate (must all hold for season 2026, the only season with an API
standings pull):** exact equality with the API pull on GP, W, L, OTL, Pts,
GF, GA, GD, RW, ROW for all 32 teams.
**Pre-declared exception rule:** any mismatch must be attributable to a
game whose `start_time_utc` falls within 4h before the standings pull
(standings snapshot 15:35 PT vs games spine 16:40 PT — in-flight matinees);
such games are listed and the gate re-judged excluding them. Any mismatch
NOT explainable this way = FAIL, investigate, never patch the check.
**Secondary sanity (era table, not gate):** season goals/game curve
matches published hockey history (7.5 GPG late-80s → dead-puck ~5.1
1999–2004 → ~6.1–6.3 now); home win pct 0.50–0.56 every era.

**VERDICT (2026-11-15): PASS** — all 32 teams exact on GP / W / L / OTL /
Pts / GF / GA / GD / RW / ROW. Run log: first run FAILED (29 teams
mismatched on `l` only, recon > api) — root cause a code bug, not data:
`losses` had counted ALL regulation+OT losses; NHL convention puts OT/SO
losses in `ot_losses` exclusively. Fixed in `build_games_mart.py`
(losses = gf<ga AND period<=3), rebuilt, re-ran: exact. In-flight exception
rule never needed (0 games started within 4h of the standings pull). The
gate did its job: the bug was found by the check, never by eye. Era curve
confirmed on the same run (7.54 GPG 1988 → ~5.1 dead-puck → ~6.3 today).
