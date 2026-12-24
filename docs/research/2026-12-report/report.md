# Players, teams and coaches in public NHL data

What can be measured, what repeats, and what cannot be seen

Brendan Waterval. Draft for review, December 24, 2026.


## Abstract

A hockey player’s results depend on his teammates, his opponents and the system he plays in. This report asks how much of that public National Hockey League (NHL) data can separate. We rebuilt a player rating from every five-on-five stretch between line changes, added a term for each team, measured how teams shoot, and read how the puck entered the zone from the league’s goal tracking clips. We wrote down 35 pass-or-fail tests; 24 passed and 11 failed. The new rating of defensemen’s defense agrees between two halves of the games at r = 0.47 on average, against 0.35 for the design it replaced. Adding the new team’s term improved forecasts for traded players in 3 of 4 periods. Six of 22 shooting-style traits repeat, and style shifts more when the coach changes. The league’s event log cannot show zone entries, and three attempts to recover them or rushes from it failed. The goal clips can: 36.2% of 15,458 five-on-five goals came off the rush. A team’s rush share did not repeat between halves of a season (r = 0.17), so one season of it says little about the team.

## 1. Introduction

Hockey people know that a player can look worse on one team and better on the next without changing much himself. His partner changes, his role changes, and the coach asks for something different. A rating that ignores this gives the player credit or blame that belongs to his surroundings.

This report works through three questions. First, how well can a player’s own effect be separated from the players around him, and is there a further effect of the team? Second, do teams and coaches have a style that shows up again in other games? Third, how much of the way teams enter the zone and attack off the rush can be seen without hand-tracked data?

We report failures beside successes. Several ideas that sound right in hockey terms did not survive testing on this data, and in several cases the data, not the idea, was the limit.

## 2. Earlier work

Regularized plus-minus models rate every player at once, so that each rating accounts for teammates and opponents. Macdonald used ridge regression for this and found the estimates steadier from year to year than ordinary least squares.[^macdonald] Gramacy, Jensen and Taddy did the same for goals and found little evidence of extra effects between particular players.[^gramacy] Thomas and colleagues rated players through scoring rates and tested the 1,000 most-used pairs.[^thomas] Public versions today work from shifts and shot rates.[^evolving] HockeyViz also includes terms for the head coach.[^magnus] HockeyStats reports that forwards’ defense carries over from one season to the next less than their offense.[^hockeystats]

On coaching, Berry and Fowler used randomization tests and found that NHL coaches matter, apparently more for goals allowed than for goals scored.[^berry] Audas, Goddard and Rowe found that teams changing coach during a season did worse afterward than teams that did not, though the effect was short-lived.[^audas] On style, Stimson grouped NHL teams into four types from hand-tracked passing data.[^stimson] In football, Garrido and colleagues measured whether a team’s passing pattern is consistent and different from other teams’.[^garrido] A review of football style research reports one study in which teams’ passing patterns changed when the manager changed.[^plakias]

On zone entries, Tulsky and colleagues hand-tracked more than 300 games and found that carrying the puck in produced more than twice as many shots as dumping it in.[^tulsky] Sznajder’s All Three Zones project, also tracked by hand, put 47.8% of 2021-22 five-on-five goals off the rush.[^a3z] McCurdy estimates blue-line crossings from the league’s own event locations.[^traverse]

## 3. Data

Table 1. Data used

| Data | Used for | Main limit |
|---|---|---|
| Play-by-play[^fastr] and league shift charts,[^feed] 2010-11 to 2025-26 | Ratings, shot styles, event-log tests | Records shots, hits, faceoffs, giveaways and takeaways, not passes, recoveries or entries |
| Goal tracking clips, 2023-24 to 2025-26[^kervin] | How the puck got in before a goal | Goals only; clips run about 12 to 14 seconds[^feed] |
| Big Data Cup 2026, ten games[^bdc] | Hand-tagged entries (1,482) and tracking to grade our methods | Small; tracking comes from broadcast video; not for profit use[^bdclegal] |
| MoneyPuck[^moneypuck] | Outside check on ice time | Non-commercial use with credit |
| NHL EDGE[^edge] | Outside check on zone time | Season totals only |
| NHL Records[^records] | Which coach was behind the bench | Some games filed under a former club |
| Published rush figures: All Three Zones,[^a3z] Edgehalla,[^edgehalla] Glin[^glin] | Outside checks on rush goals | Definitions differ between sources |

