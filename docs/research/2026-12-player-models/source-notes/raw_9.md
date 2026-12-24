source: https://www.edgehalla.com/nhl/prop-lab/line-chemistry-vs-stacking

NHL Line Stacking in DFS: Chemistry vs Correlation | Edgehalla

- ResearchProp Lab, betting research, faceoffs, referees and more NHL tools
- Season plannersFantasy playoffs, draft prep, category specialists, ice-time trends and trades
- Fantasy basketball

1. Home›
2. NHL›
3. Prop Lab›
4. NHL DFS Stacking Works. “Chemistry” Is Mostly Noise.

On this page

1. Why stacking is a thing
2. Is there special chemistry on top of that?
3. What about playing better together?
4. How to build NHL DFS stacks
5. Show the work
6. FAQ
7. More in Speed, faceoffs, lines and goalies
8. Related
9. Sources

Prop Lab/Speed, faceoffs, lines and goalies

# NHL DFS Stacking Works. “Chemistry” Is Mostly Noise.

We measured how every pair of NHL teammates scored together across nine seasons. Stacking linemates is supported by the data for a simple, structural reason. The idea that two specific players have a special connection barely survives a second season.

Verdict: Mixed

By Edgehalla Research·Published October 11, 2026·6 min read

## Key takeaways
- Forward linemates’ DraftKings points correlate at **.27–.30** every season. Teammates who are not linemates correlate at only **.02–.03**.
- The reason is structural: when one linemate scores, the other often gets an assist. That link is stable, so stacking linemates is sound.

- A pair’s extra correlation beyond its type repeats next season at only **r .05–.12**. Predicting next year from a pair’s own history was no better than using the league average for its type.

More takeaways below

- Defense pairs and forward–defense pairs correlate much less (**.05–.12** and **.07–.10**), so they add less to a stack.
Use the toolLine chemistry and DFS stacksLinemate correlations and stacks, shrunk toward what actually repeats.→
Nothing from this article is bet live. What we do test, with every result: Live tests · Betting test · Model vs market.

On this page+1. Why stacking is a thing
2. Is there special chemistry on top of that?
3. What about playing better together?
4. How to build NHL DFS stacks
5. Show the work
6. FAQ
7. More in Speed, faceoffs, lines and goalies
8. Related
9. Sources

## Why stacking is a thing

In daily fantasy (DFS), a stack is a group of players from the same team, usually the same line. If the line has a big night, every piece of the stack scores. You need that kind of upside to win a large contest.

Stacking only works if the players’ points move together. So we measured it. For every pair of NHL teammates with at least 50 minutes together at 5-on-5, in every season since 2017-18, we computed the game-by-game correlation of their DraftKings points.

### How much do teammates’ DraftKings points move together?

Typical game-by-game correlation by pair type

Forward linemates correlate about 0.27 to 0.30; non-linemate teammates only 0.02 to 0.03.

Forward linematesEvery season

.27–.30

Forward + defenseman

.07–.10

Defense partners

.05–.12

Teammates, not linematesBaseline

.02–.03

00.4

Range across NHL seasons 2017-18 to 2025-26; bar length shows the midpoint of each range. Pairs with 50+ minutes together at 5-on-5. DraftKings scoring without the shorthanded-point and shootout bonuses.

Forward linemates sit at .27–.30 in every season we checked. That is about ten times the baseline for teammates who do not share a line. The link is real and stable.

The reason is boring. Hockey goals usually come with one or two assists, and the people most likely to get them are the scorer’s linemates. Power-play units add to it. When the line scores, several stack members get paid at once.

## Is there special chemistry on top of that?

The popular idea goes further. Some pairs supposedly “just click,” so their points move together even more than normal linemates. If that were true, a pair’s extra correlation would show up again the next season.

We tested it across eight season-to-season comparisons. For each pair, we took its correlation minus the typical value for its type, then checked whether that gap repeated the following season.

### Does a pair’s “extra chemistry” repeat?

