source: https://hockeystats.com/methodology/box-war

Box WAR Explained | HockeyStats.com

Methodology/Box WAR

# BOX WAR

Player evaluation for small samples, from a few weeks of games down to a single game

By HockeyStats.com

## Introduction

We released HockeyStats WAR (Wins Above Replacement) nearly 6 years ago, in December of 2020. Since then, it has grown tremendously, beyond what we ever imagined. While WAR hasn't reached hockey's cultural zeitgeist the same way it has in baseball, we are still incredibly proud to say that our WAR-based Player Cards have been viewed by millions and appeared in articles on Sportsnet, TSN, and NHL dot com.

Our graphics have been the entry point for many hockey fans to learn about WAR, and we continue to make tweaks and improvements to our models to keep them on the frontier, such as the improvements to our expected goals model (which powers WAR) that we released early this year.

What we have not done (until now) is build a model for use in small or even medium sample sizes. Because the play-driving components of WAR use RAPM, a ridge regression model that isolates the impact of teammates and competition based on how well players play together and apart from both teammates and opponents, the results are typically not stable until we have a lot of variation in who has played with and against whom, with decent sample sizes across many different combinations.

In practice, the sweet spot that we aim for here is typically early January to release WAR results, as half of a full NHL season is a sufficient sample size for a real signal to emerge.

The obvious challenge of this approach is that hockey fans don’t want to wait months to see these types of results. In the past six seasons, we have noticed clear demand for early WAR and RAPM numbers that has often been fulfilled by other stat providers who have released “isolated” metrics as soon as early November. We have not given in to the temptation of doing this, as even a qualifier that these metrics are small samples does not adequately communicate just how noisy and ultimately meaningless they are at that point of the season, and most viewers of graphics featuring them will not be aware of these issues.

Historically, we have gotten around this in the early days of NHL seasons by computing WAR for combined samples, e.g. computing WAR for the combined sample of the completed 2025-2026 and the in-progress 2026-2027 season and defining the results as e.g. "2025-2027 NHL WAR" and displaying them as one value.

We have also shared graphics which show the change between WAR values from one full season and one combined sample and presenting them, e.g. comparing 2025-2026 NHL WAR and 2025-2027 NHL WAR and saying "here is how our best estimate of this player's impact changes when incorporating data from the 2026-2027 season in addition to last season."

This can usually tell you if a player is playing substantially better or worse than he did last season, and can tell you which players are performing the best and worst compared to last season (based on who has seen the biggest rises and biggest drops) but unfortunately cannot tell too much beyond that.

The truth is, we do not like doing things this way. We, like you, want to know how a player has performed THIS season. We exercise patience, but of course we wish we had a state-of-the-art model that we could reference which could already tell us Macklin Celebrini's WAR for the 2026-2027 season.

Because, with his (at the time of writing) team-leading 11 points and 50.9% 5-on-5 score-adjusted xGF%, I'm inclined to think he has already done very well, but I would love a model that can tell me how accurate that assessment is.

The same is true of Playoffs WAR and even single-game WAR.

This desire for a model that can evaluate player performance in these smaller samples is why we have created a new metric we call **Box WAR**. Plain and simple, we still believe WAR is the best model for hockey player evaluation, as its RAPM regression technique is second-to-none in its ability to isolate player impact from their context (i.e. teammates, competition, zone/score leverage deployment, etc.). But we believe Box WAR is the best model to evaluate hockey player performance in sample sizes as small as a single full game.

## Goals Above Average

As we did with WAR, we begin by building a model that uses average as the baseline, and work to determine the contribution that a player made to his team's goal differential compared to if an average player were in his place. That is, before computing Box WAR (Wins Above Replacement), we begin with Box GAA (Goals Above Average).

### Guiding Axioms

Because we did not come in with strong opinions on how a box-stat player evaluation metric should look, we decided to define a few guiding axioms that our model must follow. These axioms constrain both our model development process and the end results, ensuring that we rigorously adhere to a defined structure, and that we end our build with results that we can defend.

#### The Axiom of Zero Sum

To begin, we define the Axiom of Zero Sum: Within every game, each team's box GAA sums to their goal differential in the game*, so the box GAA of both teams involved sums to 0, hence the name. For example, if the San Jose Sharks defeat the Pittsburgh Penguins 5-2, the Box GAA of all San Jose Sharks players in that game must sum to +3, while the Box GAA of all Pittsburgh Penguins players in that game must sum to -3. This is the guiding principle of Box GAA, and everything that follows downstream must follow within this framework.