The record itself changes over time. Shot locations shifted more in 2023-24 than in any of the 15 seasons examined by Knodell.[^shift] Logged giveaways rose from 15.4 to 30.0 a game between 2023-24 and 2024-25.[^edgehalla] We therefore compare teams with the rest of the league in the same season.

We also found faults in our own files. The largest was that five season files, labeled 2014 to 2018, each held the following season. All seasons were replaced before the rating and style results here were produced. The zone-entry tests, run earlier, picked seasons by game number and so avoided the fault. Appendix B lists every fault and correction.

## 4. Methods

Figure 1 shows which data feeds which method, and where each result is used.

![Flow chart from three data sources through four methods to what each one feeds.](figures/fig1-pipeline.png)

Figure 1. From public data to results. Orange marks results that failed a test or have a restricted use.

### 4.1 Rules for testing

Each claim was written down with its pass mark before the test was run, in the project’s own records. This is not a public registry, and some tests followed earlier looks at the same seasons. A failed test stayed failed. When a test had to be rerun because of a fault, we say so. Many tests ask whether a number repeats: we split games into two halves, compute it in each, and correlate the two. If a trait does not repeat within a season, it cannot describe a team or player.

### 4.2 Player ratings

We cut each game into stints, stretches of five-on-five play with no change of skaters, goalies, period or score. Four periods of three seasons gave 3,177,694 stints. Each stint has two rows, one for each team attacking. The model is:

> expected goals per hour = attackers’ offense − defenders’ defense + goalie + situation

The situation covers score, home ice, period, recent faceoff zone and season. Rows are weighted by time. Ridge penalties, set by cross-validation on whole games, pull ratings with little evidence toward zero. The design it replaced used one row per shot on net and only one team’s skaters, so it could not see how many shots a defenseman prevents.

### 4.3 Team terms

We then added one attacking and one defending term for each team in each season. A team term is whatever the players’ ratings do not explain. It can hold coaching and system, but also teammate quality the ratings missed. For each player who changed teams, we asked whether his rating plus his new team’s term forecast his next season’s on-ice results better than his rating alone. Only information from before the move was used.

### 4.4 Team and coach style

For 494 team-seasons we measured 22 traits of five-on-five shooting, 11 for and 11 against: where shots come from, who takes them, what type they are, and what came just before. We used road games only. A home scorer’s habits can look like a team’s style, because a team plays half its games in one rink.

### 4.5 Zone entries and rushes from the event log

If one event is in the neutral zone and the next is in the offensive zone, the puck crossed the blue line in between. We tested this idea, a model that estimates entries hidden between events, and a rule that marks rush shots. Each was graded against ten hand-tagged games. The author ruled on unclear cases: a dump-in played by the other team’s goalie is a failed entry. The hand tags contain 109 of these among 609 dump-ins.

### 4.6 Reading the goal clips

The clips give puck and player positions ten times a second.[^feed] The reader finds the scorer’s release, then the last time before it that the puck crossed the blue line. A logistic model decides whether the entry was controlled or dumped, from how close attackers stayed to the puck, its speed, and how deep it went. It was trained on five hand-tagged games and graded on the other five. A rush goal is a controlled entry with the release within 6 seconds, the time limit Edgehalla uses on the same clips.[^edgehalla]

## 5. Results

### 5.1 Player ratings and the team effect

The stint design was steadier for defensemen in all four periods (Figure 2A). Average agreement between halves was 0.47, against 0.35 before. Offense repeated at 0.57, 0.58, 0.58 and 0.51. Ice time matched MoneyPuck at r = 0.9998 for 940 skaters.

Traded players are the harder test. The rating forecast their next season slightly better than their raw on-ice results did, by 0.03 in correlation on average, and not at all in the last period. That is a pass, but a thin one.

![Two bar charts comparing the old and new designs, and ratings with and without the new team term.](figures/fig2-ratings.png)

Figure 2. Player ratings by three-season period. A: agreement between halves for defensemen. B: forecasts for players who changed teams.

Adding the new team’s term raised the correlation from 0.27 to 0.30, 0.38 to 0.49, and 0.26 to 0.47 in three periods, and left it at 0.37 in the other (Figure 2B). The groups are small, 89 to 119 players each. The result fits the hockey view that where a player lands affects how he looks. It does not show that the coach is the reason, because the outcome also includes his new linemates.

### 5.2 Team and coach style

