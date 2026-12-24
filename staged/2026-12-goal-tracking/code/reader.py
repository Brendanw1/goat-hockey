"""§29 reader. Input: puck (T,2) and attackers (T,K,2) in feet, attack toward +x, 10 frames a second."""
import numpy as np
F=['near','held','speed','deep']
def crossings(px):
    ok=np.where(~np.isnan(px))[0]; a,b=ok[:-1],ok[1:]
    return b[(px[a]<25)&(px[b]>=25)&(b-a<=10)]
def features(pk,at,c,end=None):
    e=min(c+15,len(pk)-1 if end is None else max(end,c+1)); w=slice(c,e+1); pre=slice(max(0,c-3),min(len(pk),c+4))
    d=np.sqrt(((at-pk[:,None])**2).sum(2)); d=np.where(np.isnan(d),np.inf,d).min(1); d[np.isinf(d)]=np.nan
    seg=pk[w]; g=~np.isnan(seg[:,0]); idx=np.where(g)[0]
    if len(idx)<2 or np.isnan(d[pre]).all(): return None
    step=np.hypot(*np.diff(seg[idx],axis=0).T).sum()/((idx[-1]-idx[0])/10)
    dw=d[w]; dw=dw[~np.isnan(dw)]
    return [np.nanmin(d[pre]),(dw<6).mean() if len(dw) else 0.,step,np.nanmax(seg[:,0])]
def goal_instant(pk):
    x,y=pk[:,0],pk[:,1]; k=np.where((x>=88.5)&(x<=94)&(abs(y)<=3.6))[0]
    if len(k):
        br=np.where(np.diff(k)>10)[0]; return int(k[br[-1]+1] if len(br) else k[0]),True
    return int(np.nanargmin(np.hypot(x-89,y))),False
def release(pk,sc,g):
    d=np.hypot(*(sc-pk).T)[:g+1]; k=np.where(d<12)[0]
    if not len(k): return g,False
    i=k[-1]; j=i
    while j>0 and (d[j-1]<12): j-=1
    r=d[j:i+1]; return int(j+np.where(r<=r.min()+2)[0][-1]),True
