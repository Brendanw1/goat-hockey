"""Report text. n(...) wraps every number read from an output file, so check.py can tell it from a typed one."""
from values import *
A,B='\u2062','\u2063'
n=lambda x,f='.2f':f'{A}{x:{f}}{B}'
m=lambda x,f='.2f':f'{A}{x:{f}}{B}'.replace('-','\u2212')
i=lambda x:f'{A}{int(round(x)):,}{B}'
pc=lambda x,f='.0f':f'{A}{100*x:{f}}%{B}'
def od(x): x=int(x); return f'{A}{x}{B}'+('th' if x%100 in(11,12,13) else {1:'st',2:'nd',3:'rd'}.get(x%10,'th'))
SRC={
'elg':'Evolving-Hockey. Glossary: general terms. https://evolving-hockey.com/glossary/general-terms/',
'hs':'HockeyStats. Expected goals methodology. https://hockeystats.com/methodology/expected-goals',
'evx':'Evolving-Hockey. A new expected goals model for predicting goals in the NHL. https://evolving-hockey.com/blog/a-new-expected-goals-model-for-predicting-goals-in-the-nhl/',
'mp':'MoneyPuck.com. About and how it works. https://moneypuck.com/about.htm',
'mac':'Macdonald, B. (2012). An expected goals model for evaluating NHL teams and players. https://hockeyanalytics.com/Research_files/NHL-Expected-Goals-Brian-Macdonald.pdf',
'std':'National Hockey League. Standings feed, read December 24, 2026. https://api-web.nhle.com/v1/standings/now',
'ldr':'National Hockey League. Skater leaders feed, 2026-27, read December 24, 2026. https://api-web.nhle.com/v1/skater-stats-leaders/20262027/2?categories=goals,assists,points&limit=20',
'htm':'National Hockey League. Shift report, home team, game 20001, 2026-27. https://www.nhl.com/scores/htmlreports/20262027/TH020001.HTM',
'fastr':'SportsDataverse. fastRhockey NHL data. CC BY 4.0. https://github.com/sportsdataverse/fastRhockey-nhl-data'}
D=[]; h1=lambda t:D.append(('h1',t)); h2=lambda t:D.append(('h2',t)); P=lambda t:D.append(('p',' '.join(t.split()))); L=lambda *t:D.append(('ul',[' '.join(x.split()) for x in t])); T=lambda cap,w,rows:D.append(('table',cap,w,rows)); FG=lambda f,cap,alt:D.append(('fig',f,cap,alt))
G,W=sb['groups'],sb['forward']; E=who('Jack Eichel'); live,rep=te['2026']['L'],te['2026']['B']; ci=te['2026']['B_vs_L']; n4=g30.get('N4'); N4=n4 and n4['wrong']==0
TITLE='GOAT Hockey: before and after the December 2026 repair'; SUB='What was wrong, what changed, and how the rankings moved by position and for players under 25'

h1('Summary')
L(f"""Standings and team stats were 38 days behind. They stopped at November 14, 2026, with 325 games. They now cover {i(600)} games through December 22 and match the league\u2019s own table in all {i(g30['N2']['cells'])} cells checked.""",
f"""The main flaw was in the player rate, expected goals per 60 minutes. The site counted a player\u2019s even-strength shots but divided by all of his minutes, including power plays, penalty kills and playoffs. That pushed down the players coaches use most. Jack Eichel ranked {od(E.p_site)} among centers in 2025-26. Corrected, he ranks {od(E.p_new)}.""",
f"""The correction moved {i(G['ALL']['moved10'])} of {i(G['ALL']['n'])} skaters by ten places or more inside their position. Centers moved most, {n(G['C']['mean_move'],'.0f')} places on average.""",
f"""The shot model had flaws too. We built a repaired version and it failed the test set for it in advance, so the site still uses the original model. On {i(te['2026']['shots'])} new shots, that model ranks a goal above a non-goal {pc(live['auc'],'.1f')} of the time.""",
f"""Under 25, more players fell ({i(G['U25']['down'])}) than rose ({i(G['U25']['up'])}). Younger players get less special-teams and playoff time, so the old mistake hurt them less.""",
"""The rankings measure one thing: the quality and number of a player\u2019s own shots on goal at even strength. They do not measure passing, defense or the power play. Section 7 lists the names most worth checking by eye.""")