As a set, the 22 traits failed. The median agreement between halves was 0.26, against a pass mark of 0.50. Six traits reached the 0.40 needed to be kept (Figure 3): shot pace for and against, the share of shots by defensemen for and against, slap-shot share and wide-angle share.

![Bar chart of 22 style traits ranked by split-half correlation.](figures/fig3-traits.png)

Figure 3. How well each style trait repeats, road games. Dark bars were kept. Point share, for, was 0.395 and missed the mark.

On those six, half a season was enough to pick the right team 24% of the time, against about 3% by chance. Style also moved more from one season to the next when the main coach had changed, across 148 changes in 462 season pairs. The difference was 0.095 (95% range 0.040 to 0.161), about a tenth of the usual year-to-year distance of 0.90. Coaching changes often come with roster changes. We held constant the share of skaters returning, but not who they were.

Evidence that style travels with a coach is weaker. A coach’s new team was closer to his old one than chance would give across 73 moves (p = 0.039). Two earlier runs were thrown out for errors in the coach list, and gave p = 0.13 and 0.07. We treat this as suggestive only.

The project’s team pages show each trait with a 95% band. On seasons not used to set them, the bands covered 95.3% to 97.6% of later values. Only 22% of trait values are clearly different from the league average. A list of similar teams failed its test and is not shown.

### 5.3 What the event log cannot show

Zone time inferred from events agreed with NHL EDGE at r = 0.80. Entries did not hold up. The method found 44% as many entries as were tagged by hand, and team counts correlated at only 0.49. The model for hidden entries matched the overall total but not which team had more (r = -0.02).

The rush rule marked 22.7% of 2021-22 five-on-five goals as rushes, against 47.8% by hand.[^a3z] When it marked a rush it was usually right (precision 0.69), but it found only 27% of them. Added to the expected goals model, it made predictions slightly worse. Most rushes leave nothing in the log between a play in one end and the shot in the other.

### 5.4 What the goal clips show

The clips agreed with the event log. The scorer’s position at release was a median of 3.0 feet from the logged shot. (Kervin’s own check, with a different way of finding the release, gave 1.9 feet.[^methods]) In all, 97.7% of 24,073 regular-season goals could be used. On the hand-tagged games, the reader found 91.0% of tracked entries; the same search ten seconds earlier found 10.4%. On five games it had not seen, its balanced accuracy for controlled against dumped entries was 0.866 (95% range 0.837 to 0.895).

Of 15,458 five-on-five goals, 36.2% came off the rush. The share was flat across three seasons: 35.5%, 36.9% and 36.1%. Edgehalla found about 35% on the same clips.[^edgehalla] Glin counted about 29% of non-empty-net goals in 2025-26 with a different rule,[^glin] and our team counts for that season match his at r = 0.84. The time limit matters: 4 seconds gives 29.8% and 10 seconds gives 41.0% (Figure 4A). Even at 10 seconds the share stays below the 47.8% counted by hand for 2021-22, so the definition or the season differs in some other way as well.

![Line chart of rush share by time limit and scatter plot of team rush share in odd and even games.](figures/fig4-goals.png)

Figure 4. Rush goals from the clips. A: league share by time limit. B: each team-season, odd games against even games.

The event log misses most of these goals. Our earlier rush rule finds 37% of them, and the flag inside the live shot model finds 1.1%. Edgehalla reports the same kind of gap.[^edgehalla]

As a team trait, rush share failed. Odd and even games agreed at only 0.17 (95% range -0.01 to 0.33). Teams ran from 26% to 47%, but the spread of 4.5 points is close to the 3.8 expected by chance from about 161 goals a team. Edgehalla also found that teams’ shares differ only a little more than luck would make them.[^edgehalla]

## 6. Difficulties and how we handled them

Several problems were not in the plan. This section covers the ones that changed the results or the direction. Appendix B is the full list.

### 6.1 Season files that held the wrong season

Five play-by-play files each held the season after the one in their name. No error appeared, because every file was complete and readable. The clue was the game number, which begins with its season. We replaced all 16 seasons and now check every file by game number instead of by name.

Our first check on the new files failed. It matched rows by event number, and found only 96.67% of them because the source had renumbered events in 725 games. Matching on game, period, clock, shooter and event found 99.997%. We kept the first check on record as a failure, because the second was designed after seeing it.

The rerun also shrank a result. The ratings had first been tested without 2013-14, on the seasons we had, and their average gain for traded players was 0.07. With all seasons, the source’s updated shot values and the periods first planned, it was 0.03. We cannot say which of those changes mattered most, and we report the later, smaller number.

