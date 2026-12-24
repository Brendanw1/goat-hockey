"""Builds hockey_mart/data/export/web/fingerprints.json for /styles. Six §26 traits, road games, 2010-11 to 2025-26.

z      = season value against that season's teams
band   = where the team's repeatable level probably sits: R*z +- 1.96*sqrt(R(1-R)), R = full-season reliability
         (Spearman-Brown from the odd/even road split). §28 P2 checked the same model on held-out halves.
"""
import json, datetime
from pathlib import Path
import numpy as np, pandas as pd
R=Path(__file__).resolve().parents[3]; S=R/'staged/2026-12-season-fix'; O=R/'staged/2026-12-fingerprints/out'
W=R/'hockey_mart/data/export/web/fingerprints.json'
T=['for_pace','ag_pace','for_dman','ag_dman','for_slap','for_wide']
L={'for_pace':('Shot pace for','per 60','Unblocked 5v5 attempts per 60 minutes.'),
   'ag_pace':('Shot pace against','per 60','Unblocked 5v5 attempts allowed per 60 minutes.'),
   'for_dman':('Defensemen shooting','%','Share of the team\'s own attempts taken by defensemen.'),
   'ag_dman':('Opponent defensemen shooting','%','Share of attempts against taken by defensemen.'),
   'for_slap':('Slap shots','%','Share of the team\'s own attempts that are slap shots.'),
   'for_wide':('Wide angles','%','Share of the team\'s own attempts from more than 45 degrees off the middle.')}
J=pd.read_parquet(S/'data/style_games.parquet'); J['team']=J.team.replace({'PHX':'ARI'})
def traits(j,by):
    g=j.groupby(by).sum(numeric_only=True); w=j[j.h.notna()].groupby(by).sum(numeric_only=True); o=pd.DataFrame(index=g.index)
    for c in ('wide','slap','dman'): o['for_'+c]=100*g['for_'+c]/g.for_n
    o['ag_dman']=100*g.ag_dman/g.ag_n; o['for_pace']=w.for_n/w.h; o['ag_pace']=w.ag_n/w.h; return o[T]
