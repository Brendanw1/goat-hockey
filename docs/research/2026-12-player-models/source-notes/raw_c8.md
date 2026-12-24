source: https://onice.dev/status/

onice data status: updates, coverage and changes

# Data status

How fresh and how complete the data is, which version of the metrics is served and what changed. The numbers here are counted from the same database as the tables and the API.

## Right now

|Last daily update finished|23 Dec 2026 11:13 UTC|
|--|--|
|Last game processed|2026-12-22|
|Version of the metrics|3|
|Expected goals model|version 12, trained 2026-11-26|

The data is updated once a day, in the morning US Eastern time. A game gets its page with the chances, the shot map and the shifts after the update that follows it.

## Coverage by season

Processed games are the finished games that the calculations have read and checked. A game with no NHL shift data is missing from the tables, as the Methodology page explains. xG / goals is the expected goals of the model over the goals scored.

|Season|Finished games|Processed|No shift data|xG / goals|
|--|--|--|--|--|
|2026-27|600|600|0|0.98|
|2025-26|1394|1394|0|1.00|
|2024-25|1398|1398|0|1.00|
|2023-24|1400|1400|0|1.00|
|2022-23|1400|1400|0|1.00|
|2021-22|1401|1401|0|1.00|
|2020-21|952|952|0|1.00|

|2019-20|1212|1211|0|1.00|
|2018-19|1358|1358|0|1.00|
|2017-18|1355|1355|0|1.00|
|2016-17|1317|1317|0|1.00|
|2015-16|1321|1321|0|1.00|
|2014-15|1319|1319|0|1.00|
|2013-14|1323|1322|0|1.00|

|2012-13|806|806|0|1.00|
|2011-12|1316|1316|0|1.00|
|2010-11|1319|1319|0|1.00|

## What changed

### G-ixG in the Shooting columns of the skaters

2026-12-08

The Shooting columns of the individual skater table have G-ixG, the goals minus the expected goals of the shooter. The table can be sorted by it, and with the From and To dates it shows who has scored more or less than his chances were worth over the last weeks.

### Filter by game dates on the tables, referees, coaches and roles

2026-12-07

The filters of the player and team tables, the referees, the coaches and the Lines and units page have two new fields, From and To, for the first and the last game date. Only the games between the two dates count, and the last 5 games of the roles are the last 5 of them. The tables could always be cut by fd and td in the address and the API now takes fd, td and date for the roles too.

### API: one day, sorting by date and a range of days

2026-12-07

Every endpoint with fd and td now takes date for one game day. The list of games needs no season when it is cut by dates, sort=date works as game_date, and the parameter season is read as seasons. The referees and coaches take fd, td, date, sort and order, the role changes take sort and order, and the schedule takes td for a range of up to 31 days. A wrong sort now lists the columns that exist.

### Lines and units: sort by a click on a column, power play minutes of 5 games

2026-12-04

The Lines and units page sorts by a click on the heading of any column, the highlighted one being the column the rows are ordered by, and the API has the parameters sort and order for roles. A new column and field, recent_pp_min, has the power play minutes of the last 5 games. The power play unit 1 is the top five skaters of the team by power play time in that game and not the first unit of the coach, and the column titles and the note under the table now say so.

Lines and pairs now follow who played together at 5v5 and no longer the rank of the ice time, so a forward moved to another line is placed with his real linemates.

### RAPM, GAR and WAR now come with their uncertainty

2026-12-04

Every RAPM value has a new column with its standard deviation (rapm_xgf60_se, rapm_xga60_se, rapm_net60_se), and GAR and WAR have gar_se and war_se, the uncertainty of their RAPM parts. About two of them make a 95% interval. A player with little ice time has a wide one, a regular a narrow one. The values themselves did not change.

### RAPM on goals and shot attempts

2026-12-04

RAPM is now fitted on goals and on shot attempts (Corsi) as well as on expected goals. rapm_gf60, rapm_ga60, rapm_gnet60 and rapm_cf60, rapm_ca60, rapm_cnet60, each with an uncertainty column for the net value. The columns are in the RAPM group of the skater and goalie tables.

### GAR and WAR for goalies

2026-12-04

The goalie table now has GAR, WAR and SPAR: the goals a goalie saved above expected less what a replacement goalie would have saved on the same chances, with its uncertainty from the luck of the shots (gar_se, war_se). The methodology page explains how it is found.

### Metrics version 3: a stronger expected goals model