### 6.2 Shared minutes that looked plausible

Some defense pairs and linemates showed far too much ice time together. We first blamed one fault: shifts from different periods were being counted as overlapping. There were six. Suzuki and Caufield fell from 3,156 shared minutes to 1,025, and the pairs we checked had been about 2.9 times too high on average. Our first two repairs also failed. What settled it was a second count, written separately and working second by second, which had to agree on every pair.

### 6.3 Zone entries that nobody records

We did not have the hand-tracked data that would answer the question directly. We therefore took ten hand-tagged games, removed events until they resembled the league’s log, and asked which entries could still be found. Of every 100, 33 were found within ten seconds. Another 39 left no trace, 21 were hidden because the puck’s earlier exit was never logged, and 7 were found at the wrong time. A better model could not repair this, because the information was missing.

Some cases needed a hockey ruling, not a formula. If the other team’s goalie plays a dump-in, the author ruled that it is a failed entry. That raised the carried share of successful entries from 48.7% to 52.5%. A puck carried over the line and dumped in the same second was ruled a carry, but it happened only 6 times.

### 6.4 Rushes, and changing the data instead of the model

We fitted the rush rule’s time window to come as close as possible to the hand count. Even the longest window allowed, 15 seconds, found under half as many rush goals. We stopped adjusting the rule and looked for data that shows the puck. The league’s goal clips do, at the cost of covering goals only. Since those clips have no hand tags, we trained and graded the reader on the ten tagged games, then compared its totals with two published counts.

A reader that searches a short clip can find an entry by accident. We ran the same search ten seconds too early as a control. It found 10.4%, against 91.0% at the right time.

### 6.5 Separating a player from his team and coach

Players, teammates, system and coach change together, so no single season can separate them. Players who changed teams gave the best available test. Coaches were harder. The first list of coaches was cut off at 1,000 rows, and the second put two coaches in the wrong seasons. We threw out both runs without changing the test. The result then passed, but it moved from p = 0.13 to 0.039 as the list was corrected, so it depends on a few coaches. We call it suggestive for that reason.

### 6.6 What we would do again

- Write the pass mark before the test, and keep the failures. Eleven failed tests shaped this report as much as the passes did.
- Check important numbers a second way, with separate code or an outside source. Files that load and numbers that look reasonable can still be wrong.
- Ask whether a number repeats before explaining it. Team rush share ran from 26% to 47%, which looks like style, but most of that spread is chance.
- When a method fails, ask first whether the data contains the answer.

## 7. Discussion

The first question gets a qualified yes. A player’s effect can be separated from his teammates and opponents well enough to repeat, and more so than before for defensemen. There is also a team effect on top of the players, and knowing the new team’s helped the forecast in three of the four groups of traded players. For a player who struggled on one team, the useful question is therefore “how does he rate once his surroundings are accounted for, and what is he moving into?”

The second question gets a narrower yes. Teams differ reliably in how often they shoot and who does the shooting. They do not differ reliably, in half a season of public data, in slot share, rebounds, rush share or tips. A full “fingerprint” of how a team enters, shoots and scores is not available from these sources. The part that is available moves somewhat with the coach.

The third question splits by source. The event log cannot count entries or rushes. The goal clips can describe how goals were scored, but only goals. A high rush share could mean many rushes, good finishing on them, or few goals of other kinds, and the clips cannot say which.

## 8. Limitations

- The tests were written down in the project’s own files on the same day they were run, not on a public registry. The player rating tests were run first without the missing 2013-14 season and repeated after the files were fixed, so the second pass is not a fresh test.
- With 35 tests, some passes near the line may be luck. The coach travel result (p = 0.039) and the traded-player gain are the most exposed.
- The six style traits were chosen on the same seasons used to describe teams with them.
- The team term mixes system, coaching and teammate quality. Nothing here isolates a coach’s effect.
- All hand-tagged evidence comes from ten games. The event log for those games was simulated by thinning the tags.
- The reader was graded on broadcast-derived tracking, while the league clips come from the league’s own system. No hand tags exist for the league clips. In grading, it called 16% of controlled entries dumped and 11% of dump-ins controlled.
- 5.2% of goals have less than 6 seconds of puck track and no entry in it, so some rushes are missed. Without short clips the share is 37.4%.
- The league-share and team-count checks compare our reader with others using the same clips. They test the reader, not the clips.
- The live shot model was trained before the season labels were fixed. A refit on corrected seasons did worse, so the live model was kept.

