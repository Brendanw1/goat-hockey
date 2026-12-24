source: https://arxiv.org/pdf/1208.0799

Ratings in Ice Hockey
A.C. Thomas, Samuel L. Ventura, Shane Jensen, Stephen Ma
November 27, 2024
Abstract
Evaluating the overall ability of players in the National Hockey League (NHL) is a
difficult task. Existing methods such as the famous “plus/minus” statistic have many

shortcomings.
Standard linear regression methods work well when player substitu-
tions are relatively uncommon and scoring events are relatively common, such as in
basketball, but as neither of these conditions exists for hockey, we use an approach
that embraces the unique characteristics of the sport. We model the scoring rate for
each team as its own semi-Markov process, with hazard functions for each process that

depend on the players on the ice. This method yields offensive and defensive player
ability ratings which take into account quality of teammates and opponents, the game
situation, and other desired factors, that themselves have a meaningful interpretation
in terms of game outcomes. Additionally, since the number of parameters in this model
can be quite large, we make use of two different shrinkage methods depending on the

question of interest: full Bayesian hierarchical models that partially pool parameters
according to player position, and penalized maximum likelihood estimation to select
a smaller number of parameters that stand out as being substantially different from
average. We apply the model to all five-on-five (full-strength) situations for games in
five NHL seasons.

1
arXiv:1208.0799v2  [stat.AP]  28 Feb 2013
1
Introduction
In many situations where a desired outcome depends on the performance of a group, it
can be difficult to evaluate the individual contributions of its members. The study of sports
provides a number of examples; the easier decomposition of baseball into what are essentially

head-to-head match-ups makes it comparatively easy to tell whether one batter is superior
to another, given enough observations.
The study of goal-based team sports – ice hockey, field hockey, basketball, soccer, and
lacrosse, among others – is considerably more difficult, as the separation of roles is much
more difficult to measure with modern game statistics, especially when player efforts do not

directly lead to goals. In ice hockey, player abilities are historically quantified by citing
offensive statistics, such as goals and assists, defensive statistics such as blocked shots and a
goaltender’s saves, and combinations such as the Plus/Minus statistic (+/-), or the net goals
scored for a player’s team when that player was on the ice. However, these are measured

across many different combinations of players on the ice who contribute to the play, so an
overall assessment of individual ability is not as obvious. Even if we assume that goaltenders
have no role in team offense, there is surely a defensive assessment that can be made for
other players, which is not as easily captured by these count-based statistical measures.

The nature of ice hockey means that scoring events are often quite rare. If we divide
a game into many segments when the total number of goals scored is less than ten, the
majority of these may be empty of scoring events, requiring a treatment that is considerate
of this imbalance; segments of unequal length must also be handled appropriately.

This rarity also contributes to another important consideration – what if the data are
insufficient to adequately separate players from each other in their ratings, or have little to
no predictive value, either for a player’s own future performance or for in-game outcomes?
Any method we use to generate these ratings should take this into account, either as an

integral part of the method or as a post-analysis check.
To manage these factors and generate meaningful player ratings, we propose to measure
the abilities of players in ice hockey according to goal-scoring rates when they are on the
ice, much as in the plus/minus approach.
However, we have two particular features of

our approach that improve upon plus/minus.
First, we consider goal-scoring to be the
combination of at least two semi-Markov processes, modulated by the players on the ice for
each team, so that each player on the ice contributes to both their team offense and team
defense. Second, we regularize these estimates to ensure better predictive performance, which

may also have the benefit of selecting a subset of players to have non-zero (i.e. non-average)
ratings.
Ideally, our method for obtaining meaningful player ratings will have several important
properties. We want ratings that can be interpreted in terms of game outcomes – namely,
goals scored or prevented. In that spirit, we want to distinguish the offensive and defensive

capabilities of each player separately, allowing for a superior assessment of ability, as well
as the quality of a player’s team, teammates and opposition by factoring their abilities into
each observed event. In some cases, we would also like to distinguish a subset of players as
“exceptional” at offense or defense (in either direction).

We continue by describing previous methods for rating the offensive and defensive skill for
players in hockey and other sports in Section 2, as well as describing the data available for this
work. In Section 3 we describe our methodological approach to the problem, demonstrating
many of its applications in Sections 4 and 5. We conclude in Section 6 by discussing potential