*For "goal differential in the game" we exclude empty net goals that did not change the result regulation. For example, if team A wins 4-2 against team B, with their 4th goal coming as an empty net goal while up 3-2, that empty net goal is removed from goal differential.

But if they won that game 4-3, with the 4th goal coming as an empty net goal while up 3-2, the empty net goal is not removed from goal differential. Henceforth, unless stated otherwise, "goal differential" should be taken to mean "empty-net adjusted goal differential" as it has been defined.

We also exclude shootout goals entirely. A shootout win or loss are considered a tie and Box GAA for both teams in a shootout will be 0.

#### The Purpose of The Axiom of Zero Sum

The purpose of this axiom is to forcefully ensure that every single game result that we share can be traced back to something which we can be rigorously defended and understood. That is not to say that fans will agree with the result - they often won't - but if a team loses 5-2, this will always say that their players deserve -3 Box GAA worth of credit, and did not have a collectively good game. Conversely, if a team ekes out a 3-2 win, this will always say that their players played well, but did not have a collectively dominant game.

Without such an axiom, we could be exposed to quite unreasonable results -- for example, a game where the players on a losing team had a higher aggregate Box GAA in that game than the players on the team that beat them did. Since the purpose of hockey is to score more goals than the other team, we disagree with this outcome; a team might be outplayed and still win, but credit for overcoming that gap should still be allocated to the producers and/or goaltender who made it happen. We noted that in other game value models, such as Game Score, this imbalance actually happens quite often.*

Footnote: the losing team with the higher Game Score

In fact, with the Game Score model hosted at HockeyStatCards, this literally happened on the day of my writing this article, October 18th, 2026. The Calgary Flames defeated the Carolina Hurricanes 3-2 in regulation. In spite of the final result, the Carolina Hurricanes players somehow totaled an adjusted game score of 4.8, while the Calgary Flames players totaled an adjusted game score of 1.68.

This game was not a one off either - in 16 of 125 games that did not end in a shootout, the losing team had the higher total game score per HockeyStatCards. The most extreme example was on October 14th, when the Montreal Canadiens players earned 14.57 total adjusted game score in a 4-5 loss to the Washington Capitals, who earned only 1.86 adjusted game score.

Game score has other strengths, and there is a fair argument to make that it is a strong, useful model in spite of quirks like this. But we understand that single game results will now be shared and used for arguments, and we did not want to be the reason that fans on social media insisted a team who lost a game was actually 8x better than the winning team in terms of the performances from their players.

#### A Limitation of the Axiom of Zero Sum

We acknowledge one key flaw of this axiom at the game-to-game level: A team's players receive the same credit for a 3 goal win against the best team in the league with a full lineup as they do against the worst team in the league with players injured. As is the case with points or most other "raw metrics", it is thus reasonable to subjectively be more impressed with a player who obtains a high single-game Box GAA against a very tough opponent, or to "take with a grain of salt" the single-game Box GAA of a player who does so against a very weak opponent.

Throughout the course of a full season, it is a fair assumption that most teams ultimately play against fairly similar quality of opponents, so this issue should be mostly balanced out over a long time window. These subjective assessments may still remain valid for players who play against weak opponents, but such subjective assessments also apply to many other popular metrics such as points; the sentiment that Connor McDavid's 105 points in 56 games in the 2020-2021 NHL season should be taken with a grain of salt due to him playing exclusively against the Canadian Division - widely regarded as the weakest division in the league that season - are similarly valid.

#### The Axiom of Average

A Box GAA of 0 means an average game for a player's position. This axiom, in tandem with the axiom of zero sum, provides a clear frame for what a good game and bad game are.

#### The Axiom of Creation

Credit for contribution is created only once: In each team's goals scored and allowed within a game that contribute to goal differential. From there, it can only be distributed across players within these respective categories (i.e. home team offense, home team defense, away team offense, away team defense). Credit can never be created or removed from these pools, only across players within these pools. We will share more detail shortly on how we distribute credit across these pools.

As a result of the statement that a team's goals are the only offense credit to share comes the implication that if a team scores 0 goals, they get credit for 0 offense. Indeed, this is how our model works.

One thing to note is that we do give credit for plays that are not goals, both on the offensive and of course the defensive side. We do this by "re-distributing" some credit away from plays that are goals, reflecting our philosophical belief that there is some degree of luck involved in which shots go in that falls outside of anything players impact.

### Credit

The formula for Box GAA is as follows:

Formula

Box GAA = credit earned − credit an average player would be expected to earn in the same role.

#### Offensive Credit Earned

