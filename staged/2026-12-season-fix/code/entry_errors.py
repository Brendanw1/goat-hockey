"""Why inferred entries miss: classify every hand-tagged entry using the same fixed-seed thinned feed as E2 (one draw)."""
import glob, sys
from pathlib import Path
import numpy as np, pandas as pd
H=Path(__file__).resolve().parent; REPO=H.parents[2]; sys.path.insert(0,str(H))
from build_stints import zone_track
d=pd.concat([pd.read_csv(f).assign(g=i) for i,f in enumerate(sorted(glob.glob(str(REPO/'staged/2026-12-stint-rapm/data/bdc/*Events.csv'))))])
d=d[d.Period<=3].reset_index(drop=True); ck=d.Clock.str.split(':',expand=True).astype(int)
d['s']=(1200-ck[0]*60-ck[1]).clip(0,1200); d['home']=d.Team==d.Home_Team; d['t']=(d.Period-1)*1200+d.s
v=np.sign(d.X_Coordinate)*np.where(d.home,1,-1)*np.where(d.Period%2==1,1,-1); so=d.Event.isin(['Shot','Goal'])&(d.X_Coordinate.abs()>25)
D0={g:(1 if v[so&(d.g==g)].sum()>=0 else -1) for g in d.g.unique()}
d['z']=np.where(d.X_Coordinate.abs()<=25,0,np.sign(d.X_Coordinate)*np.where(d.Period%2==1,1,-1)*d.g.map(D0))
full=d.Event.isin(['Shot','Goal','Faceoff Win','Penalty Taken'])
rate={'Takeaway':90,'Incomplete Play':310,'Puck Recovery':410}; rate={k:n/(d.Event==k).sum() for k,n in rate.items()}
rng=np.random.default_rng(24); out=[]; fp=[]
for draw in range(50):
    m=(full|(rng.random(len(d))<d.Event.map(rate).fillna(0)))&d.X_Coordinate.notna()
    for g,x in d[m].groupby('g'):
        _,c=zone_track(x.t.to_numpy(),x.z.to_numpy().astype(int),(x.Event=='Faceoff Win').to_numpy(),x.Period.to_numpy())
        for hm,b in ((True,1),(False,-1)):
            inf=np.array([q[0] for q in c if q[1]==0 and q[2]==b]); tr=d[(d.g==g)&(d.home==hm)&(d.Event=='Zone Entry')]
            zt=x.t.to_numpy(); zz=x.z.to_numpy()*b
            for r in tr.itertuples():
                aft=np.flatnonzero(zt>=r.t); bef=np.flatnonzero(zt<=r.t); i=aft[0] if len(aft) else None
                # next kept event: is it in the zone just entered?
                seen=i is not None and zz[i]==1 and zt[i]-r.t<=20; prev=zz[bef[-1]] if len(bef) else 0
                out.append((draw,g,r.Detail_1,len(inf)>0 and np.abs(inf-r.t).min()<=10,seen,prev,(zt[i]-r.t) if i is not None else np.nan,r.Home_Team_Skaters==5 and r.Away_Team_Skaters==5))
            fp+=[(draw,g,len(tr)>0 and np.abs(tr.t.to_numpy()-q).min()<=10,len(tr)>0 and np.abs(tr.t.to_numpy()-q).min()<=20) for q in inf]
o=pd.DataFrame(out,columns=['draw','g','type','found','next_in_zone','prev_zone','gap','ev']); fp=pd.DataFrame(fp,columns=['draw','g','ok10','ok20'])
o['why']=np.where(o.found,'found',np.where(~o.next_in_zone.astype(bool),'left no trace: next logged event is elsewhere or >20 s later',np.where(o.prev_zone==1,'last logged event was already in the zone (exit unseen)','logged, but timed >10 s off')))
print('tagged',len(o)/50,o.type.value_counts()/50); print(pd.crosstab(o.type,o.why,normalize='index').round(3)); print(o.why.value_counts(normalize=True).round(3)); print('5v5 found',o[o.ev].found.mean()); print('inferred per draw',len(fp)/50,'within10',fp.ok10.mean(),'within20',fp.ok20.mean())
en=d[d.Event=='Zone Entry']; nx=[]
for g,x in d.groupby('g'):
    e=x.Event.to_numpy(); t=x.t.to_numpy(); hm=x.home.to_numpy()
    for i in np.flatnonzero(e=='Zone Entry'):
        w=slice(i+1,min(len(e),i+40)); k=(t[w]-t[i]<=15)&(hm[w]==hm[i]); nx.append((x.Detail_1.iloc[i],((e[w]=='Shot')|(e[w]=='Goal'))[k].any()))
n=pd.DataFrame(nx,columns=['type','shot15']); print(n.groupby('type').shot15.agg(['mean','size']))
pd.set_option('display.width',200); print(pd.crosstab(o.type,o.why,normalize='index').round(3).to_string())