extensions to our approach.
2
Previous Approaches for Player Ratings
2.1
Count-Based Measures: Simple Plus/Minus
The notion of tracking the number of goals scored, both for and against, for each player on
the ice is decades old, but its full application took years to reach its current state. In the

National Hockey League (NHL), the world’s premier professional ice hockey organization,
its initial use was said to be pioneered by the Montreal Canadiens hockey club in the 1950s,
though only for their own purposes and in secret. The system was popularized by NHL
coach Emile Francis during the 1960s, though the existing weaknesses of this approach were

obvious even then: it does not take into account each player’s quality of teammates, quality of
opponents, and position. Good players on bad teams often have similar plus/minus statistics
as bad players on good teams.
Without changing the basic structure of the statistic, the most obvious weakness one can
address is the effective rarity of goals, an average of roughly three per team per game. By

adding other events that can lead to goals, more information can be attributed to the efforts
of players on the ice. These typically include shots on goal, either unweighted or adjusted for
the distance from the net, possibly including those that are blocked by the opposing team’s
skaters or miss the net entirely; these include the Fenwick- and Corsi- weighted Plus/Minus;

Macdonald (2012b) lists these and others that have been adapted to the general approach.
Lock and Schuckers (2009) and Schuckers et al. (2011) extend this idea by accounting for
all events that are recorded in a modern NHL game, including faceoffs, turnovers, and hits,

all of which are thought to change the likelihood of the scoring of goals, either due to changes
in puck possession or location on the ice. Each of these has an effective “weight” in terms of
the expected number of goals scored or prevented because that event did or did not occur;
for example, a team that wins a faceoff near their opponent’s goal is more likely to score

in the following seconds than they are to be scored upon, and have a higher probability of
scoring than if their opponent had won the faceoff instead. For a player in a game, the sum
of the weights of events in which they are involved can then inform us about that player’s
overall contribution to the game.

2.2
Regression-Adjusted Measures
The other most notable weakness of the standard Plus/Minus measure, or any of its deriva-
tives, is coincident play: if two or more players are on the ice together for much of their
shared time, it can be difficult to distinguish the abilities of each player from each other

when so many of the outcomes to which they contribute are common to both. This problem
is common to all goal-based team sports.
To handle this issue in basketball, Rosenbaum (2004) proposed to divide a National
Basketball Association (NBA) game into intervals marked by the substitution of players
onto the court. From this, he derived a number of independent events, each containing a

number of scoring opportunities for each team. The outcome of each event is the difference
in points scored between the two teams divided by the time elapsed during the interval; the
predictors are indicators of the players on the court for each team – positive for the home
team, negative for the away team. Using a linear regression model of these player-predictors

on the scoring outcome, each player’s associated coefficient represents their contribution to
the change in score in favor of their team; this is their “adjusted plus/minus” rating. Ideally,
this measure will isolate a player’s contribution to their own rating and remove it from others,
as the quality of their teammates and their opponents is accounted for.

Ilardi and Barzilai (2008) modify this approach by taking every interval as not one but
two events – home scoring and away scoring – and treating them as independent, conditional
on the length of the event. Each player on the court appears in each of these two events,
as an offensive and defense player respectively, and therefore has a distinct rating for each

of these “skills”; the combination of the two can then be taken as the total adjusted player
rating.
Each of these procedures was conducted by Macdonald (2011) on NHL data by noting
player substitutions from official game logs and using these to construct a table of events.
Gramacy et al. (2013) considers a logistic regression model that focuses only on those events

where one team scores a goal, which has the benefit of considering a much smaller set of
events. Neither of these models allows for a user to simulate an entire game; the outcomes do
not correspond to goal scoring processes, but to scoring rates in the former case and relative
ability in the latter.
2.3

Regularization Methods and Variable Selection
One consequence of a regression modeling approach is the relatively large number of pre-
dictors against the number of events we can observe; in one season, there are roughly 400
different players in the NBA, and 1000 different players in the NHL. Because of this, es-

timates of ability on all players can be imprecise due to a potentially small sample on a
subset of these individuals, through large variance or collinearity. One way to adjust for
this is to regularize the estimates of each coefficient, producing biased estimates with lower
variance. Ridge regression (Hoerl and Kennard, 1970) is used by Sill (2010) for the NBA,

