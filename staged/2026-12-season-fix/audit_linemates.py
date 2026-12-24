"""Independent per-second check of linemates.json (/lines team lists, player-page linemates)."""
import json, collections, numpy as np, pandas as pd
R='/Users/brendanwaterval/Projects/goat-hockey/hockey_mart/data/'
d=pd.read_parquet(R+'mart/shifts.parquet'); print(d.columns.tolist(), len(d), 'seasons', sorted((d.game_id//1_000_000).dropna().astype(int).unique()))
s=d[(d.game_id//1_000_000)==2025].copy()
box=pd.read_parquet(R+'mart/box_player_game.parquet',filters=[('season','==',2025)]); print(box.columns.tolist())
gl=set(box[box.is_goalie.astype(bool)].nhl_pid.astype(int))
print('2025-26 shift rows',len(s),'exact dup',s.duplicated(['game_id','period','pid','start_s','end_s']).mean().round(4),'pos null share',s.pos.isna().mean().round(4),'games',s.game_id.nunique())
s=s.dropna(subset=['pid']); s['pid']=s.pid.astype(int); s['g']=s.pid.isin(gl)
nm=s.groupby('norm_name').pid.nunique(); print('names shared by >1 player:',nm[nm>1].to_dict())
miss=s[s.pos.isna()&~s.g]; print('skaters dropped because pos is null:',miss.pid.nunique(), 'share of skater time',round(miss.dur_s.sum()/s[~s.g].dur_s.sum(),4)); print(miss.groupby('norm_name').dur_s.sum().sort_values(ascending=False).head(8).div(60).round().to_dict())
gsk=s[s.g&s.pos.notna()&(s.pos!='G')]; print('goalies counted as skaters:',gsk.norm_name.unique()[:10])
sec=collections.Counter(); names={}
for (g,t),x in s[~s.g].groupby(['game_id','team']):
    P=x.pid.unique(); ix={p:i for i,p in enumerate(P)}; L=int(x.period.max())*1200; M=np.zeros((len(P),L+1),np.int32)
    for p,o,a,b in zip(x.pid,(x.period-1)*1200,x.start_s,x.end_s):
        M[ix[p],int(o+a):int(o+min(b,1200))]=1
    S=M@M.T
    for i in range(len(P)):
        for j in range(i+1,len(P)):
            if S[i,j]: sec[(t,)+tuple(sorted((P[i],P[j])))]+=int(S[i,j])
nn=s.groupby('pid').norm_name.first().to_dict()
true=collections.defaultdict(int); byid=collections.defaultdict(list)
for (t,a,b),v in sec.items(): byid[(t,)+tuple(sorted((nn[a],nn[b])))].append(v/60)
live=json.load(open(R+'export/web/linemates.json')); rows=[]
for t,L in live['teams'].items():
    for r in L: rows.append((t,r['a'],r['b'],r['toi_min'],max(byid.get((t,)+tuple(sorted((r['a'],r['b']))),[0]))))
q=pd.DataFrame(rows,columns='team a b live true'.split()); q['ratio']=q.live/q.true.replace(0,np.nan)
print(len(q),'pairs; within 1%:',(abs(q.ratio-1)<.01).mean().round(3)); print(q.ratio.describe().round(3).to_dict()); print(q.loc[(q.ratio-1).abs().sort_values(ascending=False).index].head(12).to_string())
print('season label',live['season'], 'self pairs',(q.a==q.b).sum())
# missing pairs that belong in a team top 60
have={(t,)+tuple(sorted((r['a'],r['b']))) for t,L in live['teams'].items() for r in L}; m=[]
for t in live['teams']:
    top=sorted([(v,k) for k,v in sec.items() if k[0]==t],reverse=True)[:20]
    m+= [(t,nn[k[1]],nn[k[2]],round(v/60)) for v,k in top if (t,)+tuple(sorted((nn[k[1]],nn[k[2]]))) not in have]
print('top-20 team pairs missing from the page:',len(m),m[:12])
