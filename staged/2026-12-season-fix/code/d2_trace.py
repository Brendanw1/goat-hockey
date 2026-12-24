"""Why D2 failed: are the unmatched on-net rows missing, or renumbered?"""
import pandas as pd, numpy as np, json
R='/Users/brendanwaterval/Projects/goat-hockey/'; 
o=pd.read_parquet(R+'hockey_mart/data/mart/xg_features_v65.parquet'); n=pd.read_parquet('../data/xg_features_v65.parquet')
print(o.columns.tolist())
for d in (o,n): d['game_id']=d.game_id.astype('int64')
on=lambda d:d[d.event.isin(['Shot','Goal'])]
o=on(o).drop_duplicates(['game_id','event_idx']); n=on(n)
m=o.merge(n[['game_id','event_idx']],on=['game_id','event_idx'],how='left',indicator=True); u=m[m._merge=='left_only'].drop(columns='_merge')
print('unmatched',len(u),'in games',u.game_id.nunique(), 'games absent from new',len(set(u.game_id)-set(n.game_id)))
g=o.groupby('game_id').size().rename('old').to_frame().join(n.groupby('game_id').size().rename('new'),how='left').loc[u.game_id.unique()]
g['season']=g.index//1000000; g['un']=u.groupby('game_id').size(); print(g.groupby('season').agg(games=('old','size'),old=('old','sum'),new=('new','sum'),un=('un','sum')))
tc=[c for c in ('period','game_seconds','period_seconds','event_team','shooter','event_player_1_name','x_fixed','y_fixed','event') if c in o.columns and c in n.columns]; print(tc)
key=['game_id']+tc; k=lambda d:d.assign(_i=d.groupby(key,dropna=False).cumcount())
f=k(u[key+[c for c in ['dist'] if c in u]].copy()).merge(k(n[key+['dist','event_idx']].copy()),on=key+['_i'],how='left',suffixes=('_o','_n'),indicator=True)
print('unmatched rows found by content',(f._merge=='both').mean()); print((f[f._merge!='both'].game_id//1000000).value_counts())
