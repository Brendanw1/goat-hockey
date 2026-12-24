source: https://wonderpenstoo.wordpress.com/2026/11/21/unconventional-wisdom-expected-goal-models-part-4/

Unconventional Wisdom – Expected Goal Models part 4 – WonderPens Blog Too

WonderPens Blog Too

Seattle Kraken (formerly Pittsburgh Penguins and Vegas Golden Knights)

# Unconventional Wisdom – Expected Goal Models part 4

I thought I was finished with this topic after the first few posts looking over the previous three seasons, but a couple weeks ago there was a reporter who said that Expected Goals was the most overrated stat and that the publicly available models are not even close to accurate. So that made me want to take another look at the data and see how the public data models are faring so far this season, however I decided to put off working on it until we got at least a quarter of the way through the season.

And that is where we are today, the NHL has passed the threshold for their first 25% of the games played in the 2026-27 season, so it seemed like a good time to revisit this topic. It also gives us an opportunity to see how the different metrics look in small sample sizes, since last time I examined their efficacy over three seasons of data.

And finally I wanted to see how some of the sites that updated their xG model look now compared to what they were over the prior 3 years.

## Data

I grabbed data from nine different analytics sites this time, I am only going to look at the All Situation data this time rather than comparing 5-on-5 data as well. I am also only going to look at the adjusted data when that is an option, since last time we determined that all of the sites who have adjusted data had higher correlations than they did with their raw model.

The HockeyAlchemy xG model doesn’t have the option to click for adjusted data, I could have gotten the score and venue adjusted xGF% but they didn’t have it for xGF and xGA which is what I used to calculate everything in my chart. Then NaturalStatTrick we only have raw data because we are looking at All Situation data and they only do score & venue adjusted 5-on-5 data.

The others that do not do adjusted data include Puckalytics, BenchRates, and HockeyGameBot, although they may already have the adjustments in their models and not include raw data as a separate option. Then we have HockeyStats which has an option to click for Score Adjusted, and PostHockey not only has a slider to select score & venue adjusted data but also has their xG model available to be adjusted by shooter talent and goaltending talent.

Lastly are the two that publicly announced they changed their old xG metrics this season, so we have the new EvolvingHockey score & venue adjusted model and the new MoneyPuck model using score, venue, and flurry adjustments.

We will be comparing actual Goals per 60 to Expected Goals per 60, actual Goals Against per 60 to Expected Goals Against per 60, and Goal Differential to Expected Goal Differential. One thing I noticed in gathering the data is that for some reason PostHockey had 2 fewer goals listed than everybody else, and what I think happened is that they do not include penalty shot goals, even though the NHL counts those towards the goal total in the game.

In addition, I noticed that HockeyAlchemy had a lot higher goal total than everybody else, and realized that they counted all the shootout wins as goals as well, but if you add those in their total does match what the NHL has listed on their website. When we compare G totals to xG totals the most accurate so far is Puckalytics who was a mere 0.12 GF above and 0.06 GA above the actual numbers.

HockeyStats is 19 below on both GF and GA, MoneyPuck is 44 above, HockeyAlchemy is 48 above, BenchRates is 60 below, EvolvingHockey is 61 below, NaturalStatTrick is 78 below, HockeyGameBot is 92 below, and lastly PostHockey is 174 above.

##### Goals vs Expected Goals

This time the highest Pearson correlation coefficient R-value between Goals For and Expected Goals For is EvolvingHockey, so their reworked model seems to have done well for them. After them it is HockeyStats, and then MoneyPuck who is the other one whose new model seems to be doing much better this year.

The other strong correlation is HockeyGameBot, which is impressive since they don’t even have the score adjustment option. Just below them is PostHockey, Puckalytics, Benchrates, and HockeyAlchemy. However, NaturalStatTrick still remains the lowest correlation, as I said last time they really need to rework their model as well. That also means that for now HockeyStatCards is the least correlated with actual goals, since they use NaturalStatTrick data, although I believe I saw them tweet about working on implementing their own soon.

