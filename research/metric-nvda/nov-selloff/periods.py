import os as _os; _os.chdir(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'data'))
"""LP vs holding per period. LP = pool value change minus deposits/withdrawals (each valued at the 24/7 price when it happened).
HOLD = the tokens the pool held at the period start, plus deposits, with no swaps. LP - HOLD = pricing (at trade) + inventory (swap flows marked to period end)."""
import json,pickle,datetime as dt
from week import ref
S,ev=pickle.load(open('week.pkl','rb')); st=json.load(open('start.json'))
u=lambda y,m,d,h=0,mi=0:int(dt.datetime(y,m,d,h,mi,tzinfo=dt.timezone.utc).timestamp())
def period(a,b):
    N,U=st['N0'],st['U0']
    for e in ev:
        if e[0]<a: N+=e[2]; U+=e[3]
    Pa,Pb=ref(a),ref(b); Va=N*Pa+U; at=inv=dep=0; Nh,Uh=N,U
    for te,k,dn,du,x in ev:
        if not(a<=te<b): continue
        p=ref(te)
        if k=='swap': at+=dn*p+du; inv+=dn*(Pb-p)
        else: dep+=dn*p+du; Nh+=dn; Uh+=du
        N+=dn; U+=du
    lp=N*Pb+U-Va-dep; hodl=Nh*Pb+Uh-Va-dep
    return dict(Pa=Pa,Pb=Pb,Va=Va,lp=lp,hodl=hodl,diff=lp-hodl,at=at,inv=inv,dep=dep,lp_pct=lp/Va*100,hodl_pct=hodl/Va*100,
                net_swap_nvda=sum(x['dnvda'] for x in S if a<=x['t']<b))
end=int(ev[-1][0])
P={'slide':(u(2026,11,16),u(2026,11,20,21)),'weekend':(u(2026,11,20,21),u(2026,11,23,1)),'jump':(u(2026,11,23,1),end),'week':(u(2026,11,16),end),
   'pre_news_mon':(u(2026,11,23,1),u(2026,11,23,13,56))}
out={k:period(*v) for k,v in P.items()}
json.dump(out,open('periods.json','w'),indent=1)
for k,r in out.items(): print('%-13s LP %+8.0f (%+.2f%%)  HOLD %+8.0f (%+.2f%%)  LP-HOLD %+7.0f = pricing %+6.0f + inventory %+7.0f  net swap NVDA %+.1f'%(k,r['lp'],r['lp_pct'],r['hodl'],r['hodl_pct'],r['diff'],r['at'],r['inv'],r['net_swap_nvda']))
