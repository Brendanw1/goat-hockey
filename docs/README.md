# Docs index

All hockey research, plans and notes live in this folder. New ones go here too.

## Reference
- [DATA-DICTIONARY.md](DATA-DICTIONARY.md): every table and column
- [MODELS-NHL.md](MODELS-NHL.md): model inventory
- [PLAN-12.md](PLAN-12.md): plan behind the §12 xG suite
- [ARCHITECTURE-PROPOSAL.md](ARCHITECTURE-PROPOSAL.md): ZCode's proposed repo layout (Makefile and dbt chosen 2026-12-24)
- [PLAN-SITE-AND-MODELS.md](PLAN-SITE-AND-MODELS.md): plan for a data date on every page, season selection, current-season pairs, chance quality on every shot attempt, and the EDGE reads

## Research
- **[Report: Players, teams and coaches in public NHL data](research/2026-12-report/report.md)** ([Word](research/2026-12-report/public-nhl-data-report.docx)) and [how it was checked](research/2026-12-report/VALIDATION.md)
- [Player models and defense pairs](research/2026-12-player-models/report.md): sourced report; raw reading notes in `source-notes/`
- [Stint RAPM review](research/2026-12-stint-rapm/README.md) and its [pre-registration, §24](research/2026-12-stint-rapm/REGISTRATION.md)
- [Corrected seasons, §25](research/2026-12-season-fix/REGISTRATION.md)
- [Hidden entries, team fingerprints, team effect, §26](research/2026-12-season-fix/REGISTRATION-26.md)
- [Zone-entry cases and rulings](research/2026-12-season-fix/ENTRY-CASES.md)
- [Rush input, §27: results](research/2026-12-rush/RESULTS.md) and its [pre-registration](research/2026-12-rush/REGISTRATION.md)
- [Team and coach style pages, §28: results](research/2026-12-fingerprints/RESULTS.md) and its [pre-registration](research/2026-12-fingerprints/REGISTRATION-28.md)
- [Rush goals from the NHL's goal tracking, §29: results](research/2026-12-goal-tracking/RESULTS.md), its [pre-registration](research/2026-12-goal-tracking/REGISTRATION-29.md) and [reader notes](research/2026-12-goal-tracking/READER-NOTES-29.md)
- **[Report: before and after the December 2026 repair](research/2026-12-before-after/report.md)** ([Word](research/2026-12-before-after/goat-hockey-before-and-after.docx))
- [Current standings and team stats, §30: results](research/2026-12-current-season/RESULTS.md) and its [pre-registration](research/2026-12-current-season/REGISTRATION-30.md)
- [Expected goals repair, §31: results](research/2026-12-xg-refit/RESULTS.md) and its [pre-registration](research/2026-12-xg-refit/REGISTRATION-31.md)
- [Passing and the power play in the rankings, §32-§35: results](research/2026-12-passing/RESULTS.md), the [full table](research/2026-12-passing/rankings-to-check.csv) and pre-registrations [§32-§33](research/2026-12-passing/REGISTRATION-32-33.md), [§34](research/2026-12-passing/REGISTRATION-34.md), [§35](research/2026-12-passing/REGISTRATION-35.md)
- [Player pages, name matching and links](research/2026-12-player-pages/README.md)

## Kept elsewhere on purpose
- `pipeline/RESULTS-HOCKEY.md`: the numbered results ledger; scripts and rules point to it there
- `AGENT-COORDINATION.md`: live notes between Perplexity and ZCode
- `staged/*/code` and `staged/*/out`: the code and raw outputs behind the notes above
