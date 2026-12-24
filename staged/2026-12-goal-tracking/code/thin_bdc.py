"""Stream Big Data Cup 2026 tracking and keep 10 frames a second: puck, and every player's x,y. Nothing raw is stored."""
import re, sys
from pathlib import Path
import pandas as pd, concurrent.futures as cf
D=Path(__file__).resolve().parents[1]/'data'; REPO=D.parents[2]; U='https://github.com/bigdatacup/Big-Data-Cup-2026/releases/download/Data/'
g=sorted(p.name.replace('.Events.csv','') for p in (REPO/'staged/2026-12-stint-rapm/data/bdc').glob('*Events.csv'))
C=['Image Id','Period','Game Clock','Player or Puck','Team','Player Id','Rink Location X (Feet)','Rink Location Y (Feet)']
def one(a):
    n,p=a
    try: it=pd.read_csv(U+n.replace('@','%40')+f'.Tracking_P{p}.csv',usecols=C,chunksize=400000,dtype=str)
    except Exception as e: return None if 'HTTP Error 404' in str(e) else (_ for _ in ()).throw(e)
    o=[]
    for d in it:
        d['f']=d['Image Id'].str.rsplit('_',n=1).str[1].astype(int); d=d[d.f%3==0]
        o.append(pd.DataFrame({'f':d.f,'clock':d['Game Clock'],'team':d.Team.where(d['Player or Puck']=='Player','puck'),'pid':d['Player Id'],'x':pd.to_numeric(d[C[6]],errors='coerce').astype('float32'),'y':pd.to_numeric(d[C[7]],errors='coerce').astype('float32')}))
    o=pd.concat(o); o=o[o.x.notna()]; o['g']=n; o['p']=str(p); print(n,p,len(o),flush=True); return o
with cf.ThreadPoolExecutor(4) as ex: r=[x for x in ex.map(one,[(n,p) for n in g for p in (1,2,3)]) if x is not None]
pd.concat(r).to_parquet(D/'bdc_10hz.parquet',index=False); print('DONE',len(r))
