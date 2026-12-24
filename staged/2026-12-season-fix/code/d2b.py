import pandas as pd, numpy as np, json
R='/Users/brendanwaterval/Projects/goat-hockey/'; k=['game_id','period','game_seconds','event_player_1_name','event']
c=k+['event_idx','dist','empty_net']
o=pd.read_parquet(R+'hockey_mart/data/mart/xg_features_v65.parquet',columns=c); n=pd.read_parquet('../data/xg_features_v65.parquet',columns=c)
f=lambda d:(d.assign(game_id=d.game_id.astype('int64'))[d.event.isin(['Shot','Goal'])].drop_duplicates(['game_id','event_idx']).sort_values(k+['event_idx']).pipe(lambda x:x.assign(i=x.groupby(k,dropna=False).cumcount())))
m=f(o).merge(f(n),on=k+['i'],how='left',suffixes=('_o','_n'),indicator=True); q=m[m._merge=='both']
r={'rows':len(m),'found':float((m._merge=='both').mean()),'dist_within_1ft':float(((q.dist_o-q.dist_n).abs().le(1)|(q.dist_o.isna()&q.dist_n.isna())).mean())}
r['D2b']=r['found']>=.995 and r['dist_within_1ft']>=.995; print(r); json.dump(r,open('../out/d2b.json','w'),indent=1)
