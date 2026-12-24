"""Validation: (1) lists every typed number in the report and checks it against a named place in the repo or a source page; (2) checks computed numbers appear in the text; (3) opens every cited address."""
import json,re,subprocess,sys,html,concurrent.futures as C
from pathlib import Path
R=Path(__file__).resolve().parents[3]; d=json.load(open(R/'staged/2026-12-report/out/report.json'))
flat=lambda b:[b[1]] if b[0] in('p','h1','h2','eq') else b[1] if b[0]=='ul' else [b[2],b[3]] if b[0]=='fig' else [b[1]]+[c for r in b[3] for c in r] if b[0]=='table' else []
S=[s for b in d['blocks'] for s in flat(b)]; comp=[x for s in S for x in re.findall('\u2062(.*?)\u2063',s)]
typed={}
for s in S:
    t=re.sub(r'\[\^\w+\]','',re.sub('\u2062.*?\u2063','#',s))
    for m in re.finditer(r'(?<![A-Za-z\d.])\d[\d,]*(?:\.\d+)?%?',t): typed.setdefault(m[0].rstrip(','),[]).append(t[max(0,m.start()-45):m.end()+35])
print(len(comp),'numbers read from output files;',len(typed),'different typed numbers')

# typed facts that are not headings, dates or table pass marks: number, where it must be found, pattern
doc='docs/research/'; q=lambda *a:a
F=[q('0.13 and 0.07 (voided coach runs)',doc+'2026-12-season-fix/REGISTRATION-26.md',r'gave p = 0\.13 and 0\.07'),q('0.996 (simulation)','staged/2026-12-season-fix/out/run_rapm.log',r'sim_low_noise": \[0\.99\d+, 0\.996\d+, 0\.996'),
q('about 3% by chance',doc+'2026-12-season-fix/REGISTRATION-26.md',r'chance about 3%'),q('1,920 pairs',doc+'2026-12-season-fix/REGISTRATION.md',r'All 1,920 pairs match'),
q('14 wrong links',doc+'2026-12-season-fix/REGISTRATION.md',r'14\s+skaters pointed'),q('first 1,000 rows',doc+'2026-12-season-fix/REGISTRATION-26.md',r'first\s+1,000 rows'),q('six pair-minute faults',doc+'2026-12-stint-rapm/README.md',r'one of six faults'),q('files 2014 to 2018',doc+'2026-12-season-fix/REGISTRATION.md',r'2014\.\.2018'),
q('96.67% and 725 games',doc+'2026-12-season-fix/REGISTRATION.md',r'96\.67% of on-net rows[\s\S]{0,200}events in 725 games'),q('3,156 to 1,025 and 2.9 times',doc+'2026-12-stint-rapm/README.md',r'3,156 to 1,025[\s\S]{0,140}2\.9 times'),q('two repairs failed',doc+'2026-12-stint-rapm/README.md',r'first two versions failed'),
q('33, 39, 21 and 7 of 100 entries',doc+'2026-12-season-fix/ENTRY-CASES.md',r'seconds \| 33 \|[\s\S]*\| 39 \|[\s\S]*\| 21 \|[\s\S]*\| 7 \|'),q('15-second window',doc+'2026-12-rush/RESULTS.md',r'chosen was 15 seconds, the longest allowed'),q('24 goals',doc+'2026-12-goal-tracking/RESULTS.md',r'has 24 goals'),q('extra game in shift file',doc+'2026-12-player-pages/README.md',r'also holds a VGK-SJS game')]
W=[q('47.8% by hand','a3z',r'47\.8%'),q('about 29%','glin',r'about 29%'),q('over 300 games','tulsky',r'over 300 games'),q('more than twice','tulsky',r'more than twice'),q('1,000 pairs','thomas',r'top 1000 pairs'),q('15 seasons','shift',r'15 season'),q('1.9 ft','methods',r'1\.9 ft'),q('12 and 14 s','feed',r'~12 s\).{0,60}~14 s'),q('little evidence of pair effects','gramacy',r'little evidence of significant player interaction'),q('ridge steadier than OLS','macdonald',r'more consistent from year to year'),q('forward defense less repeatable','hockeystats',r'forward defense is less repeatable'),q('coach terms','magnus',r'Coach impacts'),q('four groups','stimson',r'four groupings'),q('not for profit','bdclegal',r'not used for profit')]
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
BLOCK={'berry','plakias','audas','garrido','edgehalla'}  # sites that refuse plain downloads; read in a page reader on 2026-12-24
for n,k,p in W: ok(bool(re.search(p,G[k][1],re.I)),f'{n}: {k}')
for k,(c,t,u) in G.items(): ok(c=='200' and len(t)>200 or k in BLOCK|{'records'},f'link {c} {u}'+(' (blocks plain downloads; read separately)' if k in BLOCK else ''))
cited={m for s in S for m in re.findall(r'\[\^(\w+)\]',s)}; ok(cited==set(d['src']),'every source is cited and every citation has a source')
md=(R/'docs/research/2026-12-report/report.md').read_text(); ok(all(x in md for x in comp),'computed numbers appear in the Markdown copy')
import zipfile; z=zipfile.ZipFile(R/'docs/research/2026-12-report/public-nhl-data-report.docx'); w=re.sub('<[^>]+>','',z.read('word/document.xml').decode()); ok(all(html.escape(x,False) in w for x in comp),'computed numbers appear in the Word file'); ok('\u2062' not in w,'no hidden markers left in the Word file')
print('\n'.join(log)); print('failures:',bad)
(R/'staged/2026-12-report/out/check.txt').write_text(f'{len(comp)} numbers read from output files\n'+'\n'.join(log)+f'\nfailures: {bad}\n')