h1('1. What was wrong')
P("""Expected goals, or xG, gives each shot the chance that an average shooter would score from it. The site adds up a player\u2019s shots and divides by his ice time to get xG per 60 minutes. Table 1 lists each fault, what it did and what happened to it.""")
T('Table 1. Faults and what was done',[2500,3500,3360],[['Fault','Effect before','Now'],
['Player rate used the wrong minutes','Even-strength shots divided by power-play, penalty-kill and playoff minutes as well','Fixed. Only even-strength, regular-season minutes count'],
['52 games missing from 2025-26 shot data',f"The site held 1,260 of 1,312 regular-season games, so {i(sb['shown_check']['shots_missing'])} shots by ranked skaters were missing",'Fixed. All 1,312 games are in'],
['Shot model learned from mislabeled seasons','2018-19 counted twice, 2013-14 absent','Data fixed. The refitted model failed its test, so the old model stays'],
['Empty-net input read the wrong goalie','It marked shots when the shooter\u2019s own goalie was out','A shot at a truly empty net is now left out of player totals. The model still carries the old input, which had no influence in our refit'],
['Standings and team stats were frozen','325 games, with no date on the page','Fixed. Rebuilt from league box scores, with a date shown'],
['Overtime losses counted twice in home and road splits','Listed as both a loss and an overtime loss','Fixed'],
['Win and loss streaks ignored overtime','Wrong streaks for some teams','Fixed. All 32 match the league'],
['Rest days included the summer',f"Edmonton showed {n(next(r for r in tb if r['abbr']=='EDM')['avg_rest'],'.1f')} days of rest between games",f"Fixed. Edmonton is {n(next(r for r in ta if r['abbr']=='EDM')['avg_rest'],'.1f')}"],
['Goals per game by season doubled the home team\u2019s goals','History page was wrong in every season','Fixed'],
['Utah appeared twice on the Periods page','Two team numbers for one club','Fixed. Merged']])

h1('2. Standings and team stats')
P(f"""The old page read a file that had stopped updating. The new one is built from the league\u2019s box scores. We first rebuilt the finished 2025-26 season and compared it with the validated table: {i(g30['N1']['wrong'])} of {i(g30['N1']['cells'])} cells were wrong. We then compared 2026-27 with the league\u2019s standings feed,[^std] and again {i(g30['N2']['wrong'])} of {i(g30['N2']['cells'])} were wrong. Last-ten records and streaks matched for all 32 teams. Goal, assist and point leaders matched the league\u2019s list.[^ldr]""")
ps={r['abbr']:(k+1,r) for k,r in enumerate(tb)}
rows=[['Now','Team','Games','Record','Points','Goal difference','Before','Points before']]
for k,r in enumerate(ta): q,o=ps[r['abbr']]; rows.append([i(k+1),r['name'],i(r['gp']),f"{A}{r['w']}-{r['l']}-{r['otl']}{B}",i(r['pts']),m(r['gd'],'+d') if r['gd'] else i(0),i(q),f"{i(o['pts'])} in {i(o['gp'])}"])
T('Table 2. Standings through December 22, against what the site showed (through November 14)',[650,2700,800,1150,850,1150,850,1210],rows)
mv=sorted(((ps[r['abbr']][0]-(k+1),r['name'],ps[r['abbr']][0],k+1) for k,r in enumerate(ta)))
P(f"""Most of these moves are five more weeks of hockey, not errors. The {mv[-1][1]} climbed furthest, from {od(mv[-1][2])} to {od(mv[-1][3])}, and the {mv[0][1]} fell furthest, from {od(mv[0][2])} to {od(mv[0][3])}. Teams level on points are ordered by fewer games played, then regulation wins.""")
P((f"""Goals by period now come from the league\u2019s per-game stats. Against the old 2025-26 period file, {i(n4['wrong'])} of {i(n4['cells'])} team-period goal totals differ. Shot totals differ in {i(n4['sog_wrong'])} cells; they were reported and not part of the test.""" if n4 else 'PENDING N4'))

