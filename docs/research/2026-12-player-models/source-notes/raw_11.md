source: https://hockeyviz.com/txt/magnus9EV

Model: Magnus 9 (EV)

# The Magnus Prediction Model, version 9

## Estimating Individual Impact on NHL 5v5 Shot Rates

##### August 27, 2025, Micah Blake McCurdy, @IneffectiveMath

##### (This model, "Magnus 9", is an updated version of Magnus 8 , which was released in the northern summer of 2024. In the interests of providing a self-contained documentation here, I've copied the explanation there with changes as appropriate.)

## What's New
For old hands who want to know the quick rundown of what is new this version: - Aging effects are applied more thoroughly, both to priors and to player changeability.
- Zone terms are now capped at 35 seconds.
- A raft of technical improvements, giving better smoothness properties in some outputs.
- Goaltending rebound terms, with which I was never particularly satisfied, have been removed.

## Introduction

The results that an NHL team obtains in a given stretch of five-on-five play are affected by the players who
take the ice and the instructions those players receive from their coaches. The abilities of the players
themselves, as well as the coaching instructions, are themselves affected by various contextual
factors such as the score, the time, the venue of the rink (at home or away), and fatigue.

I am interested in measuring all of these different impacts, both because they are intrinsically interesting
(especially the abilities of the skaters themselves, isolated from all factors outside their control)
and also because such measurements improve our understanding of the sport itself.

The most important feature of this model is that I use *shot
rate maps* as the units of observation and thus also for the estimates themselves, permitting me to see not only what portion of a team's performance can be attributed to individual players but also detect how specific players cause their team to take and allow shots from specific parts of the rink.
Here, as throughout this article, "shot" means an event recorded by the NHL as either
scored, saved, missed, or blocked. Since the league does not record shot locations for
blocked shots, these locations are inferred from their block location.

**Although regression is more mathematically sophisticated than some other measures, it is
in no way a "black box". As we shall see, every estimate can be broken down into its
constituent pieces and scrutinized.**

## Method

I use a simple linear model of the form \( Y \sim WX\beta \) where \(X\) is the
*design matrix*, \(Y\) is a vector of *observations*, \(W\) is a weighting matrix, and \(\beta\) is a vector of *marginals*, that is, the impacts associated to each thing, independent of each other things.

Each passage of 5v5 play with no substitutions is encoded in the model as **two** rows, one row with the home team as the attacking team, where the response entry in \(Y\) is the pattern of shots taken by the home team, and another row with the road team as the attacking team, where the response entry in \(Y\) is their pattern of shots.

I call such passages of play with no substitutions "stints", by analogy with the same term used in basketball research, although the presence of on-the-fly changes in hockey mean that some stints can be very short. A single stint can contain within it several stoppages of play, including a variety of faceoffs, so long as the players on the ice do not change.

A typical NHL season contains about a quarter million stints and so our design matrix \(X\) has about half a million rows. Happily, as we shall see imminently, there are only about two thousand covariates, so \(X\) has about a billion entries, most of which are zero.

This is computationally non-trivial but still tractable with a level head and some half-decent computers.

### Covariates

The columns of \(X\) correspond to all of the different features that I include in the model.
There are broadly, two different types of columns. Some terms occur in pairs, one for
offence, one for defence:

- **Player** performance estimates, two columns for each skater: one for their offensive impact (that is, on their own team's shot rates), and one for their defensive impact (that is, on their opponent's shot rates);

- **Coach** impacts: for the head coach of each team: 1. One pair for general impact (attacking/defending), meant to serve as
  an umbrella for the effect the coach's general-purpose instructions have
  on how the players on the ice choose to play;
  2. Pairs of attacking/defending indicators for each of the following score states:

- Trailing by two,
  - Trailing by one,
  - Tied,
  - Leading by one, and
  - Leading by two;
  to serve for measuring specific coaching instructions for those game states. I consider "blowout" states (score differences of three or more) to not be substantially affected by coaching instructions.

3. Finally, a pair of attacking/defending "shell" indicators used only in
  "turtling" positions, that is, when tied or leading by one or two in third
  periods; these times are chosen because score effects are driven primarily by leading teams.

- **Rest** impacts: three rest patterns: - Played neither last night nor the night before ("well rested");
  - Did not play last night but did play the night before ("normal"); and
  - Played last night but did not play the night before ("tired").
  Each of these terms has an associated offence and defence map.

Most of the remaining terms apply only to the offensive team:

- **Zone** impacts: two hundred forty columns for the zones in which attacking players start their shifts. The four "shift start types" that I use are: - Offensive Zone,

