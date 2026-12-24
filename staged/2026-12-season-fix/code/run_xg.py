"""Part B: XG-G only, same code and splits as §12, on the corrected mart. Then the live model on the same 2025-26 rows."""
import json, sys
from pathlib import Path
import joblib, lightgbm as lgb, numpy as np, pandas as pd
from sklearn.linear_model import LinearRegression
H=Path(__file__).resolve().parent; REPO=H.parents[2]; sys.path.insert(0,str(REPO/'pipeline'))
import build_xg_suite as X
LIVE=X.OUTROOT; X.OUTROOT=H.parent/'models/xg_suite'
base=pd.read_parquet(H.parent/'data/xg_features_v65.parquet')
f,med=X.prep_families(X.targets(base)['XG-G']); art={}; (X.OUTROOT/'XG-G/report.json').exists() or X.fit_target('XG-G',f,med,art)
new=json.loads((X.OUTROOT/'XG-G/report.json').read_text())
te=f[f.season==2025]; y=te.y.to_numpy()
def score(root):
    a=joblib.load(root/'XG-G/model.joblib')
    if 'feats' not in a:
        c=pd.get_dummies(te[X.CAT],columns=X.CAT).reindex(columns=a['cat_cols'],fill_value=0).to_numpy()
        return a['iso'].predict(a['model'].predict_proba(np.hstack([a['spl'].transform(te[a['spline_cols']].to_numpy()),a['sc'].transform(te[a['lin_cols']].to_numpy()),c]))[:,1])
    L=te[a['feats']].copy()
    for c,k in a['cat_dtypes'].items(): L[c]=pd.Categorical(L[c],categories=k)
    return a['iso'].predict(lgb.Booster(model_file=str(root/'XG-G/model.txt')).predict(L))
r={}
P={k:score(d) for k,d in (('live',LIVE),('new',X.OUTROOT))}
for k,p in P.items(): r[k]={**X.metrics(y,p),'slope':float(LinearRegression().fit(p[:,None],y).coef_[0]),'league_pct':float((p.sum()/y.sum()-1)*100)}
n,l=r['new'],r['live']; r['rows']=len(y); r['selected']=new['selected']; r['r_new_live']=float(np.corrcoef(P['new'],P['live'])[0,1]); r['X1']=bool(new['gates']['pass']); r['X2']=bool(n['auc']>=l['auc']-.002 and n['brier']<=l['brier']+.0003)
print(json.dumps(r,indent=1)); json.dump(r,open(H.parent/'out/xg_gates.json','w'),indent=1)