zs=lambda o:(o-o.groupby('season').transform('mean'))/o.groupby('season').transform('std')
# coach behind the bench per game: same rules and three hand fixes as §26
c=pd.DataFrame(json.load(open(S/'data/coach_franchise_records.json'))['data']); c=c[(c.endSeason>=20102011)&(c.gameTypeId==2)].copy(); c['t']=c.teamAbbrev.replace({'PHX':'ARI'})
for q in ('firstCoachedDate','lastCoachedDate'): c[q]=pd.to_datetime(c[q])
gi=pd.concat([pd.read_parquet(f) for f in sorted((S/'data/game_info').glob('*.parquet'))]); J['date']=J.game.map(pd.to_datetime(gi.set_index('game_id').game_date))
k=J[['game','team','date']].drop_duplicates().merge(c[['t','coachName','firstCoachedDate','lastCoachedDate','seasons','startSeason','endSeason']],left_on='team',right_on='t')
k=k[(k.date>=k.firstCoachedDate)&(k.date<=k.lastCoachedDate)]
k['back']=(k.endSeason//10000-k.startSeason//10000+1)>(k.seasons+(k.startSeason<20042005)); k['mt']=False
for tm,cn,a0 in (('MTL','Michel Therrien','2012-10-01'),('BUF','Ted Nolan','2013-11-13'),('DAL','Ken Hitchcock','2017-09-01')): k['mt']|=(k.team==tm)&(k.coachName==cn)&(k.date>=a0)
k=k.sort_values(['mt','back','firstCoachedDate'],ascending=[True,False,True]).drop_duplicates(['game','team'],keep='last')
J=J.merge(k[['game','team','coachName']],on=['game','team'],how='left'); gap=J.coachName.isna()
# the league files Bowness's 2022-24 Jets games under the original Jets (WIN); NHL.com confirms he coached both seasons
J.loc[gap&(J.team=='WPG')&J.season.isin([2022,2023]),'coachName']='Rick Bowness'; assert J.coachName.isna().sum()==2  # TBL 2012-13, between coaches
bench=J.sort_values('date').groupby(['season','team','coachName'],sort=False).agg(g=('game','size'),d=('date','min')).reset_index()
def moves(main,Z):
    W=[]
    for co,q in main.reset_index().groupby('coachName'):
        q=q.sort_values('season').reset_index(drop=True)
        for i in range(1,len(q)):
            o,n=q.loc[i-1],q.loc[i]
            if o.team==n.team or {'ATL':'WPG','ARI':'UTA'}.get(o.team)==n.team: continue
            D=((Z.loc[n.season].drop(index=[o.team],errors='ignore')-Z.loc[(o.season,o.team)])**2).sum(axis=1); W.append((co,o.team,n.team,int(o.season),int(n.season),float((D.rank()[n.team]-1)/(len(D)-1))))
    return W
# CBJ 2011-12 is a 41-41 tie; ties go to the first coach, as §26 had it
main=bench.sort_values(['g','d'],ascending=[True,False]).drop_duplicates(['season','team'],keep='last').set_index(['season','team']).coachName
RD=J[J.road].sort_values('game').copy(); V=traits(RD,['season','team']); Z=zs(V); gp=RD.groupby(['season','team']).size()
RD['half']=RD.groupby(['season','team']).cumcount()%2; A,B=[zs(traits(RD[RD.half==q],['season','team'])) for q in (0,1)]
r={t:float(np.corrcoef(A[t],B[t])[0,1]) for t in T}; rel={t:2*r[t]/(1+r[t]) for t in T}
want=json.load(open(S/'out/fingerprints.json')); assert all(abs(r[t]-want['F1']['r_road'][t])<.0011 for t in T),r
M=moves(main,Z); old=[m for m in M if not(m[0]=='Rick Bowness' and m[2]=='WPG')]; rng=np.random.default_rng(26)
mean=lambda q:float(np.mean([m[5] for m in q])); pv=lambda q:float((rng.random((200000,len(q))).mean(1)<=mean(q)).mean())
assert len(old)==want['F4']['n'] and abs(mean(old)-want['F4']['mean_pct'])<1e-6; F4={'n':len(M),'mean_pct':mean(M),'p':pv(M),'before':{'n':len(old),'mean_pct':mean(old),'p':pv(old)},'added':[m for m in M if m not in old]}
name={x['teamAbbrev']:x['teamName'] for x in c.sort_values('endSeason').to_dict('records')}; name.update(ARI='Arizona Coyotes',ATL='Atlanta Thrashers')
mv={('WPG',2011):'ATL',('UTA',2024):'ARI'}; rows=[]
for (s,t),v in V.iterrows():
    z=Z.loc[(s,t)]; p=(s-1,mv.get((t,s),t)); d=Z.loc[p] if p in Z.index else None; b=bench[(bench.season==s)&(bench.team==t)].sort_values('d')
    rows.append({'s':int(s),'t':t,'gp':int(gp[(s,t)]),'main':main[(s,t)],'bench':[[a,int(n)] for a,n in zip(b.coachName,b.g)],
      'v':[round(float(x),1) for x in v],'z':[round(float(x),2) for x in z],
      'lo':[round(rel[q]*z[q]-1.96*(rel[q]*(1-rel[q]))**.5,2) for q in T],'hi':[round(rel[q]*z[q]+1.96*(rel[q]*(1-rel[q]))**.5,2) for q in T],
      'dz':None if d is None else [round(float(z[q]-d[q]),2) for q in T]})
g28=json.load(open(O/'gates.json')); sm=V.groupby('season').agg(['mean','std'])
doc={'generated':datetime.date.today().isoformat(),'seasons':sorted({x['s'] for x in rows}),'names':name,
 'traits':[{'k':t,'label':L[t][0],'unit':L[t][1],'desc':L[t][2],'r':round(r[t],2),'rel':round(rel[t],2),'move':round(1.96*(2*(1-rel[t]))**.5,2)} for t in T],
 'league':{str(s):{'avg':[round(float(sm.loc[s,(t,'mean')]),1) for t in T],'sd':[round(float(sm.loc[s,(t,'std')]),2) for t in T]} for s in sm.index},'rows':rows,
 'moves':[{'coach':a,'old':o,'new':n,'s0':int(x),'s1':int(y),'pct':round(float(p),2)} for a,o,n,x,y,p in M],
 'tests':{'median_r':round(want['F1']['median_road'],2),'match':round(want['F2']['road'],3),'coach_b':round(want['F3']['b_coach'],3),'coach_ci':[round(x,3) for x in want['F3']['b_coach_95']],'changes':want['F3']['coach_changes'],'pairs':want['F3']['n'],'move_pct':round(F4['mean_pct'],3),'move_p':round(F4['p'],3),'moves':F4['n'],'similar':round(g28['P3']['mean'],3)}}
W.write_text(json.dumps(doc,ensure_ascii=False,separators=(',',':')))
lo,hi=[np.array([x[q] for x in rows]) for q in ('lo','hi')]; dz=np.array([x['dz'] for x in rows if x['dz']]); m=np.array([t['move'] for t in doc['traits']])
s={'F4_corrected':F4,'rows':len(rows),'bytes':W.stat().st_size,'r':r,'rel':rel,'coaches':len({x['main'] for x in rows}),'share_clear_of_average':float(((lo>0)|(hi<0)).mean()),'clear_by_trait':dict(zip(T,((lo>0)|(hi<0)).mean(0).round(3).tolist())),'share_moves_clear':float((np.abs(dz)>m).mean()),'multi_coach':int(sum(len(x['bench'])>1 for x in rows)),'clear_2025':int(sum((l>0)|(h<0) for x in rows if x['s']==2025 for l,h in zip(x['lo'],x['hi'])))}
json.dump(s,open(O/'bake.json','w'),indent=1); print(json.dumps(s,indent=1))
print([(x['t'],x['main'],x['v'],x['z']) for x in rows if x['s']==2025][:4]); print([x['bench'] for x in rows if len(x['bench'])>2][:4])
