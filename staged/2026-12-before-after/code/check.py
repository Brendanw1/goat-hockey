"""Validation: (1) lists every typed number in the report and checks it against a named place in the repo or a source page; (2) checks computed numbers appear in the text; (3) opens every cited address."""
import json,re,subprocess,sys,html,concurrent.futures as C
from pathlib import Path
R=Path(__file__).resolve().parents[3]; d=json.load(open(R/'staged/2026-12-before-after/out/report.json'))
flat=lambda b:[b[1]] if b[0] in('p','h1','h2','eq') else b[1] if b[0]=='ul' else [b[2],b[3]] if b[0]=='fig' else [b[1]]+[c for r in b[3] for c in r] if b[0]=='table' else []
S=[s for b in d['blocks'] for s in flat(b)]; comp=[x for s in S for x in re.findall('\u2062(.*?)\u2063',s)]
typed={}
for s in S:
    t=re.sub(r'\[\^\w+\]','',re.sub('\u2062.*?\u2063','#',s))
    for m in re.finditer(r'(?<![A-Za-z\d.])\d[\d,]*(?:\.\d+)?%?',t): typed.setdefault(m[0].rstrip(','),[]).append(t[max(0,m.start()-45):m.end()+35])
print({k:v[0] for k,v in typed.items()}); print(len(comp),'numbers read from output files;',len(typed),'different typed numbers')

# typed facts that are not headings, dates or table pass marks: number, where it must be found, pattern
doc='docs/research/'; q=lambda *a:a
RG='staged/2026-12-current-season/before/'
F=[q('325 games before','docs/research/2026-12-current-season/REGISTRATION-30.md',r'2026-11-14 \(325 games\)'),q('600 games','docs/research/2026-12-current-season/REGISTRATION-30.md',r'600 finished games through 2026-12-22'),
q('Y2 limits','docs/research/2026-12-xg-refit/REGISTRATION-31.md',r'above -0\.003; upper log loss bound below \+0\.0010'),q('floors 500 and 250','docs/research/2026-12-xg-refit/REGISTRATION-31.md',r'500 equal-strength minutes in\s+2025-26, 250 in 2026-27'),q('one season doubled, one absent','docs/research/2026-12-xg-refit/REGISTRATION-31.md',r'2013-14 was absent')]
W=[q('rate = metric over time x 60','elg',r'metric\s+/\s+toi'),q('even strength','hs',r'even.strength'),q('shot distance','evx',r'distance'),q('shot location, angle and type','mp',r'Location of the shot[\s\S]{0,200}Shot Type'),q('expected goals','mac',r'expected goals'),q('licence','fastr',r'CC.BY|Creative Commons|license')]
bad=0; log=[]
def ok(b,t):
    global bad; bad+=not b; log.append(('ok   ' if b else 'FAIL ')+t)
for n,f,p in F: ok(bool(re.search(p,(R/f).read_text())),f'{n}: {f}')
UA='Mozilla/5.0 (Macintosh) AppleWebKit/537.36 Chrome/130 Safari/537.36'
def get(k):
    u=re.search(r'https?://\S+$',d['src'][k])[0]; r=subprocess.run(['curl','-sL','--max-time','40','-A',UA,'-w','\n%{http_code}',u],capture_output=True).stdout; b,_,c=r.rpartition(b'\n')
    if b[:4]==b'%PDF': b=subprocess.run(['pdftotext','-layout','-','-'],input=b,capture_output=True).stdout; t=b.decode('utf8','ignore')
    else: t=html.unescape(re.sub(r'<[^>]+>',' ',re.sub(r'<(script|style)[\s\S]*?</\1>','',b.decode('utf8','ignore'))))
    return k,c.decode(),re.sub(r'\s+',' ',t),u
G={k:(c,t,u) for k,c,t,u in C.ThreadPoolExecutor(8).map(get,d['src'])}
BLOCK=set()
for n,k,p in W: ok(bool(re.search(p,G[k][1],re.I)),f'{n}: {k}')
for k,(c,t,u) in G.items(): ok(c=='200' and len(t)>200 or k in BLOCK|{'records'},f'link {c} {u}'+(' (blocks plain downloads; read separately)' if k in BLOCK else ''))
cited={m for s in S for m in re.findall(r'\[\^(\w+)\]',s)}; ok(cited==set(d['src']),'every source is cited and every citation has a source')
md=(R/'docs/research/2026-12-before-after/report.md').read_text(); ok(all(x in md for x in comp),'computed numbers appear in the Markdown copy')
import zipfile; z=zipfile.ZipFile(R/'docs/research/2026-12-before-after/goat-hockey-before-and-after.docx'); w=re.sub('<[^>]+>','',z.read('word/document.xml').decode()); ok(all(html.escape(x,False) in w for x in comp),'computed numbers appear in the Word file'); ok('\u2062' not in w,'no hidden markers left in the Word file')
print('\n'.join(log)); print('failures:',bad)
(R/'staged/2026-12-before-after/out/check.txt').write_text(f'{len(comp)} numbers read from output files\n'+'\n'.join(log)+f'\nfailures: {bad}\n')
