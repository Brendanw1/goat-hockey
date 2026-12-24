"""G2 and G3: the reader against the ten hand-tagged Big Data Cup games."""
import json, glob, pickle
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import balanced_accuracy_score, confusion_matrix, roc_auc_score
from reader import *
S=Path(__file__).resolve().parents[1]; B=pd.read_parquet(S/'data/bdc_10hz.parquet'); games=sorted(B.g.unique()); sec=lambda c:int(c.split(':')[0])*60+int(c.split(':')[1])
E=[]
for g in games:
    ev=pd.read_csv(S.parents[0]/f'2026-12-stint-rapm/data/bdc/{g}.Events.csv'); ev=ev[ev.Event=='Zone Entry']
    for p in (1,2,3):
        b=B[(B.g==g)&(B.p==str(p))]; fr=np.sort(b.f.unique()); f0=fr[0]; T=(fr[-1]-f0)//3+1; clk=np.full(T,-1); ix=(b.f.values-f0)//3; clk[ix]=b.clock.map({c:sec(c) for c in b.clock.dropna().unique()}).fillna(-1).values
        pk=np.full((T,2),np.nan); m=(b.team=='puck').values; pk[ix[m]]=b[['x','y']].values[m]; pl={}
        for t in ('Home','Away'):
            m=(b.team==t).values; q=b[m]; col,u=pd.factorize(q.pid); A=np.full((T,len(u),2),np.nan); A[ix[m],col]=q[['x','y']].values; pl[t]=A
        for _,e in ev[ev.Period==p].iterrows():
            sg=np.sign(e.X_Coordinate); s=sec(e.Clock); t='Home' if e.Team==e.Home_Team else 'Away'; r=dict(game=g,p=p,s=s,kind=e.Detail_1)
            for name,off in (('',0),('placebo_',10)):
                w=np.where(abs(clk-(s+off))<=2)[0]
                if len(w)<20: continue
                a,z=w[0],w[-1]+1; P=pk[max(0,a-10):z+16]*sg; o=max(0,a-10); r[name+'cov']=np.mean(~np.isnan(pk[w,0])); c=crossings(P[:,0]); c=c[(c+o>=a)&(c+o<z)]; r[name+'hit']=len(c)>0
                if len(c) and not name:
                    mid=np.where(clk[a:z]==s)[0]; mid=(mid.mean() if len(mid) else (z-a)/2)+a-o; c=c[np.argmin(abs(c-mid))]; ft=features(P,pl[t][o:o+len(P)]*sg,c)
                    if ft: r.update(zip(F,ft))
            E.append(r)
E=pd.DataFrame(E); E.to_parquet(S/'out/tags.parquet'); O={}
k=E[E['cov']>.5]; q=E[E['placebo_cov']>.5]
O['G2']=dict(tagged=len(E),tracked=len(k),found=float(k.hit.mean()),by_kind=k.groupby('kind').hit.mean().round(3).to_dict(),n_kind=k.kind.value_counts().to_dict(),placebo=float(q.placebo_hit.mean()),by_game=k.groupby('game').hit.mean().round(3).to_dict())
O['G2']['pass']=O['G2']['found']>=.85
d=k[k.hit.eq(True)&k.near.notna()].copy(); d['y']=(d.kind!='Dumped').astype(int); tr,te=d[d.game.isin(games[:5])],d[d.game.isin(games[5:])]
m=make_pipeline(StandardScaler(),LogisticRegression(class_weight='balanced')).fit(tr[F],tr.y); pr=m.predict_proba(te[F])[:,1]; yh=pr>=.5
boot=[]; rng=np.random.default_rng(0)
for _ in range(2000):
    i=rng.integers(0,len(te),len(te)); boot.append(balanced_accuracy_score(te.y.values[i],yh[i]))
O['G3']=dict(train=len(tr),test=len(te),bal=float(balanced_accuracy_score(te.y,yh)),ci=np.quantile(boot,[.025,.975]).round(3).tolist(),auc=float(roc_auc_score(te.y,pr)),train_bal=float(balanced_accuracy_score(tr.y,m.predict(tr[F]))),confusion=confusion_matrix(te.y,yh).tolist(),coef=dict(zip(F,m[-1].coef_[0].round(2).tolist())),recall_by_kind=te.assign(h=yh).groupby('kind').h.mean().round(3).to_dict(),by_game={g:round(float(balanced_accuracy_score(te.y[te.game==g],yh[(te.game==g).values])),3) for g in games[5:]})
O['G3']['pass']=O['G3']['bal']>=.80
pickle.dump(m,open(S/'out/entry_model.pkl','wb')); json.dump(O,open(S/'out/tags.json','w'),indent=1); print(json.dumps(O,indent=1)); print(d.groupby('kind')[F].median())