At the team level, we have a pot which equals the number of goals that a team scored.

The pot is first re-distributed among goals that scored and goals that did not score at a rate of 0.8. This means that 80% of the pot is shared among scoring plays, and 20% is shared among non-scoring plays.

The value 0.8 is arbitrary, and reflects our view that, on average, about 20% of a goal's outcome is purely luck rather than skater or goaltender performance. This does not mean that one goal in five is pure luck, though a small portion of goals, such as Kevin Bieksa's shot off the stanchion in the 2011 Western Conference Final (which still gives me PTSD to this date as a Sharks fan) are.

What this means is that most goals are mostly earned, but that on average, there is some degree of luck in the bounce, the screen, or the deflection.

For example, suppose a team scores 5 goals in a game on 4.0 expected goals. The shots that became goals were worth 1.7 expected goals, and the shots that did not score were worth 2.3.

The pot is 5 goals. 80% of it, 4 goals of credit, goes to the goals themselves, so each goal carries 0.8 goals worth of credit. (Note: Each goal that counts will always carry 0.8 goals worth of credit) The other 20%, 1 goal of credit, is shared among all of the team's shots in proportion to their expected goals. With 4.0 expected goals in total, each expected goal is worth 0.25 of credit.

|Part of the pot|Credit|How it is shared|
|--|--|--|
|Goal part (80%)|4.0|0.8 to each of the 5 goals|
|Chance part (20%): shots that scored (1.7 xG)|0.425|0.25 per expected goal|
|Chance part (20%): shots that did not score (2.3 xG)|0.575|0.25 per expected goal|
|**Total**|**5.0**|**Equals goals scored**|

Two example shots:

|Shot|xG|Goal part|Chance part|Total credit|
|--|--|--|--|--|
|A goal|0.10|0.8|0.025|0.825|
|A miss|0.23|0|0.0575|0.0575|

The credit for each shot is then shared among the players on the ice for it. We explain how in the next sections: first for shots that became goals, then for shots that did not.

#### Dividing Credit to Players on the Ice for Goals using NHL EDGE tracking

NHL EDGE tracking data was officially announced roughly three years ago. Three years later, we have made what is, to our knowledge, the first effort in hockey analytics to rigorously evaluate the impact that players have on goals that are scored with them on the ice using NHL EDGE data.

Before we go any further, we must note that the success of our efforts is limited because although we have full NHL EDGE tracking data for the ~10 seconds of play preceding every shot that became a goal over the past three full seasons, we do not have tracking data for every shot that did not become a goal. However, as it turns out, those ~10 seconds of play preceding goals actually provide data for *some* shots that did not become goals. Using this data, we were able to find the factors which separate plays preceding goals and non-goals and then credit players for doing things which contribute to these factors.

As an example, goaltenders not being square to the shot they're facing is the biggest factor that increases goal probability in the NHL EDGE data, and thus passers who make passes to shooters in shooting positions where the opposing goaltender is not square to them are provided a large share of credit on such goals. (To close out the example, shooters who quickly make themselves available in such positions are also given credit for doing so, especially when the process of making themselves available is through sudden movements)

Conversely, on goals where the underlying play built very little chance (such as e.g. seemingly benign point shots that just took on lucky bounces), the tracking tells us very little about who did the work, and so the share of credit on these goals moves towards the shooter and primary assister if the goal was assisted.

Some other plays that can provide a rise in value to the player who caused them:

- Winning the puck via a takeaway, recovery, or faceoff win
- Carrying the puck
- Taking the shot which generates a rebound for the scoring shots

In developing our EDGE credit division model, we tried many different things, and held them all up against a rigorous test: How well could they predict future goals? More specifically, we gave every player a rating from one season: his EDGE credit per 60 minutes achieved under a given model (with shrinkage towards the mean for players who played very little).

Then, for every game of the next season, we took the players each team actually dressed, weighted each one by how much he typically played for that team that season, and added up their ratings into an expected goal rate for that team. Finally, we checked how closely that expected rate tracked the goals the team actually scored, both game by game and over the full season.

We compared our final model against two simple benchmarks: the same test using player points per 60 instead of EDGE credit, and the same test simply using a team's goals per game from last season with no player ratings at all. We ran this test over two season pairs (2023-24 predicting 2024-25, and 2024-25 predicting 2025-26), which gives us 5,248 team-games and 64 team-seasons. Below are the results:

|Rating|Correlation with team goals, per game|Correlation with team goals, per season|
|--|--|--|
|Last season's team goals per game|0.050|0.307|
|Points|0.067|0.315|
|**Box GAA EDGE credit (final model)**|**0.073**|**0.337**|

