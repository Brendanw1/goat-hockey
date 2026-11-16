# goat-hockey — agent rules

Scaffolded 2026-11-15, mirroring goat-hoops repo culture (read
`~/Projects/goat-hoops/AGENTS.md` for the full pattern; rules here only
where hockey differs or must exist from day one).

1. **Evidence ledger.** Every model claim lands as a numbered
   pre-registered read in `pipeline/RESULTS-HOCKEY.md` (§1, §2, …) BEFORE
   running: hypothesis, gate, data window. Judged against the gate, recorded
   PASS/FAIL, never edited after the fact. Corrections are new sections.
2. **The mart is derived, receipts are truth.** Everything under
   `hockey_mart/data/` is rebuildable from BDL + `hockey_mart/nhl_state.db`
   receipts. Never hand-edit pulled files; re-run the puller instead.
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
