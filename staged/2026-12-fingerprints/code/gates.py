"""§28 gates P1-P4. Reads the §26 team-game counts; P1 recounts from play-by-play with separate code."""
import json, re
from pathlib import Path
import numpy as np, pandas as pd
R=Path(__file__).resolve().parents[3]; S26=R/'staged/2026-12-season-fix'; O=R/'staged/2026-12-fingerprints/out'
PB=R/'hockey_mart/data/external/fastRhockey-nhl-v2'
T=['for_wide','for_slap','for_dman','ag_dman','for_pace','ag_pace']
J=pd.read_parquet(S26/'data/style_games.parquet'); J['team']=J.team.replace({'PHX':'ARI'}); J=J[J.road].copy()
def traits(j,by):
    g=j.groupby(by).sum(numeric_only=True); w=j[j.h.notna()].groupby(by).sum(numeric_only=True); o=pd.DataFrame(index=g.index)
    for c in ('wide','slap','dman'): o['for_'+c]=g['for_'+c]/g.for_n
    o['ag_dman']=g.ag_dman/g.ag_n; o['for_pace']=w.for_n/w.h; o['ag_pace']=w.ag_n/w.h; return o[T]
z=lambda o:(o-o.groupby('season').transform('mean'))/o.groupby('season').transform('std')
out={}
# ---- P1: loop over events one at a time, no shared helpers
import sys; sys.path.insert(0,str(S26/'code')); import rapm as RP
pos=RP.positions().pos.to_dict()
def recount(s):
    d=pd.read_parquet(PB/f'play_by_play_{s+1}.parquet',columns=['event_type','event_team_abbr','home_abbr','away_abbr','x_fixed','y_fixed','period','secondary_type','home_skaters','away_skaters','empty_net','season_type','event_player_1_id','game_id'])
    n={}
    for r in d.itertuples(index=False):
        if r.season_type!='R' or r.period>3 or r.event_type not in ('SHOT','GOAL','MISSED_SHOT'): continue
        if not(r.home_skaters==5 and r.away_skaters==5) or r.empty_net is True or r.x_fixed!=r.x_fixed: continue
        home=r.event_team_abbr==r.home_abbr
        if not home and r.event_team_abbr!=r.away_abbr: continue
        x=r.x_fixed if home else -r.x_fixed
        if x<=25: continue
        ang=np.degrees(np.arctan2(abs(r.y_fixed),max(89-x,.1))) if r.y_fixed==r.y_fixed else 0
        D=pos.get(r.event_player_1_id)=='D'; sl='slap' in str(r.secondary_type).lower()
        road=r.away_abbr; k=n.setdefault('ARI' if road=='PHX' else road,{}).setdefault(int(r.game_id),dict(fn=0,w=0,s=0,d=0,an=0,ad=0))
        if home: k['an']+=1; k['ad']+=D
        else: k['fn']+=1; k['w']+=ang>45; k['s']+=sl; k['d']+=D
    st=pd.read_parquet(S26/f'data/stints_{s}.parquet',columns=['game','dur']); gm=st.game.astype('int64'); 
    if gm.max()<1_000_000: gm=gm+s*1_000_000
    hrs=st.dur.groupby(gm).sum()/3600; rows={}
    for t,g in n.items():
        a=lambda q:sum(v[q] for v in g.values()); ok=[i for i in g if i in hrs.index]; H=sum(hrs[i] for i in ok)
        rows[t]=[a('w')/a('fn'),a('s')/a('fn'),a('d')/a('fn'),a('ad')/a('an'),sum(g[i]['fn'] for i in ok)/H,sum(g[i]['an'] for i in ok)/H]
    return pd.DataFrame(rows,index=T).T
F=traits(J,['season','team']); p1={}
for s in (2010,2017,2025):
    d=(recount(s)-F.loc[s]).abs(); p1[s]={'teams':len(d),'max_share':float(d[T[:4]].max().max()),'max_pace':float(d[T[4:]].max().max())}
out['P1']={'by_season':p1,'pass':all(v['max_share']<=.001 and v['max_pace']<=.1 for v in p1.values())}
# ---- halves
J=J.sort_values('game'); J['half']=J.groupby(['season','team']).cumcount()%2
A,B=[z(traits(J[J.half==q],['season','team'])) for q in (0,1)]
early=A.index.get_level_values(0)<=2017; r={c:float(np.corrcoef(A[c][early],B[c][early])[0,1]) for c in T}; rl={c:float(np.corrcoef(A[c][~early],B[c][~early])[0,1]) for c in T}
cov={c:float((np.abs(B[c][~early]-r[c]*A[c][~early])<=1.96*np.sqrt(1-r[c]**2)).mean()) for c in T}
out['P2']={'r_early':r,'r_late':rl,'coverage':cov,'n':int((~early).sum()),'pass':all(.90<=v<=.98 for v in cov.values())}
# ---- P3
def pct(A,B):
    h=[]
    for s,a in A.groupby('season'):
        a=a.droplevel(0); b=B.loc[s].reindex(a.index); da=((a.values[:,None]-a.values[None])**2).sum(-1); db=((b.values[:,None]-b.values[None])**2).sum(-1); n=len(a)
        for i in range(n):
            o=[k for k in range(n) if k!=i]; top=sorted(o,key=lambda k:da[i,k])[:3]; rk=pd.Series({k:db[i,k] for k in o}).rank()-1; h.append((s,np.mean([rk[k]/(n-2) for k in top])))
    return pd.DataFrame(h,columns=['s','p'])
q=pct(A,B); by=q.groupby('s').p.mean(); rng=np.random.default_rng(28); bs=[rng.choice(by.values,len(by)).mean() for _ in range(5000)]
out['P3']={'mean':float(q.p.mean()),'ci':np.percentile(bs,[2.5,97.5]).tolist(),'pass':bool(q.p.mean()<=.35 and np.percentile(bs,97.5)<.5)}
# ---- P4
mv=json.load(open(S26/'out/fingerprints.json'))['F4']['moves']; Z=z(F); g=[]
for co,o,n,s0,s1,_ in mv:
    a=Z.loc[(s0,o)]; S=Z.loc[s1].drop(index=[o],errors='ignore'); g.append(pd.concat([(S.loc[n]-a).abs().rename('new'),(S.drop(index=n)-a).abs().mean().rename('rand')],axis=1).assign(coach=co).rename_axis('trait').reset_index())
g=pd.concat(g); m=g.groupby('trait')[['new','rand']].mean(); out['P4']={'n':len(mv),'gap':m.round(3).to_dict('index')}
json.dump(out,open(O/'gates.json','w'),indent=1); print(json.dumps(out,indent=1))