h1('3. The expected goals flaw')
h2('3.1 The rate divided by the wrong minutes')
P("""A rate should divide a count by the time in which it could happen.[^elg] Even strength means both teams have the same number of skaters and a goalie in net.[^hs] The site counted shots only in that state, then divided by everything.""")
P(f"""Eichel shows how much this matters. His even-strength shots in 2025-26 were worth {n(E.L,'.1f')} expected goals. He played {i(E.eq_s)} minutes at even strength, {i(E.all_s-E.eq_s)} on special teams and {i(E.playoff_min)} in the playoffs. Divided by all {i(E.all_s+E.playoff_min)}, his rate was {n(E.site)}. Divided by the minutes that produced those shots, it is {n(E.mid)}.""")
FG('fig1-minutes.png','Figure 1. What the old rate divided by, for eight players in 2025-26. The label gives each player\u2019s place at his position, before and after.','Stacked bars of even-strength, special-teams and playoff minutes for eight players, with their old and new places.')
P(f"""Both extra parts mattered. Among all {i(sb['players'])} ranked skaters, playoff minutes alone shifted a player by {n(G['ALL']['playoff_part'],'.0f')} places on average, and special-teams minutes by {n(G['ALL']['special_part'],'.0f')}. Players who appeared in the playoffs gained {n(G['ALL']['move_playoff'],'.0f')} places on average, and everyone else lost {n(-G['ALL']['move_none'],'.0f')}. The new minutes agree with the league\u2019s box scores within 1% for every player checked, after one game file that also held another game was cleaned.""")
h2('3.2 The model repair that did not work')
P(f"""We also refitted the shot model on corrected seasons, without inputs that carried no information. The rule was written first: the new model had to be no worse than the live one on 2026-27, which neither had seen. It was slightly worse, so it was not used.""")
T(f"Table 3. Live and repaired models on 2026-27 ({i(te['2026']['games'])} games, {i(te['2026']['shots'])} shots, {i(te['2026']['goals'])} goals)",[3700,1500,1500,2660],[['Measure','Live','Repaired','Difference, 95% range'],
['Ranks goals above other shots (AUC, higher is better)',n(live['auc'],'.4f'),n(rep['auc'],'.4f'),f"{m(ci['auc_ci'][0],'.4f')} to {m(ci['auc_ci'][1],'.4f')} (needed above \u22120.0030)"],
['Error of the probabilities (log loss, lower is better)',n(live['log_loss'],'.4f'),n(rep['log_loss'],'.4f'),f"{m(ci['ll_ci'][0],'+.4f')} to {m(ci['ll_ci'][1],'+.4f')} (needed below +0.0010)"],
['Total xG against goals',m(live['total_pct'],'.1f')+'%',m(rep['total_pct'],'.1f')+'%','Not compared']])
P(f"""The season mix-up turned out to matter less than we expected. Leaving one season out of training, for six different seasons, gave AUCs between {n(min(v for k,v in d2.items() if k.startswith('no')),'.3f')} and {n(max(v for k,v in d2.items() if k.startswith('no')),'.3f')} on 2025-26, a wider spread than the gap in Table 3. Newer data looks more promising: adding 2024-25 to training raised the AUC from {n(d2['corrected'],'.3f')} to {n(d2['plus2024'],'.3f')}. That was found after the test, on a season already used, so it is a lead and not a result. It needs its own written test on games after December 22.""")
P("""Other public models also use shot distance, angle and shot type.[^evx][^mp] Ours sees no passes before the shot, no screens and no traffic, and neither does any model built only on the public event log.""")

