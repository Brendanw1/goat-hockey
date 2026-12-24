import json,sys
a,b=(json.load(open(x)) for x in sys.argv[1:3]); same=diff=0
print('only in first:',sorted(set(a)-set(b))[:8],' only in second:',sorted(set(b)-set(a))[:8])
for p in sorted(set(a)&set(b)):
    if a[p]==b[p]: same+=1; continue
    diff+=1; x,y=a[p][1].split(),b[p][1].split(); i=next((i for i,(u,v) in enumerate(zip(x,y)) if u!=v),min(len(x),len(y)))
    if diff<=8: print(p,a[p][0],b[p][0],len(x),len(y),'|',' '.join(x[max(0,i-4):i+8]),'  =>  ',' '.join(y[max(0,i-4):i+8]))
print('identical',same,'different',diff)
