# GOAT Hockey: before and after the December 2026 repair

What was wrong, what changed, and how the rankings moved by position and for players under 25

Brendan Waterval. Draft for review, December 24, 2026.


## Summary

- Standings and team stats were 38 days behind. They stopped at November 14, 2026, with 325 games. They now cover 600 games through December 22 and match the league’s own table in all 288 cells checked.
- The main flaw was in the player rate, expected goals per 60 minutes. The site counted a player’s even-strength shots but divided by all of his minutes, including power plays, penalty kills and playoffs. That pushed down the players coaches use most. Jack Eichel ranked 116th among centers in 2025-26. Corrected, he ranks 23rd.
- The correction moved 335 of 601 skaters by ten places or more inside their position. Centers moved most, 21 places on average.
- The shot model had flaws too. We built a repaired version and it failed the test set for it in advance, so the site still uses the original model. On 25,679 new shots, that model ranks a goal above a non-goal 74.8% of the time.
- Under 25, more players fell (96) than rose (48). Younger players get less special-teams and playoff time, so the old mistake hurt them less.
- The rankings measure one thing: the quality and number of a player’s own shots on goal at even strength. They do not measure passing, defense or the power play. Section 7 lists the names most worth checking by eye.

## 1. What was wrong

Expected goals, or xG, gives each shot the chance that an average shooter would score from it. The site adds up a player’s shots and divides by his ice time to get xG per 60 minutes. Table 1 lists each fault, what it did and what happened to it.

Table 1. Faults and what was done

| Fault | Effect before | Now |
|---|---|---|
| Player rate used the wrong minutes | Even-strength shots divided by power-play, penalty-kill and playoff minutes as well | Fixed. Only even-strength, regular-season minutes count |
| 52 games missing from 2025-26 shot data | The site held 1,260 of 1,312 regular-season games, so 1,889 shots by ranked skaters were missing | Fixed. All 1,312 games are in |
| Shot model learned from mislabeled seasons | 2018-19 counted twice, 2013-14 absent | Data fixed. The refitted model failed its test, so the old model stays |
| Empty-net input read the wrong goalie | It marked shots when the shooter’s own goalie was out | A shot at a truly empty net is now left out of player totals. The model still carries the old input, which had no influence in our refit |
| Standings and team stats were frozen | 325 games, with no date on the page | Fixed. Rebuilt from league box scores, with a date shown |
| Overtime losses counted twice in home and road splits | Listed as both a loss and an overtime loss | Fixed |
| Win and loss streaks ignored overtime | Wrong streaks for some teams | Fixed. All 32 match the league |
| Rest days included the summer | Edmonton showed 9.4 days of rest between games | Fixed. Edmonton is 2.2 |
| Goals per game by season doubled the home team’s goals | History page was wrong in every season | Fixed |
| Utah appeared twice on the Periods page | Two team numbers for one club | Fixed. Merged |

## 2. Standings and team stats

The old page read a file that had stopped updating. The new one is built from the league’s box scores. We first rebuilt the finished 2025-26 season and compared it with the validated table: 0 of 288 cells were wrong. We then compared 2026-27 with the league’s standings feed,[^std] and again 0 of 288 were wrong. Last-ten records and streaks matched for all 32 teams. Goal, assist and point leaders matched the league’s list.[^ldr]

Table 2. Standings through December 22, against what the site showed (through November 14)