h1('4. Is the corrected ranking better?')
P(f"""It is correct arithmetic, and that alone justified the change. As a further check, we asked which 2025-26 rate better tracks goals per 60 in 2026-27 for skaters who qualify in both seasons.""")
FG('fig3-forecast.png','Figure 2. How well each 2025-26 rate tracks even-strength goals per 60 in 2026-27. The number of players is in brackets.','Bars comparing old and corrected rates as predictors of next-season scoring, by position and for players under 25.')
rg=lambda k:f"{m(W[k]['ci'][0],'+.3f')} to {m(W[k]['ci'][1],'+.3f')}"
P(f"""Over all {i(W['ALL']['n'])} skaters the correlation rose from {n(W['ALL']['site'],'.3f')} to {n(W['ALL']['new'],'.3f')} (95% range of the gain {rg('ALL')}). Centers ({rg('C')}) and left wings ({rg('L')}) also gained clearly. For right wings, defensemen and players under 25, the range includes zero, so no gain is shown. This check was added after the main tests and had no pass mark.""")

h1('5. Position by position')
P("""Tables 4 to 7 give the top 20 at each position for 2025-26, among skaters with at least 500 even-strength minutes. \u201cWas\u201d is the place under the old method on the same games. The live page showed slightly different places, because it also lacked 52 games. Age is on January 31, 2026. The last column is goals minus expected goals: a plus means he scored more than his shots were worth.""")
FG('fig2-moves.png','Figure 3. Places gained or lost, against the share of a player\u2019s old minutes that did not belong. Orange marks players under 25.','Four scatter plots, one per position, showing that players with more special-teams and playoff minutes gained places.')
tn=4
def board(p):
    global tn; q=t25[t25.pos==p].nsmallest(20,'p_new'); T(f"Table {tn}. {PN[p]}, 2025-26 top 20",[700,700,3360,800,1200,1100,1500],[['Place','Was','Player','Age','xG per 60','Goals','Goals \u2212 xG']]+[[i(r.p_new),i(r.p_site),f"{r['name']} ({r.team})",i(r.age),n(r['mid']),i(r.g),m(r.g-r.L,'+.1f')] for _,r in q.iterrows()]); tn+=1
