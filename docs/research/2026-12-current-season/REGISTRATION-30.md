# §30 — PRE-REGISTERED 2026-12-24, before any rebuild: standings from the league's own game files

## The fault
`build_games_mart.py` reads a games file last pulled 2026-11-15, so standings and team
stats stop at 2026-11-14 (325 games) while the page shows no date. The league box scores
on disk (`boxscores_2026.pages.jsonl`) hold 600 finished games through 2026-12-22.

## The change
The season in progress comes from the league box scores: score, shots, and the last
period played with its type (regulation, overtime, shootout). Finished seasons stay on
the old file, which was checked and is final. Goals by period come from goal events.

## Gates
| Gate | Test | Pass |
|---|---|---|
| N1 rebuild a known season | 2025-26 rebuilt from league box scores against the validated file, 32 teams, GP W L OTL PTS GF GA RW ROW | every cell equal |
| N2 the official table | 2026-27 rebuilt against the league's standings page read 2026-12-24, same columns | every cell equal |
| N3 last ten and streak | against the same page | every team equal |
| N4 goals by period | 2025-26 goals per team per period against the old period file | every cell equal |
| N5 leaders | top 10 in goals, assists, points against the league's leaders page | names and values equal, ties in any order |
| N6 dates | every current-season page prints the last game date it covers | present |

If N1 or N2 fails nothing is published. If N4 fails the period split comes off the page.
Seen before writing: the league page's top four rows, and that both sources hold 600 games.