- Neutral Zone,
  - Defensive Zone, and

-

On the fly.
  For each of these four types, I use sixty different terms, corresponding to the first second of a shift, the second second, the third second, and so on through the thirty-fifth second. It turns out that the impact of a shift start change substantially over time. Throughout the remainder of this article I'll use "zone" to mean "one of the four above ways to start a shift", understanding that on-the-fly shifts happen at all parts of the ice and nevertheless *cannot* be easily broken down according to location.

A given stint may contain many faceoffs but only one of those faceoffs (at most) can be a shift start.
- **Game Time and Venue (core)**: six columns indicating if the attacking players are the home or the road team and which period the stint is in: - Home Team 1st Period,
  - Home Team 2nd Period,
  - Home Team 3rd Period,
  - Away Team 1st Period,
  - Away Team 2nd Period,
  - Away Team 3rd Period,

- **Score** impacts: a further eight-hundred-forty columns, half for the home team, half for the away team, one for each minute of regulation for each of the following score states: - trailing by three or more,
  - trailing by two,
  - trailing by one,
  - tied,
  - leading by one,
  - leading by two, and
  - leading by three or more.
  This level of detail is important, since, as we shall see, score effects vary strongly depending on venue and game time.

- **Penalty Shadows**: two columns for 5v5 play immediately following an expired penalty, before any whistle or stoppage. One of the indicators is for the team that was previously short-handed and one for the team which previously had more skaters.

### Response

The entries in \(Y\), the "responses" of the regression, are *functions* which encode the rate at which shots are generated from various parts of the ice. Specifically, I assign every shot to one of the hexes in the following grid:

Shots originating from below the goal line are understood to be in a single "hex" of their own, and there is an "out of zone" hex for all shots from the far side of the blueline, a handful of which (hilariously) result in goals every season. Each shot is associated with the hex where it was recorded by the league as originating, and so for every hex in the fabric we divide by the length of the stint to obtain a rate of shots in units of xG per sixty minutes.

The coarseness of the fabric is chosen to roughly match the accuracy I've observed for the league's records and also to produce suitably smooth estimates. The labels on each hex are simply for internal reference and have no meaning as such.

## Results

Details of precisely how the model is fit can be found below; but I have decided to present the results first, knowing that they are of somewhat broader interest.

### Game State

Every column in the regression corresponds to a map of shot rates over a half-rink. The simplest
are perhaps the six "game state" terms:

Unsurprisingly, the home team has an advantage in each period, while the second period shows
an uptick in shot danger for both teams, presumably caused in part by the long change. Home teams
perform better mostly, as we know; this advantage is in *addition* to any benefit gained by favourable matchups, which are more easily obtained by the home team because of the last change rules.

All of the maps are depicted here are to be understood as relative to league average
expected goals for the season in question. Regions in red show more-and-more-dangerous shots
coming from a given region of the ice than average, and blue regions show fewer-and-less-dangerous
shot patterns than average. White regions see shot patterns that are roughly as dangerous

as average. A full explanation of this expected goals model can be found
here and the cleverness required to encode xG rates in pictures here. Since most of my readers are more familiar with these "blobby" pictures I have decided to display my results in this way throughout, even though the underlying structure from which they are computed is the hex fabric mentioned above.

For convenience, the xG rate of the term, relative to baseline 5v5 xG rate, is also shown
in the neutral zone. For instance, the +9.3% xG/60 in the figure above menas that being the home
team during the second period is is associated with a pattern of shots likely to result in 9.3% more
goals per hour than league average, given average shooting and goaltending talent.

### Score

Teams systematically play differently depending on the score, and they do so differently
at different times of the game, which is why I have used sixty terms for each score state for
each team. Each term is a map in its own right, like every term in this model, but it is not
easy to simultaneously put one's eyes on eight-hundred-forty half-rinks. Suitably summarized,
they can all be seen at once:

Most obviously, we see that trailing teams generate more offence and leading teams generate less,
even after accounting for chance quality. These "score effects" are strongest in the third period but
are visible at the earliest stages. Some of the variations are curious to me, especially the
"let's not make anything worse" downward trend in the first half of the second period for home teams
which are losing by two, followed by an increasing urgency through the second half of the second period.

For each score state, the terms for both home and away across the various game times can be
averaged together, according to how common they are:

As we know, trailing teams dominate play, even though they still usually lose. This "global" pattern (that is, across the entire league, isolated from the system effects of any coaches) is not quite linear. Leading teams take more shots off the rush; these shots are typically from more dangerous locations, with fewer shots from high in the zone. Trailing teams gain the zone more easily and cycle the puck more, leading to increased shot rates from across the zone.

