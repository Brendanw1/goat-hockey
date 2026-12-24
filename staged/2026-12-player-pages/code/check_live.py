import json,re,sys,concurrent.futures as F
src=open('/tmp/chk.py').read().split('c,t=g("/rapm")')[0]; exec(src)
P={p["pid"]:p for p in (lambda d: d if isinstance(d,list) else d["players"])(json.load(open("hockey_mart/data/export/web/players.json")))}
def raw(p): return subprocess.run(["curl","-s",B+p],capture_output=True,text=True).stdout
def nm(p): return p.get("name") or f'{p.get("first","")} {p.get("last","")}'
want=[303,514,824,317]+[k for k,p in P.items() if k>1e6][:3]+[k for k,p in P.items() if any(s in nm(p) for s in ("Slafkovsk","Stützle","Lafreni","Pietrangelo","Celebrini"))]
for k in want:
    c,t=g(f"/players/{k}"); print(k,nm(P[k]),c,"name ok" if nm(P[k]).split()[-1] in t else "NAME MISSING","EDGE!" if re.search("top speed|max speed|skating",t,re.I) else "",t[60:200])
links=set()
for u in ("/","/leaders","/shots","/rapm","/stats","/compare","/lines","/teams","/methods"):
    h=raw(u); l=set(re.findall(r"/players/(\d+)",h)); links|=l; print(u,g(u)[0],len(l),"rush/60" if re.search("rush ?/ ?60",h,re.I) else "")
bad=[l for l in links if int(l) not in P]; print("links",len(links),"unknown",bad)
with F.ThreadPoolExecutor(6) as ex: r=dict(zip(links,ex.map(lambda l:g(f"/players/{l}")[0],links)))
print("non-200",{k:v for k,v in r.items() if v!="200"})
