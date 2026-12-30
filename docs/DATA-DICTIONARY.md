# GOAT Hockey — Data Dictionary

The standard reference for every field we hold: meaning, type, source, and
the semantic hazards proven by test. Rule: **any code touching a field
treats it per this document**; changes go through here first, then code.

Generated 2026-11-16 from live schema dumps (not memory). Maintained as
fields are added. Companion: `pipeline/RESULTS-HOCKEY.md` (gates/verdicts).

---

## 0. Global conventions (read first)

| Convention | Standard | Hazard notes |
|---|---|---|
| **Player IDs** | TWO spaces: `NHL id` (int, 847xxxx, in pbp/shiftcharts/EDGE) vs `BDL id` (int, small, in registry/leaders/box). Joins ONLY by normalized name (`nfd`-stripped, lower, no periods/dashes) | Never join ids across spaces |
| **Team IDs** | NHL numeric (e.g. FLA=13) in league feeds; BDL numeric (FLA=17) in BDL; tricode (`FLA`) is the interchange key everywhere | Verify tricode set per source (UTA vs ARI era) |
| **Coordinates** | NHL rink frame: feet from center ice, x ∈ [−100,100] (goal lines ±89), y ∈ [−42.5,42.5]. FIXED frame, NOT home-relative; teams swap ends per period | Direction = §8 votes (per game-period-team, O-zone x-sign modal). `x_fixed` in pbp is NOT attack-normalized. ~1.4% events >105 ft are feed perspective quirks — drop+log |
| **Season labels** | `YYYY` = start year (`2025` = 2025-26). fastRhockey filenames are END year (`play_by_play_2026.parquet` = 2025-26; `season` column inside = "20252026") | One-off trap; checked in every loader |
| **Clock** | `period_time` = mm:ss ELAPSED in period; OT is 5:00 clock; SO rounds are period 5 (excluded from all rate stats) | shiftcharts start/end are also period-elapsed |
| **Strength** | EV/PP/SH. Derive from `home_skaters` vs `away_skaters` (equal = EV) | `strength_code` is SPARSE on fastRhockey parquets (~65K/758K rows in some seasons; pre-~2021 seasons lack it entirely) — never filter on it alone |
| **Blocked shots** | RAW league feed: `eventOwnerTeamId` = SHOOTING team. fastRhockey parquet: `event_team_abbr` = BLOCKING team (distance-sanity proven 0/191 vs 191/191) | The one field that INVERTS between sources; both proofs in ledger §8 |
| **zst policy** | Completed raw JSONLs compressed `.zst` (level 10, 18-22×), raw deleted (rebuildable from receipts). Readers use `zst_lines()` | raw `.pages.jsonl` never exceeds 100MB in git |

---

## 1. Source layer A — fastRhockey pbp parquets (`data/external/fastRhockey-nhl/`)

17 seasons 2010–2026, ~9.7M rows total. One row per game event.
Provenance: scraped from api-web.nhle.com (identical to our own pulls;
event-count identity proven on every overlap game — ledger §2).

**Key events** (`event`): `Goal, Shot, Missed Shot, Blocked Shot, Faceoff,
Hit, Takeaway, Giveaway, Penalty, Stoppage, Change, Period Start/End,
Game End, Delayed Penalty, SHOOTOUT_COMPLETE`. Shot attempts = first four.