### Fatigue

Here "Rested" means "did not play last night or the night before", while
"Normal" means "played two nights ago but not last night", this is the most common
rest pattern. Finally, "Tired" means "played last night but not the night before", this
state which is associated with weaker results as we expect. (In rare cases (trades, reschedulings)
a player might play NHL games on three consecutive nights, these players are encoded as "Tired").
Being well-rested is less beneficial (and more common) than being tired is harmful.

The slight left-right asymmetry is curious to me (rested players defend the left-hand-side
slightly better; tired players attack and defend more weakly on the left than they do on the right)
and suggest possibly that tired skaters stay closer to the player benches, which are on the
right-hand side of the rink around two-thirds of the time (in the first and third periods).

### Zone
For each of the four zones in which one might start a shift, there are thirty-five different terms for the first thirty-five seconds of such shifts.
Consolidating each map into a single xG impact, as a % of league average, allows us to
summarize all 240 of them:

As expected, starting in the offensive zone helps boost shot rates considerably, but this
benefit tails off steadily as such shifts progress.

Starting in your own zone, or in the neutral zone, depresses shot rates, as one might
expect. Evidently the primary way to generates offence from such starts is
by first generating a new shift for most or all of one's
players, and then generating offence in *those* stints. The similarity of the offence generated in DZ and NZ shifts shows that the formidable offensive obstacle is not one's own blue line, but rather the opponent's blue line, as we expect since the offside rule governs puck movements out of the neutral zone rather than into it.

Most shifts, however, do not start with faceoffs in any zone, but instead by skaters
jumping over the boards on the fly. Most of the game is played by players in the first
thirty or forty seconds of their shifts, so we see that the sensation of games with fewer whistles
being more exciting is not an illusion caused by total running time being shorter; such games
really do have more and more dangerous 5v5 shots.

The maps themselves for every second can be seen here:

0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33 34 or, if you prefer, in animated form.

### Power-play Shadows

The immediate aftermath of a penalty is, strictly speaking, 5v5 play, but it is extremely
chaotic; when the skater serving the penalty returning to the ice is a defender it can be
especially so. Usually this "shadow" or "residual" time is very short-lived, with the team coming off

the power-play (who are usually the one with the puck) trying to urgently
force a play to the net. The shot rates for this "power-play residual" period are very, very
high, even higher than for the bulk of power-plays themselves, where a little more patience
is common.

## Distributions

One obvious reason to construct such a model is to suss out the abilities of players, which
is intrinsically interesting. However, we can also make comparisons about how much each of the
various factors in our models affect play.

### "Raw" on-ice results

Before I describe the model outputs, I turn first to the raw observed results from the
2024-2025 regular season.

This graph is constructed as follows: for every skater who played any 5v5 minutes,
compute the xG created and allowed by their team while they were on the ice;
this produces a point \((x,y)\). Then, form the density map of all such points, where each point
is weighted by the corresponding number of minutes played by the player in question.

For ease
of interpretation, I've scaled the xG values by league average, so that a value
of \((5,5)\) on the graph means "threatening to score 5% more than league average, and also
threatening to be scored on 5% more than league average".

As is my entrenched habit, the
defensive axis is inverted, so results that are favourable to the skater in question appear in the
top right (marked "GOOD" so that there can be no doubt). The contours are chosen so that ten
percent of the point mass is in the darkest region,

another ten percent in the next region, and so on. The final ten percent of the point mass
is in the white region surrounding the shaded part of the graph. For convenience the weighted
sum of the values is marked with a red dot; this dot represents the centre of the mass of the
distribution, on which you could balance the whole affair on the tip of your

steady fingertip. The black dot is the *unweighted* average.

### Player Terms

Repeating the above process with the individual player terms estimates gives the above
distributions; breaking out forwards and defenders separately gives:

Not surprisingly, forwards generate somewhat more offence, on average, while defenders are
slightly stronger defensively.

It's interesting to form (unweighted) distributions, broken out by position.

The above left figure is all forwards, sorted by offensive impact; the peak at around -5% means that
this quality of player is the most common in the league (*without* weighting by icetime). The coloured stripes are chosen so that the yellow stripe (marked "1") has an area proportional to the number of minutes usually played by "#1-forwards", as defined by all-situations icetime in 2024-2025, and so on through to the #12 forward (which includes #13 forwards, which remain rare).

