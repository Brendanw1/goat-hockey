"""Gate D: check linemates.json by intersecting shift intervals (no per-second grid)."""
import json, collections, sys, pandas as pd
sys.path.insert(0,'/Users/brendanwaterval/Projects/goat-hockey/pipeline'); from build_id_map import load_map
R='/Users/brendanwaterval/Projects/goat-hockey/hockey_mart/data/'; O=sys.path[1] if False else '../out/linemates.json'
d=pd.read_parquet(R+'mart/shifts.parquet',filters=[('game_id','>=',2025000000)]).dropna(subset=['pid']).astype({'pid':int,'period':int})
b=pd.read_parquet(R+'mart/box_player_game.parquet',filters=[('season','==',2025)]); gl=set(b[b.is_goalie.astype(bool)].nhl_pid.astype(int)); d=d[~d.pid.isin(gl)]
def union(iv):
    out=[]
    for s,e in sorted(iv):
        if out and s<=out[-1][1]: out[-1][1]=max(out[-1][1],e)
        else: out.append([s,e])
    return out
U={k:union(list(zip(g.start_s,g.end_s.clip(upper=1200)))) for k,g in d.groupby(['game_id','team','period','pid'])}
by=collections.defaultdict(list)
for (g,t,p,i),iv in U.items(): by[(g,t,p)].append((i,iv))
T=collections.Counter()
for (g,t,p),L in by.items():
    for x in range(len(L)):
        for y in range(x+1,len(L)):
            s=sum(max(0,min(e1,e2)-max(s1,s2)) for s1,e1 in L[x][1] for s2,e2 in L[y][1])
            if s: T[(t,)+tuple(sorted((L[x][0],L[y][0])))]+=s
doc=json.load(open(O)); bad=0; n=0; miss=0
for t,rows in doc['teams'].items():
    true=sorted([round(v/60,1) for k,v in T.items() if k[0]==t],reverse=True)
    got=[r['toi_min'] for r in rows]; n+=len(got); bad+=sum(abs(a-c)>.1001 for a,c in zip(got,true)); miss+=got[:20]!=true[:20]
print({'pairs':n,'off_by_more_than_0.1':bad,'teams_with_wrong_top20':miss,'max_single_total':max(T.values())/60})
box=b[~b.is_goalie.astype(bool)].groupby('nhl_pid').toi_s.sum()/60; idm=load_map(); chk=[]
for p,m in box.items():
    r=doc['by_pid'].get(str(idm.get(p)))
    if r: chk.append((m,sum(r['toi_by_period'].values())))
c=pd.DataFrame(chk,columns=['box','ours']); print('ice time vs box scores: n',len(c),'r',round(c.corr().iloc[0,1],5),'ratio',round(c.ours.sum()/c.box.sum(),4), 'worst',(c.ours-c.box).abs().max().round(1))
print('skaters',d.pid.nunique(),'by name',len(doc['players']),'page ids',len(doc['by_pid']), 'mapped skaters',sum(idm.get(p) is not None for p in d.pid.unique()))
for k in ('j t miller','dylan larkin','tim stützle','juraj slafkovský'): print(k, (doc['players'].get(k) or {}).get('linemates',[None])[0])
print([r for r in doc['teams']['VAN'] if 'pettersson' in r['a']+r['b']][:3]); print(doc['teams']['DET'][:3])