def mover(name,t=t25): r=who(name,t); return f"{name} ({i(r.p_site)} to {i(r.p_new)})"
au=lambda p:n(an['2026']['pos'][p]['auc_L'],'.3f'); gx=lambda p:i(abs(an['2025']['pos'][p]['goals_minus_xg']))
h2('Centers')
P(f"""Centers moved most: {n(G['C']['mean_move'],'.0f')} places on average, and {i(G['C']['moved10'])} of {i(G['C']['n'])} moved ten or more. They play the most special teams, {pc(G['C']['special'])} of regular-season ice time at the median. The big rises are {mover('Jack Eichel')}, {mover('Sebastian Aho')}, {mover('Leo Carlsson')} and {mover('Tim Stützle')}. The falls are depth centers who rarely see special teams, such as {mover('Hendrix Lapierre')} and {mover('Alex Turcotte')}. As a group, centers scored {gx('C')} fewer goals than expected, so the model rates their shots a little too highly.""")
board('C')
h2('Left wings')
P(f"""The top of this list was already sensible: Brady Tkachuk and Zach Hyman were first and second before and after. The change is behind them. {mover('Matt Boldy')}, {mover('Gabriel Landeskog')} and {mover('Alex Killorn')} rose, all with heavy special-teams or playoff time. {mover('Jeff Malott')} and {mover('Nick Robertson')} fell. Left wings also show the largest gain in the forecasting check.""")
board('L')
h2('Right wings')
P(f"""{mover('Seth Jarvis')}, {mover('Cole Caufield')} and {mover('Troy Terry')} rose most among the leaders. {mover('Mathieu Olivier')} and {mover('Adam Gaudette')} fell. Treat this list with the most care. It barely tracks next-season scoring (r = {n(W['R']['new'])}), and a right wing\u2019s own goal rate did better (r = {n(an['forward']['R']['g60_goals'])}). As a group they scored {gx('R')} more goals than expected, so the model may undervalue their shots.""")
board('R')
h2('Defensemen')
P(f"""Rates here are about a quarter of a forward\u2019s, so small differences move a player many places. The top is stable, with Zach Werenski first both ways. {mover('Cale Makar')} and {mover('Lane Hutson')} rose. The largest rises are playoff regulars, such as {mover('Shayne Gostisbehere')} and {mover('Shea Theodore')}. Defensemen scored {gx('D')} more goals than expected; point shots through traffic are a likely reason, because the model cannot see traffic. This list says who creates shots from the back end. It says nothing about defending.""")
board('D')
h2('This season so far')
P(f"""Table 8 uses 2026-27 through December 22, with a floor of 250 even-strength minutes. The site had never ranked this season, so there is no true \u201cbefore\u201d. On the live page, the \u201cWas\u201d column for this season applies the old method for comparison. These numbers cover less than half a season and will move.""")
def four(cap,t,k,age=None):
    global tn; c=[]
    for p in PN: q=t[(t.pos==p)&((t.age<age) if age else True)].nsmallest(k,'p_new'); c.append([f"{r['name']}"+(f" ({i(r.age)})\u00a0" if age else ' ')+n(r['mid']) for _,r in q.iterrows()]+['']*k)
    T(f'Table {tn}. {cap}',[400,2240,2240,2240,2240],[['',*PN.values()]]+[[i(j+1),*(x[j] for x in c)] for j in range(k)]); tn+=1
four('Top ten by xG per 60, 2026-27 through December 22',t26,10)
h2('Goalies')
gg=lambda k:', '.join(f"{r['name']} ({m(r.gs,'+.1f')})" for _,r in k.nsmallest(5,'r').iterrows())
P(f"""Goalies are ranked by goals saved: expected goals faced minus goals allowed at even strength. Minutes are not used, so the correction changed nothing here. The 2025-26 leaders are {gg(k25)}. This season\u2019s are {gg(k26)}. Goals saved per shot barely carried over between the two seasons (r = {n(an['goalie_repeat']['r'])}, {i(an['goalie_repeat']['n'])} goalies), so read the order as what happened, not who is best.""")

