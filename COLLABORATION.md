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