When we look at the correlation between Goals Against and Expected Goals Against the highest R-value is once again EvolvingHockey, so once more pointing out that their new reworked model seems to be quite good. After them is BenchRates, it is nice to see that they are pretty solid when it comes to defensive metrics then, followed closely by MoneyPuck and HockeyGameBot, and then HockeyStats whose weak point does still seem to be assessing defensive performance.

Next is Puckalytics, followed by HockeyAlchemy and NaturalStatTrick, and then last is PostHockey, which is very surprising because they were one of the best in the 3-year data. Maybe they just need a bigger sample size for their model to function properly. As for the differential GF% vs GF%, that is what the chart above is sorted by.

So as far as the most accurate to use, at least in a small sample size of only a quarter of the season, now seems to be HockeyStats, MoneyPuck, and EvolvingHockey. I like both HockeyStats and MoneyPuck, and I used to use EvolvingHockey a lot as well so I am pleased to see they have improved so much.

I am sure they didn’t see any of my posts, and even though a few of the graphs I posted on Twitter got a lot of retweets they probably didn’t see those either, but it is a nice coincidence that they decided they needed to rework their model shortly after I posted about how they were well behind over the past the years.

The next tier down is HockeyGameBot then Puckalytics, with PostHockey, HockeyAlchemy, and Benchrates clustered fairly close together. The bottom tier is now NaturalStatTrick, but they may have been higher had I looked at 5-on-5 data where they had score adjustments available.

##### Expected Goals vs Points%

When we compare the Pearson Correlation Coefficient between Expected Goals For and Points in the NHL standings what we find is that once again the highest R-value comes from EvolvingHockey followed closely by HockeyStats and then MoneyPuck. Those are the three top tier sites with a strong correlation above a 0.7000, while the others all still fall within a respectable moderate correlation. Next is Puckalytics followed by PostHockey and HockeyGameBot. Then it is HockeyAlchemy, with NaturalStatTrick and BenchRates bringing up the rear.

When looking at Expected Goals Against compared to Points% it is an inverse correlation, that is why they are negative numbers because the better you play defensively the better you do in the standings. The best R-value here is MoneyPuck followed by EvolvingHockey and then HockeyStats, so once again the usual suspects are in the top three. After them is HockeyGameBot then HockeyAlchemy, Puckalytics, and BenchRates still showing a strong correlation with success in the standings. The final two are PostHockey and lastly of course is the usual bottom feeder Natural Stat Trick.

Once again, the chart above is sorted by xGF% and shows us the usual top three choices are between HockeyStats, MoneyPuck, and EvolvingHockey. Really it comes down to personal preference, but they all seem to be solid options. The rest of them also still have strong correlations, just a bit lower than the top tier metrics. So the next tier down is HockeyGameBot, Puckalytics, and HockeyAlchemy then after them is PostHockey and BenchRates. However, we do find NaturalStatTrick down at the bottom in a tier of their own.

## Conclusion

Ultimately use whichever site you like best, which has the features and ease of use that works best for your own personal preferences. I personally like MoneyPuck because of the ease of downloading data and the vast array of stats they have available in their sheets, plus I tend to err more on the side of defensive performance so I like to see they do well in those metrics. I am pleased to see their new model has improved so much, and that they do well despite the small sample size of looking at just a quarter of a season.

However, I do also like HockeyStats site, and they have some things on theirs that are not available on MoneyPuck, such as WAR and GAR, and they do make it easy to navigate their site and download the data to use. I also have to reiterate how impressed I am that EvolvingHockey saw that their model was lacking and decided to completely rework it and now has one of the top metrics available.

The main thing that keeps me from using them is that so much of their features are locked behind a paywall for pro subscribers, even the ability to download the data, so it is tedious having to copy and paste to use it.

Puckalytics I am a fan of, and I am still extremely impressed that his xG model was spot on for the league-wide goal totals so far this season, although it does fall behind when it comes to addressing individual teams performance. However, his site has a nice easily accessible database of NHL Edge data, as well as his own unique Player Archetypes stats. I haven’t played around much with HockeyGameBot, but they do make those really neat animations of goal recaps.