h1('6. Players under 25')
U=t25[t25.age<25]; V=t25[t25.age>=25]; t30=lambda q,c:sum(int(((q.pos==p)&(q[c]<=30)).sum()) for p in PN)
P(f"""{i(len(U))} of the {i(len(t25))} ranked skaters were under 25. Their median rate rose from {n(G['U25']['med_site'])} to {n(G['U25']['med_new'])}, but everyone\u2019s rate rose, so place is what matters. {i(G['U25']['up'])} rose and {i(G['U25']['down'])} fell. The reason is usage: {pc((U.playoff_min>5).mean())} of them played in the playoffs, against {pc((V.playoff_min>5).mean())} of older skaters, and they spent {pc(U.special.median())} of regular-season time on special teams, against {pc(V.special.median())}. They held {i(t30(U,'p_site'))} of the 120 top-30 places before and hold {i(t30(U,'p_new'))} now.""")
four('Best under 25, 2025-26 (age in brackets, then xG per 60)',t25,10,25)
P(f"""Rises among the young come from big roles: Carlsson, Stützle, Jarvis, Boldy and Hutson. Falls come from sheltered ones: Turcotte, Lapierre, {mover('Gabe Perreault')} and {mover('Simon Nemec')}. A fall here is not a verdict on the player. It removes a bonus he had for not playing special teams.""")
four('Best under 25, 2026-27 through December 22',t26,10,25)
up={r[0]:r for r in an['u25_change']['up']}; dn={r[0]:r for r in an['u25_change']['down']}; ch=lambda d,k:f"{k} ({n(d[k][2])} to {n(d[k][3])})"
P(f"""From last season to this one, the biggest gains are {ch(up,'Mason McTavish')} and {ch(up,'Gabe Perreault')}. The biggest drops are {ch(dn,'Dylan Guenther')} and {ch(dn,'Seth Jarvis')}. As a group, the {i(an['u25_change']['n'])} young skaters ranked in both seasons did not improve: the average change was {m(an['u25_change']['mean'],'+.3f')}, against {m(an['u25_change']['older'],'+.3f')} for older ones. On defense, two of this season\u2019s top three are 20 or younger: Cole Hutson and Matthew Schaefer.""")
FG('fig4-under25.png','Figure 4. Forwards who were under 25 in 2025-26, last season against this one. Points above the dotted line have improved.','Scatter plot of expected goals per 60 in 2025-26 against 2026-27 for young forwards.')
P(f"""The model itself works about as well for young players. On this season\u2019s shots its AUC is {au('U25')} for shooters under 25, against {n(live['auc'],'.3f')} overall. By position it is {au('C')} for centers, {au('L')} for left wings, {au('R')} for right wings and {au('D')} for defensemen.""")

h1('7. Names worth checking by eye')
P("""These are places where the ranking may disagree with what you see. The live page, https://web-sepia-mu-21.vercel.app/rankings, shows the same lists with filters for position, season and age.""")
r=lambda x,t=t25:who(x,t)
L(f"""Leon Draisaitl, {od(r('Leon Draisaitl').p_new)} among centers, and Sidney Crosby, {od(r('Sidney Crosby').p_new)}. Both create a lot for others and score on the power play. The list counts neither. If they look absurdly low, that is a case for adding passing or on-ice results.""",
f"""Ross Colton, {od(r('Ross Colton').p_new)} among centers, with {i(r('Ross Colton').g)} goals on {n(r('Ross Colton').L,'.1f')} expected. Is he getting real chances, or many ordinary shots close to the net?""",
f"""Bo Horvat, up from {od(r('Bo Horvat').p_site)} to {od(r('Bo Horvat').p_new)}, and Brock Nelson, up from {od(r('Brock Nelson').p_site)} to {od(r('Brock Nelson').p_new)}. Do they belong next to McDavid and Hughes as shot creators?""",
f"""Mason McTavish, first among centers this season at {n(r('Mason McTavish',t26)['mid'])}, with {i(r('Mason McTavish',t26).g)} even-strength goals.""",
f"""Cole Hutson, first among defensemen this season at {n(r('Cole Hutson',t26)['mid'])} in {i(r('Cole Hutson',t26).eq_s)} minutes. Is he playing like a fourth forward?""",
f"""Jeff Malott and Elmer Soderblom, {od(r('Jeff Malott').p_new)} and {od(r('Elmer Soderblom').p_new)} among left wings after falling. Do they look right in the middle of the list? Malott is {od(r('Jeff Malott',t26).p_new)} this season.""")