| Now | Team | Games | Record | Points | Goal difference | Before | Points before |
|---|---|---|---|---|---|---|---|
| 1 | Edmonton Oilers | 39 | 27-8-4 | 58 | +36 | 3 | 33 in 21 |
| 2 | Carolina Hurricanes | 36 | 27-6-3 | 57 | +66 | 1 | 34 in 21 |
| 3 | Minnesota Wild | 39 | 24-8-7 | 55 | +28 | 2 | 34 in 22 |
| 4 | New Jersey Devils | 38 | 27-11-0 | 54 | +46 | 4 | 30 in 21 |
| 5 | Ottawa Senators | 38 | 23-10-5 | 51 | +18 | 7 | 28 in 21 |
| 6 | Colorado Avalanche | 36 | 22-9-5 | 49 | +37 | 10 | 27 in 21 |
| 7 | Vegas Golden Knights | 38 | 20-9-9 | 49 | +15 | 5 | 29 in 21 |
| 8 | Florida Panthers | 37 | 21-11-5 | 47 | +15 | 12 | 26 in 21 |
| 9 | Dallas Stars | 36 | 22-12-2 | 46 | +16 | 14 | 24 in 19 |
| 10 | Nashville Predators | 37 | 19-10-8 | 46 | +9 | 11 | 27 in 20 |
| 11 | St. Louis Blues | 39 | 21-14-4 | 46 | +5 | 21 | 20 in 20 |
| 12 | Tampa Bay Lightning | 37 | 20-12-5 | 45 | +4 | 8 | 28 in 20 |
| 13 | Utah Mammoth | 39 | 20-14-5 | 45 | −6 | 15 | 23 in 21 |
| 14 | Montréal Canadiens | 38 | 18-12-8 | 44 | −4 | 6 | 28 in 20 |
| 15 | Buffalo Sabres | 37 | 19-13-5 | 43 | 0 | 19 | 20 in 20 |
| 16 | New York Islanders | 37 | 18-12-7 | 43 | +4 | 17 | 22 in 19 |
| 17 | Winnipeg Jets | 39 | 19-15-5 | 43 | −2 | 16 | 23 in 21 |
| 18 | New York Rangers | 38 | 19-16-3 | 41 | −13 | 13 | 25 in 21 |
| 19 | San Jose Sharks | 40 | 19-18-3 | 41 | −31 | 20 | 20 in 22 |
| 20 | Boston Bruins | 37 | 19-17-1 | 39 | +4 | 9 | 27 in 20 |
| 21 | Anaheim Ducks | 39 | 18-18-3 | 39 | −1 | 18 | 21 in 20 |
| 22 | Washington Capitals | 34 | 19-15-0 | 38 | +9 | 22 | 20 in 18 |
| 23 | Seattle Kraken | 36 | 15-14-7 | 37 | −11 | 25 | 19 in 18 |
| 24 | Columbus Blue Jackets | 36 | 18-17-1 | 37 | −16 | 29 | 14 in 18 |
| 25 | Philadelphia Flyers | 39 | 15-17-7 | 37 | −15 | 26 | 18 in 22 |
| 26 | Los Angeles Kings | 35 | 15-17-3 | 33 | −7 | 31 | 12 in 18 |
| 27 | Detroit Red Wings | 37 | 14-18-5 | 33 | −14 | 24 | 19 in 21 |
| 28 | Pittsburgh Penguins | 37 | 15-19-3 | 33 | −12 | 28 | 16 in 20 |
| 29 | Calgary Flames | 38 | 14-20-4 | 32 | −44 | 23 | 19 in 20 |
| 30 | Toronto Maple Leafs | 39 | 12-21-6 | 30 | −25 | 27 | 18 in 22 |
| 31 | Chicago Blackhawks | 36 | 13-21-2 | 28 | −48 | 30 | 12 in 20 |
| 32 | Vancouver Canucks | 39 | 8-29-2 | 18 | −63 | 32 | 7 in 21 |

Most of these moves are five more weeks of hockey, not errors. The St. Louis Blues climbed furthest, from 21st to 11th, and the Boston Bruins fell furthest, from 9th to 20th. Teams level on points are ordered by fewer games played, then regulation wins.

Goals by period now come from the league’s per-game stats. Against the old 2025-26 period file, 0 of 96 team-period goal totals differ. Shot totals differ in 25 cells; they were reported and not part of the test.

## 3. The expected goals flaw

### 3.1 The rate divided by the wrong minutes

A rate should divide a count by the time in which it could happen.[^elg] Even strength means both teams have the same number of skaters and a goalie in net.[^hs] The site counted shots only in that state, then divided by everything.

Eichel shows how much this matters. His even-strength shots in 2025-26 were worth 17.1 expected goals. He played 1,154 minutes at even strength, 414 on special teams and 494 in the playoffs. Divided by all 2,063, his rate was 0.50. Divided by the minutes that produced those shots, it is 0.89.

![Stacked bars of even-strength, special-teams and playoff minutes for eight players, with their old and new places.](figures/fig1-minutes.png)

Figure 1. What the old rate divided by, for eight players in 2025-26. The label gives each player’s place at his position, before and after.

Both extra parts mattered. Among all 601 ranked skaters, playoff minutes alone shifted a player by 11 places on average, and special-teams minutes by 10. Players who appeared in the playoffs gained 11 places on average, and everyone else lost 11. The new minutes agree with the league’s box scores within 1% for every player checked, after one game file that also held another game was cleaned.

### 3.2 The model repair that did not work

We also refitted the shot model on corrected seasons, without inputs that carried no information. The rule was written first: the new model had to be no worse than the live one on 2026-27, which neither had seen. It was slightly worse, so it was not used.

Table 3. Live and repaired models on 2026-27 (600 games, 25,679 shots, 2,588 goals)