Roughly, #1 forwards average 21 minutes per night, and each rank on the depth chart plays about a minute less than the one above it. Here we observe a skew among forwards towards *better* offensive players; where the players with positive impact are rarer but farther from average, and the players with negative impact are more common but closer to average.

This is consistent with what we would expect in an "apex" league like the NHL, which mostly gathers the best men's hockey players and largely does not relinquish them. For any aspect of player ability which is salient enough to be selected for by the gatekeepers of the league, we expect this sort of skewed distribution, since low-performers can be replaced with plausibly-better players (even if these replacements have no NHL experience) but the high-performers have no reason to leave.

Despite this right skew, which makes the slope from average to best more gentle than the slope from average
to worst, the latter slope is nevertheless fairly gentle. This is to say that the range of talent
among first-liners is the broadest, but the second-broadest is *fourth*-liners, while second-line and third-line forwards are more self-similar.

Rather than talking, as we conventionally do, about "top six" and "bottom six" forwards, it would be more sensible to discuss "top line" / "middle six" / "bottom line" forwards; indeed, even among these three divisions it is the "middle six" group that is the most homogenous despite having far more souls in it than either of the other two.

The defensive impact of forwards (on the right above) shows the same skew towards the stronger results, though not quite
as pronounced.

For defenders, the skew towards stronger players is fainter still, but still discernible.

### Teammate and Opponent Impact

Once I have individual estimates for players in hand, I can make many interesting secondary
computations to show the distribution of various effects. Most obviously, for a given player,
I can form the sum of the player estimates of all the given player's *teammates*, weighted by their shared icetime, and then multiply it by four (since every player has four teammates at 5v5). These estimates of teammate quality can then be graphed as above, to give the blue figure here.

The same computation can be done for any given players 5v5 opponents: form the sum
of all of their isolates, weighted by head-to-head icetime, and then multiply by five, since
every player has five opponents at 5v5. This is graphed above in red.

Notice that the scale on the axes is smaller than for teammates; more discussion
of that will follow later. The variation in competition quality is more pronounced offensively,
with the range of defensive ability faced by players is much smaller.

If we add together the effect of each player's teammates
and the effect of their competition, we obtain a distribution of "total skater effects", shown
above in yellow & purple.

### Score/Zone/Coach Impacts on Players

When aggregated over their influence on each player, the score and zone terms are fairly
mild and have a noticeable "good-bad" skew, fitting our common way of talking that certain
players are "sheltered" and others exposed by their coaches. Since coaches change and players change teams,
and players do not play in every score state
equally, not every player is affected by coaching systems the same amount.
That said, there usually no more than thirty-five or forty head coaches in the league
each year, so the distribution of coaching effects on players is lumpier.

The above shows the impact on *players* due to coaches, both the general terms, the score terms, and the shell terms, as appropriate. To see the "overall" coach terms specifically, I've condensed them here:

The "shell" terms, which are applied *additionally* for teams tied or leading by one or two in the the third period, are as follows:

As experience watching suggests, most coaches/players respond to late high-defensive-leverage situations by
playing worse, especially worse defensively; although on a league-wide level this is much less
pronounced than it once was.

To get some notion of "total" coach impact for each coach, I form the weighted sum of the
overall system term with 0.2 times the "shell" term, since approximately 20% of the game is
played in these states. This "synthetic" coach impact is as follows:

### "Residuals"

Strictly speaking, residuals for a regression refer to the differences between the individual
observations (that is, each stint) and the
predicted shot rates for that stint. As a perhaps more insightful alternative,
for each player, I can compute the difference between
their raw (observed) 5v5 on-ice results and what I would expect from computing the model outputs
associated with the observed players and the zones and scores and home-ice advantage they
player under. This is shown below:

This makes a sort of "goodness of fit" measure. This version of the model is somewhat more
liberal in its attribution of credit to individual players, and so the overall scale of the residuals
is about twenty per cent smaller than the last model iteration. The year-to-year
correlation of the (net) residuals in this sense is 0.02 over the past 18 seasons.

### Relative Scale

In the above, I have shown each distribution on its own scale, so that I could discuss the
shape of each one in turn. However, to understand their relative importance, they should all
be placed on the same scale, which I have done below (except the residuals):

Here there are many interesting insights to be had:

- The teammate distribution is *much* bigger than the competition distribution, in agreement with many previous studies showing that variation in competition (which is only loosely controlled by coaches) is much smaller than the variation in teammates, which coaches control almost completely. However, there are certain players for whom the net impact of competition is much larger than that of teammates, even over the scale of full seasons. In general, a careful analysis should always begin with teammates but also include competition and contextual effects.

