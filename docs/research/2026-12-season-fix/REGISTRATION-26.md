# §26 (draft) — PRE-REGISTERED 2026-12-24 09:15, before any run: hidden entries, team and coach fingerprints, system effect

## Known limits, stated first
- The hand-tagged sample is 10 games (20 team-games). The feed for them is
  simulated by thinning the tags, so it is close to, but not, a league feed.
- Home scorers record hits, giveaways and shot spots differently. A team plays
  half its games in one rink, so a home habit would look like a style that
  repeats. All fingerprint gates therefore use ROAD games only.
- `rush_v2` in the feature mart is not used: the mart keeps only shots, so its
  "previous event" is always a shot. Rush is rebuilt here from every event.

## Part E — count hidden entries instead of only visible ones
Between two logged events, the expected number of entries by each team is
estimated from the zone before, the zone after, which team had each event and
the length of the gap (Poisson, ridge). Fitted on 9 games, scored on the 10th,
in turn; same 200-draw thinning as §24 E2.
| E4 | r with tagged entries per team-game >= 0.60 (the §24 E2 bar) AND total within 10% | both |

## Part F — fingerprints. 5v5, goalies in, regular season, 2010-11 to 2025-26
Unblocked attempts for and against. Shares: slot (<= 20 ft), point (> 45 ft),
wide (angle > 45), tips and deflections, slap shots, defensemen, rebound (own
attempt <= 3 s before), rush (last event before it in the neutral or own zone,
<= 5 s), faceoff (offensive-zone draw <= 10 s before), forecheck (own takeaway or
hit, or opponent giveaway, in the offensive zone <= 6 s before). Plus attempts
per 60. Goals: the same shares among goals. Standardised within season.
| Gate | Test | Pass |
|---|---|---|
| F1 repeats | odd against even road games in a season; a feature is kept if r >= 0.40 | median r of attempt features >= 0.50 |
| F2 identifies | match each team's odd half to the nearest even half that season | right team >= 20% of the time (chance about 3%) |
| F3 follows the coach | same team, consecutive seasons: distance = a + b*(new main coach) + c*(share of skater minutes returning) | b > 0, 95% range from resampling teams excludes 0 |
| F4 travels with the coach | coach's first season with a new team: rank of that team by closeness to his old team's last season with him | mean rank percentile < 0.5, one-sided p < 0.05 |
Goal shares are reported and get no gate: a team scores too few 5v5 road goals
in half a season for this to be expected to repeat.

## Part T — is there a team effect on top of the players?
§24 stint model plus a for and an against term for each team-season, own penalty
chosen by the same cross-validation. Windows U1-U4.
| T1 | held-out fit better with team terms than without | all 4 windows |
| T2 | traded players' next-season on-ice net xG: rating + new team's term from the window, against rating alone | r higher in >= 3 of 4 windows |
T2 uses only what was known before the move. A team term is what the players
do not explain; it is not proof that a coach caused it.

## Results so far and Amendment 1 (2026-12-24 09:20)
- **E4 FAIL.** r = -0.02 (needed 0.60); total 100% of tagged. Average miss 6.5
  entries per team-game, against 5.8 for guessing the average every time.
- **F1 FAIL.** Median road r = 0.26 (needed 0.50). Six features reach 0.40.
- **F2 PASS.** 24% against about 3% by chance, on those six features.
- **F3 and F4 first run VOID.** The league records site returned only its first
  1,000 rows, so 11% of team-games had no coach and some got the wrong one. That
  run printed F3 pass (b = 0.086) and F4 fail (0.459, p = 0.13). Rerun with the
  full list, same tests and thresholds. A coach with two spells at one club now
  gives way to any coach who had a single unbroken spell covering the date;
  Therrien is set by hand for Montreal 2012-13 to his last game there in 2017.

## Amendment 2 and final results
- **F3 and F4 second run also VOID.** The spell rule put Ted Nolan (Buffalo) and
  Ken Hitchcock (Dallas) in the wrong seasons. Both set by hand. That run had
  printed F4 p = 0.07. Tests and thresholds never changed.
- **F3 PASS** (final list): b = 0.095, 95% range 0.040 to 0.161; 148 coach
  changes in 462 season pairs.
- **F4 PASS, treat as suggestive**: mean percentile 0.437, p = 0.032, 72 moves.
  The two voided runs gave p = 0.13 and 0.07, so it depends on a few coaches.
- **T1 PASS**, 4 of 4 windows; the gain in U1 is tiny.
- **T2 PASS**, 3 of 4 windows:

| Window | Traded players | Rating alone | Rating + new team's term |
|---|---|---|---|
| U1 | 94 | 0.27 | 0.30 |
| U2 | 89 | 0.37 | 0.37 (fails by 0.002) |
| U3 | 113 | 0.38 | 0.49 |
| U4 | 119 | 0.26 | 0.47 |

The outcome is on-ice net xG, which includes the new linemates. The team term can
therefore hold system, coaching and teammate quality the ratings miss.