| Measure | Live | Repaired | Difference, 95% range |
|---|---|---|---|
| Ranks goals above other shots (AUC, higher is better) | 0.7485 | 0.7467 | −0.0031 to −0.0004 (needed above −0.0030) |
| Error of the probabilities (log loss, lower is better) | 0.2897 | 0.2905 | +0.0000 to +0.0017 (needed below +0.0010) |
| Total xG against goals | −2.5% | −2.4% | Not compared |

The season mix-up turned out to matter less than we expected. Leaving one season out of training, for six different seasons, gave AUCs between 0.746 and 0.749 on 2025-26, a wider spread than the gap in Table 3. Newer data looks more promising: adding 2024-25 to training raised the AUC from 0.748 to 0.753. That was found after the test, on a season already used, so it is a lead and not a result. It needs its own written test on games after December 22.

Other public models also use shot distance, angle and shot type.[^evx][^mp] Ours sees no passes before the shot, no screens and no traffic, and neither does any model built only on the public event log.

## 4. Is the corrected ranking better?

It is correct arithmetic, and that alone justified the change. As a further check, we asked which 2025-26 rate better tracks goals per 60 in 2026-27 for skaters who qualify in both seasons.

![Bars comparing old and corrected rates as predictors of next-season scoring, by position and for players under 25.](figures/fig3-forecast.png)

Figure 2. How well each 2025-26 rate tracks even-strength goals per 60 in 2026-27. The number of players is in brackets.

Over all 482 skaters the correlation rose from 0.665 to 0.691 (95% range of the gain +0.007 to +0.045). Centers (+0.016 to +0.161) and left wings (+0.012 to +0.198) also gained clearly. For right wings, defensemen and players under 25, the range includes zero, so no gain is shown. This check was added after the main tests and had no pass mark.

## 5. Position by position

Tables 4 to 7 give the top 20 at each position for 2025-26, among skaters with at least 500 even-strength minutes. “Was” is the place under the old method on the same games. The live page showed slightly different places, because it also lacked 52 games. Age is on January 31, 2026. The last column is goals minus expected goals: a plus means he scored more than his shots were worth.

![Four scatter plots, one per position, showing that players with more special-teams and playoff minutes gained places.](figures/fig2-moves.png)

Figure 3. Places gained or lost, against the share of a player’s old minutes that did not belong. Orange marks players under 25.

### Centers

Centers moved most: 21 places on average, and 121 of 191 moved ten or more. They play the most special teams, 19% of regular-season ice time at the median. The big rises are Jack Eichel (116 to 23), Sebastian Aho (117 to 32), Leo Carlsson (78 to 20) and Tim Stützle (65 to 21). The falls are depth centers who rarely see special teams, such as Hendrix Lapierre (28 to 81) and Alex Turcotte (17 to 59). As a group, centers scored 116 fewer goals than expected, so the model rates their shots a little too highly.

Table 4. Centers, 2025-26 top 20

| Place | Was | Player | Age | xG per 60 | Goals | Goals − xG |
|---|---|---|---|---|---|---|
| 1 | 1 | Auston Matthews (TOR) | 28 | 1.42 | 19 | −3.8 |
| 2 | 5 | Nathan MacKinnon (COL) | 30 | 1.17 | 34 | +7.3 |
| 3 | 2 | Jack Hughes (NJD) | 24 | 1.13 | 19 | −0.7 |
| 4 | 11 | Bo Horvat (NYI) | 30 | 1.12 | 21 | +3.2 |
| 5 | 35 | Brock Nelson (COL) | 34 | 1.08 | 21 | +0.7 |
| 6 | 10 | Connor McDavid (EDM) | 29 | 1.08 | 25 | −0.9 |
| 7 | 3 | Ross Colton (COL) | 29 | 1.07 | 7 | −8.1 |
| 8 | 41 | Jake Guentzel (TBL) | 31 | 1.00 | 24 | +4.8 |
| 9 | 7 | Oliver Kapanen (MTL) | 22 | 1.00 | 19 | +3.0 |
| 10 | 34 | Tage Thompson (BUF) | 28 | 0.99 | 31 | +10.8 |
| 11 | 25 | Evgeni Malkin (PIT) | 39 | 0.99 | 12 | −0.8 |
| 12 | 6 | Connor Bedard (CHI) | 20 | 0.97 | 18 | −0.6 |
| 13 | 23 | Dylan Cozens (OTT) | 24 | 0.96 | 13 | −4.4 |
| 14 | 44 | Anthony Cirelli (TBL) | 28 | 0.94 | 16 | +1.7 |
| 15 | 39 | Logan Stankoven (CAR) | 22 | 0.94 | 15 | −2.3 |
| 16 | 26 | Sam Bennett (FLA) | 29 | 0.94 | 19 | +2.6 |
| 17 | 8 | Jack McBain (UTA) | 26 | 0.92 | 7 | −6.6 |
| 18 | 19 | John Tavares (TOR) | 35 | 0.91 | 17 | −1.2 |
| 19 | 4 | Cody Glass (NJD) | 26 | 0.90 | 18 | +5.1 |
| 20 | 78 | Leo Carlsson (ANA) | 21 | 0.89 | 21 | +6.3 |