While the differences in results are modest (and the per-game numbers are quite low across the board, which makes sense because per-game results are quite noisy and difficult to predict), the key is that the most rigorous method of validation that we could build did prefer our EDGE model, albeit only by a bit.

The EDGE model is more of a descriptive model than a predictive model - it tells a story about what happened in the past more so than it tells us what will happen in the future. But the fact that it predicts the future slightly better than points validates that we're not just pulling numbers out of the dark here.

#### Offensive Credit Earned on Scoring Plays

Each goal carries two types of credit which reach players in two ways.

The first, the goal part (0.8), goes by the EDGE shares. If our EDGE model gives the scorer 60% of a goal and the first assist 40%, the scorer gets 0.48 and the first assist 0.32.

The second, the chance part (0.2), is split in half. The first half goes by the same EDGE shares. The second half is shared among all of the team's skaters on the ice: equally at first, then adjusted for each player's projected impact based on RAPM computed through games prior to the game where Box GAA is computed.

(We are introducing the involvement of RAPM as a prior for the first time here, but it is used in multiple areas, which we will discuss in detail going forward). A player who did not touch the puck still helped create the chance, by drawing defenders, holding the zone or getting open, or potentially even screening the goalie, and we still provide credit for this.

For example, take the goal from the earlier table: a goal scored on a 0.10 xG shot, worth 0.825 of credit, with five skaters on the ice.

|Player|Goal part (0.8)|Chance part, by EDGE (0.0125)|Chance part, equal (0.0125)|Total|
|--|--|--|--|--|
|Scorer (60%)|0.480|0.0075|0.0025|0.490|
|First assist (40%)|0.320|0.0050|0.0025|0.3275|
|Each of the other 3 skaters|0|0|0.0025|0.0025|
|**Total**|**0.800**|**0.0125**|**0.0125**|**0.825**|

#### Offensive Credit Earned on non-Scoring Plays

Shots that did not score get only the chance part: their share of the 20%, in proportion to their expected goals. As is the case with goals, this credit is split in half: One half is shared among all the team's skaters on the ice, and the other half goes to the (mostly inferred set of) players involved in the shot.

Because we do not have NHL EDGE data for most shots that did not score, and because the NHL play-by-play names only the shooter, we provide credit based on the likelihood that each player on the ice was the passer. This is mostly positional, with a slight adjustment based on primary assist rate and RAPM offence computed through games prior to the game where Box GAA is computed.

(This is the second case of involvement of a prior to infer the split of credit for an event among players who are on the ice.) This slight adjustment based on primary assist rate and RAPM offence is tuned to be most historically accurate based on real passer signal on non-goal shots in over one thousand games tracked by Corey Sznajder (AllThreeZones) over the past three seasons.

To test this, we took every 5v5 shot in those games that did not score and where one of the shooter's four teammates made the last pass. For each shot, each method gives every teammate a share of the passer credit, and we check how much of it went to the real passer. We tuned on 2023-24 and 2024-25, and tested on 2025-26 (11,657 shots).

|Method|Average share given to the real passer|Real passer given the largest share|
|--|--|--|
|Equal weight to all four teammates|25.0%|23.8%|
|Position only|28.2%|31.7%|
|**Position + primary assist rate + RAPM offence**|**28.9%**|**36.8%**|

#### Defensive Credit Earned

On defence, each team's pot is the goals it allowed, as a negative number. For example, if a team allows 3 goals, its players share −3 of defensive credit.

Unlike offence, skaters are charged by expected goals against, not by goals against. We acknowledge that our expected goal model is not perfect, but we believe adhering to it as such is better than any measure which punishes skaters in any way for the ability of their goaltender to save more or fewer shots than expected - we have never found any signal that defenders have any influence on the rate at which goaltenders stop pucks relative to our expected goal model.

For every unblocked shot against, the skaters on the ice share a charge equal to the shot's expected goals. A charge is first made to the player who gave the puck away, and then distributed equally to the other players on the ice after that. The charge made to the player who gave the puck away depends on whether the shot is a goal or not.

On a goal against, our NHL EDGE model measures how much of the chance came from winning the puck from the defending team. The player who lost the puck takes that part of the charge.

On a shot that did not score, we do not have EDGE data, but if a defending skater had a giveaway in the same possession (where possession is determined based on other play-by-play tracking events rather than NHL Edge Data) within 10 seconds before the shot, he takes the average turnover share for that type of shot. The rest of the charge is then shared equally among the skaters on the ice, including the player who lost the puck.

