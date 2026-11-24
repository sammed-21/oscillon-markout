import os as _os; _os.chdir(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'data'))
import json,pickle,statistics,datetime as dt
from week import ref,H1,H15
S,ev=pickle.load(open('week.pkl','rb'))
u=lambda y,m,d,h=0,mi=0:int(dt.datetime(y,m,d,h,mi,tzinfo=dt.timezone.utc).timestamp())
def win(a,b): return [x for x in S if a<=x['t']<b]
def stats(lab,a,b,pend=None):
    w=win(a,b)
    if not w: print(lab,'no swaps'); return
    at=sum(x['dnvda']*x['p']+x['dusdg'] for x in w); vol=sum(abs(x['dusdg']) for x in w)
    gap=statistics.median(abs(x['px']/x['p']-1)*1e4 for x in w)
    inside=below=above=n1=0
    for x in w:
        s=int(x['t']-x['t']%60)
        if s in H1:
            n1+=1; lo,hi=float(H1[s]['l']),float(H1[s]['h'])
            if x['px']<lo*(1-0.0005): below+=1
            elif x['px']>hi*(1+0.0005): above+=1
            else: inside+=1
    d=dict(lab=lab,n=len(w),vol=vol,at=at,at_bp=at/vol*1e4,med_gap_bp=gap,netN=sum(x['dnvda'] for x in w),netU=sum(x['dusdg'] for x in w),inside=inside,below=below,above=above,n1m=n1)
    if pend: d['pend']=pend; d['lp_net']=d['netN']*pend+d['netU']; d['inv']=d['lp_net']-at
    print({k:(round(v,2) if isinstance(v,float) else v) for k,v in d.items()}); return d
R={}
R['week']=stats('week Nov16-now',u(2026,11,16),u(2026,11,25))
for day in range(16,24):
    R[f'day{day}']=stats(f'Nov{day} UTC',u(2026,11,day),u(2026,11,day+1))
pS=float(H15[u(2026,11,23,1)]['c']); print('Sun 8pm ET price',pS)
R['wkend']=stats('weekend Nov20',u(2026,11,20,21),u(2026,11,23,1),pS)
R['fri_session']=stats('Fri crash session',u(2026,11,20,14,30),u(2026,11,20,21))
R['jump']=stats('jump 13:55-14:15',u(2026,11,23,13,55),u(2026,11,23,14,15))
R['jump5']=stats('jump 13:55-14:00',u(2026,11,23,13,55),u(2026,11,23,14,0))
R['pre_news_mon']=stats('Mon 01:00-13:55',u(2026,11,23,1),u(2026,11,23,13,55))
json.dump(R,open('week_stats.json','w'),indent=1)