### Left wings

The top of this list was already sensible: Brady Tkachuk and Zach Hyman were first and second before and after. The change is behind them. Matt Boldy (49 to 10), Gabriel Landeskog (32 to 9) and Alex Killorn (59 to 24) rose, all with heavy special-teams or playoff time. Jeff Malott (24 to 55) and Nick Robertson (16 to 34) fell. Left wings also show the largest gain in the forecasting check.

Table 5. Left wings, 2025-26 top 20

| Place | Was | Player | Age | xG per 60 | Goals | Goals − xG |
|---|---|---|---|---|---|---|
| 1 | 1 | Brady Tkachuk (OTT) | 26 | 1.36 | 12 | −5.5 |
| 2 | 2 | Zach Hyman (EDM) | 33 | 1.24 | 15 | −3.6 |
| 3 | 9 | Brandon Hagel (TBL) | 27 | 1.24 | 23 | +1.7 |
| 4 | 6 | Jason Robertson (DAL) | 26 | 1.17 | 26 | +1.1 |
| 5 | 10 | Cutter Gauthier (ANA) | 22 | 1.15 | 26 | +6.2 |
| 6 | 11 | Artturi Lehkonen (COL) | 30 | 1.13 | 18 | −1.0 |
| 7 | 4 | Blake Coleman (CGY) | 34 | 1.09 | 16 | −0.9 |
| 8 | 3 | Anders Lee (NYI) | 35 | 1.07 | 9 | −9.8 |
| 9 | 32 | Gabriel Landeskog (COL) | 33 | 1.00 | 11 | −2.3 |
| 10 | 49 | Matt Boldy (MIN) | 24 | 1.00 | 23 | +4.8 |
| 11 | 34 | Jason Zucker (BUF) | 34 | 0.99 | 14 | +1.7 |
| 12 | 23 | Alex Ovechkin (WSH) | 40 | 0.99 | 19 | +2.5 |
| 13 | 14 | Kyle Connor (WPG) | 29 | 0.98 | 27 | +4.7 |
| 14 | 26 | Brad Marchand (FLA) | 37 | 0.97 | 18 | +7.7 |
| 15 | 5 | Brandon Saad (VGK) | 33 | 0.96 | 3 | −6.7 |
| 16 | 20 | Connor McMichael (WSH) | 25 | 0.93 | 11 | −4.6 |
| 17 | 15 | Viktor Arvidsson (BOS) | 32 | 0.93 | 18 | +5.0 |
| 18 | 45 | Zach Benson (BUF) | 20 | 0.91 | 8 | −4.8 |
| 19 | 17 | Kevin Fiala (LAK) | 29 | 0.91 | 14 | +1.0 |
| 20 | 13 | Michael Carcone (UTA) | 29 | 0.91 | 12 | −1.9 |

### Right wings

Seth Jarvis (22 to 1), Cole Caufield (20 to 3) and Troy Terry (39 to 9) rose most among the leaders. Mathieu Olivier (11 to 38) and Adam Gaudette (5 to 23) fell. Treat this list with the most care. It barely tracks next-season scoring (r = 0.15), and a right wing’s own goal rate did better (r = 0.29). As a group they scored 75 more goals than expected, so the model may undervalue their shots.

Table 6. Right wings, 2025-26 top 20

