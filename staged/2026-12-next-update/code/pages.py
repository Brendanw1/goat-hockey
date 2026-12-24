"""Fetch every kind of page and save its status and visible text. Run: pages.py <base url> <out.json>"""
import sys,re,json,html,subprocess,concurrent.futures as C
base,out=sys.argv[1:3]
def get(p):
    r=subprocess.run(['curl','-s','--max-time','90','-w','\n%{http_code}',base+p],capture_output=True,text=True).stdout; b,_,c=r.rpartition('\n')
    t=re.sub(r'<(script|style)[\s\S]*?</\1>','',b); return p,int(c),re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>',' ',t))).strip(),b
P=['/','/leaders','/lines','/rapm','/stats','/shots','/odds','/eras','/periods','/methods','/compare','/teams','/styles','/styles/coaches','/not-a-page']
R=[get(p) for p in P]; links=set(re.findall(r'href="(/[^"#]*)"',' '.join(x[3] for x in R)))
for pre,k in (('/players/',12),('/teams/',40),('/games/',12)): R+=list(C.ThreadPoolExecutor(4).map(get,sorted(l for l in links if l.startswith(pre))[:k]))
R+=[get(l) for l in sorted(links) if '?' in l][:15]
json.dump({p:[c,t] for p,c,t,_ in R},open(out,'w'),indent=0); print(len(R),'pages',{c:sum(x[1]==c for x in R) for c in {x[1] for x in R}}); print([ (p,c) for p,c,_,_ in R if c!=200])