and Macdonald (2012a) for the NHL, to account for these difficulties; the degree of regular-
ization was chosen through cross-validation on withheld observations. This approach, plus
other Gaussian-derived models such as James-Stein estimation (James and Stein, 1961), are
compared for the case of batting averages in Brown (2008); this type of comparison is equally

valid in this case.
Gaussian regularization methods produce estimates that are non-zero, but if the point
is to distinguish the relative ability of two or more players, it may be that we are far
less interested in the comparison between players ranked 499 and 500 than we would be
between players ranked 1 and 2.

Many of these lesser players may simply be nuisances
for estimating parameters of greater interest. As a result, incorporating variable selection
along with regularization may be useful. A standard method for this would be the Lasso
(Tibshirani, 1996), in which we obtain both a subset of non-zero parameters as well as

estimates for these parameters.
2.4
Process Models
The nature of substitution and scoring data from the NBA is vastly different from that of
the NHL. In the NBA, there are typically several scoring events for either team per rotation
(the equivalent of a “shift” in hockey), and there are relatively few substitutions per game.

In the NHL, scoring events are much rarer, on the order of 10 minutes between goals, while
players typically only spend about 30-60 seconds on the ice before returning to the bench for
a substitution. As we show in Section 2.5, roughly 98% of these intervals have a total of zero

goals scored. Using this linear regression approach, the event durations will not factor in, and
significant information will be lost. Additionally, since the data are clearly non-Gaussian,
methods based on Gaussian convergence properties may not be reliable, as the error terms
and the prediction terms must be highly dependent to produce the majority-zero data.

The rarity of scoring events relative to the number of observable intervals suggests the use
of a Poisson-type process model. Each event represents an observation of the same players
on the ice, and any event that does not end in a goal is essentially censored by the change in
players. This directly incorporates the observed duration of the event as well as accounting

for the relatively sparse number of goals. Simple Poisson models have been used for making
strategic decisions in hockey (Morrison, 1976; Beaudoin and Swartz, 2010); these methods
can be improved to account for heterogeneity in the scoring rate over time (Thomas, 2007).

Moreover, the game can often be divided into a number of discrete states that give
additional information about the game. Hirotsu and Wright (2002) examine soccer as a
continuous-time Markov process with 6 states: 2 teams can possess the ball on either half
of the field, plus the state of having a goal scored in either net. Thomas (2006) considers

a larger state space for hockey with a semi-Markov process instead. Only when a team has
possession of the ball/puck in their opponent’s territory can they score a goal, so that this
underlying state will then directly influence the scoring rate for each team. This method can
be applied if data on location and possession is available, but this is not currently available

to the public.
We expect that players in the game will similarly affect the scoring rates for each team.
The Cox process model (Cox, 1972) decomposes the rate of this process, described by the haz-
ard function h(t, X) = λ(t, X), into a time-varying component λ0(t) and a time-independent

term for the inclusion of covariates λx(X). Just as in the linear model case, these models
can also be regularized, such as with the Lasso (Tibshirani, 1997).
Table 1: A count of the events of each type in the database. A home team advantage is

apparent.
Seasons: 2007-2012
Away Goal
No Goal (Changes)
Home Goal
Total Events
10,935
1,301,799
11,981
Percent of Total Events
0.83
98.27
0.90
2.5
Source of Data

Records of many National Hockey League (NHL) games are available to varying levels of
detail. For the sake of dividing the game into discrete intervals, we use the interpretation of
Rosenbaum (2004) and Macdonald (2011) that an interval should end either when a player
substitution is made by either team or when an event occurs (e.g. when a goal is scored).

This level of detail is available with ease in game records from the 2007-2008 season until
the 2011-2012 season. We select those shifts in which both teams are at full strength –
each team has five skaters and one goaltender on the ice – and note the duration of the

event in seconds. The outcome is one of three possibilities: the home team scores, the away
team scores, or neither team scores and at least one player substitution occurs. As Table 1
shows, over 98% of the observations are non-goal outcomes, which is highly disproportionate
compared to basketball.

For this analysis, we consider a process whose only events are goals scored by each team.
We have additional information on shots on goal that did not result in goals, on penalties
called that result in man-advantage situations, and on time-outs called (extremely rarely) by
coaches. We do not include these at this stage to keep the analysis on events that directly

influence the final result of winning or losing the game, since shots on goal only lead to goals
a fraction of the time, and the relationship between shots on goal and goals is not as simple
as a fixed fraction of events. Any processes that lead to shots must also lead to goals, and to
add additional competing processes to the model would add an additional level of complexity