| Place | Was | Player | Age | xG per 60 | Goals | Goals − xG |
|---|---|---|---|---|---|---|
| 1 | 22 | Seth Jarvis (CAR) | 24 | 1.24 | 19 | −0.9 |
| 2 | 4 | Dylan Guenther (UTA) | 22 | 1.14 | 31 | +11.1 |
| 3 | 20 | Cole Caufield (MTL) | 25 | 1.12 | 39 | +17.5 |
| 4 | 12 | Jackson Blake (CAR) | 22 | 1.09 | 16 | −4.7 |
| 5 | 17 | Josh Doan (BUF) | 24 | 1.05 | 15 | −3.2 |
| 6 | 21 | Rickard Rakell (PIT) | 32 | 1.02 | 13 | −1.7 |
| 7 | 1 | Timo Meier (NJD) | 29 | 1.01 | 13 | −7.3 |
| 8 | 13 | Beckett Sennecke (ANA) | 20 | 1.01 | 22 | +2.0 |
| 9 | 39 | Troy Terry (ANA) | 28 | 0.99 | 12 | −1.8 |
| 10 | 24 | Jack Quinn (BUF) | 24 | 0.96 | 14 | −3.1 |
| 11 | 8 | Alex DeBrincat (DET) | 28 | 0.96 | 19 | +0.1 |
| 12 | 18 | Owen Tippett (PHI) | 26 | 0.94 | 19 | +1.5 |
| 13 | 2 | Justin Brazeau (PIT) | 27 | 0.94 | 13 | +1.6 |
| 14 | 47 | Andrei Svechnikov (CAR) | 25 | 0.94 | 18 | +1.4 |
| 15 | 10 | Collin Graf (SJS) | 23 | 0.93 | 17 | +0.5 |
| 16 | 3 | Anthony Beauvillier (WSH) | 28 | 0.92 | 14 | −3.4 |
| 17 | 43 | Valeri Nichushkin (COL) | 30 | 0.91 | 12 | −2.8 |
| 18 | 7 | Brendan Gallagher (MTL) | 33 | 0.90 | 5 | −7.4 |
| 19 | 6 | Ethen Frank (WSH) | 27 | 0.90 | 8 | −1.9 |
| 20 | 28 | Clayton Keller (UTA) | 27 | 0.89 | 18 | −0.5 |

### Defensemen

Rates here are about a quarter of a forward’s, so small differences move a player many places. The top is stable, with Zach Werenski first both ways. Cale Makar (9 to 3) and Lane Hutson (24 to 11) rose. The largest rises are playoff regulars, such as Shayne Gostisbehere (62 to 23) and Shea Theodore (57 to 20). Defensemen scored 80 more goals than expected; point shots through traffic are a likely reason, because the model cannot see traffic. This list says who creates shots from the back end. It says nothing about defending.

Table 7. Defensemen, 2025-26 top 20

| Place | Was | Player | Age | xG per 60 | Goals | Goals − xG |
|---|---|---|---|---|---|---|
| 1 | 1 | Zach Werenski (CBJ) | 28 | 0.43 | 18 | +6.5 |
| 2 | 3 | Matthew Schaefer (NYI) | 18 | 0.43 | 12 | +0.9 |
| 3 | 9 | Cale Makar (COL) | 27 | 0.41 | 13 | +3.7 |
| 4 | 2 | Jakob Chychrun (WSH) | 27 | 0.40 | 18 | +7.7 |
| 5 | 7 | Evan Bouchard (EDM) | 26 | 0.39 | 12 | +2.1 |
| 6 | 8 | Rasmus Dahlin (BUF) | 25 | 0.39 | 10 | +0.4 |
| 7 | 20 | John Carlson (ANA) | 36 | 0.37 | 9 | +1.5 |
| 8 | 5 | Luke Hughes (NJD) | 22 | 0.36 | 4 | −4.0 |
| 9 | 6 | Olen Zellweger (ANA) | 22 | 0.35 | 6 | −0.8 |
| 10 | 4 | Brandon Montour (SEA) | 31 | 0.35 | 8 | +0.6 |
| 11 | 24 | Lane Hutson (MTL) | 21 | 0.34 | 8 | −1.0 |
| 12 | 23 | Erik Karlsson (PIT) | 35 | 0.33 | 10 | +2.7 |
| 13 | 25 | Darren Raddysh (TBL) | 29 | 0.32 | 10 | +3.2 |
| 14 | 10 | Roman Josi (NSH) | 35 | 0.32 | 9 | +2.0 |
| 15 | 26 | Quinn Hughes (MIN) | 26 | 0.31 | 5 | −3.6 |
| 16 | 41 | Jackson LaCombe (ANA) | 25 | 0.31 | 5 | −2.8 |
| 17 | 39 | Charlie McAvoy (BOS) | 28 | 0.30 | 9 | +2.7 |
| 18 | 15 | Josh Manson (COL) | 34 | 0.30 | 5 | −1.2 |
| 19 | 13 | Mattias Ekholm (EDM) | 35 | 0.30 | 5 | −2.3 |
| 20 | 57 | Shea Theodore (VGK) | 30 | 0.30 | 7 | +0.2 |

### This season so far

Table 8 uses 2026-27 through December 22, with a floor of 250 even-strength minutes. The site had never ranked this season, so there is no true “before”. On the live page, the “Was” column for this season applies the old method for comparison. These numbers cover less than half a season and will move.

Table 8. Top ten by xG per 60, 2026-27 through December 22