## 9. Next steps

- Grade the reader on real league clips. A list of 24 goals with replay links is ready for the author to judge.
- Test the shot model again on corrected seasons under a new written plan.
- Separate coach from roster by following coaches and players who moved at different times.
- If a season of hand-tracked entries becomes available, test entry style as a team trait directly. Public data cannot answer it.

## Data, code and authorship

Code, outputs, test plans and results are in the project repository, which is private. Results are indexed in docs/README.md. Clips and hand-tagged data are available from their publishers under their own terms. Big Data Cup data may be used only for work that is not for profit, and MoneyPuck data requires credit.

Brendan Waterval set the questions, supplied the hockey rulings on unclear zone entries and directed the work. An AI assistant, Perplexity Computer, wrote the analysis code, ran the tests, searched the literature and drafted this report. This is a draft for the author’s review and has not been peer reviewed.

## References

- Audas, R., Goddard, J., and Rowe, W. G. (2006). Modelling employment durations of NHL head coaches: turnover and post-succession performance. Managerial and Decision Economics, 27(4), 293-306. Abstract read. https://onlinelibrary.wiley.com/doi/10.1002/mde.1259/abstract
- Berry, C. R., and Fowler, A. (2021). Leadership or luck? Randomization inference for leader effects in politics, business, and sports. Science Advances, 7(4), eabe3404. https://pmc.ncbi.nlm.nih.gov/articles/PMC7817108/
- Big Data Cup (2026). Big Data Cup 2026 data. https://github.com/bigdatacup/Big-Data-Cup-2026
- Big Data Cup (2026). Terms of use. https://github.com/bigdatacup/Big-Data-Cup-2026/blob/main/legal.md
- Edgehalla Research (2026). Is the rush dying in the NHL? October 29, 2026. https://www.edgehalla.com/nhl/data-stories/nhl-rush-chances-history
- Evolving-Hockey. Reviving regularized adjusted plus-minus for hockey. https://evolving-hockey.com/blog/reviving-regularized-adjusted-plus-minus-for-hockey/
- Garrido, D., Antequera, D. R., Busquets, J., López del Campo, R., Resta Serra, R., Jos Vielcazat, S., and Buldú, J. M. (2020). Consistency and identifiability of football teams: a network science perspective. Scientific Reports, 10, 19735. https://www.nature.com/articles/s41598-020-76835-3
- Glin, D. (2026). Defining rush goals with puck tracking data. May 4, 2026. https://danielglin.github.io/jekyll/update/2026/05/04/defining-rush-goals-puck-tracking-data.html
- Gramacy, R. B., Jensen, S. T., and Taddy, M. (2013). Estimating player contribution in hockey with regularized logistic regression. Journal of Quantitative Analysis in Sports, 9(1), 97-111. Preprint read, arXiv:1209.5026. https://arxiv.org/html/1209.5026v2
- HockeyStats. RAPM methodology. https://hockeystats.com/methodology/rapm
- Kervin, E. (2026). NHL goal event tracking data [data set]. Zenodo. MIT License. https://doi.org/10.5281/zenodo.21608977
- Kervin, E. (2026). NHL tracking pipeline: data sources. https://github.com/eker3777/nhl-tracking-pipeline/blob/main/docs/DATA_SOURCES.md
- Kervin, E. (2026). NHL tracking pipeline: methods. https://github.com/eker3777/nhl-tracking-pipeline/blob/main/docs/METHODS.md
- Knodell, A. (2024). Something strange is going on with the NHL’s play-by-play. Puck Over the Glass, December 19, 2024. https://puckovertheglass.substack.com/p/something-strange-is-going-on-with
- Macdonald, B. (2012). Adjusted plus-minus for NHL players using ridge regression with goals, shots, Fenwick, and Corsi. Journal of Quantitative Analysis in Sports. Preprint read, arXiv:1201.0317. https://arxiv.org/html/1201.0317
- McCurdy, M. B. (2024). Blueline traversals. HockeyViz, May 1, 2024. https://hockeyviz.com/txt/bluelineTraversals
- McCurdy, M. B. (2025). The Magnus prediction model, version 9. HockeyViz, August 27, 2025. https://hockeyviz.com/txt/magnus9EV
- MoneyPuck.com. Data downloads. Free for non-commercial use with credit. https://moneypuck.com/data.htm
- NHL.com (2024). Arniel hired as coach of Jets, replaces retired Bowness. May 27, 2024. https://www.nhl.com/news/winnipeg-jets-name-scott-arniel-coach
- National Hockey League. NHL EDGE advanced stats. https://www.nhl.com/nhl-edge/
- National Hockey League. NHL Records: coaches. https://records.nhl.com/coaches/78
- Plakias, S., Moustakidis, S., Kokkotis, C., Tsatalas, T., Papalexi, M., Plakias, D., Giakas, G., and Tsaopoulos, D. (2023). Identifying soccer teams’ styles of play: a scoping and critical review. Journal of Functional Morphology and Kinesiology, 8(2), 39. https://pmc.ncbi.nlm.nih.gov/articles/PMC10123610/
- SportsDataverse. fastRhockey NHL data. CC BY 4.0. https://github.com/sportsdataverse/fastRhockey-nhl-data
- Stimson, R. (2017). Identifying team playing styles with clustering. Hockey Graphs, May 15, 2017. https://hockey-graphs.com/2017/05/15/identifying-team-playing-styles-with-clustering/
- Sznajder, C. (2024). What a rush. All Three Zones, October 4, 2024. https://allthreezones.substack.com/p/what-a-rush
- Thomas, A. C., Ventura, S. L., Jensen, S. T., and Ma, S. (2013). Competing process hazard function models for player ratings in ice hockey. Annals of Applied Statistics, 7(3), 1497-1524. https://faculty.wharton.upenn.edu/wp-content/uploads/2015/07/shanejensen.hazardhockey.2013.pdf
- Tulsky, E., Detweiler, G., Spencer, R., and Sznajder, C. (2013). Using zone entry data to separate offensive, neutral, and defensive zone performance. https://hockeyanalytics.com/Research_files/Using%20Zone%20Entry%20Data%20To%20Separate%20Offensive,%20Neutral,%20And%20Defensive%20Zone%20Performance.pdf

