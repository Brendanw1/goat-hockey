"""§29 on every goal: writes out/goal_entries.parquet and gates G1, G4, G5, G6."""
import json, pickle
from pathlib import Path
import numpy as np, pandas as pd
from reader import *
S=Path(__file__).resolve().parents[1]; M=pickle.load(open(S/'out/entry_model.pkl','rb')); L=[]
for s in ('20232024','20242025','20252026'):
    R=pd.read_parquet(S/f'data/goals_{s}.parquet'); Z=np.load(S/f'data/pos_{s}.npz'); P=Z['pos'].astype('float32'); P[P==-32768]=np.nan; P/=10; pid=Z['pid']; o=[]
    for i in range(len(R)):
        r=dict(usable=False); a=P[i]; pk=a[:,0]; w=np.where(pid[i][1:8]==R.scorer[i])[0]
        if R['clip'][i] and len(w):
            sc=a[:,1+w[0]]; g,innet=goal_instant(pk); rel,near=release(pk,sc,g); c=crossings(pk[:rel+1,0]); start=int(np.where(~np.isnan(pk[:,0]))[0][0])
            r=dict(usable=not np.isnan(sc[rel,0]),innet=innet,near_scorer=near,goal_s=g/10,release_s=rel/10,seen_before=(rel-start)/10,sx=sc[rel,0],sy=sc[rel,1],entry=len(c)>0)
            if len(c):
                e=int(c[-1]); ft=features(pk,a[:,1:8],e,rel); r.update(entry_s=e/10,to_release=(rel-e)/10,from_dz=bool(np.nanmin(pk[:e+1,0])<-25),y_entry=pk[e,1])
                r['p_ctrl']=1. if ft is None else float(M.predict_proba([ft])[0,1]); r['no_feat']=ft is None
        o.append(r)
    L.append(pd.concat([R,pd.DataFrame(o)],axis=1)); print(s,len(R),flush=True)
D=pd.concat(L,ignore_index=True); D['ctrl']=D.p_ctrl>=.5; D['entry']=D.entry.eq(True); sit=D.sit.astype(str).str.zfill(4)
D['fives']=(sit=='1551'); D['en']=np.where(D.home,sit.str[0]=='0',sit.str[3]=='0')
for k in (4,5,6,7,8,10): D[f'rush{k}']=D.entry&D.ctrl&(D.to_release<=k)
D.to_parquet(S/'out/goal_entries.parquet',index=False); O={}
u=D[D.usable]; gap=np.hypot(u.sx-u.x,u.sy-u.y).dropna(); O['G1']=dict(goals=len(D),usable=float(D.usable.mean()),by_season=D.groupby('season').usable.mean().round(4).to_dict(),median_ft=float(gap.median()),p90=float(gap.quantile(.9)),innet=float(u.innet.mean())); O['G1']['pass']=O['G1']['usable']>=.97 and O['G1']['median_ft']<=4
f=u[u.fives&(u.gtype==2)]; O['G4']=dict(n=len(f),share=float(f.rush6.mean()),by_season=f.groupby('season').rush6.mean().round(4).to_dict(),limits={k:round(float(f[f'rush{k}'].mean()),4) for k in (4,5,6,7,8,10)},no_entry_in_clip=float((~f.entry).mean()),dumped=float((f.entry&~f.ctrl).mean()),controlled_later=float((f.entry&f.ctrl&~f.rush6).mean()),origin_dz_of_rush=float(f[f.rush6].from_dz.mean()),median_seen=float(f.seen_before.median()),within5_all=float((f.to_release<=5).mean()),within6_any=float((f.entry&(f.to_release<=6)).mean())); O['G4']['pass']=abs(O['G4']['share']-.35)<=.05
G=dict(zip('CAR PIT UTA BUF EDM LAK MTL ANA STL TBL CBJ NYR CGY MIN TOR NYI PHI VGK NJD WPG COL SJS DET FLA VAN SEA OTT BOS WSH CHI DAL NSH'.split(),[89,86,85,84,80,77,75,73,73,73,71,71,70,69,69,68,68,68,66,66,65,65,64,62,61,59,58,58,58,57,56,45]))
GS=dict(zip('LAK CGY STL UTA BUF NYR NJD CAR PHI CBJ NYI WPG PIT EDM TOR VAN SEA ANA DET CHI MTL TBL MIN FLA SJS VGK WSH COL OTT BOS DAL NSH'.split(),[37,36,34,34,33,32,32,32,31,31,31,31,31,30,30,30,29,29,29,28,28,28,27,27,27,27,25,24,23,23,21,20]))
q=u[(u.season=='20252026')&(u.gtype==2)&~u.en]; t=q.groupby('team').rush6.agg(['sum','mean','size']); t['glin']=pd.Series(G); t['glin_share']=pd.Series(GS)
O['G5']=dict(teams=int(t.glin.notna().sum()),r_count=float(t['sum'].corr(t.glin)),r_share=float(t['mean'].corr(t.glin_share)),spearman=float(t['sum'].corr(t.glin,method='spearman')),mine=int(t['sum'].sum()),glin=int(t.glin.sum()),share_mine=float(q.rush6.mean())); O['G5']['pass']=O['G5']['r_count']>=.70
f=f[f.period<=3].copy(); gm=pd.concat([D[['season','game','date']].assign(team=D.team),D[['season','game','date']].assign(team=D.opp)]).drop_duplicates(['game','team']).sort_values(['date','game']); gm['odd']=gm.groupby(['season','team']).cumcount()%2; f=f.merge(gm[['game','team','odd']],on=['game','team'])
h=f.groupby(['season','team','odd']).rush6.mean().unstack(); n=f.groupby(['season','team']).size(); H=h-h.groupby('season').transform('mean'); rng=np.random.default_rng(0); b=[H.iloc[rng.integers(0,len(H),len(H))].corr().iloc[0,1] for _ in range(4000)]
tm=f.groupby(['season','team']).rush6.mean(); chance=(tm.groupby('season').transform('mean')*(1-tm)/n).mean(); r=float(H.corr().iloc[0,1])
yy=tm.unstack('season'); O['G6']=dict(team_seasons=len(h),r=float(h.corr().iloc[0,1]),r_within_season=r,ci=np.quantile(b,[.025,.975]).round(3).tolist(),full_season_reliability=2*r/(1+r),sd=float(tm.std()),sd_from_chance=float(chance**.5),range=[float(tm.min()),float(tm.max())],goals_per_team=float(n.mean()),year_to_year=float(np.nanmean([yy.iloc[:,0].corr(yy.iloc[:,1]),yy.iloc[:,1].corr(yy.iloc[:,2])]))); O['G6']['pass']=O['G6']['r']>=.40
json.dump(O,open(S/'out/goals.json','w'),indent=1); print(json.dumps(O,indent=1)); print(f[f.rush6].scorer.value_counts().head(10).to_dict())
