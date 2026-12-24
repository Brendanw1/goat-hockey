import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from values import *
O=R/'docs/research/2026-12-report/figures'; N,TEAL,OR,G='#1F3A5F','#2A7F8E','#C8602B','#8A939C'
plt.rcParams.update({'font.family':'Arial','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#8A939C','savefig.dpi':220})
# 1 pipeline
f,a=plt.subplots(figsize=(6.5,3.5)); a.set_xlim(0,100); a.set_ylim(0,60); a.axis('off')
def box(x,y,w,h,t,c,fc='white',tc='black'): a.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.4,rounding_size=1.2',lw=1.2,ec=c,fc=fc)); a.text(x+w/2,y+h/2,t,ha='center',va='center',fontsize=8.6,color=tc,linespacing=1.25)
arr=lambda x0,y0,x1,y1:a.annotate('',(x1,y1),(x0,y0),arrowprops=dict(arrowstyle='-|>',color=G,lw=1.2,shrinkA=0,shrinkB=0))
for x,t in ((12.5,'Public data'),(50,'What was built'),(87.5,'What it feeds')): a.text(x,58,t,ha='center',fontsize=9.5,fontweight='bold',color=N)
for y,t in ((42,'Shift charts and\nplay-by-play,\n16 seasons'),(23,'Hand-tagged games\n(Big Data Cup, 10)'),(4,'Goal tracking,\n3 seasons')): box(1,y,23,11,t,TEAL)
for y,t in ((46,'Stint ratings\n(teammates, opponents,\ngoalie, score, zone)'),(31,'Six shooting-style traits,\nroad games only'),(16,'Tests of hidden\nzone entries'),(2,'Goal-clip reader:\nhow the puck got in')): box(36,y,28,9.5,t,N)
for y,t in ((46,'Player ratings;\nteam terms'),(31,'Team and coach\nstyle pages'),(16,'Not published\n(failed)'),(2,'Rush goals only;\nnot a team trait')): box(76,y,23,9.5,t,OR if y in (16,2) else TEAL)
for p in ((25,48.5,35,50.7),(25,46,35,36.5),(25,43,35,22.5),(25,28,35,20),(25,25,35,8.5),(25,8,35,6.5),(65,50.7,75,50.7),(65,35.7,75,35.7),(65,20.7,75,20.7),(65,6.7,75,6.7)): arr(*p)
f.savefig(O/'fig1-pipeline.png',bbox_inches='tight',facecolor='white'); plt.close()
# 2 ratings and team term
f,(a,b)=plt.subplots(1,2,figsize=(6.5,3.0)); X=np.arange(4); lab=['2010-13','2013-16','2016-19','2019-22']
a.bar(X-.19,oldD,.36,color=G,label='Previous design'); a.bar(X+.19,newD,.36,color=N,label='Stint design')
for x,v in zip(X-.19,oldD): a.text(x,v+.012,f'{v:.2f}',ha='center',fontsize=8,bbox=dict(fc='white',ec='none',pad=.4))
for x,v in zip(X+.19,newD): a.text(x,v+.012,f'{v:.2f}',ha='center',fontsize=8,bbox=dict(fc='white',ec='none',pad=.4))
a.set_title('A. Defensemen, defensive rating:\nagreement between halves (r)',fontsize=9.5,loc='left'); a.set_ylim(0,.75)
b.bar(X-.19,ra,.36,color=G,label='Rating alone'); b.bar(X+.19,rb,.36,color=TEAL,label="Rating + new team's term")
for x,v in zip(X-.19,ra): b.text(x,v+.012,f'{v:.2f}',ha='center',fontsize=8,bbox=dict(fc='white',ec='none',pad=.4))
for x,v in zip(X+.19,rb): b.text(x,v+.012,f'{v:.2f}',ha='center',fontsize=8,bbox=dict(fc='white',ec='none',pad=.4))
b.set_title('B. Traded players: correlation with\nnext-season on-ice results (r)',fontsize=9.5,loc='left'); b.set_ylim(0,.75)
for q in (a,b): q.set_xticks(X,lab,fontsize=8.5); q.legend(frameon=False,fontsize=8,loc='upper left'); q.tick_params(length=0)
f.tight_layout(w_pad=2); f.savefig(O/'fig2-ratings.png',facecolor='white'); plt.close()
# 3 traits
nm=dict(slot='Slot share',point='Point share',wide='Wide-angle share',tip='Tip share',slap='Slap-shot share',dman='Defensemen share',rebound='Rebound share',rush='Rush share (event log)',faceoff='After faceoff',forecheck='After forecheck',pace='Attempts per 60')
v=pd.Series(vals_fp).sort_values(); f,a=plt.subplots(figsize=(6.5,4.6)); keep=set(fp['F1']['kept'])
a.barh(range(len(v)),v,color=[N if k in keep else '#C3CAD1' for k in v.index],height=.68); a.axvline(.40,color=OR,lw=1.3,ls='--'); a.text(.405,.2,'kept at 0.40 or more',color=OR,fontsize=8.5,va='center')
a.set_yticks(range(len(v)),[nm[k.split('_')[1]]+(', for' if k[:3]=='for' else ', against') for k in v.index],fontsize=8.5); a.tick_params(axis='y',length=0); a.set_xlim(0,.75)
for i,x in enumerate(v): a.text(x+.008,i,f'{x:.2f}',va='center',fontsize=8,bbox=dict(fc='white',ec='none',pad=.6))
a.set_xlabel('Correlation between odd and even road games in the same season (r)'); f.tight_layout(); f.savefig(O/'fig3-traits.png',facecolor='white'); plt.close()
# 4 goal tracking
D=pd.read_parquet(S/'2026-12-goal-tracking/out/goal_entries.parquet'); q=D[D.usable&D.fives&(D.gtype==2)&(D.period<=3)].copy(); gm=pd.concat([D[['season','game','date']].assign(team=D.team),D[['season','game','date']].assign(team=D.opp)]).drop_duplicates(['game','team']).sort_values(['date','game']); gm['odd']=gm.groupby(['season','team']).cumcount()%2
h=q.merge(gm[['game','team','odd']],on=['game','team']).groupby(['season','team','odd']).rush6.mean().unstack(); assert abs(h.corr().iloc[0,1]-go['G6']['r'])<1e-9
f,(a,b)=plt.subplots(1,2,figsize=(6.5,3.1)); L=go['G4']['limits']; k=list(L); a.plot([int(i) for i in k],[100*L[i] for i in k],'-o',color=N,ms=4.5)
for i in k: a.text(int(i),100*L[i]+1.3,f'{100*L[i]:.0f}%',ha='center',fontsize=8,bbox=dict(fc='white',ec='none',pad=.4))
a.axvline(6,color=OR,ls='--',lw=1.2); a.text(6.1,22.5,'registered limit',color=OR,fontsize=8.5); a.set_ylim(20,50); a.set_xlabel('Seconds allowed from entry to shot'); a.set_title('A. Share of five-on-five goals\ncounted as rushes (%)',fontsize=9.5,loc='left')
b.scatter(100*h[0],100*h[1],s=16,color=TEAL,alpha=.75,lw=0); b.plot([15,60],[15,60],color=G,lw=1,ls=':'); b.set_xlim(15,60); b.set_ylim(15,60); b.set_xlabel('Odd games (%)'); b.set_ylabel('Even games (%)'); b.set_title(f'B. Team rush share, half against\nhalf of a season (r = {go["G6"]["r"]:.2f})',fontsize=9.5,loc='left')
f.tight_layout(w_pad=2); f.savefig(O/'fig4-goals.png',facecolor='white')
