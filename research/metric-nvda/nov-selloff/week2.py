import os as _os; _os.chdir(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'data'))
import json,pickle,statistics,datetime as dt
from week import ref, H15
S,ev=pickle.load(open('week.pkl','rb')); st=json.load(open('start.json'))
u=lambda y,m,d,h=0,mi=0:int(dt.datetime(y,m,d,h,mi,tzinfo=dt.timezone.utc).timestamp())
T0=u(2026,11,16); TEND=int(ev[-1][0])+1
N,U=st['N0'],st['U0']; P=ref(T0); hold=at=dep=0
series=[]; i=0; step=300
marks=[]
for t in list(range(T0,TEND,step))+[TEND]:
    while i<len(ev) and ev[i][0]<t:
        te,kind,dn,du,x=ev[i]; p=ref(te)
        hold+=N*(p-P); P=p
        if kind=='swap': at+=dn*p+du
        elif kind=='lp': dep+=dn*p+du
        N+=dn; U+=du; i+=1
    p=ref(t); hold+=N*(p-P); P=p
    series.append(dict(t=t,P=p,N=N,U=U,V=N*p+U,hold=hold,at=at,dep=dep))
json.dump(series,open('series.json','w'))
def at_t(t): return min(series,key=lambda s:abs(s['t']-t))
for lab,t in [('Mon16 00',T0),('Fri20 13:30 open',u(2026,11,20,14,30)),('Fri20 21:00 close',u(2026,11,20,21)),('Mon23 01:00 Sun8pm',u(2026,11,23,1)),('Mon23 13:55 news',u(2026,11,23,13,55)),('Mon23 14:15',u(2026,11,23,14,15)),('Mon23 21:00',u(2026,11,23,21)),('end',series[-1]['t'])]:
    s=at_t(t); print('%-20s P %.2f N %.0f U %.0f V %.0f | hold %+.0f at %+.0f dep %+.0f'%(lab,s['P'],s['N'],s['U'],s['V'],s['hold'],s['at'],s['dep']))