that is beyond the scope of this investigation. (See Macdonald (2012b) for how shots can be
used in a standard regression scheme.)
For each season, we divide the games into two groups, uniformly at random – one for in-
sample training (all observations from 80% of the games) and one for out-of-sample validation

(the remaining 20% of games). When we perform any tuning parameter selection, we further
subdivide the in-sample training set for cross-validation.
3
Model Specification
We model the stochastic nature of the game as a model of two competing processes for the
scoring of a goal, censored by player substitutions. Each process has parameters for offensive

and defensive characteristics, and these parameters are regularized by partial pooling. We
use penalized maximum likelihood and full hierarchical Bayesian models to infer parameters
of interest.
3.1
Events Obey A Competing Processes Model
There are, at a minimum, two opposing processes in a hockey game: the home team tries to

score on the away team, and vice versa. Both of these events are relatively rare compared
to the number of observed event intervals, so that it is natural to model these as competing
stochastic processes.
Predictors that modulate these processes can be the teams in the
game, the score of the game, the players on the ice, or some other combination, and the

same predictors appear in each process.
We choose a Cox proportional hazards model for each process, so that the hazard function
has separate components for time dependence and predictors, as h(X, t) = h0(t)h1(X),
where X can represent various factors such as the players and/or team on the ice. For this

investigation we begin with h0(t) = 1; more information on the location of the puck at each
t = 0 may allow us to refine the time-based component in future investigations.
From this, each team’s scoring rate is modeled as a log-linear Poisson process.
The
intercept terms, labeled rh and ra, represent the baseline scoring rates for the home and

away teams, since as we see in Table 1, the overall scoring rate for the home team is greater
than for the away team; in this way, we explicitly detect a home-ice advantage. For each
predictor indexed by p, let (ωp, δp) be a measure of the offensive and defensive contribution

for that predictor, so that a rating of zero corresponds to an “average” contribution; the
corresponding indicators are Xh
p and Xa
p.
The scoring rates for each process are
λh
=
exp(rh +
�
p
(Xh
p ωp + Xa
pδp));

λa
=
exp(ra +
�
p
(Xa
pωp + Xh
p δp))
for this combination.
For each instance of this process, T h and T a are the times to
each event for these processes, and let t be the first time at which any players on the ice

are substituted, thereby censoring the scoring process. We assume that the (unmodeled)
censoring time is independent of these event times, and that conditional on the predictors,
these events are independent of each other. The outcome can then be registered as
Y =












1
if T h < T a, T h < t
−1
if T a < T h, T a < t
0
otherwise

so that (1, 0, −1) represents a home goal, no goal and away goal respectively.
Let T =
min{t, Th, Ta} be the observed time of the event.
Because of the independence condition, the likelihood for this event is then the product
of the individual likelihoods, noting if either or each of the events was censored. With the

survival function form S(x) = P(T > x), we have
f(Y |λh, λa, T)
=
fh(T|λh)I(Y =1)Sh(T|λh)I(Y ̸=1) ×
fa(T|λa)I(Y =−1)Sa(T|λa)I(Y ̸=−1).

Using this approach, each predictor’s offensive parameter coefficient represents the change
in the team goal scoring rate with respect to a baseline rate (in particular, if they are
replaced by another player of typical ability), and likewise for their defensive parameter and
the opposing goal rate.
This method has several advantages for this class of data. Rather than trying to model a

single outcome, such as goal differential, we can simultaneously calculate both the offensive
and the defensive player ability parameters for each player, which are known to be distinct.
The parameters we calculate have a meaningful interpretation in terms of game outcomes,
since it reflects an increase or decrease in scoring rate. We can assess a player’s marginal

goal fraction over data in question by comparing the expected number of goals scored and
allowed by their team given their ratings against the same data with ratings set to zero.
In addition to the offensive and defensive abilities of each player, we can account for
several other possible influences. We can fit parameters to a whole team to capture their

average ability, rather than simply including all the players independently. If we include
both teams and players as predictors, this would change the interpretation of a “player
effect” to be relative to the performance of one’s team. We can also model an effect for
the in-game score differential, since many teams may change their offensive and defensive

strategies depending on how far ahead or behind they are in the game. This may best be
accomplished by selecting a different intercept term depending on the score.
3.2
Regularization of Parameter Estimates
Even though we observe hundreds of thousands of discrete shift intervals in a season, the
potential number of parameters in this model is also very large, and many of the player

