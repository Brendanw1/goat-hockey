"""§26 Part F. Team-game style counts from the full event feed, then F1-F4."""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
import rapm as R
H=Path(__file__).resolve().parent; REPO=H.parents[2]; PB=REPO/'hockey_mart/data/external/fastRhockey-nhl-v2'; D=H.parent/'data'; O=H.parent/'out'
POS=R.positions().pos
C=['event_type','event_team_type','event_team_abbr','home_abbr','away_abbr','x_fixed','y_fixed','period','game_seconds','event_idx','secondary_type','home_skaters','away_skaters','empty_net','season_type','event_player_1_id','game_id']
SH=['slot','point','wide','tip','slap','dman','rebound','rush','faceoff','forecheck']
def season(s):
    d=pd.read_parquet(PB/f'play_by_play_{s+1}.parquet',columns=C); d=d[(d.season_type=='R')&(d.period<=3)&~d.event_type.isin(['CHANGE'])]
    d=d.sort_values(['game_id','event_idx']); d=d[d.x_fixed.notna()&d.event_team_type.isin(['home','away'])].reset_index(drop=True)
    sg=np.where(d.event_team_type=='home',1,-1); X=d.x_fixed.to_numpy(float)*1; t=d.game_seconds.to_numpy(float); g=d.game_id.to_numpy(); e=d.event_type.astype(str).to_numpy()
    d['a']=X*sg; UN=np.isin(e,['SHOT','GOAL','MISSED_SHOT'])
    z=lambda k:np.r_[np.full(k,np.nan),X[:-k]]*sg                # event k back, x in this shooter's direction
    same=lambda k:np.r_[np.zeros(k,bool),(g[k:]==g[:-k])&(d.period.to_numpy()[k:]==d.period.to_numpy()[:-k])]
    gap=lambda k:np.where(same(k),t-np.r_[np.full(k,np.nan),t[:-k]],np.inf)
    pe=lambda k:np.r_[np.full(k,'',object),e[:-k]]; own=lambda k:np.r_[np.zeros(k,bool),sg[k:]==sg[:-k]]
    f={}
    dx=89-d.a; di=np.hypot(dx,d.y_fixed); f['slot']=di<=20; f['point']=di>45; f['wide']=np.degrees(np.arctan2(d.y_fixed.abs(),dx.clip(lower=.1)))>45
    st=d.secondary_type.astype(str).str.lower(); f['tip']=st.str.contains('tip|deflect'); f['slap']=st.str.contains('slap')
    f['dman']=d.event_player_1_id.map(POS).eq('D')
    shot=np.array(['SHOT','GOAL','MISSED_SHOT','BLOCKED_SHOT'])
    # blocked shots carry the blocking team in some seasons, so only unblocked ones start a rebound
    f['rebound']=(gap(1)<=3)&np.isin(pe(1),shot[:3])&own(1); f['rush']=(gap(1)<=5)&(z(1)<=25)&(pe(1)!='FACEOFF')
    fo=np.zeros(len(d),bool); fc=fo.copy()
    for k in range(1,7):
        fo|=(gap(k)<=10)&(pe(k)=='FACEOFF')&(z(k)>25)
        fc|=(gap(k)<=6)&(z(k)>25)&((own(k)&np.isin(pe(k),['TAKEAWAY','HIT']))|(~own(k)&(pe(k)=='GIVEAWAY')))
    f['faceoff'],f['forecheck']=fo,fc
    F=pd.DataFrame({k:np.asarray(v,float) for k,v in f.items()}); F['n']=1.; F['goal']=(e=='GOAL').astype(float)
    k=UN&(d.home_skaters==5)&(d.away_skaters==5)&~d.empty_net.eq(True).to_numpy()&(d.a>25)
    F=F[k]; d=d[k]; F['game']=d.game_id; F['team']=np.where(d.event_team_type=='home',d.home_abbr,d.away_abbr); F['opp']=np.where(d.event_team_type=='home',d.away_abbr,d.home_abbr); F['road']=(d.event_team_type=='away').to_numpy()
    for c in SH: F['g_'+c]=F[c]*F.goal
    v=SH+['n','goal']+['g_'+c for c in SH]
    a=F.groupby(['game','team','road'])[v].sum().add_prefix('for_').reset_index(); b=F.assign(team=F.opp,road=~F.road).groupby(['game','team','road'])[v].sum().add_prefix('ag_').reset_index()
    j=a.merge(b,on=['game','team','road'],how='outer').fillna(0); j['season']=s
    S=pd.read_parquet(D/f'stints_{s}.parquet'); S['game']=S.game.astype('int64')
    if S.game.max()<1_000_000: S['game']+=s*1_000_000
    m=S.groupby('game').dur.sum()/3600; j['h']=j.game.astype('int64').map(m); return j