The goaltender receives the credit for expected goals of every shot he faced, minus the goals he allowed. This is goals saved above expected. The expected goals here are scaled by a scaling factor set each season which ensures that the Box GAA of all of the league's goaltenders adds up to zero. (Doing this was not my first choice, as I like staying entirely faithful to the expected goal models rather than adding any kind of scaling or constants, but the Axiom of Average was something I had to respect here.)

When a goal that counts is scored into an empty net, there is no goaltender to carry it, and the skaters on the ice thus share the full goal.

Skater charges and goaltender credit always add up to the goals allowed. For example:

|Shot against|xG|Puck loser|Each of 5 skaters (equal share)|Goaltender|Total|
|--|--|--|--|--|--|
|A goal, 30% of the chance came from a turnover|0.20|−0.060|−0.028|+0.20 − 1 = −0.80|−1.00|
|A save, no giveaway|0.10|none|−0.020|+0.10|0|

This charge is then adjusted between linemates by RAPM (see below).

#### Adjusting Credit Between Linemates with RAPM

Thus far, we've done just about everything we can to re-distribute event credit across players on the ice based on their verified individual contributions: We distribute different amounts of credit to players involved in goals based on NHL EDGE tracking data, we distribute extra credit to shot takers on all shots, and we distribute extra credit to players who appear to be directly involved in shots or goals based on takeaways or giveaways that occur before the events.

We have also begun re-distributing further event credit across skaters on the ice based on *inferred* contributions. If Connor McDavid and Mattias Janmark are both on the ice for a Leon Draisaitl shot that is stopped by the goaltender, we know McDavid likely made a larger contribution to that shot.

Intuitively, we measure this based on our general prior knowledge of each player. We already hinted earlier at how we measure this mathematically based on prior statistics: Recall, we build a "passer prior" using RAPM and primary assist rates from every game up until the game we are scoring. In a similar vein, we add an additional linemate split which moves credit between all skaters on the ice, both for offense and defense, based on their RAPM isolated impact across a multi-season weighted blend which uses every game up to the game we are scoring.

This is not tied to any one shot; it is based on the time each player spends on the ice with his linemates, and is effectively a post hoc adjustment made to their stats.

To reflect this, we move credit between the skaters on the ice using each player's projected RAPM. For every stretch of play, each skater gains or loses:

- **Offence:** (his projected RAPM offence − the average projected RAPM offence of the skaters on the ice, including himself) × the time played
- **Defence:** the same, using projected RAPM defence, scaled by the same season factor used for expected goals against

Which projected RAPM we use depends on the strength state:

|Strength state|Offence|Defence|
|--|--|--|
|5v5, 4v4, 3v3|Projected even-strength RAPM offence|Projected even-strength RAPM defence|
|Power play unit|Projected power play RAPM offence|Not adjusted|
|Penalty kill unit|Not adjusted|Projected penalty kill RAPM defence|
|Empty net|Not adjusted|Not adjusted|

On the power play, we do not adjust the power play unit's defence or the penalty kill unit's offence, because our RAPM does not rate players on these.

For example, take 10 minutes of 5v5 play with five skaters whose projected RAPM offence (in expected goals per 60) is:

|Skater|Projected RAPM offence|Minus the on-ice average (0.0)|× 10 minutes (1/6 hour)|
|--|--|--|--|
|A|+0.4|+0.4|+0.067|
|B|+0.2|+0.2|+0.033|
|C|0.0|0.0|0|
|D|−0.1|−0.1|−0.017|
|E|−0.5|−0.5|−0.083|
|**Total**| | |**0**|

Because each player is compared to the average of the skaters on the ice, the moves always add up to zero. Credit only moves between linemates. No credit is created or removed, so the Axiom of Zero Sum and the Axiom of Creation still hold.

The projected RAPM used for a game is fitted only on games played before that date. It blends the current season's RAPM with the two prior seasons, using the same weights as our multi-year RAPM projections. Each player's projected RAPM is first centred so that the average forward and the average defenceman are at 0.

#### Credit An Average Player Would be Expected to Earn in the Same Role

In terms of raw goal credit, player X will have a non-negative offensive value and a non-positive defensive value in every single game. In order to achieve the axiom of the average and properly credit players for having strong and weak games on the ice, we need to determine the raw goal credit that an average player would be expected to earn in player X's role.

#### Building the Expected Pot

