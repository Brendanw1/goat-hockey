"""E4: expected entries per gap, leave one game out."""
import json, sys
import numpy as np, pandas as pd
from sklearn.linear_model import PoissonRegressor
sys.argv=['x']; import contextlib, io
src=open('entry_errors.py').read().split("rng=np.random.default_rng(24)")[0]; exec(src)
tr=d[d.Event=='Zone Entry']; truth=tr.groupby(['g','home']).size(); rng=np.random.default_rng(24)
gb=[0,2,4,7,11,16,25,45,1e9]
def gaps(m):
    R=[]
    for (g,p),x in d[m].groupby(['g','Period']):
        t=np.r_[(p-1)*1200,x.t.to_numpy(),p*1200]; z=np.r_[0,x.z.to_numpy(),9].astype(int); h=np.r_[2,x.home.to_numpy().astype(int),2]; fo=np.r_[0,(x.Event=='Faceoff Win').to_numpy().astype(int),0]
        for hm,s in ((1,1),(0,-1)):
            e=np.sort(tr[(tr.g==g)&(tr.Period==p)&(tr.home==bool(hm))].t.to_numpy()); n=np.diff(np.searchsorted(e,t,side='left')); n[-1]+=0
            f=lambda q:np.where(q==9,9,q*s); own=lambda q:np.where(q==2,2,(q==hm).astype(int))
            R.append(pd.DataFrame({'g':g,'home':bool(hm),'n':n,'za':f(z[:-1]),'zb':f(z[1:]),'oa':own(h[:-1]),'ob':own(h[1:]),'fb':fo[1:],'dt':np.diff(t)}))
    return pd.concat(R)
def mat(r,cols=None):
    b=np.digitize(r.dt,gb); X=pd.get_dummies(pd.DataFrame({'zz':r.za.astype(str)+'>'+r.zb.astype(str)+'f'+r.fb.astype(str),'zd':r.za.astype(str)+'>'+r.zb.astype(str)+'|'+pd.Series(np.minimum(b,7),index=r.index).astype(str),'o':r.oa.astype(str)+r.ob.astype(str)+r.zb.astype(str),'d':b.astype(str)})).astype(float)
    X['ldt']=np.log1p(r.dt.to_numpy()); return X if cols is None else X.reindex(columns=cols,fill_value=0)
def draw(): return (full|(rng.random(len(d))<d.Event.map(rate).fillna(0)))&d.X_Coordinate.notna()
train=pd.concat([gaps(draw()) for _ in range(20)]).reset_index(drop=True); X=mat(train); M={}
for g in range(10):
    k=(train.g!=g).to_numpy(); M[g]=PoissonRegressor(alpha=1e-3,max_iter=500).fit(X[k],train.n[k])
rs,tot=[],[]; acc=0
for _ in range(200):
    q=gaps(draw()).reset_index(drop=True); Xq=mat(q,X.columns); q['p']=0.
    for g in range(10):
        k=(q.g==g).to_numpy(); q.loc[k,'p']=M[g].predict(Xq[k])
    s=q.groupby(['g','home']).p.sum().reindex(truth.index); rs.append(np.corrcoef(s,truth)[0,1]); tot.append(s.sum()/truth.sum()); acc=acc+s/200
r={'r':float(np.mean(rs)),'p5_p95':list(np.percentile(rs,[5,95])),'total':float(np.mean(tot)),'n_team_games':len(truth),'mean_abs_err_per_team_game':float((acc-truth).abs().mean()),'baseline_mae_guess_mean':float((truth-truth.mean()).abs().mean())}
r['E4']=bool(r['r']>=.6 and abs(r['total']-1)<=.1); print(json.dumps(r,indent=1)); json.dump(r,open('../out/entries_model.json','w'),indent=1)
print(pd.DataFrame({'tagged':truth,'model':acc.round(1)}).T.to_string())