| Field | Type | Meaning / standard treatment |
|---|---|---|
| `game_id` | int | NHL game id: YYYYTGNNNN (chars 4-5: 01 pre, 02 reg, 03 playoffs) |
| `season` / `season_type` | str | "20252026" / "R" (regular) |
| `event`, `event_type` | str | Event vocabulary (above) / secondary code |
| `event_idx` | int | Stable sort key within game (unlike raw feed `order`) |
| `period`, `period_type` | int/str | 1-3 REG, 4+ OT, SO rounds = period 5. `period_type` is spelled `REGULAR`, `OVERTIME`, `SHOOTOUT` (hazard 22) |
| `period_time`, `period_seconds` | str/int | Elapsed in period (see conventions) |
| `game_seconds` | int | Elapsed since game start (across periods) |
| `x`, `y` | int | Rink-frame feet from center (see conventions; §8-normalize before use) |
| `x_fixed`, `y_fixed` | int | Their "fixed" coords — NOT attack-normalized; cross-check only |
| `shot_distance`, `shot_angle` | double | Computed in THEIR frame conventions — recompute after §8 normalization |
| `secondary_type` | str | Shot kind: wrist/snap/slap/tip-in/backhand/deflected/wrap-around |
| `reason` | str | Miss vocabulary: `wide-left/right, above-crossbar, high-and-wide-*, short, hit-left-post, hit-right-post, hit-crossbar, failed-bank-attempt` — frame-hits = the three `hit-*` |
| `event_player_{1,2,3}_{id,name,type}` | int/str/str | NHL ids. Roles by event: p1=shooter/scorer/hitter/facoff-winner/penalty-committed; p2=goalie/assist/hittee/fo-loser/drawn-by; p3=second assist |
| `event_team_abbr`, `event_team_type` | str | **See block hazard (§0)**; type = "home"/"away" |
| `home/away_on_{1..7}_{id,name}` | int/str | On-ice skaters at event, NHL ids (skaters only — goalies never in slots; proven zero overlap) |
| `home/away_goalie_{id,name}`, `*_goalie_in` | int/str/int | Goalie + in-net flag (0 = empty net side) |
| `home/away_skaters` | int | Skater counts incl. goalie? NO — these are the strength counts (5/5 = EV). EV = counts equal |
| `home/away_score` | int | Running score after event |
| `empty_net`, `extra_attacker` | bool | EN flag; extra-attacker situation |
| `strength`, `strength_code`, `strength_state` | str | EV/PP/SH — SPARSE, see hazard |
| `xg` | double | External xG (fastRhockey/hockeyR model) on Shot/Goal rows (~98% coverage; null on miss/block). Attribution required when displayed |
| `penalty_minutes`, `penalty_severity` | int/str | On Penalty events |
| `description`, `pptReplayUrl` | str | Human text; replay URL |
| `players_on/off`, `ids_on/off`, `num_on/off` | str/int | Line-change metadata (Change events) |

## 2. Source layer B — BDL NHL v1 (`data/raw/`, trial window ends 2026-11-22)

BDL ids (see §0). Receipts in `nhl_state.db` (steps: games, registry,
team_periods, player_periods, lineups, odds_opening, odds_current,
props_opening, leaders, player_injuries).

| File pattern | Fields (type) | Notes |
|---|---|---|
| `games_{season}.pages.jsonl` | id int, season int (start yr), game_date str, start_time_utc str, home/away_team {id,full_name,tricode,...} obj, home/away_score int, home/away_sog int, game_state/status_state str (final/in_progress/...), period int, in_intermission bool, postseason bool, venue obj | Coverage 1988+; `period` at final = decisive period (3=reg, 4+=OT, 5=SO per our probes on modern; historical ties: >3 + equal score) |
| `box_{season}` | per player-game: goals, assists, points, plus_minus, penalty_minutes, power_play_goals, shots_on_goal, faceoff_winning_pctg, time_on_ice (mm:ss str), blocked_shots, hits, shifts, giveaways, takeaways; goalie: saves, shots_against, save_pctg, goals_against, starter, decision; player/team nested objs | 2005+ |
| `team_periods_{season}` | per team-period: goals, assists, shots_on_goal, missed_shots, blocked_shot_attempts, blocked_shots, faceoffs_won/lost, hits, giveaways, takeaways, penalty_minutes, period, period_type; team obj | 2010+, trial-gated ✓ secured |
| `player_periods_{season}` | same fields per player-period + goalie saves/SA/GA | 2010+, trial-gated, pulling now |
| `trial_lineups_{season}` | game_id, team_id, forwards/defense/goalies (obj lists), injured, scratched | Pre-game projected; trial-gated ✓ |
| `odds_opening_{season}_b*` | moneyline_home/away_odds int (American), spread_* value+odds, total_value str + over/under odds, vendor str, opened_at | Sparse: BDL stores ~4% of games (74 games for 2 seasons). American odds → prob: |ML|/(|ML|+100) neg, 100/(ML+100) pos |
| `odds_current_{date}` | same shape, current lines | Daily snapshot while trial open |
| `props_opening_{season}` | prop_type (anytime_goal, points_1p-3p, shots_on_goal, saves...), line_value, over/under odds | Per game |
| `leaders.pages.jsonl` | season, scope (player/team), type (stat key), name (STAT name — entity is in player/team obj!), value, postseason bool | Per-season tops; name-field trap proven |
| `player_injuries.pages.jsonl` | player obj, injury_type, status/status_abbreviation, return_date, comment | Current-state snapshot, overwrite semantics |