## Appendix A. Test results

24 of 35 tests passed. In the table, r is a correlation and AUC measures how well a model ranks goals above other shots (0.5 is chance). Tests E2, E4, R2, G2 and G3 rest on the ten hand-tagged games. Two further items were recorded without a pass mark of their own: whether to show rush rates on the project’s site (R5, removed after R1 and R2 failed) and how close each trait stays when a coach moves (P4, reported only).

Table A1. Tests, pass marks and results

| Test | What it asked | Needed | Found | Result |
|---|---|---|---|---|
| S0 | Stint model recovers known answers; ice time against MoneyPuck | r ≥ 0.95; r ≥ 0.99 | r ≥ 0.996; 0.9998 | Pass |
| S1 | Defensemen’s defensive rating repeats between halves | Beats old design in 4 of 4; mean ≥ 0.40 | 4 of 4; mean 0.47 against 0.35 | Pass |
| S2 | Offensive rating repeats between halves | ≥ 0.55 in 3 of 4 | 3 of 4 (0.57, 0.58, 0.58 and 0.51) | Pass |
| S3 | Traded players: rating beats raw on-ice results | Mean difference above 0 | Mean +0.03 | Pass |
| S4 | Goalie terms help predict goals minus expected goals | 3 of 4 | 4 of 4 | Pass |
| S5 | Career list is believable | McDavid in top 8; 2 of 8 named players in top 10 | McDavid 1; 3 of 8 | Pass |
| T1 | Team terms improve held-out fit | 4 of 4 | 4 of 4 | Pass |
| T2 | New team’s term improves forecasts for traded players | 3 of 4 | 3 of 4 | Pass |
| E1 | Inferred offensive-zone time against NHL EDGE | r ≥ 0.70 | 0.80, 593 skaters | Pass |
| E2 | Inferred entries against hand tags | r ≥ 0.60 | 0.49 | Fail |
| E3 | Crossing ratings repeat between halves | Mean ≥ 0.40 for each of 4 | 0.46 to 0.55 | Pass |
| E4 | Hidden entries estimated by a model | r ≥ 0.60 | -0.02 | Fail |
| F1 | 22 style traits repeat between halves | Median r ≥ 0.50 | 0.26; 6 traits reach 0.40 | Fail |
| F2 | A team can be recognized from its other half season | ≥ 20% | 24.1% | Pass |
| F3 | Style moves more when the coach changes | 95% range above 0 | 0.095 (0.040 to 0.161) | Pass |
| F4 | Style travels with the coach | p < 0.05 | p = 0.039; third run | Pass |
| C | Shared minutes for player pairs match an independent count | Every pair | 1,920 of 1,920 pairs | Pass |
| D1 | Every season file holds its own season | Exact | Exact | Pass |
| D2 | Rows matched after the season fix, by event number | ≥ 99.5% | 96.67% | Fail |
| D2b | Rows matched by content (added after D2 failed) | ≥ 99.5% | 99.997% | Pass |
| X1 | Refitted shot model meets the original standards | AUC ≥ 0.70 and two others | AUC 0.7322 | Pass |
| X2 | Refitted shot model is no worse than the live one | AUC within 0.002 | 0.7322 against 0.7482 | Fail |
| R1 | Rush rule matches hand-tracked origins | 65% ± 10 from defensive zone; 51% ± 10 turnovers | 75.7%; 54.2% | Fail |
| R2 | Rush rule matches hand tags | Precision and recall ≥ 0.60 | 0.69 and 0.27 | Fail |
| R3 | New rush input improves the shot model | 95% range above 0 | AUC -0.0019 (-0.0029 to -0.0009) | Fail |
| R4 | Replace the live shot model | R3 and four checks | R3 failed | Fail |
| P1 | Six traits recounted by separate code | Shares within 0.001, pace within 0.1 | Identical | Pass |
| P2 | 95% bands are honest on later seasons | Cover 90% to 98% | 95.3% to 97.6% | Pass |
| P3 | Closest-match list repeats | Mean rank ≤ 0.35 | 0.367 | Fail |
| G1 | Goal clips agree with the event log | Median ≤ 4 ft; ≥ 97% usable | 3.0 ft; 97.7% | Pass |
| G2 | Reader finds hand-tagged entries | ≥ 85% | 91.0% | Pass |
| G3 | Reader separates controlled from dumped | Balanced accuracy ≥ 0.80 | 0.866 | Pass |
| G4 | League rush share against Edgehalla | Within 5 points of 35% | 36.2% | Pass |
| G5 | Team rush counts against Glin | r ≥ 0.70 | 0.84 | Pass |
| G6 | Team rush share repeats between halves | r ≥ 0.40 | 0.17 | Fail |

