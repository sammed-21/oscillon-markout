import os as _os; _os.chdir(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'data'))
import json,pickle,datetime as dt,sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, matplotlib.dates as md
from week import H1,H5
OUT=sys.argv[1]
S,ev=pickle.load(open('week.pkl','rb')); ser=json.load(open('series.json'))
SURF,INK,INK2,MUTED,GRID,AXIS,BLUE,GOOD,BAD='#fcfcfb','#0b0b0b','#52514e','#898781','#e1e0d9','#c3c2b7','#2a78d6','#0ca30c','#d03b3b'
plt.rcParams.update({'font.size':13,'axes.edgecolor':AXIS,'axes.labelcolor':INK2,'xtick.color':INK2,'ytick.color':INK2,'axes.facecolor':SURF,'figure.facecolor':SURF,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.color':GRID,'grid.linewidth':0.8,'axes.axisbelow':True})
U=lambda d,h=0,mi=0,s=0:dt.datetime(2026,11,d,h,mi,s)
toD=lambda t:dt.datetime.utcfromtimestamp(t)
def head(fig,title,sub):
    fig.text(0.04,0.955,title,fontsize=20,fontweight='bold',color=INK,va='top')
    fig.text(0.04,0.895,sub,fontsize=13.5,color=INK2,va='top')
def foot(fig,txt): fig.text(0.04,0.02,txt,fontsize=10.5,color=MUTED)
SRC='Data: Robinhood Chain swap events, Metric pool 0xbc64…eedc; Hyperliquid xyz:NVDA candles. Times UTC.'
# ---- Chart 1: the week
fig=plt.figure(figsize=(16,9)); g=fig.add_gridspec(2,1,height_ratios=[2.2,1],hspace=0.12,left=0.07,right=0.97,top=0.83,bottom=0.09)
a1=fig.add_subplot(g[0]); a2=fig.add_subplot(g[1],sharex=a1)
pts=sorted((k,float(v['c'])) for k,v in H5.items() if k>=int(U(16).replace(tzinfo=dt.timezone.utc).timestamp()))
a1.plot([toD(k) for k,_ in pts],[p for _,p in pts],color=INK2,lw=1.6,label='24/7 NVDA price (Hyperliquid perp)')
a1.scatter([toD(x['t']) for x in S],[x['px'] for x in S],s=6,color=BLUE,alpha=0.35,lw=0,label='Metric pool trades')
for a in (a1,a2): a.axvspan(U(20,21),U(23,1),color='#efeee9',zorder=0)
a1.text(U(21,23),167,'Weekend\n(Nasdaq shut)',ha='center',color=INK2,fontsize=12)
a1.annotate('Fri Nov 20: NVDA −14%\non the day',xy=(U(20,20),128),xytext=(U(18,20),131),color=INK,fontsize=12,arrowprops=dict(arrowstyle='-',color=MUTED))
a1.annotate('Mon Nov 23, 13:55 UTC:\n+17% in 5 minutes',xy=(U(23,13,56),150),xytext=(U(21,12),153),color=INK,fontsize=12,arrowprops=dict(arrowstyle='-',color=MUTED))
a1.set_ylabel('\\$ per NVDA'); a1.legend(loc='lower left',frameon=False,markerscale=3)
plt.setp(a1.get_xticklabels(),visible=False)
a2.plot([toD(s['t']) for s in ser],[s['N'] for s in ser],color=BLUE,lw=2)
a2.set_ylabel('NVDA the pool holds'); a2.set_ylim(0,None)
a2.xaxis.set_major_formatter(md.DateFormatter('%a %d'))
head(fig,"Metric's NVDA pool through NVDA's worst week",'Pool trades (blue dots) stayed on the 24/7 price as NVDA fell 24%, then gained 31% on Monday. Bottom: the NVDA the pool held.')
foot(fig,SRC+' Grey band: Fri 4 pm to Sun 8 pm ET.'); fig.savefig(f'{OUT}/1_week.png',dpi=110); plt.close(fig)
# ---- Cover: 5:2, no small text near the edges, so X's crop can't cut anything
fig=plt.figure(figsize=(15,6)); ax=fig.add_axes([0.06,0.1,0.88,0.8])
ax.plot([toD(k) for k,_ in pts],[p for _,p in pts],color=INK2,lw=2)
ax.scatter([toD(x['t']) for x in S],[x['px'] for x in S],s=8,color=BLUE,alpha=0.35,lw=0)
ax.axvspan(U(20,21),U(23,1),color='#efeee9',zorder=0)
ax.set_ylim(118,186)
ax.text(U(17,18),136,'NVDA −24%\nin five sessions',ha='center',va='center',fontsize=24,fontweight='bold',color=INK)
ax.annotate('+17% in 5 minutes',xy=(U(23,13,57),160),xytext=(U(23,6),176),ha='right',va='center',fontsize=24,fontweight='bold',color=INK,arrowprops=dict(arrowstyle='-',color=MUTED,lw=1.5))
ax.text(U(21,23),148,'Weekend',ha='center',fontsize=15,color=INK2)
ax.set_xticks([]); ax.set_yticks([]); ax.grid(False)
for s_ in ax.spines.values(): s_.set_visible(False)
fig.savefig(f'{OUT}/cover.png',dpi=100); plt.close(fig)
# ---- Chart 2: the news minute
fig,a=plt.subplots(figsize=(16,9)); fig.subplots_adjust(left=0.07,right=0.97,top=0.83,bottom=0.09)
lo,hi=U(23,13,30),U(23,16,30)
pts=sorted((k,float(v['c'])) for k,v in H1.items() if lo<=toD(k)<=hi)
a.plot([toD(k) for k,_ in pts],[p for _,p in pts],color=INK2,lw=1.8,label='24/7 NVDA price, 1-minute')
w=[x for x in S if lo<=toD(x['t'])<=hi]
a.scatter([toD(x['t']) for x in w],[x['px'] for x in w],s=[max(25,abs(x['dusdg'])/150) for x in w],color=BLUE,alpha=0.8,lw=0,label='Metric pool trades (size = \\$)')
a.axvspan(U(23,13,55,46),U(23,15,29,33),color='#efeee9',zorder=0)
a.text(U(23,14,42),141,'No swaps on the pool\nfor 94 minutes',ha='center',color=INK,fontsize=14,fontweight='bold')
a.annotate('13:55:46  one buyer takes\n709.5 NVDA for \\$99,000 at \\$139.53',xy=(U(23,13,55,46),139.53),xytext=(U(23,13,33),150),color=INK,fontsize=12.5,arrowprops=dict(arrowstyle='-',color=MUTED))
a.annotate('15:29:33  same buyer, 582 NVDA\nfor \\$99,000 at \\$170.10',xy=(U(23,15,29,33),170.1),xytext=(U(23,15,45),172.5),color=INK,fontsize=12.5,arrowprops=dict(arrowstyle='-',color=MUTED))
a.axvline(U(23,14,30),color=AXIS,lw=1,ls='--'); a.text(U(23,14,31),0.03,'Nasdaq opens 14:30',color=INK2,fontsize=11,transform=a.get_xaxis_transform())
a.set_ylabel('\\$ per NVDA'); a.legend(loc='lower right',frameon=False); a.xaxis.set_major_formatter(md.DateFormatter('%H:%M'))
head(fig,'The jump minute: one \\$99k fill, then the pool went quiet','Monday Nov 23. NVDA jumped from \\$136 to \\$159 in five minutes. The pool filled one trade inside that minute\'s range, then nothing until 15:29.')
foot(fig,SRC); fig.savefig(f'{OUT}/2_jump_minute.png',dpi=110); plt.close(fig)
# ---- Chart 3: daily pricing edge
R=json.load(open('week_stats.json'))
days=[(f'Nov {d}',R[f'day{d}']['at']) for d in range(16,24)]
fig,a=plt.subplots(figsize=(16,9)); fig.subplots_adjust(left=0.07,right=0.97,top=0.80,bottom=0.12)
xs=range(len(days)); vals=[v for _,v in days]
a.bar(xs,vals,width=0.6,color=[GOOD if v>=0 else BAD for v in vals],alpha=0.75)
for x,v in zip(xs,vals): a.text(x,v+(60 if v>=0 else -60),f"{'+' if v>=0 else '−'}\\${abs(v):,.0f}",ha='center',va='bottom' if v>=0 else 'top',fontsize=13,fontweight='bold',color=INK)
a.axhline(0,color=AXIS,lw=1.2); a.set_xticks(list(xs)); a.set_xticklabels([d for d,_ in days]); a.set_ylabel('\\$ LPs earned vs the 24/7 price'); a.grid(axis='x',visible=False)
a.set_ylim(-2300,2300)
a.text(6.62,-1250,'one \\$99k trade at the\nnews minute: −\\$1,915',ha='right',fontsize=11.5,color=INK2)
head(fig,'Trade by trade, the pool priced at or better than the market on 7 of 8 days','Each swap valued at the 24/7 price at that moment, summed by day. Green: LPs gained. Red: LPs gave up. Week: +\\$5,869 on \\$9.3M (6.3 bp).')
foot(fig,SRC+' Before Nov 20 18:06 the price is 5-minute, after it 1-minute, so daily figures are approximate.'); fig.savefig(f'{OUT}/3_daily_pricing.png',dpi=110); plt.close(fig)
# ---- Chart 4: six weekends
W=[('Oct 16',1315.52,214.13,216.42),('Oct 23',1511.20,210.96,212.60),('Oct 30',897.05,204.64,206.85),('Nov 6',942.58,186.64,178.80),('Nov 13',4886.02,162.85,162.51),('Nov 20',8498.81,125.53,133.17)]
fig,a=plt.subplots(figsize=(16,9)); fig.subplots_adjust(left=0.07,right=0.97,top=0.80,bottom=0.15)
xs=range(len(W)); a.bar(xs,[w[1] for w in W],width=0.6,color=[BLUE if w[0]=='Nov 20' else '#c3c2b7' for w in W])
for x,w in zip(xs,W):
    a.text(x,w[1]+120,f'+\\${w[1]:,.0f}',ha='center',fontsize=14,fontweight='bold',color=INK)
    g_=(w[3]/w[2]-1)*100; a.text(x,-900,f'NVDA {g_:+.1f}%'.replace('-','−'),ha='center',fontsize=12,color=INK2)
a.axhline(0,color=AXIS,lw=1.2); a.set_xticks(list(xs)); a.set_xticklabels([w[0] for w in W]); a.set_ylabel('LP trading result, \\$'); a.grid(axis='x',visible=False); a.set_ylim(-1300,9800)
a.set_yticks([0,2000,4000,6000,8000])
head(fig,'Six weekends, six positive trading results: +\\$18,051 on \\$25.9M','Metric NVDA/USDG swaps, Fri 4 pm to Sun 8 pm ET, marked at the Sunday 8 pm 24/7 price. Under each bar: NVDA, Fri close to Sun 8 pm.')
foot(fig,'Data: Robinhood Chain swap events; Hyperliquid xyz:NVDA 15-minute close at Sun 8 pm ET; Nasdaq Friday close. Before Metric\'s and the curator\'s fee share.'); fig.savefig(f'{OUT}/4_six_weekends.png',dpi=110); plt.close(fig)
PR=json.load(open('periods.json'))
mv=lambda k:f"NVDA {(PR[k]['Pb']/PR[k]['Pa']-1)*100:+.0f}%".replace('-','−')
dd=lambda k:f"LPs vs hold: {'+' if PR[k]['diff']>=0 else '−'}\\${abs(PR[k]['diff'])/1e3:.1f}k"
LB={'slide':'Slide\nMon 16 to Fri close','weekend':'Weekend\nFri close to Sun 8 pm','jump':'Jump\nSun 8 pm to Tue','week':'Whole week\nMon 16 to Tue 24'}
P=[(f"{LB[k]}\n({mv(k)})\n{dd(k)}",PR[k]['lp_pct'],PR[k]['hodl_pct']) for k in ('slide','weekend','jump','week')]
fig,a=plt.subplots(figsize=(16,9)); fig.subplots_adjust(left=0.07,right=0.97,top=0.80,bottom=0.21)
import numpy as np
xs=np.arange(len(P)); bw=0.34
a.bar(xs-bw/2,[p[1] for p in P],bw,color=BLUE,label='LPs in the pool')
a.bar(xs+bw/2,[p[2] for p in P],bw,color='#c3c2b7',label='Holding the same tokens')
for x,p in zip(xs,P):
    for dx,v in ((-bw/2,p[1]),(bw/2,p[2])):
        a.text(x+dx,v+(0.6 if v>=0 else -0.6),f'{v:+.1f}%'.replace('-','−'),ha='center',va='bottom' if v>=0 else 'top',fontsize=13,fontweight='bold',color=INK)
a.axhline(0,color=AXIS,lw=1.2); a.set_xticks(xs); a.set_xticklabels([p[0] for p in P]); a.grid(axis='x',visible=False)
a.set_ylabel('Return over the period'); a.set_ylim(-32,17); a.legend(loc='lower right',frameon=False)
a.axvspan(2.5,3.5,color='#efeee9',zorder=0)
head(fig,'LPs beat holding in the slide, then gave it back on the jump','Metric NVDA/USDG LPs vs holding the tokens the pool held at the start of each period. Marked to the 24/7 price; deposits and withdrawals excluded.')
foot(fig,'Data: Robinhood Chain, Metric pool 0xbc64…eedc; Hyperliquid xyz:NVDA. Times UTC. % of pool value at period start; fees collected for Metric and the curator count against LPs.'); fig.savefig(f'{OUT}/0_lp_vs_hold.png',dpi=110); plt.close(fig)
print('ok')