|  | Centers | Left wings | Right wings | Defensemen |
|---|---|---|---|---|
| 1 | Mason McTavish 1.24 | Brandon Hagel 1.72 | Timo Meier 1.22 | Cole Hutson 0.71 |
| 2 | Boone Jenner 1.19 | Taylor Hall 1.48 | Pavel Dorofeyev 1.14 | John Carlson 0.58 |
| 3 | Jiri Kulich 1.07 | William Carrier 1.26 | Jackson Blake 1.13 | Matthew Schaefer 0.54 |
| 4 | Jack Hughes 1.07 | Brady Tkachuk 1.24 | Josh Doan 1.12 | Jakob Chychrun 0.47 |
| 5 | Logan Stankoven 1.05 | Kyle Connor 1.18 | Gabe Perreault 1.09 | Cale Makar 0.45 |
| 6 | Jordan Staal 1.04 | Joel Farabee 1.14 | Adrian Kempe 1.08 | Roman Josi 0.44 |
| 7 | Tage Thompson 1.04 | Artturi Lehkonen 1.13 | David Pastrnak 1.06 | Zach Werenski 0.42 |
| 8 | Matthew Poitras 1.01 | Jeff Malott 1.07 | Josh Anderson 1.04 | Sean Walker 0.40 |
| 9 | Joel Eriksson Ek 1.01 | Jason Robertson 1.04 | Alex Laferriere 1.00 | Rasmus Dahlin 0.39 |
| 10 | Michael McCarron 1.01 | Dylan Holloway 1.02 | Rickard Rakell 0.96 | Philip Broberg 0.38 |

### Goalies

Goalies are ranked by goals saved: expected goals faced minus goals allowed at even strength. Minutes are not used, so the correction changed nothing here. The 2025-26 leaders are Logan Thompson (+28.4), Jeremy Swayman (+27.2), Ilya Sorokin (+20.6), Igor Shesterkin (+15.2), Scott Wedgewood (+14.0). This season’s are Linus Ullmark (+12.1), Brandon Bussi (+10.9), Ilya Sorokin (+9.7), Jesper Wallstedt (+8.6), Connor Hellebuyck (+8.4). Goals saved per shot barely carried over between the two seasons (r = 0.22, 45 goalies), so read the order as what happened, not who is best.

## 6. Players under 25

145 of the 601 ranked skaters were under 25. Their median rate rose from 0.50 to 0.63, but everyone’s rate rose, so place is what matters. 48 rose and 96 fell. The reason is usage: 42% of them played in the playoffs, against 53% of older skaters, and they spent 15% of regular-season time on special teams, against 17%. They held 37 of the 120 top-30 places before and hold 31 now.

Table 9. Best under 25, 2025-26 (age in brackets, then xG per 60)

|  | Centers | Left wings | Right wings | Defensemen |
|---|---|---|---|---|
| 1 | Jack Hughes (24) 1.13 | Cutter Gauthier (22) 1.15 | Seth Jarvis (24) 1.24 | Matthew Schaefer (18) 0.43 |
| 2 | Oliver Kapanen (22) 1.00 | Matt Boldy (24) 1.00 | Dylan Guenther (22) 1.14 | Luke Hughes (22) 0.36 |
| 3 | Connor Bedard (20) 0.97 | Zach Benson (20) 0.91 | Jackson Blake (22) 1.09 | Olen Zellweger (22) 0.35 |
| 4 | Dylan Cozens (24) 0.96 | Dylan Holloway (24) 0.87 | Josh Doan (24) 1.05 | Lane Hutson (21) 0.34 |
| 5 | Logan Stankoven (22) 0.94 | Emil Heineman (24) 0.85 | Beckett Sennecke (20) 1.01 | Brock Faber (23) 0.28 |
| 6 | Leo Carlsson (21) 0.89 | William Eklund (23) 0.82 | Jack Quinn (24) 0.96 | Ian Moore (24) 0.28 |
| 7 | Tim Stützle (24) 0.89 | Nick Robertson (24) 0.82 | Collin Graf (23) 0.93 | Owen Power (23) 0.27 |
| 8 | Matt Savoie (22) 0.88 | Elmer Soderblom (24) 0.80 | Jimmy Snuggerud (21) 0.89 | Justin Barron (24) 0.25 |
| 9 | Marco Kasper (21) 0.87 | Jake Neighbours (23) 0.75 | Mackie Samoskevich (23) 0.87 | Pavel Mintyukov (22) 0.25 |
| 10 | Ben Kindel (18) 0.87 | Alexis Lafrenière (24) 0.74 | Alex Laferriere (24) 0.84 | Brandt Clarke (22) 0.25 |

Rises among the young come from big roles: Carlsson, Stützle, Jarvis, Boldy and Hutson. Falls come from sheltered ones: Turcotte, Lapierre, Gabe Perreault (31 to 53) and Simon Nemec (27 to 49). A fall here is not a verdict on the player. It removes a bonus he had for not playing special teams.