Year-over-year correlation of a pair’s DK correlation minus its pair-type average

Table

A pair’s extra correlation barely repeats: r 0.05 to 0.12 depending on pair type.

Forward–forward

.07

Forward–defense

.05

Defense–defense

.12

01

Eight season-to-season comparisons, 2017-18 to 2025-26. Pairs: forward–forward n 701; forward–defense n 1,900; defense–defense n 184. An r of 1 would mean a pair’s chemistry carries over perfectly; 0 means not at all.

It barely does. The year-over-year correlation was .07 for forward pairs, .05 for forward–defense pairs and .12 for defense pairs. Even the forward pairs with the highest chemistry scores (top quarter) correlated only .30 the next season, against .26 for the bottom quarter.

The cleanest test is prediction. We tried to forecast each pair’s correlation next season three ways: its own raw number, a shrunk version of it, or just the league average for its pair type.

### Forecasting next season’s pair correlation

Mean squared error (lower is better)

Table

The pair’s own raw number was the worst forecast; the league average for its type did as well as anything.

Forward–forward

Pair’s raw number

0.1

Shrunk estimate

0

Pair-type average

0

Forward–defense

Pair’s raw number

0.1

Shrunk estimate

0

Pair-type average

0

Defense–defense

Pair’s raw number

0

Shrunk estimate

0

Pair-type average

0

00.1

- Pair’s raw number
- Shrunk estimate
- Pair-type average
Across eight season-to-season comparisons, 2017-18 to 2025-26. Shrunk = empirical-Bayes estimate pulled toward the pair-type average.

Shrinking a pair’s raw number cut the forecast error by about 45%. And the shrunk estimate was no better than ignoring the pair entirely and using the average for its type. In plain terms: knowing which two players they are adds almost nothing.

Myth

Verdict: stacking is real, “chemistry” is mostly a myth

Linemates correlate because they share goals, and that is stable. A specific pair’s special connection beyond that barely repeats. Our chemistry tool shows raw pair numbers with their uncertainty, but ranks stacks on what repeats.

## What about playing better together?

Fantasy correlation is one question. Whether a pair creates more chances together than apart is another. Here the signal is a bit stronger, though still modest.

A pair’s shrunk “with you vs without you” lift in expected goals for per 60 minutes repeated year to year at r .14–.28. Its lift in expected-goals share repeated at r .08–.21. So some pairs do drive more offence together, but the effect is small and noisy. Lines also change often, which shortens how long any of it is useful.

## How to build NHL DFS stacks
1. **Start from the line.** Confirm who is actually together tonight on line combinations today. A broken line breaks the correlation.
2. **Stack forwards who both score.** The value of a stack is shared upside, so combined scoring matters more than any pair’s past correlation. The top 2025-26 stacks by that measure were MacKinnon + Necas, Draisaitl + McDavid and Kucherov + Hagel.

3. **Add a defenseman for the power play, not for even strength.** Forward–defense correlation is only .07–.10 overall, so a shared power-play unit is the usual reason to add one.
4. **Do not pay up for “chemistry.”** A pair that ran hot together last season is not more likely to do it again than a normal pair of linemates.

Related: the faceoff matchups article covers the other team-play “matchup” people overrate, and game script myths covers garbage-time scoring.

Note

If you bet

Set a budget you can afford to lose. If betting stops being fun, free help is available: Responsible Gambling Council, ConnexOntario at 1-866-531-2600, or the National Council on Problem Gambling (1-800-GAMBLER).

## Show the work
- **Tests written down**
  Not in advance (exploratory)
- **Results computed**
  October 3, 2026

Exploratory, not pre-registered. Every regular season from 2017-18 to 2025-26, scored as eight out-of-sample season-to-season comparisons: each season’s pair numbers predict the next season.

Every test we graded