- Controlling for teammates, competition, and zone effects, as we do, the aggregate size
  of score effects is surprisingly small—almost negligible. Within a single game
  the score is important; at the scale of a whole season it is not, for most
  players.
- Zone effects are also surprisingly small; their total extent is considerably smaller than
  competition effects which are themselves smaller than
  teammate effects. By focussing on only offensive zone faceoffs and defensive zone faceoffs,
  as some analyses do, small differences between contexts can appear heavily inflated.

- Coaching *system* effects, over and above coaching choices like score and zone usage, have an effect broadly similar to that of competition.
- The fatigue distribution is incredibly tiny, invisible in comparison to the others. (In fact
  it is so small it can't be seen on axes at this scale, so I didn't graph it)

## Previous Work and Acknowledgements

Using zero-biased (also known as "regularized") regression in sports has a long history;
the first application to hockey that I know of is the work of
Brian MacDonald in 2012. His paper notes many earlier applications in basketball, for those who are curious about history; also I am very grateful for many useful conversations with Brian during the preparation of the first version of Magnus.

Shortly after MacDonald's article followed a somewhat more ambitious effort from Michael Schuckers and James Curro, using a similar approach. Persons interested in the older history of such models will be delighted to read the extensive references in both of those papers.

More recently, regularized regression has been
the foundation of WAR stats from both Emmanuel Perry and Josh and Luke Younggren, who publish their results at Corsica (now sadly defunct) and Evolving-Hockey, respectively.

Finally, I am very thankful to Luke Peristy and Nate Brown for many helpful discussions, and to the
generalized ridge regression lecture notes of Wessel N. van Wieringen which were both of immense value to me.

As far as I can tell, the extension of ridge regression to functions
(that is, shot maps instead of just single numbers) is new, at least in
this context.

### Fitting

To *fit* a simple model such as \(Y = WX\beta \) using ordinary least squares fitting is to find the \(\beta\) which minimizes the total error $$||Y-X\beta||_W^2$$

where \(||x||_W = \sqrt{x^TWx}\) is the "\(W\)-norm".