Table 10. Best under 25, 2026-27 through December 22

|  | Centers | Left wings | Right wings | Defensemen |
|---|---|---|---|---|
| 1 | Mason McTavish (24) 1.24 | Trevor Connelly (20) 1.00 | Jackson Blake (23) 1.13 | Cole Hutson (20) 0.71 |
| 2 | Jiri Kulich (22) 1.07 | Cutter Gauthier (23) 0.95 | Gabe Perreault (21) 1.09 | Matthew Schaefer (19) 0.54 |
| 3 | Logan Stankoven (23) 1.05 | Will Cuylle (24) 0.95 | Ryan Leonard (22) 0.94 | Luke Hughes (23) 0.34 |
| 4 | Matthew Poitras (22) 1.01 | Zach Benson (21) 0.92 | Cole Knuble (22) 0.93 | Sam Rinzel (22) 0.34 |
| 5 | Oliver Kapanen (23) 1.00 | Aydar Suniev (22) 0.77 | Danila Yurov (23) 0.86 | Stian Solberg (21) 0.34 |
| 6 | Macklin Celebrini (20) 0.96 | Sandis Vilmanis (23) 0.76 | Luke Evangelista (24) 0.85 | Olen Zellweger (23) 0.33 |
| 7 | Wyatt Johnston (23) 0.93 | Lucas Raymond (24) 0.74 | Beckett Sennecke (21) 0.84 | Pavel Mintyukov (23) 0.32 |
| 8 | Marat Khusnutdinov (24) 0.92 | Ivar Stenberg (19) 0.69 | Dalibor Dvorsky (21) 0.82 | Zayne Parekh (20) 0.30 |
| 9 | Adam Fantilli (22) 0.89 | Juraj Slafkovský (22) 0.66 | Michael Brandsegg-Nygård (21) 0.81 | Simon Nemec (22) 0.30 |
| 10 | Ben Kindel (19) 0.88 | Matthew Knies (24) 0.62 | Jimmy Snuggerud (22) 0.77 | Daemon Hunt (24) 0.29 |

From last season to this one, the biggest gains are Mason McTavish (0.78 to 1.24) and Gabe Perreault (0.72 to 1.09). The biggest drops are Dylan Guenther (1.14 to 0.70) and Seth Jarvis (1.24 to 0.82). As a group, the 123 young skaters ranked in both seasons did not improve: the average change was +0.004, against −0.016 for older ones. On defense, two of this season’s top three are 20 or younger: Cole Hutson and Matthew Schaefer.

![Scatter plot of expected goals per 60 in 2025-26 against 2026-27 for young forwards.](figures/fig4-under25.png)

Figure 4. Forwards who were under 25 in 2025-26, last season against this one. Points above the dotted line have improved.

The model itself works about as well for young players. On this season’s shots its AUC is 0.745 for shooters under 25, against 0.748 overall. By position it is 0.724 for centers, 0.725 for left wings, 0.736 for right wings and 0.745 for defensemen.

## 7. Names worth checking by eye

These are places where the ranking may disagree with what you see. The live page, https://web-sepia-mu-21.vercel.app/rankings, shows the same lists with filters for position, season and age.

- Leon Draisaitl, 120th among centers, and Sidney Crosby, 114th. Both create a lot for others and score on the power play. The list counts neither. If they look absurdly low, that is a case for adding passing or on-ice results.
- Ross Colton, 7th among centers, with 7 goals on 15.1 expected. Is he getting real chances, or many ordinary shots close to the net?
- Bo Horvat, up from 11th to 4th, and Brock Nelson, up from 35th to 5th. Do they belong next to McDavid and Hughes as shot creators?
- Mason McTavish, first among centers this season at 1.24, with 10 even-strength goals.
- Cole Hutson, first among defensemen this season at 0.71 in 574 minutes. Is he playing like a fourth forward?
- Jeff Malott and Elmer Soderblom, 55th and 37th among left wings after falling. Do they look right in the middle of the list? Malott is 8th this season.

## 8. Limits

- The rankings use shots on goal by the player himself at even strength. Missed and blocked shots, passes, defending and power plays are left out.
- Position is the league’s label. A center who plays wing is still listed as a center.
- The rankings do not update each night. They cover games through December 22 and carry that date. Standings update nightly, but the update pauses while a separate league data download is running.
- The style groups on player pages were built on the old rate and have not been rebuilt.
- The game-winning goals board was removed, because the league box scores do not list them. Old links to single game pages that used the previous provider’s game numbers no longer open.
- The two-way ratings (RAPM) shown beside the rankings were not touched by this repair.
- 276 shift charts for 2026-27 were empty in the league’s feed and were filled from its printed shift reports.[^htm] In five games with both, 3,696 of 3,697 shifts were identical.
- Only regular-season games count. That was our choice while building, not part of the written plan.

