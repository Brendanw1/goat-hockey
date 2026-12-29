# goat-hockey — agent rules

Scaffolded 2026-11-15, mirroring goat-hoops repo culture (read
`~/Projects/goat-hoops/AGENTS.md` for the full pattern; rules here only
where hockey differs or must exist from day one).

1. **Evidence ledger.** Every model claim lands as a numbered
   pre-registered read in `pipeline/RESULTS-HOCKEY.md` (§1, §2, …) BEFORE
   running: hypothesis, gate, data window. Judged against the gate, recorded
   PASS/FAIL, never edited after the fact. Corrections are new sections.
2. **The mart is derived, receipts are truth.** Tables under
   `hockey_mart/data/` are rebuilt by the pullers and builders, and the
   receipts in `hockey_mart/nhl_state.db` say what was pulled. Never
   hand-edit pulled files; re-run the puller instead. The BDL pulls cannot
   be fetched again (the trial ended 2026-11-21): they exist on disk and in
   the R2 backup only.
3. **One puller process at a time.** BDL's cap is shared account-wide;
   `harvest_nhl_trial.sh` and `nhl_pull.py` must never overlap (the chain
   script's pgrep guard does this — don't bypass it).
4. **Trial-gated data first.** team/player period stats, projected lineups,
   opening odds/props die when the trial window closes; games, box scores,
   plays survive it. When time is short, protect the gated list.
5. **Commit at phase boundaries** with the phase number/topic, KB note at
   each pause point (`library/notes/`, `sport: hockey`).
6. **Pacing rule.** `BDL_PAUSE_S=13` (5 req/min) unless the owner changes
   it; the 2026-10-29 owner rule stands for trial windows.
7. **No data in git.** The repository is public. Never commit anything
   under `hockey_mart/data/`, a receipts database, a model binary, a
   build folder or a log; `.gitignore` blocks them and a commit cannot be
   undone by a later commit once it is pushed. Keep the data safe with
   `python hockey_mart/r2_data.py push`. Licensed data is never published.
8. **No credentials in git.** Keys live in the ignored `.env` files and are
   never printed, logged or written into a document.
9. **Keep the Mac awake within limits.** Jobs call `./hold_wake.sh $$`
   instead of a plain `caffeinate`: held on the charger always; on battery
   only for a short job that passes a cap in seconds, above 40% charge. A
   plain hold ran the battery out on 2026-12-25 (section 9 of
   `docs/DATA-DICTIONARY.md`).

## Data on the external SSD
Some `vt_baseball` data this project may read (trackman_data raw/compat, stuff-model, pitcher-forecast, umpires cache, _archive) lives on `/Volumes/Brendan_SSD_1TB` behind symlinks at the old paths. The SSD must be plugged in. Details: `/Users/brendanwaterval/Projects/DATA_LOCATIONS.md`
