# §27 results: the new rush input fails, live xG stays (2026-12-24)

Registered first in [REGISTRATION.md](REGISTRATION.md). Code and raw outputs:
`staged/2026-12-rush/`. Hand-tracked figures: Corey S., All Three Zones, "What A
Rush" (2024-10-04).

| Gate | Needed | Got | Result |
|---|---|---|---|
| R1 defensive-zone origin of rush goals | 65%, give or take 10 | 75.7% | FAIL |
| R1 turnovers among neutral-zone rush goals | 51%, give or take 10 | 54.2% | ok |
| R2 precision against hand tags | 0.60 | 0.69 | ok |
| R2 recall against hand tags | 0.60 | 0.27 | FAIL |
| R3 AUC change on 2025-26 | interval above zero | -0.0019 (-0.0029 to -0.0009) | FAIL |
| R4 replace live xG | R3 plus four checks | R3 failed | FAIL, live xG stays |
| R5 rush/60 on the site | R1 and R2 pass | neither passed | column removed |

The window chosen was 15 seconds, the longest allowed. Even so it marks only
22.7% of 2021-22 five-on-five goals as rushes, against 47.8% by hand.

## Why
The league feed logs shots, hits, draws, giveaways and takeaways. It does not log
a clean recovery, a pass or a zone entry. Most rushes therefore leave nothing
between the play in one end and the shot in the other. When the new rule does
mark a rush it is usually right, but it misses about three in four.

Marked rush shots do score more often (10.3% against 8.1%), but shot distance,
angle and the time since the previous shot already carry that information.

## What this does not say
- It does not say rushes are unimportant. It says this feed cannot see them.
- 2025-26 has been a test season before, so it is not a fresh test.
- R2 rests on ten games.

## Also learned
On corrected seasons the tree model with the old inputs scores AUC 0.7471, close to
the live 0.7482. The 0.7322 in §25 came from a rule that fell back to a logistic
model. A corrected-season refit needs its own registration.