## 9. How this was tested

Pass marks were written down and committed before anything was rebuilt or scored. Results are in Table 11. The comparisons in Sections 4 to 6 were planned as description, without pass marks, apart from the split of playoff minutes, which was added later. Y3 failed on its first run, with 95.3% of 2025-26 players within 1%, because one shift file also held another game. It passed once those rows were removed.

Table 11. Tests set in advance

| Test | Question | Found | Result |
|---|---|---|---|
| N1 | Does the method rebuild 2025-26 exactly? | 0 of 288 cells wrong | Pass |
| N2 | Does 2026-27 match the league table? | 0 of 288 wrong | Pass |
| N3 | Do last-ten records and streaks match? | 0 of 32 teams wrong | Pass |
| N4 | Do 2025-26 goals by period match? | 0 of 96 wrong | Pass |
| N5 | Do the scoring leaders match the league list? | All equal | Pass |
| N6 | Does every current-season page show its date? | Present | Pass |
| Y1 | Is the repaired shot model sound? | AUC 0.747, total within 2.4% | Pass |
| Y2 | Is it no worse than the live model? | Both limits missed | Fail |
| Y3 | Do the new minutes match box scores? | All within 1% | Pass |
| Y4 | Do five-on-five minutes match an earlier count? | r = 0.99995 | Pass |

Shot and shift data come from the league’s public feeds, with older seasons from the fastRhockey collection.[^fastr] The idea of expected goals for hockey players goes back at least to Macdonald.[^mac] Code, tests and outputs are in the project repository under staged/2026-12-current-season, staged/2026-12-xg-refit and staged/2026-12-before-after.

Brendan Waterval set the questions and directed the work. An AI assistant, Perplexity Computer, wrote the code, ran the tests and drafted this report. It has not been peer reviewed.

## References

- Evolving-Hockey. A new expected goals model for predicting goals in the NHL. https://evolving-hockey.com/blog/a-new-expected-goals-model-for-predicting-goals-in-the-nhl/
- Evolving-Hockey. Glossary: general terms. https://evolving-hockey.com/glossary/general-terms/
- HockeyStats. Expected goals methodology. https://hockeystats.com/methodology/expected-goals
- Macdonald, B. (2012). An expected goals model for evaluating NHL teams and players. https://hockeyanalytics.com/Research_files/NHL-Expected-Goals-Brian-Macdonald.pdf
- MoneyPuck.com. About and how it works. https://moneypuck.com/about.htm
- National Hockey League. Shift report, home team, game 20001, 2026-27. https://www.nhl.com/scores/htmlreports/20262027/TH020001.HTM
- National Hockey League. Skater leaders feed, 2026-27, read December 24, 2026. https://api-web.nhle.com/v1/skater-stats-leaders/20262027/2?categories=goals,assists,points&limit=20
- National Hockey League. Standings feed, read December 24, 2026. https://api-web.nhle.com/v1/standings/now
- SportsDataverse. fastRhockey NHL data. CC BY 4.0. https://github.com/sportsdataverse/fastRhockey-nhl-data

[^elg]: Evolving-Hockey. Glossary: general terms. https://evolving-hockey.com/glossary/general-terms/
[^hs]: HockeyStats. Expected goals methodology. https://hockeystats.com/methodology/expected-goals
[^evx]: Evolving-Hockey. A new expected goals model for predicting goals in the NHL. https://evolving-hockey.com/blog/a-new-expected-goals-model-for-predicting-goals-in-the-nhl/
[^mp]: MoneyPuck.com. About and how it works. https://moneypuck.com/about.htm
[^mac]: Macdonald, B. (2012). An expected goals model for evaluating NHL teams and players. https://hockeyanalytics.com/Research_files/NHL-Expected-Goals-Brian-Macdonald.pdf
[^std]: National Hockey League. Standings feed, read December 24, 2026. https://api-web.nhle.com/v1/standings/now
[^ldr]: National Hockey League. Skater leaders feed, 2026-27, read December 24, 2026. https://api-web.nhle.com/v1/skater-stats-leaders/20262027/2?categories=goals,assists,points&limit=20
[^htm]: National Hockey League. Shift report, home team, game 20001, 2026-27. https://www.nhl.com/scores/htmlreports/20262027/TH020001.HTM
[^fastr]: SportsDataverse. fastRhockey NHL data. CC BY 4.0. https://github.com/sportsdataverse/fastRhockey-nhl-data