P=D/'style_games.parquet'
if not P.exists() or '--rebuild' in sys.argv: pd.concat([season(s) for s in range(2010,2026)]).to_parquet(P)
J=pd.read_parquet(P); J['team']=J.team.replace({'PHX':'ARI'}); print(len(J),J.groupby('season').game.nunique().to_dict(),'hours missing',J.h.isna().mean())
FT=[f'{s}_{c}' for s in ('for','ag') for c in SH]+['for_pace','ag_pace']; GT=[f'{s}_g_{c}' for s in ('for','ag') for c in SH]
def style(j,by):
    g=j.groupby(by).sum(numeric_only=True); o=pd.DataFrame(index=g.index); w=j[j.h.notna()].groupby(by).sum(numeric_only=True)
    for s in ('for','ag'):
        for c in SH: o[f'{s}_{c}']=g[f'{s}_{c}']/g[f'{s}_n']; o[f'{s}_g_{c}']=g[f'{s}_g_{c}']/g[f'{s}_goal'].clip(lower=1)
        o[f'{s}_pace']=(w[f'{s}_n']/w.h).reindex(o.index)
    return o
zs=lambda o:(o-o.groupby('season').transform('mean'))/o.groupby('season').transform('std')
res={'league_shares':style(J.assign(a=1),['a']).iloc[0].round(3).to_dict()}
def halves(j):
    j=j.sort_values('game').copy(); j['half']=j.groupby(['season','team']).cumcount()%2; return [zs(style(j[j.half==q],['season','team'])) for q in (0,1)]
A,B=halves(J[J.road]); r1=pd.Series({c:R.r(A[c].fillna(0),B[c].fillna(0)) for c in FT}); rg=pd.Series({c:R.r(A[c].fillna(0),B[c].fillna(0)) for c in GT})
A2,B2=halves(J); rall=pd.Series({c:R.r(A2[c].fillna(0),B2[c].fillna(0)) for c in FT})
keep=list(r1.index[r1>=.4]); res['F1']={'r_road':r1.round(3).to_dict(),'r_all_games':rall.round(3).to_dict(),'median_road':float(r1.median()),'kept':keep,'goal_share_r_road':rg.round(3).to_dict(),'goal_median':float(rg.median()),'n':len(A),'pass':bool(r1.median()>=.5)}
use=keep if len(keep)>=3 else list(r1.nlargest(5).index); res['F2_F4_features']=use
def ident(A,B):
    h=[]
    for s,a in A[use].groupby('season'):
        b=B[use].loc[s]; a=a.droplevel(0); dd=((a.to_numpy()[:,None]-b.to_numpy()[None])**2).sum(-1); h+=list(b.index.to_numpy()[dd.argmin(1)]==a.index.to_numpy())
    return float(np.mean(h))
res['F2']={'road':ident(A,B),'all_games':ident(A2,B2)}; res['F2']['pass']=res['F2']['road']>=.2
# coaches
c=pd.DataFrame(json.load(open(D/'coach_franchise_records.json'))['data']); c=c[(c.endSeason>=20102011)&(c.gameTypeId==2)].copy(); c['t']=c.teamAbbrev.replace({'PHX':'ARI','ATL':'ATL'})
for q in ('firstCoachedDate','lastCoachedDate'): c[q]=pd.to_datetime(c[q])
gi=pd.concat([pd.read_parquet(f) for f in sorted((D/'game_info').glob('*.parquet'))]); dt=pd.to_datetime(gi.set_index('game_id').game_date)
J['date']=J.game.map(dt)
al={'WPG':['WPG'],'ATL':['ATL','WPG'],'ARI':['ARI','PHX'],'UTA':['UTA']}
k=J[['game','team','date']].drop_duplicates().merge(c[['t','coachName','firstCoachedDate','lastCoachedDate','games','seasons']],left_on='team',right_on='t',how='left')
k=k[(k.date>=k.firstCoachedDate)&(k.date<=k.lastCoachedDate)]
key=c.set_index(['coachName','t'],drop=False); span=key.endSeason//10000-key.startSeason//10000+1; back=set(span.index[(span>key.seasons+(key.startSeason<20042005))]) # 2004-05 was not played
k['back']=[(a,b) in back for a,b in zip(k.coachName,k.team)]; k['mt']=False
for tm,cn,a0 in (('MTL','Michel Therrien','2012-10-01'),('BUF','Ted Nolan','2013-11-13'),('DAL','Ken Hitchcock','2017-09-01')): k['mt']|=(k.team==tm)&(k.coachName==cn)&(k.date>=a0)
k=k.sort_values(['mt','back','firstCoachedDate'],ascending=[True,False,True]).drop_duplicates(['game','team'],keep='last')
print('two spells:',sorted(b for b in back if b in set(zip(k.coachName,k.team))))
J=J.merge(k[['game','team','coachName']],on=['game','team'],how='left'); res['coach_found']=float(J.coachName.notna().mean()); print('coach found',res['coach_found'],J[J.coachName.isna()].groupby(['team','season']).size().to_dict())
v=k[k.firstCoachedDate>='2010-10-01'].groupby(['coachName','team']).agg(ours=('game','size'),rec=('games','first'),last=('lastCoachedDate','first')); v=v[v['last']<'2026-07-01']; res['coach_games_check']={'n':len(v),'within_2_games':float(((v.ours-v.rec).abs()<=2).mean())}; print(v[(v.ours-v.rec).abs()>2].to_string())
mc=J.groupby(['season','team','coachName']).size().rename('n').reset_index().sort_values('n').drop_duplicates(['season','team'],keep='last').set_index(['season','team']).coachName
q=mc.reset_index(); print('main coach of two teams in one season:',q[q.duplicated(['season','coachName'],keep=False)].to_string())
# roster continuity from stints
mins={}
for s in range(2010,2026):
    S=pd.read_parquet(D/f'stints_{s}.parquet'); p=pd.concat([pd.DataFrame({'p':S[f'{q}{i}'],'t':S[sd].astype(str),'d':S.dur}) for q,sd in (('h','home'),('a','away')) for i in range(5)]); p['t']=p.t.replace({'PHX':'ARI'}); mins[s]=p.groupby(['t','p']).d.sum()