2026-11-24

The expected goals model is now gradient boosting that learns from the newest seasons only. Besides the place and the kind of the shot it looks at the play before the shot (a faceoff, a hit, a giveaway, a takeaway or another shot, how long before and how far away) and at how long the players on the ice had been in their shifts.

On a season it never saw it tells goals from other shots better than the old model, and its calibration is closer for the most dangerous shots. Expected goals and the numbers built on them changed a little: goals saved above expected, finishing, shooting talent, RAPM, GAR and WAR. The metrics version in every answer of the API is now 3.

### Copy image and Embed on the compare and luck pages

2026-11-16

The Compare players page now has a head-to-head card of the two players that can be copied as a picture and embedded, and the Luck and regression page has a bar chart for each of its four lists with the same buttons.

### Buy low and sell high, trade check and a chart builder

2026-11-16

Buy low, sell high lists the skaters whose shooting luck is far from their own norm of the three seasons before. The Trade check sets one to three players against one to three in the numbers fantasy leagues count, with the games left and how hard they are. The Chart builder draws one number over the games of a season for up to five players or teams, to copy, download as a picture or embed. All three are in the API too.

### Fantasy hockey: risers and fallers, opponents in the calendar, player cards

2026-11-16

A new Fantasy section gathers the tools. Risers and fallers lists the skaters whose ice time, power play time or place in the lines changed in their last 5 or 10 games against their own season. The Fantasy calendar now says how hard the opponents of the week are, for skaters and for goalies, with a rating of the week. Every player page has a card with the percentiles of the player among his position, to download and to share, and the percentiles are in the API. All of it is in the API too.

### Sign in with Google

2026-11-13

You can create an account and sign in with your Google account: one click, no password to invent and no confirmation letter, because Google has checked the e-mail already. An account with the same e-mail is the same account.

### Visitor counts: only people are counted as people

2026-11-11

A page view now counts as a person only when the page confirms in a browser that it was shown. Programs that copy pages and pose as browsers, which made single days look ten times busier, are counted apart. Pages that were not found are no longer recorded as visits.

### Pages that explain the ideas behind the numbers

2026-11-09

The glossary now has a page for each idea: expected goals, Corsi, Fenwick, PDO, score and venue adjustment, danger chances, GAR and WAR, RAPM, zone starts, relative stats, goals saved above expected, WOWY, quality of competition and the game situations. Every game page also has a short summary with its own numbers. The API lists the same pages at glossary/terms.

### Every table downloads as CSV or Excel, more charts to embed

2026-11-06

Signed-in visitors can download any table of a page as a CSV or an Excel file, or all the tables of a page in one Excel file (a sheet for each table). This works on the team, player and game pages and on the tools too, not only on the main tables. The rolling charts are four in a row on a wide screen.

The Embed and Copy image buttons are now also on the shot map and the game flow, power plays, shift chart and player maps of a game, on the shot locations of a team and of a player, on the shift curves of a player and on the two charts under the standings. An embedded chart always names what it is about: the team, the player, the game or the season.

### Charts you can embed and copy, a fantasy calendar, a luck board, ice time usage

2026-11-05

Every rolling chart of the rolling page and of a team page has an Embed button (the code of an iframe with a preview) and a Copy image button. The Fantasy calendar lists the games of every team in a week, the back-to-back nights and the games left. The Luck and regression page shows who scores above or below the chances, who has a high or low PDO and which goalies save more or less than expected.

The Ice time usage page shows who plays how many minutes for a team, how much of the power play and the penalty kill each player is on the ice for, and the pairs and lines with the most minutes.

### Metrics version 2: a better expected goals model

2026-11-04

The expected goals model counts recent seasons more and gives every finished season a level of its own, so the xG of each season now matches its goals. Expected goals and the numbers built on them changed a little: goals saved above expected, finishing, GAR and WAR, shooting talent. The metrics version in every answer of the API is now 2.

### Games the NHL gave no shift chart for are filled from its reports

2026-11-04

For 119 games (57 of 2024-25 and 62 of 2026-27) the NHL data service has an empty shift chart. Their shifts now come from the official time-on-ice reports of the NHL, which agree with the chart where both exist and with the box score. These games are in the season tables and the API now.

### The Methodology page

2026-11-02

The Methodology page describes how the numbers are made and checked, with figures counted every day from the database: the data behind the numbers and how the expected goals model fits each season.

See also Methodology for how the numbers are made and checked.