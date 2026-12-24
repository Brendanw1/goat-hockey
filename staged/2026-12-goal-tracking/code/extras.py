"""Reported items for §29 (no gate): older rush rules against the clips, short clips, players, and a review list."""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
S=Path(__file__).resolve().parents[1]; R=S.parents[1]; D=pd.read_parquet(S/'out/goal_entries.parquet'); O={}
f=D[D.usable&D.fives&(D.gtype==2)].copy(); f['season_i']=f.season.str[:4].astype(int)
short=f.seen_before<6; O['short_clip']=dict(share_under_6s=float(short.mean()),and_no_entry=float((short&~f.entry).mean()),by_season=f.assign(s=short&~f.entry).groupby('season').s.mean().round(4).to_dict(),rush_share_if_long=float(f[~short].rush6.mean()))
O['unusable']=dict(no_clip=float((~D['clip']).mean()),scorer_not_in_clip=float((D['clip']&~D.usable).mean()))
b=pd.read_parquet(R/'staged/2026-12-season-fix/data/xg_features_v65.parquet',columns=['game_id','event_idx','season','period','game_seconds','event','rush_v2','nx','event_team_abbr']); b=b[(b.event=='Goal')&(b.season>=2023)]
r=pd.read_parquet(R/'staged/2026-12-rush/data/rush.parquet').drop_duplicates(['game_id','event_idx']); r['game_id']=r.game_id.astype('int64'); b['game_id']=b.game_id.astype('int64'); b=b.merge(r,on=['game_id','event_idx'],how='left')
f['gs']=(f.period-1)*1200+f.clock.str[:2].astype(int)*60+f.clock.str[3:].astype(int); m=f.merge(b,left_on=['game','gs'],right_on=['game_id','game_seconds'],how='left'); O['matched_log']=float(m.event.notna().mean()); m=m[m.event.notna()]
sys.path.insert(0,str(R/'staged/2026-12-rush/code')); from rush import is_rush
m['r27']=np.asarray(is_rush(m,15))==1; m['v2']=m.rush_v2==1
for k in ('v2','r27'): O[k]=dict(share=float(m[k].mean()),precision=float(m[m[k]].rush6.mean()),recall=float(m[m.rush6][k].mean()),recall_by_season=m[m.rush6].groupby('season_x')[k].mean().round(3).to_dict())
q=f[f.rush6]; O['by_player']=[[int(a),int(b)] for a,b in q.scorer.value_counts().head(15).items()]
O['near_line']=dict(within_1s_of_six=float((f.entry&f.ctrl&f.to_release.between(5,7)).mean()),unsure_model=float((f.entry&(f.to_release<=6)&f.p_ctrl.between(.35,.65)).mean()))
rng=np.random.default_rng(29); L=[]
for name,c in (('carried or dumped is unclear',f.entry&(f.to_release<=6)&f.p_ctrl.between(.35,.65)),('entry 5 to 7 seconds before the shot',f.entry&f.ctrl&f.to_release.between(5,7)),('quick shot after a dump-in',f.entry&~f.ctrl&(f.to_release<=5)&(f.p_ctrl<.25)),('clear rush (control)',f.rush6&(f.to_release<4)&(f.p_ctrl>.9))):
    p=f[c&(f.season=='20252026')]; p=p.iloc[rng.choice(len(p),6,replace=False)]
    for _,x in p.iterrows(): L.append(dict(group=name,date=x.date,game=f'{x.team} v {x.opp}',period=x.period,clock=x.clock,reader='rush' if x.rush6 else 'not a rush',seconds=round(x.to_release,1),p_controlled=round(x.p_ctrl,2),link=f'https://www.nhl.com/ppt-replay/goal/{x.game}/{x.ev}'))
pd.DataFrame(L).to_csv(S/'out/review_24_goals.csv',index=False); json.dump(O,open(S/'out/extras.json','w'),indent=1); print(json.dumps(O,indent=1)); print(pd.DataFrame(L).to_string())