## 3. Source layer C — NHL direct (`data/raw_nhl/`, free league API)

| File | Fields | Notes |
|---|---|---|
| `schedule_{season}` | nhl_id int, date str, away/home tricode | Our sweep, reg+playoffs only (type chars in id) |
| `nhl_plays_{season}.jsonl.zst` | full api-web play objects: eventId, periodDescriptor{number,periodType}, timeInPeriod, situationCode "1551" (away-goalie-home-skaters…actually AHHSS form), homeTeamDefendingSide (NOT period-aware — never use), details{xCoord,yCoord,zoneCode O/N/D (owner-relative),shotType,scoringPlayerId,assist1/2PlayerId + running totals,goalieInNetId,eventOwnerTeamId (shooter for ALL events incl blocks — raw-feed convention),discreteClip/highlightClip ids}, scores | 1,389/1,394 games banked for 2025-26; 443K events |
| `nhl_shiftcharts_{season}.jsonl.zst` | per shift: playerId, firstName/lastName, teamAbbrev/teamId, period, startTime/endTime/duration (mm:ss elapsed), shiftNumber, typeCode (517=shift, 505=goal marker), detailCode, eventDescription/Details | 1.06M rows, complete 2025-26+playoffs. THE on-ice source (RAPM unlock) |
| `edge_skater_detail.pages.jsonl` | nhl_pid, season "20242025", skatingSpeed{speedMax{imperial,metric,percentile,leagueAvg,overlay{game context}}, burstsOver20{value,percentile,leagueAvg}}, totalDistanceSkated{imperial,percentile}, topShotSpeed{imperial,percentile} | Per skater-season; ~40% of skaters 404 (no report) |
| `boxscores/{gid}.json` | api-web gamecenter boxscore: homeTeam/awayTeam{id,abbrev}, playerByGameStats{forwards/defense/goalies: [{playerId, name{default}, position, sweaterNumber, goals, assists, ...}]} | Cached per game; name.default is the join surface |

## 4. Source layer D — MoneyPuck reference (`data/external/moneypuck/`)

Season-summary CSVs (skaters/goalies/lines × 2025/2026 regular). Key
fields: `situation` (ALL/5v5/...), `icetime` (seconds), `I_F_xGoals`
(individual xG), `I_F_flurryAdjustedxGoals`, `onIce_xGoalsPercentage`,
danger-band splits, `I_F_xGoalsFromxReboundsOfShots`. Per-shot download
surface discontinued (2026-11-16). Use: external validation reference only.

## 5. Mart layer (`data/mart/`)

| Table | Fields beyond source | Notes |
|---|---|---|
| `xg_shots_v66`, `player_minutes`, `rates_ev`, `rank_range_passing` | shots scored by the live model; minutes by state; the §32 rates per skater and season; each rank's 80% range | The rankings' inputs (`build_xg_surface.py`), copied from `staged/` and not rebuilt nightly, so they stop at 2026-12-22. The last two are copies made 2026-12-29 (hazard 29) |
| `shifts.parquet` | game_id, period, team, pid (NHL), name, norm_name, pos (registry join), start_s/end_s/dur_s (int) | typeCode 517 only; SO excluded; **16 seasons 2010-2026 (15.99M rows, 20,533 games; backfill completed 2026-11-19)**; 71 bad-duration + malformed-clock rows skipped; pos from CURRENT roster registry → historical players pos=null (pid joins unaffected; name-keyed sanity prints collide on same-name players — use pid) |
| `xg_features_v65.parquet` | v1 sanctioned features + §11 F1 flurry_pos (all-strengths chain, ≤3s), F2 puck_travel_ft, F3 rush_v2, **F4 time_into_shift_s (§12; 88.1% on-net coverage, 87-93%/season; period-elapsed clocks both sides; NaN = no covering shift)** + target + on-ice ids | producer hockey_features.py (shared by ALL xG/RAPM builds — single source) |
| `games/team_game/team_season/era_season` | era-correct points (OTL pt from 1999, ties ≤2004, SO≠ROW), rest_days, is_b2b, games_last_7, rest_delta, streak | §1-validated (standings exact), §3 gates |