Since \(X\beta\) is the vector of model-predicted results (where \(\beta\) is the set of model measurements and \(X\) is the circumstances we observe them in), the difference between \(X\beta\) and the observed results \(Y\) is a measure of error; forming the weighted product of \(Y-X\beta\) with itself is squaring this error (to ensure it's positive), and then we want to minimize this total error: hence the name "least squares".

When the entries of \(Y\) are numbers, as is typical,
this error expression is a one-by-one matrix which I naturally identify with the single number it contains,
and I can find the \(\beta\) which minimizes it by the usual methods of matrix differentiation,
as $$ \beta = (X^TX)^{-1}X^TWY $$

In our case, however, the elements of \(Y\) are hex fabrics of numbers; but since these can be added
and scaled like any other vector space element we can understand ordinary least squares regression
as applicable in our case also, where the unit of \(\beta\) are naturally the same as those of \(Y\),
just as we would like.

However, I choose not to fit this model with *ordinary* least-squares, preferring instead to use *generalized ridge regression*;

that is, instead of minimizing \( ||Y - X\beta||_W \) as in ordinary least squares, I add two so-called *ridge penalties*, to instead minimize: $$ ||Y - X\beta||_W^2 + ||\beta-\beta_0||_\Lambda^2 + ||\beta||_K^2$$

We consider three separate ways to measure *how wrong* the measurements \(\beta\) are: the first term says that deviation from the given year's data is bad; the second term says that deviations from our prior skater estimates \(\beta_0\) are bad, and the third term says that deviations from zero (that is, from league average) are bad.

The matrixes \(W\), \(\Lambda\), and \(K\) control how bad specific deviations are to be considered. I call \(||\beta-\beta_0||_\Lambda^2\) the "skater penalty" and \(||\beta||_K^2\) the "structural penalty", and they are explained in detail below.

While the matrix \(W\) is simply diagonal with entries corresponding to the length of each stint, we have considerably more choice about the entries of \(\Lambda\) and \(K\), which we will not discuss in excruciating detail.

### Skater penalty

Although the exposition here focusses on 2024-2025, the most-recent season of NHL hockey
as I write, in practice I fit this model successively, first on 2007-2008, the first
season for which the NHL provides data at this level of detail, and then repeating the process

for all subsequent seasons. Thus, after each season, I have a suite of estimates of player
ability which I do not throw away. Athletic ability, being as it is the result of physical
and mental processes within the human body, changes slowly. (There are exceptions, of course;
the most obvious of which being injury, which I do not attempt to model here.)

Furthermore, the game of hockey itself also
changes (that is, its rules change, and also managers and coaches in the aggregate choose
their players and instructions differently) but these changes also are known to be slow.
Thus, every skater term in the model is biased towards its value from the
previous season, with some adjustments described below.

#### Individual Adjustments

##### New Players

For players who have never appeared before in the league, we use an "entry prior" of -10% of
league average for offence and +10% of league average for defence; that is, we assume until
shown otherwise that previously unseen players are not particularly good. A truly sophisticated
approach (to which we endlessly aspire) would look carefully into what is known about each of

these individuals (at what draft position they were drafted, if applicable; how old they are,
what leagues they played in before appearing in the NHL, &c.), but at very least we have
the information that they have not previously been considered NHL quality but now are.

Whether our conception of how good a player was last season comes from our own previous
measurement or else from the entry prior above, it concerns a set of days which are, more or less
exactly, one calendar year prior to the set of days which we consider in a given regression. Since
we know that athletic abilities are affected by the passage of time we must adjust for this

one-year difference. We assume a simple parabolic aging curve, centered on age 24, where (average)
ability is assumed to follow \(f(a) = c(a-24)^2\) for some empirical constant \(c\). Then the expected
change from age \(n\) to age \(n+1\) for a member of the population described by this curve

can be obtained by evaluating the derivative of this parabola at \(a = n+1/2\); we adjust the prior
for each player in this way, using 25 basis points of league average as the value for \(c\). I do not
have a theoretical justification for this value (or, come to that, for the choice of age 24 for the
vertex of the aging curve) but these values are broadly consistent with previous aging work, both
by me and by others.

As an aside, I should note that using prior estimates for player ability (which is vital to avoid
manifestly incorrect measurements, especially where newish players are played heavily with players
who are well-known to be very strong or very weak) commits me to including some sort of aging
behaviour explicitly. Indeed, not making any adjustment is implicitly assuming that aging does not
exist, either for better or for worse, which was a weakness of some of my earlier work.

In particular, eagle-eyed readers of the aging curves linked above may eyeball
from their graphs a value for \(c\) of perhaps half as big as the one I have used here; I have come
to think that the aging curves there are insufficiently steep, in part because of being built using
measurements that suffered from this age-downplaying assumption.

Strictly speaking,
individual player measurements and the measurement of the aging curve itself must be done in tandem,
not in separate projects as I have done; but uniting these two is prohibitively complicated both
for my poor brain and also for my poor computer, edgar. We may nevertheless attempt it some day,
God willing.

#### Population Adjustments

In addition to the individual adjustments above, we make a set of adjustments for position,
which I do not particularly like. As discussed above, forwards are observed to be somewhat better,
as a population, at generating offence, and defenders somewhat better, collectively, at
suppressing offence. This much is inoffensive; indeed it obviously accords with the well-known

roles which give the positions their names. These roles, of course, are almost entirely "made up"
in the sense of having nearly no source in the rules of the sport itself but instead are merely
cultural conventions built on top of those rules. For this reason, I would strongly prefer not to
put any weight on them, preferring wherever possible to *measure* the distinctions between them.

However, the selection bias which managers and coaches apply to the personnel who comprise the league tends to accumulate offensive skill in the forwards who remain in the league and defensive ability in the defenders who remain in the league, and so the small, sensible, gap between the ability of the positions which appears after a single season's regression tends to grow over the course of five or six seasons until it is entirely unjustifiable.

In order to prevent this I see as yet no course of action but to adjust the priors for all forwards, and similarly for all defenders, to have a time-weighted average of 0 both for offence and for defence. In some future I will do better but the matter is too subtle for me at the moment.

The above describes how the vector \(\beta_0\) of prior skater estimates is formed; we must
also specify the matrix \(\Lambda\) which specifies how certain we are about those estimates; each
diagonal entry corresponds to a given player. A large value corresponds to a great certainty in our

prior estimate, a small one to a lesser certainty. Here again we use the same parabolic aging
curve \(k(a-24)^2\) as our guide, where we again assume players are changing less rapidly near to
age 24 and more rapidly away from it. Here we must have positive values throughout, though, so

for a player aging from age \(n\) to age \(n+1\) we use a penalty of \(b(n+1/2)\) where \(b\)
is a bell curve centred on 24 with parameters chosen so that \(b(24) = 50,000\) and
\(b(18) = b(30) = 5,000\) and where \(b(x)\) is 2,000 for large ages.

I am not in a position to compute precisely what penalty values would be optimal, especially not in the
context of age-variation; but rough out-of-sample testing
suggest that they should be in this sort of ballpark, and in any case more involved theoretical
estimates of optimal penalty values (such as computing the generalized
cross-validation error, following Brian MacDonald (Section 5.3)) suggest much smaller values which give wildly varying (and hence unphysical) year-to-year estimates of player ability.

In addition to the diagonal entries of \(\Lambda\), we can also use the off-diagonal elements
to encode our **prior** belief that certain players will have similar results; such penalties are called ''fusion'' penalties. I have chosen to fuse the Sedins in this way, with a penalty term of weight 10,000, because they are twins. I don't consider any more-distant relation than twins as legitimate grounds for this kind of prior.

In 2007-2008, with no prior year of data to guide me, I use as prior the average age measurement
obtained from iteratively re-fitting the model over all eighteen seasons, beginning with a zero prior,
which produces the following, which I reproduce here for the sake of my ideological devotion to
completeness rather than the scintillation I expect it will produce in your person:

Offence:

>

`18: -0.0951, 19: -0.1016, 20: -0.0996, 21: -0.0844, 22: -0.0716, 23: -0.0545,`
>  `24: -0.0368, 25: -0.0236, 26: -0.0121, 27: -0.0092, 28: -0.0078, 29: -0.0102,`

>  `30: -0.0165, 31: -0.0232, 32: -0.0270, 33: -0.0294, 34: -0.0265, 35: -0.0342,`
>  `36: -0.0280, 37: -0.0360, 38: -0.0417, 39: -0.0440, 40: +0.0078, 41: -0.0135,`

>  `42: -0.0460, 43: -0.0536, 44: -0.0348, 45: -0.0082, 46: +0.0165, 47: -0.0035,`

Defence:

>

`18: +0.1234, 19: +0.1112, 20: +0.1004, 21: +0.0831, 22: +0.0675, 23: +0.0490,`
>  `24: +0.0298, 25: +0.0143, 26: +0.0052, 27: +0.0011, 28: -0.0017, 29: -0.0009,`

>  `30: -0.0012, 31: +0.0041, 32: +0.0092, 33: +0.0014, 34: +0.0069, 35: +0.0150,`
>  `36: +0.0133, 37: +0.0128, 38: +0.0295, 39: +0.0532, 40: +0.0390, 41: +0.0239,`

>  `42: +0.0574, 43: +0.0206, 44: +0.0602, 45: -0.0117, 46: +0.0111, 47: -0.0229,`
Where all figures are to be understood as percentages of league average.

### The structural penalty

The structural penalty \(||\beta||_K^2\) is somewhat more technical and the matrix \(K\)
has several sub-components. They all have the same pattern, where a certain linear combination of terms
of \(\beta\)
is biased to be closer to zero. Sometimes the linear combinations are very simple (a single
term which we want to tame) but sneakily chosen linear combinations can encode some more
subtle concepts, as we shall see.

#### Coaching penalties

For the "overall" and "shell" coaching terms, I use a penalty of 100,000; considerably higher than
the penalties used for skaters. This encodes our understanding of just how much influence
coaches, collectively, can have on the on-ice results. This value is somewhat ad-hoc but gives better
out-of-sample accuracy than at least one larger and at least one smaller value.

#### Non-human diagonal penalties

For the score columns, the zone columns, the rest columns, and the venue-period terms
(in short, for all of the terms that measure the impact of a thing that is not a human)
I use a diagonal penalty value of 0. These terms are not individually theoretically constrained, and the fitting
in this region of the model
is like ordinary-least-squares fitting. I do not expect any overfitting in these terms
because they all have very large data support. Certain aggregates of these terms are penalized, though,
as is described below.

#### Group Penalties

The diagonal penalties allow us to encode beliefs about specific terms. However, the methods we
are using will converge so long as our penalty matrixes are positive semi-definite; such matrixes
are precisely the ones that arise as sums of terms of the form \(ww^T\) where \(w\) is a vector of

coefficient weights. Such terms correspond to asking that the weighted sum
\(\left(\sum_k w_ka_k\right)^2\) of the model covariates \(a_k\) should be small, as can be seen by expanding the
square. In particular, if \(w_i\) is non-zero for a given index \(i\) and zero elsewhere, then we
recover the diagonal penalty \(w_i^2\), necessarily positive, used above for a term \(a_i\).
However, more interesting behaviour can be obtained with more interesting linear combinations.

For example;
whatever the particulars of who starts which shifts in which zones, we expect that the *total* impact of zone starts on the entire league over a season to be zero, since every effect that helps one team should have a matching effect hurting their opponents.

There are a fair few zone terms in the model (thirty-five second-by-second terms for each of the four zone-start terms, for a total of one-hundred-forty), but we can make sure that they collectively have zero impact by adding a term \(ww^T\) to the penalty matrix where \(w\) is the vector whose entry \(w_i\) is the amount of time spent by all skaters in the full season under the zone term corresponding to the index \(i\).

By multiplying this term \(ww^T\) by a very large number (one quadrillion suffices) we can make sure that this degree of freedom is reduced to nearly nothing. Effectively, this makes all of the 140 zone terms behave like 139 terms (since we have imposed one equation on them), without having to resort to asymmetric tricks like designating one of the zone terms as the "reference" relative to which the others must be understood.

I greatly enjoy being able to interpret every term relative to "league average", the fixed notion which anybody can impress on themself by watching a great deal of hockey without their glasses on.

So, after forming the design matrix \(X\), but before considering the on-ice results \(Y\), we
can obtain the relevant weights \(w_k\) with which to encode our prior expectation that shift-start terms
should be, in aggregate, zero-sum.

In the same way, we enforce that:

- The skaters as a group have zero impact on offence and zero impact on defence;
- The six "base" structure terms (home/away, 1st/2nd/3rd period) should have no net impact.
- For each of the home team and the away team, for each of the sixty minutes in the game,
  the seven score terms should have no net impact;

- The rest terms should sum to zero;
- The six "structure" (period and home/away) terms should sum to zero;
- All of the "system" and "shell" coaching terms for all of the coaches taken together should sum to zero;
- For *each* coach, the score-specific system terms should balance, so that every weakness at a given score is balanced by strength at some other set of scores. This lets us interpret those terms as the *changes* in the coach's behaviour from their "normal" (that is, score-free) behaviour.

These penalties are qualitatively different from the individual (diagonal) penalties for players. The diagonal
penalties encode a belief about how the individuals belong to a group whose properties are broadly known but yet
may nevertheless contain many weird and wonderful aspects;
these aggregation penalties enforce logical necessities about our design and so have numerical values that are
many orders of magnitude higher.

#### Smoothness Penalties

Several of the terms, taken together, form a natural sequence. For instance, all of the thirty-five
"offensive zone shift start" terms share a common origin (a chap dropping a puck on one of two faceoff dots)
and while we naturally expect that the impact of this faceoff should change as we get farther from it we

still expect this change to be *smooth*. To say that a function \(f(x)\) is smooth at a given point \(x\) is to say that the changes produced in \(f\) as we move from \(x-\delta x\) to \(x\) are similar to the changes as we move from \(x\) to \(x + \delta x\), as long as \(\delta x\) is not too big.

In our case, we ask that the change \(z_i - z_{i-1}\) should be similar to the change \(z_{i+1}-z_i\); if we subtract the two expressions then we see that we can encode this smoothness at \(i\) with a weight vector with entries \((w_{i-1},w_i,w_{i+1}) = (1,-2,1)\) and zero elsewhere.

By imposing penalties of this type for every \(i\) between 1 and 34 (inclusive) we can obtain zone impact estimates which vary smoothly. Here some care must be taken, since multiplying these penalties with a very large overall factor (like we did with the "net zero" penalties above) will make the sequence of values perfectly smooth; that is, a straight line. By judiciously varying the overall parameter we can obtain sensible variation in every case.

In addition to the four sequences of zone terms, we also apply smoothing penalties to the score terms for
each team, so that each minute links smoothly to the next minute within each period. For both sets of
terms we use an overall scaling of one million.

Previously I used the somewhat clumsier assumption that adjacent values themselves should be similar, rather
than the gentler (and more accurate) assumption that the variation should be smooth. I am grateful to
user @yuzisee in the HockeyViz discord, who pointed out to me that any derivative can be "set to zero"
in this manner, and not merely the first as I had previously done.

### Computational Details

So, after all that, the thing we would like to put our impatient hands on is the
vector \(\beta\) of estimates which minimizes the following expression:
$$

||Y - X\beta||_W^2 + ||\beta-\beta_0||_\Lambda^2 + ||\beta||_K^2

$$

Happily, the usual methods (that is, differentiating with respect to \(\beta\) to find
the unique minimum of the error expression) gives a closed form for \(\beta\) as:
$$

\beta = (X^TWX + \Lambda + K)^{-1}(X^TW Y + \Lambda \beta_0)

$$
In effect, instead of assuming every season that the league is full of new players about
whom we know nothing, we use all of the information from the last eighteen years, implicitly
weighted as seasons pass to prefer newer information without ever discarding old information
entirely.