Z=zs(style(J[J.road],['season','team']))[use]; rows=[]
mv={'ATL':'WPG','ARI':'UTA'}
for (s,t),x in Z.iterrows():
    u=(s+1,t) if (s+1,t) in Z.index else (s+1,mv.get(t,'-'))
    if u not in Z.index or s>=2025: continue
    a,b=mins[s].loc[t],mins[s+1].loc[u[1]]; rows.append((t,s,float(np.sqrt(((x-Z.loc[u])**2).mean())),mc.get((s,t))!=mc.get(u),float(b[b.index.isin(a.index)].sum()/b.sum())))
y=pd.DataFrame(rows,columns=['team','season','dist','new','ret']); fit=lambda q:np.linalg.lstsq(np.c_[np.ones(len(q)),q.new.astype(float),q.ret],q.dist,rcond=None)[0]
b0=fit(y); rng=np.random.default_rng(26); T=y.team.unique(); G={t:q for t,q in y.groupby('team')}; bs=np.array([fit(pd.concat([G[t] for t in rng.choice(T,len(T))])) for _ in range(2000)])
res['F3']={'n':len(y),'coach_changes':int(y.new.sum()),'dist_same':float(y[~y.new].dist.mean()),'dist_new':float(y[y.new].dist.mean()),'b_coach':float(b0[1]),'b_coach_95':np.percentile(bs[:,1],[2.5,97.5]).tolist(),'b_returning':float(b0[2]),'b_returning_95':np.percentile(bs[:,2],[2.5,97.5]).tolist()}; res['F3']['pass']=res['F3']['b_coach_95'][0]>0
W=[]
for co,q in mc.reset_index().groupby('coachName'):
    q=q.sort_values('season').reset_index(drop=True)
    for i in range(1,len(q)):
        o,n=q.loc[i-1],q.loc[i]
        if o.team==n.team or mv.get(o.team)==n.team: continue
        S=Z.loc[n.season]; S=S.drop(index=[o.team],errors='ignore'); dd=((S-Z.loc[(o.season,o.team)])**2).sum(axis=1); W.append((co,o.team,n.team,o.season,n.season,float((dd.rank()[n.team]-1)/(len(dd)-1))))
W=pd.DataFrame(W,columns=['coach','old','new','s0','s1','pct']); m=len(W); sim=rng.random((20000,m)).mean(1); res['F4']={'n':m,'mean_pct':float(W.pct.mean()),'p':float((sim<=W.pct.mean()).mean()),'moves':W.round(2).values.tolist()}; res['F4']['pass']=bool(res['F4']['mean_pct']<.5 and res['F4']['p']<.05)
json.dump(res,open(O/'fingerprints.json','w'),indent=1,default=str); q=dict(res); q['F4']={k:v for k,v in res['F4'].items() if k!='moves'}; print(json.dumps(q,indent=0,default=str)); print(W.sort_values('pct').to_string())
z26=zs(style(J,['season','team'])).loc[2025][FT]; z26.round(2).to_csv(O/'fingerprints_2025_26.csv')