## 6. Export layer (`data/export/web/*.json` — the app's only data surface)

Every document carries its data date since 2026-12-30: `through` (the last game
it covers, or null), `status` (`live`, `final`, `closed` or `none`),
`season_start`, `caveat` and `built_at`, written by `pipeline/docstamp.py` where
the builder writes. `python pipeline/docstamp.py` checks all of them and names
any that is silent or, for the season in progress, more than three days behind
the league without a caveat; the nightly and `r2_sync.py` both refuse to publish
on a failure (hazard 20). The per-game shot maps are covered by their index.

| Doc | Key fields | Producer |
|---|---|---|
| `meta.json` | asof, season, validation stamps | hockey_export.py |
| `era.json` | per season: gp, gpg, home_win_pct, home_pts_share, ot/so/tie rates, label | hockey_export (rows from build_era_analytics) |
| `periods.json` | window, league{p1-3_g/s}, teams[{p*_gd_pg}], seasons | build_periods (§4 verdicts baked) |
| `stats.json` | teams[{record, pts_pct, splits home/away/b2b/rested/last10, streak, periods}] | build_stats |
| `leaders.json` | player/team {season_type: [{name (entity), pid, pos, team, value}]} | build_stats |
| `odds.json` | coverage, favorite_overall, by_season, calibration[{bucket,n,fav_win_pct,small_n}] | build_stats (§5 verdict in-doc) |
| `shots_index.json` + `shots/game_{gid}.json` | index{id,date,home,away,n,goals}; shots[{g,p,t,s,pid (the shooter's league id),ty,st,x,y (§8-normalized),d,a,tm,str,en,xg?}] — `str` is EV, PP or SH, and since 2026-12-30 `6v5` or `5v6` for an extra attacker with no penalty between the teams (the owner's ruling; ledger §2 fourth note); 1,312 regular-season games; `xg` is GOAT xG v2 only, absent where that model does not score the attempt (hazards 26, 30) | build_shots_full; `xg` filled by build_xg_surface |
| `shots_player/<league id>.json` | {nhl_pid,name,shots[as on the game files, `xg` included], and the season's data date} — one player's every attempt of the season, for the map on his page; 949 files, 152,832 attempts | build_xg_surface (`write_player_files`), written after the value is filled (hazard 33) |
| `players.json` | bio + usage{games,toi_min,toi_pg,shifts,...} + impact{cf,ca,cf_pct,gf,ga,gf_pct,xgf,xca,xg_share (the scraped external xG),on_toi_min} + edge{speed_max_mph,...} + leaders + game_toi | build_players |
| `linemates.json` | teams[{a,b,toi_min}], players[{pid,toi_by_period,linemates}] | build_linemates |
| `rapm.json` | players[{nhl_pid,season,off/def coef}] + gates | the stint RAPM of §24; the live file was written by `staged/2026-12-season-fix/code/run_career.py`, and five scripts under `pipeline/` can write the same path |
| `reads.json` | ledger §-sections parsed | hockey_export |
| `xg.json` | model{name,val_auc,spec,coverage}, by_ixg, by_ixg60, by_finishing, players | build_xg_surface |
| `rankings.json` | passing{section, gates, p1, basis}; seasons{label, through, rank_by, skaters[{rk (chances created), was (own xG alone), c60, xa60, x60, lo, hi, RAPM off/def}], goalies[{gsax}]} | build_xg_surface (§32, published 2026-12-29 on the owner's ruling) |

## 7. Models (`hockey_mart/models/xg_v1/`)

`xg_v1_lightgbm.txt` + `report.json`: selected M1 logistic + isotonic
calibration (fit on validation only). Features (the only sanctioned set):
dist, angle, time_since_prev, empty_net, rebound (≤3s, data-confirmed),
is_pp/is_sh, shot_type, prev_event, strength, era. Test: AUC 0.7423,
slope 0.993, league −3.0%.

---

## 8. Hazard register (proven traps — cite, don't rediscover)

1. Block ownership inverts between raw feed and fastRhockey (§0).
2. `x_fixed` not attack-normalized; frame is period-rotated (§0 coords).
3. `homeTeamDefendingSide` not period-aware — banned. (Measured again 2026-12-29 on the full 2025-26 play-by-play pull, where every play carries it: one value in each of the 4,534 game-periods, and the frame it gives agrees with the shot-sign votes on 8,421 of 8,428 team-periods. It can orient coordinates; `build_shots_full.py` still reads the votes.)
4. BDL leaders `name` = stat name; entity nested.
5. fastRhockey filename = end-year season — except files 2014 to 2018 (see 16).
6. `strength_code` sparse/absent — derive from skater counts. Since 2026-12-29 the shot maps take strength and the empty net from the league play-by-play's `situationCode` on every attempt (`build_shots_full.py`). The scraped code is blank on 60% of attempts, counts a sixth attacker as a power play, and its empty-net flag misses 266 attempts on the maps.
7. Two id spaces; join by norm-name only.
8. BDL `seasons[]=` array syntax; `postseason=true` lowercase.
9. NHL EDGE `team-zone-time-detail` (singular) is 404; `team-zone-time-details` answers (re-probed 2026-12-23). draft/picks live.
10. pandas `merge_asof` needs globally-sorted on-key and matching dtypes.
11. Never mask pipeline exits through `head` (two crashes hidden this way).
12. `qcut` bins drift between frames (M3 failure) — store train edges.
13. json.dumps writes literal NaN — sanitize every nullable field.
14. A leftover loop variable can stand in for a row's own key: 869 player pages showed one skater's EDGE (ledger, §18 ops note). Compute the key from the row, and verify a join on a second row, never one.
15. Two season conventions for one source: `build_xg_model.py` labels by END year, `hockey_features.py` by start year, so the same split literals mean different seasons (ledger, §10 record note). State the convention next to every split.
16. Until 2026-12-29 the source files were wrong (ledger §25): `play_by_play_2014..2018.parquet` held the season after their name, 2018-19 was on disk twice, and 2013-14 was absent. Fixed (§25 application): the live-path builders read `external/fastRhockey-nhl-v2`, where every file is named by the season END year, and `hockey_features.load_season` stops if the game ids inside a file disagree with that. The older folder stays beside it as the record of finished reads; never mix the two, because the external xg column was re-scored upstream. Still never take a season from a file name: `season = game_id // 1_000_000`.
17. `xg_features_v65.xg_v1` is read by four scripts. The scorer is committed (`build_rapm_diag.response_v1`: train through 2023-24, isotonic on 2024-25, seasons by start year), and since 2026-12-29 `hockey_features.py` writes the column when run as the builder, so a rebuild keeps it (before, only a staged script wrote it). It is the v1 spec refit on a later split than the §10 report, which tested on 2024-25.
18. A first initial and a surname are not a name. Until 2026-12-24 `build_id_map.py` fell back to them, and 29 league ids linked to another man's page (Todd Bertuzzi to Tyler Bertuzzi, Michael Stone to Mark Stone, five of them a brother). The registry holds recent players, so a retired player's name was missing and the current player with the same initial was taken. Now matched on surname and birth date from the EDGE records; goalies, who have no birth date there, still fall back to full name, then initial and surname, and every fallback is printed.
19. Shift files are not one game each: game 2025020565 also contains a VGK-SJS game, and about 60 games list every shift twice (Perplexity, 2026-12-24). Count games and stints from ids, never from raw rows.
20. A fresh file date is not fresh data. `build_games_mart.py` reads the BDL games spine, last pulled 2026-11-15, so `team_game.parquet` and `team_season.parquet` end at 2026-11-14 (325 games of 2026-27). The nightly rebuilds `teams.json`, `games.json`, `periods.json` and `era.json` from that input, and `meta.json` records the build time, so `asof` advances while the data does not (found 2026-12-24). `stats.json`, `leaders.json` and `odds.json` are older still: `build_stats.py` is in no schedule. Only box-score-backed documents follow the season. Check the last game date inside a document, never its `mtime` or `asof`. **Closed in two parts.** §30 (2026-12-24) moved the season in progress onto the league's own files, and `build_stats.py` runs nightly. From 2026-12-30 every document carries its data date, and `pipeline/docstamp.py` refuses a silent one, or one for the season in progress more than three days behind the league without a printed caveat (section 6): the trap now stops the publish instead of waiting to be noticed.
21. The league boxscore carries a final score and no goals by period (2026-12-24). Period splits need the linescore endpoint.
22. The shootout filter was `period_type != "SO"`, and the feed spells it `SHOOTOUT`. So `build_shots_full.py` excluded nothing from 2026-11-16 to 2026-12-29: 511 shootout attempts, 250 of them goals, were on the shot maps (ledger, §2 follow-through). The corrected folder also holds the playoffs under `season_type` "P"; take the regular season from the game id.
23. "1,394 games" in the 2025-26 files is 1,312 regular-season games and 82 playoff games. The box-score table, the league play-by-play pull and the corrected folder all file both under season 2025, because `season = game_id // 1_000_000` ignores the game type. Count games by game id.
24. A distance cap is not a sanity check. 1,950 goals, shots on goal and misses of 2025-26 come from beyond 105 ft, and the league files 1,923 of them in the shooter's own or the neutral zone: 136 empty-net goals, the rest mostly dump-ins a goalie stopped. The cap kept nearly every empty-net goal off the maps. It applies to blocked shots only now.
25. A blocked shot's `event_team_abbr` is not a fixed convention. The older download labelled every block with the blocking team; the corrected one labels 3,836 of 43,664 with the shooting team, the ones where the named blocker is the shooter's own teammate. `strength_code` follows that label. Take the shooting team from `box_player_game.parquet` (which team `event_player_1_id` dressed for; it matches the on-ice lists wherever they are usable and covers goalies, who are never in the slots), and turn the code round when the label is the other team.
26. The shot-map tooltip labels every value in a shot's `xg` "GOAT xG v2", but `build_xg_surface.py` fills only the attempts its shot table holds (89,004 of 152,832: equal-strength, not at an empty net). Until 2026-12-29 the scraped model's value stayed on every other attempt under that label. `build_shots_full.py` now writes `xg` empty and the fill skips blocks. An external value needs its own field and its own label.
27. The older play-by-play folder lists the skaters on the ice for only 61% of attempts; the corrected folder for 99.5% (measured on the same 1,260 games, 2026-12-29). Any on-ice count built on the older folder is about 39% short. The player pages' chances for and against were, until that day.
28. The box score's blocked shots follow the league's named blocker, and on 3,617 blocked shots of 2025-26 the named blocker is the shooter's teammate. So the box score puts about 2,600 blocks on the shooting team, and beyond that it differs from the play-by-play's named blockers by about 2.5%. It cannot check which team shot. The play-by-play's named shooter can: his team is the one whose net the block does not sit in front of, on all but 10 blocks (hazard 25).
29. `rates_ev.parquet` and `rank_range_passing.parquet` in the mart are copies, made 2026-12-29, of the §32 study's output in `staged/2026-12-passing/`. The study's code is in that folder and not committed, so the two tables cannot be rebuilt from the repository. `build_xg_surface.py` stops if the first lacks a skater who meets the rankings floor (ledger, §32 application).
30. "Even strength" is two different sets, counted 2026-12-29. The model's shot table, `xg_shots_v66.parquet`, holds only attempts with the same number of skaters on each side (five, four or three) and a goalie in each net: 134,176 rows over two seasons, no power play, no sixth attacker. The shot maps, by the rule of that day, call a sixth attacker even strength, because only a penalty makes a power play. So 2,341 attempts labelled EV on the maps have no model row: six against five or five against six with the shooter's own goalie off, 2,063 of them in the third period. No even-strength board counts them. The table also lacks 1,041 attempts that the corrected folder holds at five against five or four against four, with a shooter and a location, spread evenly over the periods. Cause not found; the table is built by uncommitted staged code (`staged/2026-12-xg-refit/`). Together: 3,416 attempts labelled EV with a goalie in carry no xG, 190 of them goals. Boards built on that table are short by the same 1,041, about 1.2%, spread across players. Update, 2026-12-30: on the owner's ruling the sixth attacker has a label of its own, `6v5` or `5v6`, so a map file of that day or later no longer calls it even strength (the trap stands for any earlier bake). The whole of it is 4,594 attempts of 2025-26, none in the table: 3,430 by the team with six skaters, 1,164 by the team with five into its empty net, and 528 of them after a delayed penalty (ledger §2 fourth note). The 1,041 recounted as 1,075: for 1,074 of them the table holds no play at that game, period and clock, in 719 games, so the attempt is absent from the table, not filed under another shooter. Cause still not found.
31. The odds carry the licensed feed's game ids. `build_odds` matched them against `team_game.parquet`, whose 2026-27 rows have carried the league's game ids since §30: a rerun on 2026-12-30 found 53 of the study's 66 games and would have said nothing. It reads the feed's own games spine now (`raw/games_{2025,2026}.pages.jsonl`) and counts the games that had a result before 15 Nov 2026, which reproduces the published document figure for figure. The study's last game is 12 Nov 2026. Join on the id space the file itself carries.
32. `box_player_game.parquet`, and so every `box_season_<year>.json`, counts playoff games. Of the sixteen finished seasons on the site, fourteen run to June, 2020-21 to 7 July 2021, and 2019-20 to 11 March 2020, the pause; its playoffs are not in the table. The league lists in `leaders.json` beside them are regular season only (`build_leaders` filters on the game id). Two "season totals" on one page with different meanings; each says which since 2026-12-30. The same day, on the owner's ruling, the season documents came to count regular-season games only and dropped their caveat; 2025-26 is 1,312 games through 16 Apr 2026, where it was 1,394 through the final (ledger §17 note). The table still keeps every game, and the completeness gate counts regular-season games on the league's schedule. A reader of the table itself filters on the game id.
33. A file derived from another derived file is written after the last writer of its source. `build_xg_surface.py` fills `xg` onto the map files after `build_shots_full.py` has written them. The per-player maps were first written by the first of the two, and would have shown no value on any goal ring; the xG step writes them now, from the game files as filled. There is no staging bake (README), so the last writer of a file is what the bucket gets.

## 9. Environment hazard (ops, 2026-11-20)

The KB venv was created with system-site-packages enabled: pandas, scipy,
sklearn and lightgbm resolve to anaconda's site-packages. Installing
compiled deps via pip into the venv SHADOWS anaconda's numpy and breaks
the shared stack ABI-wide (umap-learn pulled numba, numba downgraded
numpy, sklearn imports failed). Rule: NO compiled pip installs into this
venv - use sklearn-native implementations (sklearn 1.9 ships HDBSCAN) or
ask the owner for a dedicated env. Recovered by uninstalling the shadow;
verified back on numpy 1.26.4 / sklearn 1.9.1.

**Sleep (2026-12-24).** A sleeping Mac runs nothing: cron skips the run and
launchd waits for wake. The EDGE pull stood still for eight hours on 12-24,
from `Clamshell Sleep` at 00:39 (lid shut, on battery). `edge_pull.sh`,
`league_pull.sh` and `refresh_daily.sh` now hold the Mac awake while they
run through `hold_wake.sh <pid>`, which releases a long pull's hold the
moment the charger is off. The first version looked for the charger only
when the job started. On 12-25 the charger came off in the evening, the
hold kept the Mac
awake on battery, and it shut down at 01:01 at 1%, mid-pull; launchd
restarted the pull at 01:08 from its receipts. Never hold a Mac awake
without watching the charger.

**Sleep, second lesson (2026-12-29).** With the lid shut a sleeping Mac
stirs for a few seconds every quarter hour, and launchd starts a due job
inside one of those wakes. On 12-27 and 12-29 the nightly ran on battery in
those slices: 06:35 to 08:39, and 06:33 to 08:04, for a job that takes a
minute awake. On 12-28, on the charger, the hold kept the wake open and it
finished in 86 seconds. Since 12-29 `refresh_daily.sh` passes a cap of
1,200 seconds: on battery the hold is taken only above 40% charge and for
at most twenty minutes, and the long pulls pass no cap and stay
charger-only. Not yet observed: a hold keeping a battery wake open with the
lid shut. `hockey_mart/hold_wake.log` and the start and end times in
`refresh.log` will show it on the first unplugged night. A scheduled wake
(`sudo pmset repeat wakeorpoweron <days> <time>`) remains the owner's
option; it takes a password. Check with `pmset -g log | grep "Entering
Sleep"`, and remember that a job only advances while the machine is awake.

**zsh and `path` (2026-12-30, the second time).** In zsh `path` is an array
tied to `PATH`. A loop variable or a function parameter named `path` replaces
the command path, and the next `curl`, `sort` or `sleep` is "command not
found". It happened on 12-29 and again on 12-30, each time in a check that
then reported every route as failed. Name a loop variable `route`, `f` or
`file`, and read a "command not found" streak as this before anything else.