ability measures will be made with only a small number of observations, such as players who
appear in only one game. Worse yet are those players who are not on the ice for any goal
by one team and therefore have a maximum likelihood estimate of minus infinity for each
of their parameters. To account for this, we use a hierarchical model to shrink parameter

estimates toward a common mean (namely, zero), with the possibility that different positions
(center, goaltender, winger and defenseman) have different shrinkage behavior. We have a
number of choices for how to carry out this regularization: the choice of prior distribution
or penalty term, the degree of hierarchical structure we impose, and whether we choose to

minimize a function or integrate over a distribution.
The two standard choices for a prior/penalty distribution are the Gaussian and the
Laplace, which penalize the mean squared error and absolute error respectively. We can also
consider a third class that joins the two, in the spirit of the Elastic Net method (Zou and

Hastie, 2005), the Laplace-Gaussian distribution:
Prior Type
PDF
Lasso/L1
f(x|λ) = λ
2 exp(−λ|x|)
Ridge/L2
f(x|σ2) = exp(−x2/(2σ2))/

√
2πσ2
Elastic Net/L1+L2
f(x|λ, σ2) = exp(−σ2λ2/2−λ|x|−x2/(2∗σ2))
√
8πσ2Φ(−σλ)
While each of these regularization options act to stabilize parameter estimates, both in

cases with few observations and in those pairs or multiples with high collinearity, each family
gives a different interpretation for the shrinkage behavior of the covariates.
If we choose the L1 method and set each λ to a constant, then we have a (relatively
standard) Lasso implementation, in which the penalized MLE or MAP estimates for the

parameter may be exactly zero with non-zero probability, which yields a smaller subset of
predictors for which the scoring rate change is distinguishable from zero. The L2 method
with constant σ2 terms yields a ridge regression-like result, in which the penalized MLE or
MAP estimates for each parameter are brought closer but not exactly to zero. Compromising

with the L1+L2 method allows for some of the benefits of both properties, but may sacrifice
the ease of implementation that can be found in the simpler cases. In the case of simple
optimization, the L1 and L2 cases are suited to using cross-validation to choose the penalty
weights λ and σ2. If we are considering multiple partially pooled groups, cross-validation

may no longer be computationally feasible, since searching the space of possible parameters
becomes more difficult the more dimensions we add.
3.3
Implementation
We have two types of problems that we consider: those in which the total distribution
of predictors and their group-level variance terms is of direct interest, and those in which

we are only interested in selecting a subset of relevant predictors. The former case requires
simultaneous estimation of a number of shrinkage parameters, and this dimensionality makes
a search of the space difficult to accomplish with cross-validated methods, so we use the full
hierarchical Bayesian approach. In the latter case, there is typically only one dimension of

interest, as we wish to select from only one relevant subset of predictors, and so here we can
use penalized maximum likelihood estimation much more easily.
3.3.1
Optimization of Penalized Likelihood
We use maximization of a penalized likelihood to get rough parameter estimates, with modest
levels of L1 and/or L2 shrinkage to handle parameters with minimal information in the data,

such as players who played in only one game. We can use this as a starting point for Markov
Chain Monte Carlo to obtain estimates for the pooled variance/shrinkage parameters. For
each MCMC routine, we discard a sufficient number of initial samples as burn-in and thin the
chain sufficiently so that the thinned chain has negligible autocorrelation for all parameters

and a sufficient number of uncorrelated samples (in each of our cases, a minimum of 500)
for use in inference.
We can also simply scan through a series of values for each shrinkage parameter, selecting
the optimal value through out-of-sample validation. This is easiest when there is only one
shrinkage parameter to estimate.

3.3.2
Full Posterior Estimation with MCMC
The full hierarchical model has three levels: from the data, to the predictor coefficients, and
finally to their partial pooling prior distributions. We use a Gibbs sampler blocked on pairs
of variables to estimate model parameters.
• Level 1: Each outcome (Y |Xh, Xa, ω, δ, t)i is distributed as the competing process

model. Each predictor block (Xh
i , Xa
i ) is stored as a sparse vector, given that there are
typically no more than 16 total non-zero terms in each row.
• Level 2: Each coefficient pair (ω, δ)p is distributed according to its prior distribution.
In the Laplace-Gaussian case, this has four terms corresponding to the group g(p) that