## Appendix B. Faults and corrections

Table B1. Faults found in the project’s data and code

| Fault | Correction |
|---|---|
| Season files labeled 2014 to 2018 each held the following season; 2013-14 was missing and 2018-19 was counted twice | All 16 seasons replaced with corrected copies and checked by game number |
| Shared minutes for player pairs were too high, from six separate faults, including shifts in different periods counted as overlapping | Rebuilt; all 1,920 published pairs match an independent count |
| A name-matching shortcut linked 14 skaters’ ratings to another player’s page | Links rebuilt from league player numbers |
| The coach list stopped at its first 1,000 rows, and two coaches were placed in the wrong seasons | Two runs discarded; full list used; both coaches set by hand |
| Rick Bowness’s 2022-24 Winnipeg games were filed under the original Jets[^records] | Corrected after checking NHL.com;[^bowness] the coach travel test changed from 72 moves and p = 0.032 to 73 moves and p = 0.039 |
| One shift file also contained another game | Extra game removed |

[^berry]: Berry, C. R., and Fowler, A. (2021). Leadership or luck? Randomization inference for leader effects in politics, business, and sports. Science Advances, 7(4), eabe3404. https://pmc.ncbi.nlm.nih.gov/articles/PMC7817108/
[^audas]: Audas, R., Goddard, J., and Rowe, W. G. (2006). Modelling employment durations of NHL head coaches: turnover and post-succession performance. Managerial and Decision Economics, 27(4), 293-306. Abstract read. https://onlinelibrary.wiley.com/doi/10.1002/mde.1259/abstract
[^macdonald]: Macdonald, B. (2012). Adjusted plus-minus for NHL players using ridge regression with goals, shots, Fenwick, and Corsi. Journal of Quantitative Analysis in Sports. Preprint read, arXiv:1201.0317. https://arxiv.org/html/1201.0317
[^gramacy]: Gramacy, R. B., Jensen, S. T., and Taddy, M. (2013). Estimating player contribution in hockey with regularized logistic regression. Journal of Quantitative Analysis in Sports, 9(1), 97-111. Preprint read, arXiv:1209.5026. https://arxiv.org/html/1209.5026v2
[^thomas]: Thomas, A. C., Ventura, S. L., Jensen, S. T., and Ma, S. (2013). Competing process hazard function models for player ratings in ice hockey. Annals of Applied Statistics, 7(3), 1497-1524. https://faculty.wharton.upenn.edu/wp-content/uploads/2015/07/shanejensen.hazardhockey.2013.pdf
[^evolving]: Evolving-Hockey. Reviving regularized adjusted plus-minus for hockey. https://evolving-hockey.com/blog/reviving-regularized-adjusted-plus-minus-for-hockey/
[^magnus]: McCurdy, M. B. (2025). The Magnus prediction model, version 9. HockeyViz, August 27, 2025. https://hockeyviz.com/txt/magnus9EV
[^hockeystats]: HockeyStats. RAPM methodology. https://hockeystats.com/methodology/rapm
[^traverse]: McCurdy, M. B. (2024). Blueline traversals. HockeyViz, May 1, 2024. https://hockeyviz.com/txt/bluelineTraversals
[^garrido]: Garrido, D., Antequera, D. R., Busquets, J., López del Campo, R., Resta Serra, R., Jos Vielcazat, S., and Buldú, J. M. (2020). Consistency and identifiability of football teams: a network science perspective. Scientific Reports, 10, 19735. https://www.nature.com/articles/s41598-020-76835-3
[^plakias]: Plakias, S., Moustakidis, S., Kokkotis, C., Tsatalas, T., Papalexi, M., Plakias, D., Giakas, G., and Tsaopoulos, D. (2023). Identifying soccer teams’ styles of play: a scoping and critical review. Journal of Functional Morphology and Kinesiology, 8(2), 39. https://pmc.ncbi.nlm.nih.gov/articles/PMC10123610/
[^stimson]: Stimson, R. (2017). Identifying team playing styles with clustering. Hockey Graphs, May 15, 2017. https://hockey-graphs.com/2017/05/15/identifying-team-playing-styles-with-clustering/
[^tulsky]: Tulsky, E., Detweiler, G., Spencer, R., and Sznajder, C. (2013). Using zone entry data to separate offensive, neutral, and defensive zone performance. https://hockeyanalytics.com/Research_files/Using%20Zone%20Entry%20Data%20To%20Separate%20Offensive,%20Neutral,%20And%20Defensive%20Zone%20Performance.pdf
[^a3z]: Sznajder, C. (2024). What a rush. All Three Zones, October 4, 2024. https://allthreezones.substack.com/p/what-a-rush
[^edgehalla]: Edgehalla Research (2026). Is the rush dying in the NHL? October 29, 2026. https://www.edgehalla.com/nhl/data-stories/nhl-rush-chances-history
[^glin]: Glin, D. (2026). Defining rush goals with puck tracking data. May 4, 2026. https://danielglin.github.io/jekyll/update/2026/05/04/defining-rush-goals-puck-tracking-data.html
[^kervin]: Kervin, E. (2026). NHL goal event tracking data [data set]. Zenodo. MIT License. https://doi.org/10.5281/zenodo.21608977
[^methods]: Kervin, E. (2026). NHL tracking pipeline: methods. https://github.com/eker3777/nhl-tracking-pipeline/blob/main/docs/METHODS.md
[^feed]: Kervin, E. (2026). NHL tracking pipeline: data sources. https://github.com/eker3777/nhl-tracking-pipeline/blob/main/docs/DATA_SOURCES.md
[^bdc]: Big Data Cup (2026). Big Data Cup 2026 data. https://github.com/bigdatacup/Big-Data-Cup-2026
[^bdclegal]: Big Data Cup (2026). Terms of use. https://github.com/bigdatacup/Big-Data-Cup-2026/blob/main/legal.md
[^fastr]: SportsDataverse. fastRhockey NHL data. CC BY 4.0. https://github.com/sportsdataverse/fastRhockey-nhl-data
[^moneypuck]: MoneyPuck.com. Data downloads. Free for non-commercial use with credit. https://moneypuck.com/data.htm
[^edge]: National Hockey League. NHL EDGE advanced stats. https://www.nhl.com/nhl-edge/
[^shift]: Knodell, A. (2024). Something strange is going on with the NHL’s play-by-play. Puck Over the Glass, December 19, 2024. https://puckovertheglass.substack.com/p/something-strange-is-going-on-with
[^records]: National Hockey League. NHL Records: coaches. https://records.nhl.com/coaches/78
[^bowness]: NHL.com (2024). Arniel hired as coach of Jets, replaces retired Bowness. May 27, 2024. https://www.nhl.com/news/winnipeg-jets-name-scott-arniel-coach