HockeyAlchemy I also haven’t used too often, I discovered them this past summer when I was comparing different WAR and Player Share models, but I do see that they have updated their UI to make their site more user friendly and it is now easier to access their data. Not only do they do WAR but they also have their own neat little goal recap animations with on-screen information.

However, I will say that I expected their correlations to be higher, I had heard that it was touted as the most accurate data, but perhaps they need a larger sample size to work with, I will have to remember to look at the 3-year data and see how they stack up against my past posts now that I can access the data.

PostHockey is perhaps the most surprising, because when we looked at the 3-year data they were at or near the top, or at least their adjusted data was. So either they are suffering from small sample size and may improve as the season continues, or else the other sites that reworked their models just got that much better and surpassed them.

Of course, last time when I has the Tweet that got shared a lot and introduced me to PostHockey via their reply they were the one that complained about me looking at linear correlations within season data and said their model was meant to be predictive of future performance. However, since I do not have access to data to compare even minutes vs odd minutes I cannot say whose model is the best at predictive evaluations, only which are best able to assess current performance and grade how a team did now rather than how they may do some day.

They are also one of the sites whose features are mostly behind a paywall, you have to copy-paste since you can’t download without a subscription. The biggest reason I don’t check them more is that my antivirus blocks their site, it pops up saying it detected a malicious phishing script, and even after I clicked false detection months ago it informed me that they evaluated it and determined it does indeed contain malicious scripts.

So any time I want to grab data from them I have to pause the antivirus, which means I don’t really take the time to look around and see what all they have available without paying a monthly fee to access it.

I also like BenchRates, the people that run in are nice and always active on Twitter, but their site is mostly geared towards evaluating which players are most worth their contract, so I suppose a bit similar to SPAR. It is an interesting and unique way to visualize player performance, but I personally like looking at raw data and doing calculations myself to get the different metrics to analyze.

They do have a lot of neat data though, including the ability to look at the xG from just shots on goal, which is something that takes a lot more effort for me to do manually from the MoneyPuck shot data. I suppose I should also point out that I do occasionally get a pop up from their site that the antivirus is blocking a malicious phishing URL, but in this case it is a single element on the site and it does not prohibit me from accessing the site itself the way PostHockey’s malicious scripts do.

So while I shy away from using PostHockey due to the way it effects my antivirus software, I can still access what I need from BenchRates.

Lastly of course is NaturalStatTrick, and I am left with the same conclusion I had in my other posts. I cannot recommend using their data, and unless they rework their model the way that some of the other sites did they are going to continue being left far behind. And unfortunately it means I am still forced to disregard any of the information from HockeyStatCards as long as they continue using their data, which is unfortunate because I enjoy the concept of the Game Score method of player analysis.

However, once they do produce their own data models to use, or switch to using one of the better sites, then they will once again be a fun and valuable way of visualizing performance. I’m sure there are other sites out there I could look at as well, I would never have known BenchRates, HockeyGameBot, or PostHockey existed if they had not replied to the tweet and discussed how their models matched up against the rest, and then HockeyStats and HockeyAlchemy I only ended up accidentally stumbling upon them this past summer when I was searching for WAR models.

Whichever site you choose, the xG models all have at least high moderate correlations and some of them quite strong, so just use whichever has the features you prefer.

## Author: TKNoodle

I write about hockey, mostly focused on the Pittsburgh Penguins but will occasionally write about Vegas Golden Knights and Seattle Kraken.

NHL, AHL (Wilkes-Barre/Scranton Penguins, Henderson Silver Knights, and Coachella Valley Firebirds), ECHL (Wheeling Nailers), and various prospects from my teams playing in Europe (SHL, Liiga, KHL, etc...), the Canadian Major Juniors (OHL, QMJHL, and WHL), and in the NCAA (and some in lower tier juniors prior to joining the NCAA). View all posts by TKNoodle

Author TKNoodlePosted on November 21, 2026November 20, 2026Categories Unconventional WisdomTags NHL

Praise Be To Foley, Vegas Golden Knights Hockey Website