has predictor p as a member: the Laplace terms (λω,g, λδ,g) and the Gaussian terms
(σ2
ω,g, σ2
δ,g).
As the intercept terms rh and ra effectively correspond to their own (ω, δ) pair and
belong to their own group, each acts as their own group mean; weak hyperpriors on

their own prior terms act marginally as weak prior distributions.
Each pair (ωp, δp) is updated using a Metropolis sampler with a bivariate Gaussian
proposal distribution. Indexing each observed shift with i, the target distribution
f(ωp, δp|Y, X, σω,g(p), σδ,g(p), λω,g(p), λδ,g(p))

equals the product
f(ωp, δp|σω,g(p), σδ,g(p), λω,g(p), λδ,g(p))
�
i:p∈(Xh
i ,Xa
i )
f(Y |Xh, Xa, ω, δ, t)i.
We initialize all (ω, δ) terms with a penalized maximum likelihood estimate using rel-

atively loose shrinkage parameters.
• Level 3: Each Laplace λ term has a weak Gamma conjugate prior; each Gaussian
σ2 term has a weak Inverse Gamma conjugate prior. If the Laplace-Gaussian is used,
these priors are no longer conjugate to their respective parameter forms.

Each pair (λω,g, σ2
ω,g) is updated through a pair of univariate grid approximation sam-
plers.
The first samples according to the density along the sum of approximate
total shrinkage, 1/σω,g + λω,g/
√
2, while keeping the relative fraction of shrinkage

λω,g/
√
2
λω,g/
√
2+1/σω,g constant;1 after updating these values, the second samples the relative
fraction while keeping the approximate total constant. This is repeated for each pair
(λδ,g, σ2
δ,g). (One can always sample directly from the bivariate grid approximation as

well, though this is less computationally efficient.)
We constructed the sampler using the R programming language with supporting back-end
code in C++. Execution time varies with the total number of covariates, with the simplest
cases (200,000 outcomes and 60 covariates) taking 30 processor-minutes, to the more com-

plicated runs (200,000 outcomes and 2600 covariates) requiring roughly 60 processor-hours.
We used multiple parallel chains with sufficient burn-in periods to collect a sufficient number
of uncorrelated samples. We validated the sampler using the method of posterior quantiles
(Cook et al., 2006).

1The
√
2 factor is added to reflect the fact that a Laplace distribution with scale 1 has a variance of 2.
In each of these cases, we can judge the performance of each selected model initially using
in-sample measures, then confirming goodness of fit by checking against our held-out data.

For MCMC, we use the Deviance Information Criterion, calculated using the individual
samples and the average over all samples, applied to the likelihood of the original (fitted)
data for in-sample fit, as well as to our withheld data for out-of-sample validation.
4
Analysis of Full Posterior Distribution

Since all analyses in this investigation are conducted on events where both teams are at
full strength, we refer to any particular coefficient pair (ωp, δp) as the Mean Even Strength
Hazard (MESH) rating for the corresponding predictor, such as the team (as in Section 4.2),

a particular player (Section 4.3), or the extra contribution of a pair of players (Section 5.2).
We estimate the net MESH rating as offensive ability minus defensive liability, ωp −δp.
4.1
Home-Ice Advantage and Game Score
The simplest version of this process model has only two coefficients, the intercepts for the

home team and away team processes:
λh = exp(rh);
λa = exp(ra).
We can extend this by specifying different intercepts for different game score situations.
For this analysis we choose three: when the home team is winning, tied or trailing.2 Figure
1 shows the estimates of these intercepts in each of the five seasons under consideration,

for home and away teams, by taking each exp(rh) and exp(ra), the per-second rates, and
multiplying up to a full (hypothetical) 60-minute game.
It is clear that the home team has a consistent advantage. Whether or not the effective
2While we can extend this more generally to all combinations of game score, the results of this division

are quite robust.
Scoring Rate by Game Score
Team
Estimate
2.0
2.2
2.4
2.6
2.8
3.0
Home, Trails
Home, Leads
Home, Tied
Away, Trails
Away, Leads
Away, Tied

G
G
G
G
G
G G
G
G
G
G
G
G
G
G
G
G
G
G
G
G
G G G G
G
G
G G
G
Figure 1: The scoring rates per 60 minutes for generic home and away teams in each in-

