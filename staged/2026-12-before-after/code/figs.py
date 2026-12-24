import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import numpy as np
from values import *
F=O/'figures'; F.mkdir(parents=True,exist_ok=True); N,T,OR,G='#1F3A5F','#2A7F8E','#C8602B','#8A939C'
plt.rcParams.update({'font.family':'Arial','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':G,'savefig.dpi':220})
# 1 what the old rate divided by
P=['Jack Eichel','Seth Jarvis','Lane Hutson','Nathan MacKinnon','Connor McDavid','Matt Boldy','Auston Matthews','Alex Turcotte'][::-1]
f,a=plt.subplots(figsize=(6.5,3.9)); a.spines['left'].set_visible(False)
for i,p in enumerate(P):
    r=who(p); e,s,o=r.eq_s,r.all_s-r.eq_s,r.playoff_min; a.barh(i,e,color=N,height=.62); a.barh(i,s,left=e,color='#E0A458',height=.62); a.barh(i,o,left=e+s,color=OR,height=.62)
    a.text(e+s+o+25,i,f'{PN[r.pos][:-1] if r.pos!="D" else "Defenseman"}: {int(r.p_site)} to {int(r.p_new)}',va='center',fontsize=8.5)
a.set_yticks(range(len(P)),P); a.tick_params(axis='y',length=0); a.set_xlim(0,2750); a.set_xlabel('Minutes in the old rate, 2025-26')
for c,l in ((N,'Even strength (belongs)'),('#E0A458','Power play and penalty kill'),(OR,'Playoffs')): a.bar(0,0,color=c,label=l)
a.legend(frameon=False,ncol=3,fontsize=8.5,loc='lower center',bbox_to_anchor=(.45,1.0)); f.tight_layout(); f.savefig(F/'fig1-minutes.png',facecolor='white'); plt.close()
# 2 moves by position
t=t25.copy(); t['x']=100*(1-t.eq_s/(t.all_s+t.playoff_min)); f,ax=plt.subplots(2,2,figsize=(6.5,5.2))
for a,(p,l) in zip(ax.flat,PN.items()):
    q=t[t.pos==p]; y=q.age<25; a.axhline(0,color=G,lw=.8); a.scatter(q.x[~y],q.move[~y],s=13,color='#9DB2C6',lw=0,label='25 and over'); a.scatter(q.x[y],q.move[y],s=17,color=OR,lw=0,label='Under 25'); a.set_title(f'{l} ({len(q)})',loc='left',fontsize=10); a.set_xlim(0,60)
for a in ax[1]: a.set_xlabel('Minutes that did not belong (%)')
for a in ax[:,0]: a.set_ylabel('Places gained')
ax[0,0].legend(frameon=False,fontsize=8.5,loc='upper left',handletextpad=.1); f.tight_layout(); f.savefig(F/'fig2-moves.png',facecolor='white'); plt.close()
# 3 forecasts
K=[('ALL','All skaters'),('C','Centers'),('L','Left wings'),('R','Right wings'),('D','Defensemen'),('U25','Under 25')]; W=sb['forward']; x=np.arange(6); f,a=plt.subplots(figsize=(6.5,3.0))
for d,c,k,l in ((-.19,'#B4BEC8','site','Old rate'),(.19,N,'new','Corrected rate')):
    v=[W[q][k] for q,_ in K]; a.bar(x+d,v,.36,color=c,label=l)
    for i,z in enumerate(v): a.text(i+d,z+.012,f'{z:.2f}',ha='center',fontsize=8.5)
a.set_xticks(x,[f'{l}\n({W[q]["n"]})' for q,l in K],fontsize=9); a.tick_params(axis='x',length=0); a.set_ylim(0,.95); a.set_ylabel('Correlation (r)'); a.legend(frameon=False,fontsize=8.5,ncol=2,loc='upper center'); f.tight_layout(); f.savefig(F/'fig3-forecast.png',facecolor='white'); plt.close()
# 4 under 25, one season to the next
j=t25.merge(t26[['nhl_pid','mid']].rename(columns={'mid':'nx'}),on='nhl_pid'); j=j[(j.age<25)&(j.pos!='D')]; f,a=plt.subplots(figsize=(6.5,4.3)); a.plot([.3,1.35],[.3,1.35],color=G,ls=':',lw=1); a.scatter(j.mid,j.nx,s=20,color=T,alpha=.75,lw=0)
L={'Mason McTavish':(6,2),'Gabe Perreault':(-6,5),'Dalibor Dvorsky':(-5,8),'Dylan Guenther':(6,-8),'Seth Jarvis':(-2,7),'Jackson Blake':(6,2),'Cutter Gauthier':(6,2),'Mackie Samoskevich':(6,-7),'Logan Stankoven':(-6,5)}
for n,(dx,dy) in L.items():
    q=j[j.name==n]
    if len(q): a.annotate(n,(q.mid.iloc[0],q.nx.iloc[0]),(dx,dy),textcoords='offset points',fontsize=8.5,ha='left' if dx>0 else 'center' if n in('Seth Jarvis','Dalibor Dvorsky') else 'right')
a.set_xlabel('2025-26 expected goals per 60'); a.set_ylabel('2026-27 so far'); a.set_xlim(.3,1.42); f.tight_layout(); f.savefig(F/'fig4-under25.png',facecolor='white')
