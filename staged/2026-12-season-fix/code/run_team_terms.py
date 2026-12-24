"""§26 Part T: add for/against terms per team-season to the §24 model."""
import json, time, numpy as np, pandas as pd
from scipy import sparse
from scipy.linalg import cho_factor, cho_solve
import rapm as R
OUT=R.DATA.parent/'out'; res={}
def mainteam(S):
    p=pd.concat([pd.DataFrame({'p':S[f'{c}{j}'],'t':S[sd].astype(str),'d':S.dur}) for c,sd in (('h','home'),('a','away')) for j in range(5)]).groupby(['p','t']).d.sum().reset_index().sort_values('d'); return p.drop_duplicates('p',keep='last').set_index('p').t
def net(S):
    t=R.minutes(S); f=R.minutes(S,{'h':S.xg_h.to_numpy(float),'a':S.xg_a.to_numpy(float)}); a=R.minutes(S,{'h':S.xg_a.to_numpy(float),'a':S.xg_h.to_numpy(float)}); return t/60,(f-a)/t*3600
def slv(G,b,d):
    A=G.copy(); A[np.diag_indices_from(A)]+=d; u=np.diag(A)>0; o=np.zeros(len(b)); o[u]=cho_solve(cho_factor(A[np.ix_(u,u)],lower=True),b[u]); return o
for w,seas in R.WIN.items():
    t0=time.time(); S=R.load(seas); sk,gl=R.index(S); ns=len(sk)
    X,h,y=R.rows(S,sk,gl,seas,count=lambda c:S[f'xg_{c}'].to_numpy(float),goalies=True)
    k0=X[0].shape[1]; ho=S.home.astype(str)+S.season.astype(str); aw=S.away.astype(str)+S.season.astype(str); T=np.unique(np.r_[ho,aw]); nt=len(T); n=len(S); ar=np.arange(n)
    X2=[]
    for x,at,df in ((X[0],ho,aw),(X[1],aw,ho)):
        E=sparse.csr_matrix((np.ones(2*n),(np.r_[ar,ar],np.r_[np.searchsorted(T,at),nt+np.searchsorted(T,df)])),shape=(n,2*nt)); X2.append(sparse.hstack([x,E]).tocsr())
    G,b=R.normal(X2,h,y,R.labels(S,'fold',[np.ones(n,bool)]*2),5); GT,bT=sum(G),sum(b); ng=len(gl)
    def D(ls,lt):
        d=np.zeros(k0+2*nt); d[:2*ns]=ls; d[2*ns:2*ns+ng]=1000.; d[k0:]=lt; return d
    seen={}
    def err(ls,lt):
        if (ls,lt) not in seen: seen[(ls,lt)]=sum(R.held_out(g,q,slv(GT-g,bT-q,D(ls,lt))) for g,q in zip(G,b))
        return seen[(ls,lt)]
    gs=[3.,10.,30.,100.]; none=1e12; b0=min(gs,key=lambda v:err(v,none)); ls,lt=b0,30.
    for _ in range(3):
        old=(ls,lt); lt=min([1.,3.,10.,30.,100.,300.,1000.,3000.],key=lambda v:err(ls,v)); ls=min(gs,key=lambda v:err(v,lt))
        if old==(ls,lt): break
    B0,B1=slv(GT,bT,D(b0,none)),slv(GT,bT,D(ls,lt)); nul=[sum(R.held_out(g[np.ix_(I,I)],q[I],np.linalg.lstsq((GT-g)[np.ix_(I,I)],(bT-q)[I],rcond=None)[0]) for g,q in zip(G,b)) for I in [np.arange(2*ns+ng,k0)]][0]
    nx=R.load([R.NEXT[w]]); t1,t2=mainteam(S[S.season==seas[-1]]),mainteam(nx); m1,_=net(S); m2,z=net(nx)
    ids=[p for p in t1.index.intersection(t2.index) if t1[p]!=t2[p] and m1[p]>=800 and m2[p]>=400 and {t1[p],t2[p]} not in ({'ARI','UTA'},{'PHX','ARI'},{'ATL','WPG'})]
    st=[p for p in t1.index.intersection(t2.index) if t1[p]==t2[p] and m1[p]>=800 and m2[p]>=400]
    r0=pd.Series(B0[:ns]-B0[ns:2*ns],sk); r1=pd.Series(B1[:ns]-B1[ns:2*ns],sk); tt=pd.Series(B1[k0:k0+nt]-B1[k0+nt:],T)
    ids=[p for p in ids if t2[p]+str(seas[-1]) in tt.index]; new=np.array([tt[t2[p]+str(seas[-1])] for p in ids]); old_=np.array([tt[t1[p]+str(seas[-1])] for p in ids]); zz=z[ids].to_numpy(); sd=lambda v:(v-v.mean())/v.std()
    o={'lam':[b0,ls,lt],'gain_players':nul-err(b0,none),'extra_from_team':err(b0,none)-err(ls,lt),'sd_team_net':float(tt.std()),'n':len(ids),'r_rating':R.r(r0[ids],zz),'r_rating_plus_new_team':R.r(r1[ids].to_numpy()+new,zz),'r_rating_from_team_model':R.r(r1[ids],zz),'r_new_team_term_alone':R.r(new,zz),'r_old_team_term':R.r(old_,zz),
       'reg_std_coefs_rating_newteam':np.linalg.lstsq(np.c_[np.ones(len(zz)),sd(r1[ids].to_numpy()),sd(new)],zz,rcond=None)[0].round(4).tolist(),'n_stay':len(st),'r_rating_stayers':R.r(r0[st],z[st])}
    o['T1']=o['extra_from_team']>0; o['T2']=o['r_rating_plus_new_team']>o['r_rating']; res[w]=o; print(w,round(time.time()-t0),json.dumps(o,default=float),flush=True); json.dump(res,open(OUT/'team_terms.json','w'),indent=1,default=float); del G,X2,X
print('T1',all(o['T1'] for o in res.values()),'T2',sum(o['T2'] for o in res.values())>=3)