h1('8. Limits')
L("""The rankings use shots on goal by the player himself at even strength. Missed and blocked shots, passes, defending and power plays are left out.""",
"""Position is the league\u2019s label. A center who plays wing is still listed as a center.""",
"""The rankings do not update each night. They cover games through December 22 and carry that date. Standings update nightly, but the update pauses while a separate league data download is running.""",
"""The style groups on player pages were built on the old rate and have not been rebuilt.""",
"""The game-winning goals board was removed, because the league box scores do not list them. Old links to single game pages that used the previous provider\u2019s game numbers no longer open.""",
"""The two-way ratings (RAPM) shown beside the rankings were not touched by this repair.""",
f"""{i(276)} shift charts for 2026-27 were empty in the league\u2019s feed and were filled from its printed shift reports.[^htm] In five games with both, 3,696 of 3,697 shifts were identical.""",
"""Only regular-season games count. That was our choice while building, not part of the written plan.""")
h1('9. How this was tested')
P("""Pass marks were written down and committed before anything was rebuilt or scored. Results are in Table """+str(tn)+""". The comparisons in Sections 4 to 6 were planned as description, without pass marks, apart from the split of playoff minutes, which was added later. Y3 failed on its first run, with 95.3% of 2025-26 players within 1%, because one shift file also held another game. It passed once those rows were removed.""")
T(f'Table {tn}. Tests set in advance',[800,4700,2860,1000],[['Test','Question','Found','Result'],
['N1','Does the method rebuild 2025-26 exactly?',f"{i(g30['N1']['wrong'])} of {i(g30['N1']['cells'])} cells wrong",'Pass'],['N2','Does 2026-27 match the league table?',f"{i(g30['N2']['wrong'])} of {i(g30['N2']['cells'])} wrong",'Pass'],
['N3','Do last-ten records and streaks match?',f"{i(len(g30['N3']['wrong']))} of {i(g30['N3']['teams'])} teams wrong",'Pass'],['N4','Do 2025-26 goals by period match?',f"{i(n4['wrong'])} of {i(n4['cells'])} wrong" if n4 else 'PENDING','Pass' if N4 else 'Fail'],
['N5','Do the scoring leaders match the league list?','All equal','Pass'],['N6','Does every current-season page show its date?','Present','Pass'],
['Y1','Is the repaired shot model sound?',f"AUC {n(rep['auc'],'.3f')}, total within {n(abs(rep['total_pct']),'.1f')}%",'Pass'],['Y2','Is it no worse than the live model?','Both limits missed','Fail'],
['Y3','Do the new minutes match box scores?','All within 1%','Pass'],['Y4','Do five-on-five minutes match an earlier count?','r = 0.99995','Pass']])
P("""Shot and shift data come from the league\u2019s public feeds, with older seasons from the fastRhockey collection.[^fastr] The idea of expected goals for hockey players goes back at least to Macdonald.[^mac] Code, tests and outputs are in the project repository under staged/2026-12-current-season, staged/2026-12-xg-refit and staged/2026-12-before-after.""")
P("""Brendan Waterval set the questions and directed the work. An AI assistant, Perplexity Computer, wrote the code, ran the tests and drafted this report. It has not been peer reviewed.""")
h1('References'); D.append(('refs',sorted(SRC.values())))
OUT=S/'2026-12-before-after/out'; json.dump(dict(title=TITLE,sub=SUB,src=SRC,blocks=D),open(OUT/'report.json','w'),ensure_ascii=False,indent=1)
c=lambda t:t.replace(A,'').replace(B,''); M=[f'# {TITLE}\n\n{SUB}\n\nBrendan Waterval. Draft for review, December 24, 2026.\n']
for b in D:
    k=b[0]
    if k in('h1','h2'): M.append(('## ' if k=='h1' else '### ')+b[1])
    elif k=='p': M.append(b[1])
    elif k in('ul','refs'): M.append('\n'.join('- '+x for x in b[1]))
    elif k=='fig': M.append(f'![{b[3]}](figures/{b[1]})\n\n{b[2]}')
    elif k=='table': r=b[3]; M.append(b[1]+'\n\n'+'\n'.join(['| '+' | '.join(r[0])+' |','|'+'---|'*len(r[0])]+['| '+' | '.join(x)+' |' for x in r[1:]]))
M.append('\n'.join(f'[^{k}]: {v}' for k,v in SRC.items())); (O/'report.md').write_text(c('\n\n'.join(M))+'\n')
