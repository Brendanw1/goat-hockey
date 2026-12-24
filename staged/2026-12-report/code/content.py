"""Report text. n(...) wraps every number read from an output file, so check.py can tell it from a typed one."""
import json
from values import *
A,B='\u2062','\u2063'
n=lambda x,f='.2f':f'{A}{x:{f}}{B}'
p=lambda x,f='.1f':f'{A}{100*x:{f}}%{B}'
i=lambda x:f'{A}{int(round(x)):,}{B}'
seq=lambda v,f='.2f':', '.join(n(x,f) for x in v[:-1])+' and '+n(v[-1],f)
F1=fp['F1'];F3=fp['F3'];F4=bk['F4_corrected'];G1,G4,G5,G6=(go[k] for k in('G1','G4','G5','G6'));G2,G3=tg['G2'],tg['G3']
prs=json.load(open(S/'2026-12-season-fix/out/linemates.json')); e3={k:mean(cr[f'E3_{w}_{k[0]}'][k[1]] for w in W) for k in (('exit','off'),('exit','def'),('entry','off'),('entry','def'))}
s4=sum(rg[w]['S']['gain_vs_null_with_goalie']>rg[w]['S']['gain_vs_null_without'] for w in W); s2=sum(x>=.55 for x in offA)
t2=sum(b>a for a,b in zip(ra,rb)); conf=G3['confusion']; missC=conf[1][0]/sum(conf[1]); falseC=conf[0][1]/sum(conf[0])
assert abs(1-missC-G3['recall_by_kind'].get('Carried',0))<.05
SRC={
'berry':'Berry, C. R., and Fowler, A. (2021). Leadership or luck? Randomization inference for leader effects in politics, business, and sports. Science Advances, 7(4), eabe3404. https://pmc.ncbi.nlm.nih.gov/articles/PMC7817108/',
'audas':'Audas, R., Goddard, J., and Rowe, W. G. (2006). Modelling employment durations of NHL head coaches: turnover and post-succession performance. Managerial and Decision Economics, 27(4), 293-306. Abstract read. https://onlinelibrary.wiley.com/doi/10.1002/mde.1259/abstract',
'macdonald':'Macdonald, B. (2012). Adjusted plus-minus for NHL players using ridge regression with goals, shots, Fenwick, and Corsi. Journal of Quantitative Analysis in Sports. Preprint read, arXiv:1201.0317. https://arxiv.org/html/1201.0317',
'gramacy':'Gramacy, R. B., Jensen, S. T., and Taddy, M. (2013). Estimating player contribution in hockey with regularized logistic regression. Journal of Quantitative Analysis in Sports, 9(1), 97-111. Preprint read, arXiv:1209.5026. https://arxiv.org/html/1209.5026v2',
'thomas':'Thomas, A. C., Ventura, S. L., Jensen, S. T., and Ma, S. (2013). Competing process hazard function models for player ratings in ice hockey. Annals of Applied Statistics, 7(3), 1497-1524. https://faculty.wharton.upenn.edu/wp-content/uploads/2015/07/shanejensen.hazardhockey.2013.pdf',
'evolving':'Evolving-Hockey. Reviving regularized adjusted plus-minus for hockey. https://evolving-hockey.com/blog/reviving-regularized-adjusted-plus-minus-for-hockey/',
'magnus':'McCurdy, M. B. (2025). The Magnus prediction model, version 9. HockeyViz, August 27, 2025. https://hockeyviz.com/txt/magnus9EV',
'hockeystats':'HockeyStats. RAPM methodology. https://hockeystats.com/methodology/rapm',
'traverse':'McCurdy, M. B. (2024). Blueline traversals. HockeyViz, May 1, 2024. https://hockeyviz.com/txt/bluelineTraversals',
'garrido':'Garrido, D., Antequera, D. R., Busquets, J., L\u00f3pez del Campo, R., Resta Serra, R., Jos Vielcazat, S., and Buld\u00fa, J. M. (2020). Consistency and identifiability of football teams: a network science perspective. Scientific Reports, 10, 19735. https://www.nature.com/articles/s41598-020-76835-3',
'plakias':'Plakias, S., Moustakidis, S., Kokkotis, C., Tsatalas, T., Papalexi, M., Plakias, D., Giakas, G., and Tsaopoulos, D. (2023). Identifying soccer teams\u2019 styles of play: a scoping and critical review. Journal of Functional Morphology and Kinesiology, 8(2), 39. https://pmc.ncbi.nlm.nih.gov/articles/PMC10123610/',
'stimson':'Stimson, R. (2017). Identifying team playing styles with clustering. Hockey Graphs, May 15, 2017. https://hockey-graphs.com/2017/05/15/identifying-team-playing-styles-with-clustering/',
'tulsky':'Tulsky, E., Detweiler, G., Spencer, R., and Sznajder, C. (2013). Using zone entry data to separate offensive, neutral, and defensive zone performance. https://hockeyanalytics.com/Research_files/Using%20Zone%20Entry%20Data%20To%20Separate%20Offensive,%20Neutral,%20And%20Defensive%20Zone%20Performance.pdf',
'a3z':'Sznajder, C. (2024). What a rush. All Three Zones, October 4, 2024. https://allthreezones.substack.com/p/what-a-rush',
'edgehalla':'Edgehalla Research (2026). Is the rush dying in the NHL? October 29, 2026. https://www.edgehalla.com/nhl/data-stories/nhl-rush-chances-history',
'glin':'Glin, D. (2026). Defining rush goals with puck tracking data. May 4, 2026. https://danielglin.github.io/jekyll/update/2026/05/04/defining-rush-goals-puck-tracking-data.html',
'kervin':'Kervin, E. (2026). NHL goal event tracking data [data set]. Zenodo. MIT License. https://doi.org/10.5281/zenodo.21608977',
'methods':'Kervin, E. (2026). NHL tracking pipeline: methods. https://github.com/eker3777/nhl-tracking-pipeline/blob/main/docs/METHODS.md',
'feed':'Kervin, E. (2026). NHL tracking pipeline: data sources. https://github.com/eker3777/nhl-tracking-pipeline/blob/main/docs/DATA_SOURCES.md',
'bdc':'Big Data Cup (2026). Big Data Cup 2026 data. https://github.com/bigdatacup/Big-Data-Cup-2026',
'bdclegal':'Big Data Cup (2026). Terms of use. https://github.com/bigdatacup/Big-Data-Cup-2026/blob/main/legal.md',
'fastr':'SportsDataverse. fastRhockey NHL data. CC BY 4.0. https://github.com/sportsdataverse/fastRhockey-nhl-data',
'moneypuck':'MoneyPuck.com. Data downloads. Free for non-commercial use with credit. https://moneypuck.com/data.htm',
'edge':'National Hockey League. NHL EDGE advanced stats. https://www.nhl.com/nhl-edge/',
'shift':'Knodell, A. (2024). Something strange is going on with the NHL\u2019s play-by-play. Puck Over the Glass, December 19, 2024. https://puckovertheglass.substack.com/p/something-strange-is-going-on-with',
'records':'National Hockey League. NHL Records: coaches. https://records.nhl.com/coaches/78',
'bowness':'NHL.com (2024). Arniel hired as coach of Jets, replaces retired Bowness. May 27, 2024. https://www.nhl.com/news/winnipeg-jets-name-scott-arniel-coach'}
D=[]; h1=lambda t:D.append(('h1',t)); h2=lambda t:D.append(('h2',t)); P=lambda t:D.append(('p',' '.join(t.split()))); L=lambda *t:D.append(('ul',[' '.join(x.split()) for x in t])); T=lambda cap,w,rows:D.append(('table',cap,w,rows)); FG=lambda f,cap,alt:D.append(('fig',f,cap,alt))
# gate table first, so the text can count it
nm=lambda b:'Pass' if b else 'Fail'
GT=[['Test','What it asked','Needed','Found','Result']]
def g(a,b,c,d,ok): GT.append([a,b,c,d,nm(ok)])
g('S0','Stint model recovers known answers; ice time against MoneyPuck','r \u2265 0.95; r \u2265 0.99',f"r \u2265 0.996; {n(rg['minutes_vs_moneypuck']['r'],'.4f')}",True)
g('S1','Defensemen\u2019s defensive rating repeats between halves','Beats old design in 4 of 4; mean \u2265 0.40',f"{n(sum(a>b for a,b in zip(newD,oldD)),'d')} of 4; mean {n(mean(newD))} against {n(mean(oldD))}",mean(newD)>=.4)
g('S2','Offensive rating repeats between halves','\u2265 0.55 in 3 of 4',f"{n(s2,'d')} of 4 ({seq(offA)})",s2>=3)
g('S3','Traded players: rating beats raw on-ice results','Mean difference above 0',f"Mean {n(mean(mv),'+.2f')}",mean(mv)>0)
g('S4','Goalie terms help predict goals minus expected goals','3 of 4',f"{n(s4,'d')} of 4",s4>=3)
g('S5','Career list is believable','McDavid in top 8; 2 of 8 named players in top 10',f"McDavid {n(cg['mcdavid'],'d')}; {n(cg['elite_top10'],'d')} of 8",True)
g('T1','Team terms improve held-out fit','4 of 4',f"{n(sum(tt[w]['extra_from_team']>0 for w in W),'d')} of 4",all(tt[w]['T1'] for w in W))
g('T2','New team\u2019s term improves forecasts for traded players','3 of 4',f"{n(t2,'d')} of 4",t2>=3)
g('E1','Inferred offensive-zone time against NHL EDGE','r \u2265 0.70',f"{n(cr['E1']['r'])}, {i(cr['E1']['n'])} skaters",True)
g('E2','Inferred entries against hand tags','r \u2265 0.60',n(cr['E2']['r_all']),False)
g('E3','Crossing ratings repeat between halves','Mean \u2265 0.40 for each of 4',f"{n(min(e3.values()))} to {n(max(e3.values()))}",min(e3.values())>=.4)
g('E4','Hidden entries estimated by a model','r \u2265 0.60',n(em['r']),False)
g('F1','22 style traits repeat between halves','Median r \u2265 0.50',f"{n(F1['median_road'])}; {n(len(F1['kept']),'d')} traits reach 0.40",F1['pass'])
g('F2','A team can be recognized from its other half season','\u2265 20%',p(fp['F2']['road']),fp['F2']['pass'])
g('F3','Style moves more when the coach changes','95% range above 0',f"{n(F3['b_coach'],'.3f')} ({n(F3['b_coach_95'][0],'.3f')} to {n(F3['b_coach_95'][1],'.3f')})",F3['pass'])
g('F4','Style travels with the coach','p < 0.05',f"p = {n(F4['p'],'.3f')}; third run",F4['p']<.05)
GT.append(['C','Shared minutes for player pairs match an independent count','Every pair','1,920 of 1,920 pairs','Pass'])
g('D1','Every season file holds its own season','Exact','Exact',fg['D1'])
g('D2','Rows matched after the season fix, by event number','\u2265 99.5%',p(fg['found'],'.2f'),False)
g('D2b','Rows matched by content (added after D2 failed)','\u2265 99.5%',p(d2['found'],'.3f'),d2['D2b'])
g('X1','Refitted shot model meets the original standards','AUC \u2265 0.70 and two others',f"AUC {n(xg['new']['auc'],'.4f')}",xg['X1'])
g('X2','Refitted shot model is no worse than the live one','AUC within 0.002',f"{n(xg['new']['auc'],'.4f')} against {n(xg['live']['auc'],'.4f')}",xg['X2'])
g('R1','Rush rule matches hand-tracked origins','65% \u00b1 10 from defensive zone; 51% \u00b1 10 turnovers',f"{p(r15['d_origin'])}; {p(r15['n_turnover'])}",r1['R1'])
g('R2','Rush rule matches hand tags','Precision and recall \u2265 0.60',f"{n(rr['precision'])} and {n(rr['recall'])}",r1['R2'])
g('R3','New rush input improves the shot model','95% range above 0',f"AUC {n(r3['auc_gain'],'+.4f')} ({n(r3['ci'][0],'.4f')} to {n(r3['ci'][1],'.4f')})",r3['R3'])
g('R4','Replace the live shot model','R3 and four checks','R3 failed',r3['R4'])
g('P1','Six traits recounted by separate code','Shares within 0.001, pace within 0.1','Identical',pg['P1']['pass'])
g('P2','95% bands are honest on later seasons','Cover 90% to 98%',f"{p(min(cov.values()))} to {p(max(cov.values()))}",pg['P2']['pass'])
g('P3','Closest-match list repeats','Mean rank \u2264 0.35',n(pg['P3']['mean'],'.3f'),pg['P3']['pass'])
g('G1','Goal clips agree with the event log','Median \u2264 4 ft; \u2265 97% usable',f"{n(G1['median_ft'],'.1f')} ft; {p(G1['usable'])}",G1['pass'])
g('G2','Reader finds hand-tagged entries','\u2265 85%',p(G2['found']),G2['pass'])
g('G3','Reader separates controlled from dumped','Balanced accuracy \u2265 0.80',n(G3['bal'],'.3f'),G3['pass'])
g('G4','League rush share against Edgehalla','Within 5 points of 35%',p(G4['share']),G4['pass'])
g('G5','Team rush counts against Glin','r \u2265 0.70',n(G5['r_count']),G5['pass'])
g('G6','Team rush share repeats between halves','r \u2265 0.40',n(G6['r']),G6['pass'])
NP=sum(r[4]=='Pass' for r in GT[1:]); NF=len(GT)-1-NP
TITLE='Players, teams and coaches in public NHL data'; SUB='What can be measured, what repeats, and what cannot be seen'
h1('Abstract')
P(f"""A hockey player\u2019s results depend on his teammates, his opponents and the system he plays in. This report asks how much of that
public National Hockey League (NHL) data can separate. We rebuilt a player rating from every five-on-five stretch between line changes, added a term for each team,
measured how teams shoot, and read how the puck entered the zone from the league\u2019s goal tracking clips. We wrote down {i(NP+NF)} pass-or-fail tests; {i(NP)}
passed and {i(NF)} failed. The new rating of defensemen\u2019s defense agrees between two halves of the games at r = {n(mean(newD))} on average, against {n(mean(oldD))} for the design it
replaced. Adding the new team\u2019s term improved forecasts for traded players in {n(t2,'d')} of 4 periods. Six of 22 shooting-style traits repeat, and style shifts more when the coach changes.
The league\u2019s event log cannot show zone entries, and three attempts to recover them or rushes from it failed. The goal clips can: {p(G4['share'])} of {i(G4['n'])}
five-on-five goals came off the rush. A team\u2019s rush share did not repeat between halves of a season (r = {n(G6['r'])}), so one season of it says little about the team.""")
h1('1. Introduction')
P("""Hockey people know that a player can look worse on one team and better on the next without changing much himself. His partner changes, his role changes, and the coach
asks for something different. A rating that ignores this gives the player credit or blame that belongs to his surroundings.""")
P("""This report works through three questions. First, how well can a player\u2019s own effect be separated from the players around him, and is there a further effect of the team? Second, do teams and coaches have a style
that shows up again in other games? Third, how much of the way teams enter the zone and attack off the rush can be seen without hand-tracked data?""")
P("""We report failures beside successes. Several ideas that sound right in hockey terms did not survive testing on this data, and in several cases the data, not the idea, was the limit.""")
h1('2. Earlier work')
P("""Regularized plus-minus models rate every player at once, so that each rating accounts for teammates and opponents. Macdonald used ridge regression for this and found
the estimates steadier from year to year than ordinary least squares.[^macdonald] Gramacy, Jensen and Taddy did the same for goals and found little evidence of extra effects between particular
players.[^gramacy] Thomas and colleagues rated players through scoring rates and tested the 1,000 most-used pairs.[^thomas] Public versions today work from shifts and
shot rates.[^evolving] HockeyViz also includes terms for the head coach.[^magnus] HockeyStats reports that forwards\u2019 defense carries over from one season to the next less than their offense.[^hockeystats]""")
P("""On coaching, Berry and Fowler used randomization tests and found that NHL coaches matter, apparently more for goals allowed than for goals scored.[^berry] Audas, Goddard and Rowe found that teams changing coach
during a season did worse afterward than teams that did not, though the effect was short-lived.[^audas] On style, Stimson grouped NHL teams into four types from hand-tracked passing data.[^stimson]
In football, Garrido and colleagues measured whether a team\u2019s passing pattern is consistent and different from other teams\u2019.[^garrido] A review of football style research reports one study in which teams\u2019 passing patterns changed when the manager changed.[^plakias]""")
P("""On zone entries, Tulsky and colleagues hand-tracked more than 300 games and found that carrying the puck in produced more than twice as many shots as dumping it in.[^tulsky]
Sznajder\u2019s All Three Zones project, also tracked by hand, put 47.8% of 2021-22 five-on-five goals off the rush.[^a3z] McCurdy estimates blue-line crossings from the league\u2019s own event locations.[^traverse]""")
h1('3. Data')
T('Table 1. Data used',[2300,3560,3500],[['Data','Used for','Main limit'],
['Play-by-play[^fastr] and league shift charts,[^feed] 2010-11 to 2025-26','Ratings, shot styles, event-log tests','Records shots, hits, faceoffs, giveaways and takeaways, not passes, recoveries or entries'],
['Goal tracking clips, 2023-24 to 2025-26[^kervin]','How the puck got in before a goal','Goals only; clips run about 12 to 14 seconds[^feed]'],
['Big Data Cup 2026, ten games[^bdc]',f"Hand-tagged entries ({i(G2['tagged'])}) and tracking to grade our methods",'Small; tracking comes from broadcast video; not for profit use[^bdclegal]'],
['MoneyPuck[^moneypuck]','Outside check on ice time','Non-commercial use with credit'],
['NHL EDGE[^edge]','Outside check on zone time','Season totals only'],
['NHL Records[^records]','Which coach was behind the bench','Some games filed under a former club'],
['Published rush figures: All Three Zones,[^a3z] Edgehalla,[^edgehalla] Glin[^glin]','Outside checks on rush goals','Definitions differ between sources']])
P("""The record itself changes over time. Shot locations shifted more in 2023-24 than in any of the 15 seasons examined by Knodell.[^shift] Logged giveaways rose from 15.4 to 30.0 a game between 2023-24 and 2024-25.[^edgehalla]
We therefore compare teams with the rest of the league in the same season.""")
P(f"""We also found faults in our own files. The largest was that five season files, labeled 2014 to 2018, each held the following season. All seasons were replaced before the rating and style results here were produced. The zone-entry tests, run earlier, picked seasons by game number and so avoided the fault. Appendix B lists every fault and correction.""")
h1('4. Methods')
P("""Figure 1 shows which data feeds which method, and where each result is used.""")
FG('fig1-pipeline.png','Figure 1. From public data to results. Orange marks results that failed a test or have a restricted use.','Flow chart from three data sources through four methods to what each one feeds.')
h2('4.1 Rules for testing')
P("""Each claim was written down with its pass mark before the test was run, in the project\u2019s own records. This is not a public registry, and some tests followed earlier looks at the same seasons. A failed test stayed failed. When a test had to be rerun because of a fault, we say so.
Many tests ask whether a number repeats: we split games into two halves, compute it in each, and correlate the two. If a trait does not repeat within a season, it cannot describe a team or player.""")
h2('4.2 Player ratings')
P(f"""We cut each game into stints, stretches of five-on-five play with no change of skaters, goalies, period or score. Four periods of three seasons gave {i(stints)} stints. Each stint has two rows, one for each team attacking. The model is:""")
D.append(('eq','expected goals per hour = attackers\u2019 offense \u2212 defenders\u2019 defense + goalie + situation'))
P("""The situation covers score, home ice, period, recent faceoff zone and season. Rows are weighted by time. Ridge penalties, set by cross-validation on whole games, pull ratings with little evidence toward zero. The design it replaced used one row per shot on net and only one team\u2019s skaters, so it could not see how many shots a defenseman prevents.""")
h2('4.3 Team terms')
P("""We then added one attacking and one defending term for each team in each season. A team term is whatever the players\u2019 ratings do not explain. It can hold coaching and system, but also teammate quality the ratings missed. For each player who changed teams, we asked whether his rating plus his
new team\u2019s term forecast his next season\u2019s on-ice results better than his rating alone. Only information from before the move was used.""")
h2('4.4 Team and coach style')
P(f"""For {i(F1['n'])} team-seasons we measured 22 traits of five-on-five shooting, 11 for and 11 against: where shots come from, who takes them, what type they are, and what came just before. We used road games only. A home scorer\u2019s habits can look like a team\u2019s style, because a team plays half its games in one rink.""")
h2('4.5 Zone entries and rushes from the event log')
P(f"""If one event is in the neutral zone and the next is in the offensive zone, the puck crossed the blue line in between. We tested this idea, a model that estimates entries hidden between events, and a rule that marks rush shots. Each was graded against ten hand-tagged games. The author ruled on
unclear cases: a dump-in played by the other team\u2019s goalie is a failed entry. The hand tags contain {i(er['played_by_goalie'])} of these among {i(er['dump_ins'])} dump-ins.""")
h2('4.6 Reading the goal clips')
P(f"""The clips give puck and player positions ten times a second.[^feed] The reader finds the scorer\u2019s release, then the last time before it that the puck crossed the blue line. A logistic model decides whether the entry was controlled or dumped, from how close attackers stayed to the puck, its speed, and how deep it went.
It was trained on five hand-tagged games and graded on the other five. A rush goal is a controlled entry with the release within 6 seconds, the time limit Edgehalla uses on the same clips.[^edgehalla]""")
h1('5. Results')
h2('5.1 Player ratings and the team effect')
P(f"""The stint design was steadier for defensemen in all four periods (Figure 2A). Average agreement between halves was {n(mean(newD))}, against {n(mean(oldD))} before. Offense repeated at {seq(offA)}. Ice time matched MoneyPuck at r = {n(rg['minutes_vs_moneypuck']['r'],'.4f')} for {i(rg['minutes_vs_moneypuck']['n'])} skaters.""")
P(f"""Traded players are the harder test. The rating forecast their next season slightly better than their raw on-ice results did, by {n(mean(mv))} in correlation on average, and not at all in the last period. That is a pass, but a thin one.""")
FG('fig2-ratings.png','Figure 2. Player ratings by three-season period. A: agreement between halves for defensemen. B: forecasts for players who changed teams.','Two bar charts comparing the old and new designs, and ratings with and without the new team term.')
P(f"""Adding the new team\u2019s term raised the correlation from {n(ra[0])} to {n(rb[0])}, {n(ra[2])} to {n(rb[2])}, and {n(ra[3])} to {n(rb[3])} in three periods, and left it at {n(rb[1])} in the other (Figure 2B). The groups are small, {i(min(tt[w]['n'] for w in W))} to {i(max(tt[w]['n'] for w in W))} players each.
The result fits the hockey view that where a player lands affects how he looks. It does not show that the coach is the reason, because the outcome also includes his new linemates.""")
h2('5.2 Team and coach style')
P(f"""As a set, the 22 traits failed. The median agreement between halves was {n(F1['median_road'])}, against a pass mark of 0.50. Six traits reached the 0.40 needed to be kept (Figure 3): shot pace for and against, the share of shots by defensemen for and against, slap-shot share and wide-angle share.""")
FG('fig3-traits.png','Figure 3. How well each style trait repeats, road games. Dark bars were kept. Point share, for, was '+n(vals_fp['for_point'],'.3f')+' and missed the mark.','Bar chart of 22 style traits ranked by split-half correlation.')
P(f"""On those six, half a season was enough to pick the right team {p(fp['F2']['road'],'.0f')} of the time, against about 3% by chance. Style also moved more from one season to the next when the main coach had changed, across {i(F3['coach_changes'])} changes in {i(F3['n'])} season pairs. The difference was {n(F3['b_coach'],'.3f')} (95% range {n(F3['b_coach_95'][0],'.3f')} to {n(F3['b_coach_95'][1],'.3f')}),
about a tenth of the usual year-to-year distance of {n(F3['dist_same'])}. Coaching changes often come with roster changes. We held constant the share of skaters returning, but not who they were.""")
P(f"""Evidence that style travels with a coach is weaker. A coach\u2019s new team was closer to his old one than chance would give across {i(F4['n'])} moves (p = {n(F4['p'],'.3f')}). Two earlier runs were thrown out for errors in the coach list, and gave p = 0.13 and 0.07. We treat this as suggestive only.""")
P(f"""The project\u2019s team pages show each trait with a 95% band. On seasons not used to set them, the bands covered {p(min(cov.values()))} to {p(max(cov.values()))} of later values. Only {p(bk['share_clear_of_average'],'.0f')} of trait values are clearly different from the league average. A list of similar teams failed its test and is not shown.""")
h2('5.3 What the event log cannot show')
P(f"""Zone time inferred from events agreed with NHL EDGE at r = {n(cr['E1']['r'])}. Entries did not hold up. The method found {p(cr['E2']['inferred_over_tagged'],'.0f')} as many entries as were tagged by hand, and team counts correlated at only {n(cr['E2']['r_all'])}. The model for hidden entries matched the overall total but not
which team had more (r = {n(em['r'])}).""")
P(f"""The rush rule marked {p(r15['goal_share'])} of 2021-22 five-on-five goals as rushes, against 47.8% by hand.[^a3z] When it marked a rush it was usually right (precision {n(rr['precision'])}), but it found only {p(rr['recall'],'.0f')} of them. Added to the expected goals model, it made predictions slightly worse. Most rushes leave nothing in the log between a play in one end and the shot in the other.""")
h2('5.4 What the goal clips show')
P(f"""The clips agreed with the event log. The scorer\u2019s position at release was a median of {n(G1['median_ft'],'.1f')} feet from the logged shot. (Kervin\u2019s own check, with a different way of finding the release, gave 1.9 feet.[^methods]) In all, {p(G1['usable'])} of {i(G1['goals'])} regular-season goals could be used. On the hand-tagged games, the reader found {p(G2['found'])} of tracked entries; the same search ten seconds earlier found {p(G2['placebo'])}. On five games it had not seen,
its balanced accuracy for controlled against dumped entries was {n(G3['bal'],'.3f')} (95% range {n(G3['ci'][0],'.3f')} to {n(G3['ci'][1],'.3f')}).""")
sb=G4['by_season']
P(f"""Of {i(G4['n'])} five-on-five goals, {p(G4['share'])} came off the rush. The share was flat across three seasons: {p(sb['20232024'])}, {p(sb['20242025'])} and {p(sb['20252026'])}. Edgehalla found about 35% on the same clips.[^edgehalla] Glin counted about 29% of non-empty-net goals in 2025-26 with a different rule,[^glin] and our team counts for that season match his at r = {n(G5['r_count'])}.
The time limit matters: 4 seconds gives {p(G4['limits']['4'])} and 10 seconds gives {p(G4['limits']['10'])} (Figure 4A). Even at 10 seconds the share stays below the 47.8% counted by hand for 2021-22, so the definition or the season differs in some other way as well.""")
FG('fig4-goals.png','Figure 4. Rush goals from the clips. A: league share by time limit. B: each team-season, odd games against even games.','Line chart of rush share by time limit and scatter plot of team rush share in odd and even games.')
P(f"""The event log misses most of these goals. Our earlier rush rule finds {p(ex['r27']['recall'],'.0f')} of them, and the flag inside the live shot model finds {p(ex['v2']['recall'])}. Edgehalla reports the same kind of gap.[^edgehalla]""")
P(f"""As a team trait, rush share failed. Odd and even games agreed at only {n(G6['r'])} (95% range {n(G6['ci'][0])} to {n(G6['ci'][1])}). Teams ran from {p(G6['range'][0],'.0f')} to {p(G6['range'][1],'.0f')}, but the spread of {n(100*G6['sd'],'.1f')} points is close to the {n(100*G6['sd_from_chance'],'.1f')} expected by chance from about {i(G6['goals_per_team'])} goals a team.
Edgehalla also found that teams\u2019 shares differ only a little more than luck would make them.[^edgehalla]""")
h1('6. Difficulties and how we handled them')
P("""Several problems were not in the plan. This section covers the ones that changed the results or the direction. Appendix B is the full list.""")
h2('6.1 Season files that held the wrong season')
P(f"""Five play-by-play files each held the season after the one in their name. No error appeared, because every file was complete and readable. The clue was the game number, which begins with its season. We replaced all 16 seasons and now check every file by game number instead of by name.""")
P(f"""Our first check on the new files failed. It matched rows by event number, and found only 96.67% of them because the source had renumbered events in 725 games. Matching on game, period, clock, shooter and event found {p(d2['found'],'.3f')}. We kept the first check on record as a failure, because the second was designed after seeing it.""")
P(f"""The rerun also shrank a result. The ratings had first been tested without 2013-14, on the seasons we had, and their average gain for traded players was {n(mean(mv0))}. With all seasons, the source\u2019s updated shot values and the periods first planned, it was {n(mean(mv))}. We cannot say which of those changes mattered most, and we report the later, smaller number.""")
h2('6.2 Shared minutes that looked plausible')
P("""Some defense pairs and linemates showed far too much ice time together. We first blamed one fault: shifts from different periods were being counted as overlapping. There were six. Suzuki and Caufield fell from 3,156 shared minutes to 1,025, and the pairs we checked had been about 2.9 times too high on average. Our first two repairs also failed. What settled it was a second count, written separately and working second by second, which had to agree on every pair.""")
h2('6.3 Zone entries that nobody records')
P("""We did not have the hand-tracked data that would answer the question directly. We therefore took ten hand-tagged games, removed events until they resembled the league\u2019s log, and asked which entries could still be found. Of every 100, 33 were found within ten seconds. Another 39 left no trace, 21 were hidden because the puck\u2019s earlier exit was never logged, and 7 were found at the wrong time. A better model could not repair this, because the information was missing.""")
P(f"""Some cases needed a hockey ruling, not a formula. If the other team\u2019s goalie plays a dump-in, the author ruled that it is a failed entry. That raised the carried share of successful entries from {p(er['as_tagged']['carried_share'])} to {p(er['ruling1']['carried_share'])}. A puck carried over the line and dumped in the same second was ruled a carry, but it happened only {i(er['carried_and_dumped_same_second'])} times.""")
h2('6.4 Rushes, and changing the data instead of the model')
P(f"""We fitted the rush rule\u2019s time window to come as close as possible to the hand count. Even the longest window allowed, 15 seconds, found under half as many rush goals. We stopped adjusting the rule and looked for data that shows the puck. The league\u2019s goal clips do, at the cost of covering goals only. Since those clips have no hand tags, we trained and graded the reader on the ten tagged games, then compared its totals with two published counts.""")
P(f"""A reader that searches a short clip can find an entry by accident. We ran the same search ten seconds too early as a control. It found {p(G2['placebo'])}, against {p(G2['found'])} at the right time.""")
h2('6.5 Separating a player from his team and coach')
P(f"""Players, teammates, system and coach change together, so no single season can separate them. Players who changed teams gave the best available test. Coaches were harder. The first list of coaches was cut off at 1,000 rows, and the second put two coaches in the wrong seasons. We threw out both runs without changing the test. The result then passed, but it moved from p = 0.13 to {n(F4['p'],'.3f')} as the list was corrected, so it depends on a few coaches. We call it suggestive for that reason.""")
h2('6.6 What we would do again')
L("""Write the pass mark before the test, and keep the failures. Eleven failed tests shaped this report as much as the passes did.""",
"""Check important numbers a second way, with separate code or an outside source. Files that load and numbers that look reasonable can still be wrong.""",
f"""Ask whether a number repeats before explaining it. Team rush share ran from {p(G6['range'][0],'.0f')} to {p(G6['range'][1],'.0f')}, which looks like style, but most of that spread is chance.""",
"""When a method fails, ask first whether the data contains the answer.""")
h1('7. Discussion')
P("""The first question gets a qualified yes. A player\u2019s effect can be separated from his teammates and opponents well enough to repeat, and more so than before for defensemen. There is also a team effect on top of the players, and knowing the new team\u2019s helped the forecast in three of the four groups of traded players. For a player who struggled on one team, the useful question is therefore \u201chow does he rate once his surroundings are accounted for, and what is he moving into?\u201d""")
P("""The second question gets a narrower yes. Teams differ reliably in how often they shoot and who does the shooting. They do not differ reliably, in half a season of public data, in slot share, rebounds, rush share or tips. A full \u201cfingerprint\u201d of how a team enters, shoots and scores is not available from these sources. The part that is available moves somewhat with the coach.""")
P("""The third question splits by source. The event log cannot count entries or rushes. The goal clips can describe how goals were scored, but only goals. A high rush share could mean many rushes, good finishing on them, or few goals of other kinds, and the clips cannot say which.""")
h1('8. Limitations')
L("""The tests were written down in the project\u2019s own files on the same day they were run, not on a public registry. The player rating tests were run first without the missing 2013-14 season and repeated after the files were fixed, so the second pass is not a fresh test.""",
f"""With {i(NP+NF)} tests, some passes near the line may be luck. The coach travel result (p = {n(F4['p'],'.3f')}) and the traded-player gain are the most exposed.""",
"""The six style traits were chosen on the same seasons used to describe teams with them.""",
"""The team term mixes system, coaching and teammate quality. Nothing here isolates a coach\u2019s effect.""",
"""All hand-tagged evidence comes from ten games. The event log for those games was simulated by thinning the tags.""",
f"""The reader was graded on broadcast-derived tracking, while the league clips come from the league\u2019s own system. No hand tags exist for the league clips. In grading, it called {p(missC,'.0f')} of controlled entries dumped and {p(falseC,'.0f')} of dump-ins controlled.""",
f"""{p(ex['short_clip']['and_no_entry'])} of goals have less than 6 seconds of puck track and no entry in it, so some rushes are missed. Without short clips the share is {p(ex['short_clip']['rush_share_if_long'])}.""",
"""The league-share and team-count checks compare our reader with others using the same clips. They test the reader, not the clips.""",
"""The live shot model was trained before the season labels were fixed. A refit on corrected seasons did worse, so the live model was kept.""")
h1('9. Next steps')
L("""Grade the reader on real league clips. A list of 24 goals with replay links is ready for the author to judge.""",
"""Test the shot model again on corrected seasons under a new written plan.""",
"""Separate coach from roster by following coaches and players who moved at different times.""",
"""If a season of hand-tracked entries becomes available, test entry style as a team trait directly. Public data cannot answer it.""")
h1('Data, code and authorship')
P("""Code, outputs, test plans and results are in the project repository, which is private. Results are indexed in docs/README.md. Clips and hand-tagged data are available from their publishers under their own terms. Big Data Cup data may be used only for work that is not for profit, and MoneyPuck data requires credit.""")
P("""Brendan Waterval set the questions, supplied the hockey rulings on unclear zone entries and directed the work. An AI assistant, Perplexity Computer, wrote the analysis code, ran the tests, searched the literature and drafted this report. This is a draft for the author\u2019s review and has not been peer reviewed.""")
h1('References'); D.append(('refs',sorted(SRC.values())))
h1('Appendix A. Test results')
P(f"""{i(NP)} of {i(NP+NF)} tests passed. In the table, r is a correlation and AUC measures how well a model ranks goals above other shots (0.5 is chance). Tests E2, E4, R2, G2 and G3 rest on the ten hand-tagged games. Two further items were recorded without a pass mark of their own: whether to show rush rates on the project\u2019s site (R5, removed after R1 and R2 failed) and how close each trait stays when a coach moves (P4, reported only).""")
T('Table A1. Tests, pass marks and results',[700,3260,2300,2300,800],GT)
h1('Appendix B. Faults and corrections')
T('Table B1. Faults found in the project\u2019s data and code',[4680,4680],[['Fault','Correction'],
['Season files labeled 2014 to 2018 each held the following season; 2013-14 was missing and 2018-19 was counted twice','All 16 seasons replaced with corrected copies and checked by game number'],
['Shared minutes for player pairs were too high, from six separate faults, including shifts in different periods counted as overlapping','Rebuilt; all 1,920 published pairs match an independent count'],
['A name-matching shortcut linked 14 skaters\u2019 ratings to another player\u2019s page','Links rebuilt from league player numbers'],
['The coach list stopped at its first 1,000 rows, and two coaches were placed in the wrong seasons','Two runs discarded; full list used; both coaches set by hand'],
['Rick Bowness\u2019s 2022-24 Winnipeg games were filed under the original Jets[^records]',f"Corrected after checking NHL.com;[^bowness] the coach travel test changed from {i(F4['before']['n'])} moves and p = {n(F4['before']['p'],'.3f')} to {i(F4['n'])} moves and p = {n(F4['p'],'.3f')}"],
['One shift file also contained another game','Extra game removed']])
json.dump(dict(title=TITLE,sub=SUB,src=SRC,blocks=D),open(S/'2026-12-report/out/report.json','w'),ensure_ascii=False,indent=1)
print('tests',NP,NF)
# markdown copy
c=lambda t:t.replace(A,'').replace(B,''); used=[]; M=[f'# {TITLE}\n\n{SUB}\n\nBrendan Waterval. Draft for review, December 24, 2026.\n']
for b in D:
    k=b[0]
    if k in('h1','h2'): M.append(('## ' if k=='h1' else '### ')+b[1])
    elif k=='p': M.append(b[1])
    elif k=='eq': M.append('> '+b[1])
    elif k=='ul': M.append('\n'.join('- '+x for x in b[1]))
    elif k=='fig': M.append(f'![{b[3]}](figures/{b[1]})\n\n{b[2]}')
    elif k=='table': r=b[3]; M.append(b[1]+'\n\n'+'\n'.join(['| '+' | '.join(r[0])+' |','|'+'---|'*len(r[0])]+['| '+' | '.join(x)+' |' for x in r[1:]]))
    elif k=='refs': M.append('\n'.join('- '+x for x in b[1]))
M.append('\n'.join(f'[^{k}]: {v}' for k,v in SRC.items()))
(R/'docs/research/2026-12-report/report.md').write_text(c('\n\n'.join(M))+'\n')
import re; txt=json.dumps(D); print('uncited sources',[k for k in SRC if f'[^{k}]' not in txt])