dividual season, divided by game score. Points are posterior means, lines are central 95%
credible intervals. The home team consistently outscores the away team in all five seasons
and overall within each game situation; scoring rates for both sides are elevated when the
game is not tied, whichever team is winning.

home scoring rate is actually identical in each of the five seasons, they are so close as to be
indistinguishable from each other; this is similar for the away scoring rate. The year-to-year
variability in home and away mean rates is consistent with a common goal-scoring rate across
all five seasons; simulations verify that the change in estimated means is consistent with the

spread in estimation based on the generation of a season’s worth (1230 games) of goals for
each team from the Poisson model.
It is also clear that there is a change in scoring rates by game score. Interestingly, the
scoring rates for each team are raised by the same amount when a team is leading or trailing,

compared to when the score is tied. This suggests that teams are more cautious during tie
scores, and that efforts by the trailing team to increase their own scoring rate, or by the
leading team to increase their margin, result in a corresponding and roughly equal increase
in their opponents’ rate.
4.2

Overall Team Performance, Per Season
Because each of the 30 teams in the data is present in roughly one fifteenth of the total
events, we do not expect the degree of sparsity as when we model the impact of individual
players. This does not mean, however, that the model cannot benefit from partial pooling

on team parameters, both to reduce the effective dimensionality of the model and to improve
predictive accuracy. This model is then specified as
λh = exp(rh + ωhome + δaway);
λa = exp(ra + ωaway + δhome)
with partial pooling under one of our chosen schemes; in general, this is of the form

ωteam ∼Laplace −Gaussian(λteam, σ2
team)
where the shrinkage behavior depends on the prior specification for the parameters (λteam, σ2
team).
We include three sets of intercepts for game score situation, though additional analysis shows
Team Ability, Total
Team
Estimate

−0.3
−0.2
−0.1
0.0
0.1
0.2
0.3
BOS
VAN
DET
WSH
PIT
NYR
PHX
CHI
STL
PHI
S.J
BUF
NSH

DAL
N.J
OTT
CGY
ANA
L.A
MTL
CBJ
COL
FLA
CAR
T.B
EDM
ATL
TOR
MIN
NYI
G
G
G
G
G
GG
GGG
G
G
GG
G

G
G
G
G
G
G
GG
G
G
G
G
GG
G
G
G
G
G
G
G
G
G
G
G
GGGG
G
G
GG
GG
G
G
G
G

G
G
GGGG
G
G
G
G
G
G
G
G
GG
GGG
G
G
GGG
G
G
GG
GG
G
G
G
G
G
G
G
G
GGG
GG
G

GG
G
G
GG
G
G
G
G
GG
GG
GG
G
G
G
GGG
G
G
G
G
G
G
G
GGG
G
GG
GG
GG
G
G
G
GG
G

G
G
G
G
G
G
G
Figure 2: Total team ability estimates for each team in the NHL, grouped by team for
each season; order is by overall team rating. Points are posterior means, lines are central
95% credible intervals. A rating of 0.1 corresponds to a differential of roughly 0.3 goals per

game scored or prevented. Note that only two team-years, the 2012 Boston Bruins and 2010
Washington Capitals, have effects that are significantly different than average.
that our parameter estimates are insensitive to this model choice.
We estimate these parameters within each season using MCMC for each of the three
submodels for pooling. For each shrinkage mode, two variance components are estimated,

for total offensive and defensive ability respectively. For the Laplace-Gaussian prior form,
there are four total parameters, rather than two, and this mode has the lowest Deviance
Information Criterion for all five seasons, both in- and out-sample, as shown in Table 2.
From this point on, we focus on results using only the full Laplace-Gaussian prior.

Figure 2 shows the posterior distributions for each team’s net MESH rating within each
season, using the Laplace-Gaussian prior. As expected, these track well with the number
of goals scored and allowed by each team during these seasons, since the correlation of
parameters across teams is minimal; teams play each other no more than eight times per

season out of a total of 82 games. There are also several significant deviations for some
Table 2: DIC for the Laplace, Gaussian and Laplace-Gaussian pooling priors for the model
with teams as explanatory variables. The Laplace-Gaussian performs the best in each season
and overall in both the in-sample and out-of-sample cases.

Insample
Outsample
Season
L1
L2
L1+L2
L1
L2
L1+L2
2007-2008
57701
57703
57691
14088
14088
14085
2008-2009
59996