We begin by creating an expected pot. We start with the league average goals per team-game using a multi-year sample up to the game that Box GAA is being scored on. Each team's skaters are expected to both score and allow that number of goals. A player's offense is his credit minus his share of the expected goals for, and his defense credit is his share of the expected goals against minus his negative credit on expected goals against. Both teams expect the same number of goals for and against, so the expected shares cancel out and the Axiom of Zero Sum still holds.

This expected pot is shared between forwards and defensemen at one rate per minute for each position - the expected pot on offense is larger for forwards because forwards create more offense per minute. The expected rates per player are set each season so that the average forward game and the average defenseman game are both exactly 0.

Within each player's position, their exact share of the expected pot depends on when and where he plays. At 5v5, we use the zone of the most recent faceoff, the time since that faceoff, and the score, and we measure the league's expected goals for and against in each of these situations each season.

A player who takes an offensive zone start with 3 minutes left in the game, down 3-2, is obviously expected to create a lot more offense than they concede. On the power play and the penalty kill, players are expected to score and allow at the league's power play and penalty kill rates.

We have not mentioned it yet, but players are also provided credit for drawing and (negative credit for) taking penalties. A player who draws a penalty is credited with the value of the man advantage he gave his team, with that value measured by how much more a power play scores compared to 5v5 over that time frame, in addition to the fewer chances his team faces while on the power play.

A player who takes a penalty is charged in the same vein, in addition to the offense that his team loses while shorthanded. Goaltenders are treated the same way: a goaltender who draws or takes a penalty is credited or charged on defense, compared to the average goaltender, and his team's skaters share the opposite amount based on their ice time.

#### Additional Adjustments

To account for a few of the pieces that we may have missed, we make a few additional adjustments.

#### Competition Adjustment

Box GAA already contains a teammate adjustment which directly redistributes credit between linemates on the ice for the same shift based on prior information such as RAPM. It is, up to this point, missing a competition adjustment.

A competition adjustment cannot be applied using the same in-shift mechanism the linemate adjustment uses because within a shift, all players face the exact same competition. Thus, our competition adjustment instead must compare shifts, and distribute credit from the players who faced the opponent's weakest players to the players who faced the opponent's strongest players.

This is done using an RAPM prior, in a similar fashion as the teammate adjustment: We measure the strength of the opponents on the ice using their projected RAPM, weighted by the length of each shift, and compare it to the team's average for that game. Credit then moves from the players who faced the opponent's weakest players to the players who faced its strongest.

As with every adjustment, this is zero sum within each team-game.

#### Ice Time Adjustment

We began with a long-standing hypothesis that, although we have never formally incorporated it into one of our models before, we understand that coaches' subjective assessments do have a correlation with real player performance that may not be immediately picked up by any of our models, or in any signal that we can statistically measure anywhere outside of the coach's assessment, which we can easily measure through ice time.

To measure this: For every skater, we took his Box GAA rate, his projected RAPM, and his ice time compared to the rest of his team's forwards or defensemen, all from the games up to a given date. We then used them to predict his Box GAA rate in later games that the model had not seen.

We then added ice time (up to that point) as a feature and found that adding ice time made a statistically significant improvement to our ability to predict those later games beyond what Box GAA rate + projected RAPM could tell us. The size of this effect is our weight:

|Position|GAA per 60 for each extra minute per game over his team's average at his position|
|--|--|
|Forwards|+0.0186|
|Defensemen|+0.0100|

We apply this weight to the minutes each player plays in each game, because Box GAA rates individual games and the coach's decision in each game is the clearest view we have of how much he trusted that player on that night, another latent variable with proven signal that we can use to "infer" player performance beyond the individual stats and even on-ice stats we have access to.

