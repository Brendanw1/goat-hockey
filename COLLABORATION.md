# COLLABORATION — goat-hockey

Working ledger for sessions on this repo (goat-hoops culture).

## Session log

- **2026-11-15 (KB session)** — repo created; `hockey_mart/` relocated from
  `~/Projects/vt_baseball/` (owner direction: own repo per sport, data layer
  inside). `harvest_nhl_trial.sh` relaunched from the new path mid-run;
  receipts made the move free. Trial window: 7 days from 2026-11-15.
- **2026-11-15 (owner go)** — pushed to private GitHub: `github.com/Brendanw1/goat-hockey` (origin/main). Secret scan clean: `.env` gitignored, receipts db holds request keys only.

## Conventions

- Phases are short; end every session with the mart state + next actions in
  the KB (pause-point note) and a commit here.
- Validation reference for any computed stat: Natural Stat Trick published
  numbers (Corsi/xG), Evolving-Hockey for GSAx/GAR sanity ranges.
- **2026-11-15 (build 1)** — games mart built (`pipeline/build_games_mart.py`: games/team_game/team_season parquet, era-correct points). §1 standings gate **PASS** (32 teams × 10 cols exact vs API pull; one caught code bug: regulation-loss convention — see RESULTS-HOCKEY §1). Plays parser skeleton + fixture (`pipeline/plays_schema.py`): clock/sort/strength/Corsi-Fenwick extraction ready for the real pull (~Nov 20).
- **2026-11-15 (build 2)** — schedule features (rest/B2B/load/rest_delta on team_game) + era analytics table. §3 ledger arc: (a) B2B gate PASS (0.430 win% in 3,700 asymmetric games); (b) home-ice FAIL → tie-era metric artifact; (c) FAIL (noise-unaware band) → (d) pooled PASS (0.5502 ± 0.0024). Two FAILs kept in history; one premature-PASS edit caught and corrected.
- **2026-11-15 (build 3)** — web app v1 live (`web/`, Next 16 + Tailwind 4, sibling design tokens: Lato/Be Vietnam/Wremena, semantic color law verbatim, ice/lamp brand accents, scanline retro texture). Bake contract: `pipeline/hockey_export.py` -> data/export/web/{meta,era,teams,games,reads}.json with §-gate stamps; app renders only baked docs. Pages: hub (scoreboard/era curve/points race/fatigue watch/reads), /eras level-select grid, /teams + /[abbr], /games/[gid] v1, /methods (ledger rendered, FAILs kept). Era-label order bug + stale-server detour fixed; verified rendered.
- **2026-11-15 (build 4, night)** — §4 period shape pre-registered and judged on 2010-21 (14,995 games): goals P1<P2≤P3 PASS, P3 push>P2 lift PASS, shot ramp REFUTED (P2 = volume peak 10.5, P3 9.7 < P1 9.9, stable 10/12 seasons — lead protection; retest 5v5 in §4b when plays land). /periods page live (league shape + fast starters/closers — BOS tops both; first run's team table was a self-join bug, fixed and re-verified).
- **2026-11-15 (build 5, overnight setup)** — build_periods now receipt-season-aware (self-extends 2010→2026 as the chain lands; window was 2010-22/16.4K games at last run, pattern unchanged). Nightly refresh: `refresh_daily.sh` + launchd `com.goat-hockey.refresh` (06:30) — chain-aware (no API calls while a puller runs), force-refreshes games_2026+standings when free, rebuilds mart→schedule→era→periods→bake. Exit-code discipline: gate verdicts (§3b/§4b standing FAILs) no longer fail refresh runs — artifact health only. ZCode automation 'Daily 8am GOAT hockey status' watches chain/gated-checklist/refresh/site.
- **2026-11-16 (pause)** — owner pause point. Overnight: team_periods 17/17 secured (trial-gated layer COMPLETE), odds_opening 2026 pulled (18 ok / 34 empty — BDL has no opening lines for most games), lineups 2026 secured + 2025 pulling. Manual rebake serves periods 2010-2026 (20,917 games; §4 pattern holds in full window). First launchd 06:30 + 8am automation runs still ahead (created ~22:00 last night). Chain: box scores next.
- **2026-11-16 (build 6)** — stats/leaders/odds layer: leaders endpoints pulled (14K rows, player+team, 2025+2026, unsupported types receipted); /leaders (category pills + season/scope switch), /stats (full team table + venue/rest/period splits + conf filter), /odds (§5 calibration). §5 verdict: FAIL on gate (c) — BDL opening odds cover only 74 games (~4%); monotonic + spread PASS on 66 scored, per-game deduped (per-vendor rows were the first-run bug, ledger-recorded). Two bake bugs caught on render: leaders 'name' is the stat name (entity name nested), odds season parse split on relative path.
- **2026-11-16 (build 7, pause)** — leaderboards: team chips (registry pid→tricode join, 50/50 match, current-affiliation caveat noted on page). Trial sweep completed: player_injuries (116 rows, return dates) + odds/current (8-day window, 113 rows) pulled live and added to refresh script as trial-extras (run daily while window open + puller free). BDL NHL endpoint coverage now 100% of spec: every endpoint pulled, queued in chain, or consciously rejected (player_period_stats — redundant with plays; historical standings — derivable, §1-exact).
- **2026-11-16 (build 8)** — owner challenge reversed the player_period_stats rejection: gated-first chain reorder (pp 2026→2010 before box/plays), density probe pending first season. Stacked-chain race caught and cleaned (one instance enforced). Ops: injuries + odds-current tested live (116 rows; 113 rows/8 days).

