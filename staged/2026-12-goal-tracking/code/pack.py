"""Archive zip -> one compact file per season. Positions in tenths of a foot, rotated so the scoring team attacks +x.
pos[g, t, k] : k=0 puck, 1-7 scoring team, 8-14 other team (goalies included, `pid` says who). -32768 = not there."""
import zipfile, json, sys, collections
from pathlib import Path
import numpy as np, pandas as pd
D=Path(__file__).resolve().parents[1]/'data'; s=sys.argv[1]; NA=-32768; T=230
z=zipfile.ZipFile(D/f'nhl-tracking-raw-{s}.zip'); names=set(z.namelist()); rows=[]; pos=[]; pids=[]; why=collections.Counter()
for pn in sorted(n for n in names if n.startswith(f'pbp/{s}/')):
    q=json.loads(z.read(pn)); gid=q['id']
    if q['gameType'] not in (2,3): why['not regular or playoff game']+=1; continue
    pl=q['plays']; roster={r['playerId']:(r['positionCode'],r['teamId']) for r in q['rosterSpots']}; home=q['homeTeam']['id']; ab={q[t]['id']:q[t]['abbrev'] for t in ('homeTeam','awayTeam')}
    for e in pl:
        if e['typeDescKey']!='goal' or e['periodDescriptor']['periodType']=='SO': continue
        d=e['details']; own=d['eventOwnerTeamId']; ish=own==home
        r=dict(game=gid,ev=e['eventId'],date=q['gameDate'],gtype=q['gameType'],period=e['periodDescriptor']['number'],clock=e['timeInPeriod'],team=ab[own],opp=[v for k,v in ab.items() if k!=own][0],home=ish,sit=e.get('situationCode'),x=d.get('xCoord'),y=d.get('yCoord'),scorer=d.get('scoringPlayerId'),a1=d.get('assist1PlayerId'),goalie=d.get('goalieInNetId'),side=e.get('homeTeamDefendingSide'),shot=d.get('shotType'),clip=False,n=0)
        sg=1 if (r['side']=='left')==ish else -1
        if r['x'] is not None: r['x']*=sg; r['y']*=sg
        sp=f'sprites/{s}/{gid}/ev{e["eventId"]}.json'; a=np.full((T,15,2),NA,np.int16); pid=np.zeros(15,np.int64)
        if sp in names and r['side']:
            try: fr=json.loads(z.read(sp))
            except json.JSONDecodeError: why['clip is not JSON']+=1; fr=[]
            fr=[f for f in fr if f.get('onIce')] if isinstance(fr,list) else []
            slot={}; nx={0:1,1:8}; cnt=collections.Counter(str(v.get('playerId')) for f in fr for k,v in f['onIce'].items() if k!='1')
            for i,f in enumerate(fr[:T]):
                if len(f['onIce'])>14: continue
                for k,v in f['onIce'].items():
                    if v.get('x') is None: continue
                    xy=(sg*(v['x']/12-100),sg*(42.5-v['y']/12))
                    if k=='1': j=0
                    else:
                        p=v['playerId']; t=int(v['teamId']!=own)
                        if p not in slot:
                            if nx[t]>(7 if t==0 else 14):   # late change: reuse the slot of whoever left
                                gone=[q0 for q0,j0 in slot.items() if (j0<8)==(t==0) and q0 not in {w.get('playerId') for w in f['onIce'].values()}]
                                if not gone: why['no slot']+=1; continue
                                continue
                            slot[p]=nx[t]; pid[nx[t]]=p; nx[t]+=1
                        j=slot[p]
                    if abs(xy[0])<200 and abs(xy[1])<200: a[i,j]=np.round(np.array(xy)*10)
            r['clip']=(a[:,0,0]!=NA).sum()>=20; r['n']=min(len(fr),T)
        rows.append(r); pos.append(a); pids.append(pid)
R=pd.DataFrame(rows); R['season']=s; R.to_parquet(D/f'goals_{s}.parquet',index=False)
np.savez_compressed(D/f'pos_{s}.npz',pos=np.stack(pos),pid=np.stack(pids))
print(s,len(R),'with clip',R['clip'].sum(),R.gtype.value_counts().to_dict(),dict(why)); print(R.groupby('period')['clip'].mean().round(4).to_dict())