In each game, the Box GAA that a skater gains or loses is his positional weight × (his minutes − the average minutes of his team's skaters at his position in that game) × his minutes / 60. We then subtract the average of these values across his team's forwards (or defensemen) in that game, so that the adjustment adds up to zero within every team-game, like every other adjustment.

To better illustrate this, take the following simplified example with three forwards:

|Forward|Minutes|Minus the average (16.0)|Raw adjustment|After subtracting the average (+0.0074)|
|--|--|--|--|--|
|A|22.0|+6.0|+0.0409|+0.0335|
|B|16.0|0.0|0|−0.0074|
|C|10.0|−6.0|−0.0186|−0.0260|
|**Total**| | |+0.0223|**0**|

Because the weights are quite small, the impact of this adjustment is quite small as well. It ranges from about -1.8 to +4.1 GAA for all skaters at the most extreme ends across all 3 seasons. Because no credit is created or removed within a team-game, the Axiom of Zero Sum and the Axiom of Average still hold.

The ice time adjustment is an extension of our willingness to change and be open to new ways of doing things. Just as we incorporated CSB rankings into our draft model after finding it could help us perform better, we decided to incorporate an ice time adjustment into our model after we found that there is a real signal behind coaches' decisions and player performance quality that our model was up to this point not taking into account.

## Goals Above Replacement

Goals Above Average tells us how a player performed compared to an average player.

Sometimes we want to know something different, though. We want to know what degree of heroics a player was pulling for his team, i.e., how would his team have done if he went down with an injury in warmups of game 1 of the season, and the team had to replace him with the first player they could get off of waivers, or the UFA market, for a low cost? That is, after all, the real value added, and that is why we also like to compare to replacement level players.

Converting to replacement level is something we have done before, and we follow familiar territory: Use the median performance (as measured by GAA) of all players who have played any NHL hockey, between 2023-2024 and 2025-2026, with cap hit of $1M or less, signed the deal as a UFA, and not on an over 35 contract (as these often carry performance bonuses and have other circumstances attached). These are players that are very easy to acquire and replace other members of ones' team with (hence the term "replacement level").

For each player-season in this group, we compute his Box GAA per 60 minutes, and take the median by position:

|Position|Replacement level (GAA per 60)|Per 82 games at the group's median ice time|
|--|--|--|
|Forwards|−0.430|−6.1|
|Defensemen|−0.259|−5.0|
|Goaltenders|−0.192|−14.8|

A player's Box GAR is then his Box GAA plus the replacement level's shortfall over his minutes:

Formula

Box GAR = Box GAA − (replacement level × his time on ice)

Our model is somewhat conservative, stating that a replacement level forward is only about 6 goals per season worse than a league average player, and a replacement level defenseman only about 5.0 goals worse. Of course, that is with their relatively low ice time; Connor McDavid, who plays substantially more minutes than your typical replacement level player, will have a bigger gap between his GAR and his GAA, because a replacement level player would be expected to have a larger negative impact in all of those extra minutes.

## Wins Above Replacement

To express Box GAR in wins, we divide it by the number of goals that a team needs to add one win. As with WAR, we derive this from the Pythagorean expectation. This is a formula first built for baseball, which estimates a team's win percentage from the goals it scores and allows:

Formula

Win % = GF^x^GF^x^ + GA^x^

For an average team, each extra goal adds a nearly fixed amount of win percentage. This gives the number of goals per win:

Formula

Goals per win = 2 × (goals per game, both teams)x

This is the same method that baseball uses to arrive at its familiar figure of roughly 10 runs per win.

To find the exponent x, we used every team-season from 2023-24 to 2025-26. We left out every game that ended in a shootout, and chose the exponent that best predicted each team's real win percentage in the remaining games, landing on a value of 2.080. (This is similar to the value of 2.022 we found many years ago).

For goals per game, we count even-strength and power-play goals (including short-handed goals) and leave out empty-net goals. Empty-net goals come from a team pulling its goalie late in a game, not from the normal flow of play. We measure this separately for each season:

|Season|Goals per game (EV + PP)|Goals per win|
|--|--|--|
|2023-24|5.670|5.452|
|2024-25|5.455|5.245|
|2025-26|5.615|5.399|

Formula

Box WAR = Box GARgoals per win

For example, Connor McDavid's 60.2 Box GAR in 2025-26 is 60.2 / 5.399 = 11.2 Box WAR.

## Validation

Every "Descriptive" test on a player-level metric that I have conducted has always rolled things up to the team level and basically asked the question "If Team A's players are as good as metric X says they are, would their goal differential/standings points be what they were?" In the case of Box WAR, the answer is unequivocally yes: By the Axiom of Zero Sum, Box GAA is perfectly descriptive - it quite literally correlates perfectly with goal differential at the team level.

This test is not perfect, and does not necessarily mean the metric is good even from a descriptive standpoint (as it could still descriptively assign credit to the wrong players) but it is a clear starting point that our metric was designed in a way that it would be descriptive at the team level.

Often, the way we validate whether a descriptive model correctly distributes credit across players within a team (after validating that it correctly distributes credit across teams) is actually still through predictive tests. It's very difficult and subjective to build any kind of rigorous "ground truth" answer to the question "which player contributed what amount", and much easier to argue that good players tend to be generally good going forward, and if you're predicting the future at least somewhat well with a metric that is designed first and foremost to be descriptive, that's probably a good sign that you're also describing the past with a good degree of accuracy.

The predictive test is the same method as we used for WAR when we first released it: Look at how well Box GAA and Box GAR predict future goal differential, both game by game and over an entire team season.

We compute every skater's Box GAA per game for a season and then plug that Box GAA into team lineups for each game of the following season, creating a projected Box GAA at the game or full season level for each team. We then subtract the away team's projected Box GAA from that of the home team, creating a projected goal differential from the perspective of the home team.

We then compare this to actual goal differential. We ran the test for 2023-2024 Box GAA predicting 2024-2025 goal differential and 2024-2025 Box GAA predicting 2025-2026 goal differential, which gives 2,624 games for the per game test set and 64 team-seasons for the per team-season test set.

We also built a test using Box GAR and converting that to a projected rating. Below are the results as compared to a few other metrics.

|Rating|r with goal differential, per game|R² with goal differential, per team-season|
|--|--|--|
|**Box WAR**|**0.182**|**0.337**|
|Box GAA|0.180|0.332|
|Points|0.172|0.303|
|Previous season's goal differential per game|0.137|0.238|

As we see, Box WAR and Box GAA both perform very close to one another, and both perform better than skater points or the previous season's goal differential per game. Thus, Box WAR is both more predictive and more descriptive than points, which gives us confidence in using it as a general player evaluation metric, since points is typically the baseline that any advanced metric is compared against. This is still a small sample size, and this test is far from the be-all end-all, but it is a good sign that we do well in this test.

## Results

### Skaters

**Top 10 skater seasons by Box WAR (2023-24 to 2025-26)**

|#|Player|Season|Pos|GP|TOI|G|A|P|GAA|GAR|WAR↓|
|--|--|--|--|--|--|--|--|--|--|--|--|

**Bottom 10 skater seasons by Box WAR**

|#|Player|Season|Pos|GP|TOI|G|A|P|GAA|GAR|WAR↑|
|--|--|--|--|--|--|--|--|--|--|--|--|

**Top 10 skater games by Box GAA**

|#|Player|Pos|Date|Result|TOI|G|A|P|Off GAA|Def GAA|Pens GAA|Adjustment|GAA↓|
|--|--|--|--|--|--|--|--|--|--|--|--|--|--|

**Bottom 10 skater games by Box GAA**

|#|Player|Pos|Date|Result|TOI|G|A|P|Off GAA|Def GAA|Pens GAA|Adjustment|GAA↑|
|--|--|--|--|--|--|--|--|--|--|--|--|--|--|

### Goaltenders

**Top 10 goaltender seasons by Box WAR (2023-24 to 2025-26)**

|#|Player|Season|GP|GAA|GAR|WAR↓|
|--|--|--|--|--|--|--|

**Bottom 10 goaltender seasons by Box WAR**

|#|Player|Season|GP|GAA|GAR|WAR↑|
|--|--|--|--|--|--|--|

**Top 10 goaltender games by Box GAA**

|#|Player|Date|Result|TOI|GAA↓|
|--|--|--|--|--|--|

**Bottom 10 goaltender games by Box GAA**

|#|Player|Date|Result|TOI|GAA↑|
|--|--|--|--|--|--|

These numbers pass the smell test as much as one could reasonably desire while giving a few surprises.

## Conclusion

Box WAR adds a few cutting edge improvements over any other "Box stat" that we have seen before, and any model that we have released before:

- Box WAR contains the first use of NHL EDGE tracking to conduct a thorough examination of who deserves credit for every single goal and provide credit accordingly.
- Box WAR uses RAPM player isolation from player games leading up to an individual game in order to infer who deserves more credit (positive and negative) for outcomes in said game. This effectively extends some of the statistical rigour of regression based analysis to individual games.

- Box WAR uses over one thousand games worth of hand-tracked data from AllThreeZones to credit the likely passer on shots that did not score, based on an algorithm we tested and tuned.

In full season samples, however, we still subjectively consider our original WAR model our flagship stat due to its unique ability to rigorously isolate player impact via RAPM ridge regression. We still feel the main reason to use Box WAR is when analyzing sample sizes smaller than at least half of an NHL season, such as early full-season samples, Stanley Cup Playoff runs, and even single games. However, we also see a lot of value in Box WAR, and would not fault anybody who prefers Box WAR due to its strengths and feels more confidnet in its methodology.

### Explore Box WAR Data

© 2026 HockeyStats.com

²

NHL and the NHL Shield are registered trademarks of the National Hockey League. All NHL logos and marks and NHL team logos and marks depicted herein are the property of the NHL and the respective teams. This site is not affiliated with, endorsed by, or sponsored by the NHL or any NHL team.