59966
59962
15071
15064
15064
2009-2010
61415
61359
61348
15710
15704
15702
2010-2011
62552
62521
62515
15541
15538
15537
2011-2012

62398
62398
62377
15983
15983
15982
teams for one season compared to the rest, such as St. Louis in 2012 (very positive) and
Minnesota in 2012 (very negative), that are not statistically distinguishable from their other
performances but still illuminating nonetheless.

It is worth noting that very few of these parameters have 95% credible intervals that
do not contain zero, suggesting that the amount of information to distinguish a team from
being truly “average” is quite small; however, it is clear that some teams are highly probable
to be better (or worse) than other teams in the league, so that distinguishing a statistically

significant ordering is within the reach of this model. Given the limited amount of infor-
mation, the question arises as to whether we can reliably distinguish player abilities from
average when the information on a single player is much less than that for a single team.
We address this question in the following section.
4.3

Distribution of Player Abilities, Across All Seasons
The estimation procedure for team effects is relatively straightforward, given the relative
balance of the design matrix. Once we consider individual players, more questions arise
since the design matrix can be far more unbalanced; for example, a player’s defensive rating
may be trickier to estimate because they share the majority of their shifts with a single

goaltender. Arguably, it gets worse if both players are great players, since they may both be
retained by a single team for much of their careers.
This is made easier when dealing with data from multiple seasons, as the more players
change teams, the more the players in the league will mix. We therefore model player abilities

as constant over all five seasons, which we refer to as the “grand model”, specified with the
following terms:
• Overall home and away effects with score differential effects.
• Offensive and defensive parameters for all skaters (centers, wingers and defensemen).
• Defensive parameters only for goaltenders.
• Laplace-Gaussian pooling for each type of ability and each position parameter (center,

left wing, right wing, defenseman, goaltender).
We do not include team effects at this stage specifically because we are trying to compare
players across teams, and their collinearity with goaltenders is needlessly complicating. We
are still resigned to the degree of confounding in defensive estimates, since the goaltender

not only plays a large role, but is not typically replaced throughout the game, most often
only relieved during a poor outing. We use the standard MCMC implementation to estimate
parameters.
There is only a small subset of players whose ratings can be considered statistically
significant. Of 1592 total players over five seasons, 37 have player ratings whose effective

total (offensive skill minus defensive liability) have 95% central credible intervals that do
not contain zero.
Of these, 36 are positive; only one player, Stephane Veilleux, had a
negative total rating with statistical significance, suggesting that he is a good enough player
to log regular ice time with a major league team, but not so good that his contributions

in even strength are less than the league average. (This is not necessarily the same as a
“replacement”-level player.) The top five players at each position group are given in Table
3.
4.3.1
Overall Variability of Rating By Position
Figure 3 shows the variability of player abilities at each position according to their respective

Laplace-Gaussian distributions. The first graph shows us an approximate proportion of the
fraction of variability best explained by the Laplace term, as an indicator of the degree to
which a distribution of players has heavier tails; the higher this is, the higher the number
of “extreme” players. The second graph shows the total variability of player abilities as the

standard deviation of player estimates at each iteration of the MCMC.
Several matters are apparent. There is considerable variability in offensive ability for
forwards (centers and wingers) but far less for defensemen. This is consistent with the notion
that defensemen have less impact on offensive output during even-strength situations.

For all positions other than goaltender, defensive variability is far smaller than it is for
offense. Two explanations are immediate. First, it may be that the collinearity between
skaters and goaltenders is causing our estimates of goaltender ability to be more variable
than they are in reality, and less variable for the skaters. Second, since the total defensive

burden is shared by six players (five skaters plus one goaltender) rather than the five for
offense, and the bulk of defensive skill is taken up by the goaltender, the total amount of
“defensive skill” available to be shared by skaters is considerably smaller, and therefore there

is less total variability between players.
How valuable is an individual position to a team? A typical starting goaltender plays
about 60 full games a season for their team, while first-line offensive and defensive players
will have the equivalent of roughly 30 and 35 full games respectively. On average, a good

goaltender is worth roughly what a good offensive player is to a team’s total output with
respect to “average” players, while a good defensive player appears to be worth considerably
less.
The center position has, on the whole, more effect on defensive performance than a
defenseman does, and wingers seem to have roughly equal defensive variability as the defense

position has total variability. This would seem to confirm the case that when forwards have