|Test|Result|Verdict|
|--|--|--|
|Forward linemates’ DraftKings points move together|r .27–.30 every season|Real|
|Teammates who are not linemates|r .02–.03|Baseline|
|Forward–defense and defense pairs|r .07–.10 and .05–.12|Weaker|
|A pair’s extra correlation repeats next season|r .07 forwards (n 701), .05 F–D (n 1,900), .12 D–D (n 184)|Barely|

|A pair’s own history beats its type average|next-season squared error .0279 vs .0281 (F–F), .0299 vs .0301 (F–D), .0220 vs .0223 (D–D)|Myth|

More tests below

Rows 6–8 of 8

|Test|Result|Verdict|
|--|--|--|
|Shrinking beats a pair’s raw correlation|about 45% lower error (raw .050 / .056 / .043)|Real|
|Top-quartile forward pairs stay higher next season|next-season r .30 vs .26 for the bottom quartile|Small|
|A pair’s on-ice lift repeats|year to year r .14–.28 (xGF/60), .08–.21 (xG share)|Weak|

## Frequently asked questions

### Should you stack linemates in NHL DFS?
+
Yes. Forward linemates’ DraftKings points correlated .27–.30 in every season from 2017-18 to 2025-26, against .02–.03 for teammates who are not linemates. When one scores, the other often gets an assist.

### Do some NHL linemates have special chemistry?
+
Not in a way you can bet on. A pair’s correlation beyond the normal linemate level repeated the next season at only r .05–.12, and forecasting from the pair’s own history was no better than using the league average for its pair type.

### What is a normal DraftKings correlation between NHL linemates?
+
About .27 to .30 for two forwards on the same line. Forward–defense pairs run .07–.10 and defense partners .05–.12. Teammates who do not share a line run .02–.03.

### Should you stack a defenseman with forwards in NHL DFS?
+
Only with a reason, usually a shared power-play unit. At even strength, forward–defense pairs correlate .07–.10, much less than forward linemates at .27–.30.

### Do some NHL pairs create more chances together?

A little. A pair’s shrunk with-vs-without lift in expected goals for per 60 minutes repeated year to year at r .14–.28. That is a real but modest signal, and line changes limit how long it lasts.

## More in Speed, faceoffs, lines and goalies
- Verdict: Exploratory

  ### Who Benefits When an NHL Top-Liner Gets Hurt? Measuring the Real Bump
- Verdict: Mixed

  ### How Much of a Goalie’s Save Percentage Is the Goalie?
- Verdict: Mixed

  ### The Best and Worst NHL Teams for Goalies: Boston Helps Most, Philadelphia Hurts Most
- Verdict: Mixed

  ### When a Good Goalie Joins a Bad Team for Goalies, Save % Drops About .007. The Team Explains Part of It, and Luck Plays a Part
- Verdict: Mixed

  ### NHL Faceoff Matchups: Ignore the Head-to-Head, Watch the Hands
- Verdict: Myth

  ### Does Playoff Hockey Reward Hitters Over Speed? We Tested Five Postseasons

All Prop Lab research →

## Keep reading
- NHL faceoff head-to-head matchups →Why handedness and dot side beat raw head-to-head records.
- Momentum, game script and garbage time →Which in-game hockey stories hold up in the data, and which are coin flips.
- Do faster NHL teams win more? →NHL EDGE skating speed, expected goals, and a small moneyline lean we are tracking.

- NHL Prop Lab: hockey betting edges and myths →The full hockey research hub: what survived testing, what failed, and what we are tracking live.

## Sources and method
1. NHL stats (NHL.com)
2. NHL API reference (community documentation)
3. Empirical Bayes shrinkage
4. Responsible Gambling Council (Canada)
5. ConnexOntario (1-866-531-2600)
6. National Council on Problem Gambling (1-800-GAMBLER)

Research and analysis, not betting advice. Past results do not guarantee future returns; bet only what you can afford to lose.

See Edgehalla first when you search. Add Edgehalla as a preferred source on Google

© 2026 Edgehalla. Sharpen your insight. Enter Edgehalla.

Free fantasy hockey tools and NHL analytics. Not affiliated with the NHL or any fantasy platform.