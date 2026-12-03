import os as _os; _os.chdir(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'data'))
import json, bisect, statistics, datetime as dt
from collections import defaultdict
A=json.load(open('anchors.json')); AB=[a for a,_ in A]; AT=[t for _,t in A]
def bts(b):
    i=bisect.bisect_right(AB,b)-1
    if i>=len(AB)-1: return AT[-1]
    b0,b1,t0,t1=AB[i],AB[i+1],AT[i],AT[i+1]; return t0+(t1-t0)*(b-b0)/(b1-b0)
H1={x['t']//1000:x for x in json.load(open('hl_1m.json'))}; H5={x['t']//1000:x for x in json.load(open('hl_5m.json'))}
H15={x['t']//1000:x for x in json.load(open('hl_15m.json'))}
def ref(t):
    for H,w in ((H1,60),(H5,300)):
        s=int(t-t%w)
        if s in H: o,c=float(H[s]['o']),float(H[s]['c']); return o+(c-o)*(t-s)/w
    raise KeyError(t)
S=sorted(json.load(open('swaps.json')),key=lambda x:(x['blk'],x['li']))
for x in S: x['t']=bts(x['blk']); x['p']=ref(x['t']); x['px']=-x['dusdg']/x['dnvda']
TR=json.load(open('transfers.json'))
swap_tx={x['tx'] for x in S}
# reconcile swap transfers with swap events
tn=sum((r['amt'] if r['side']=='in' else -r['amt']) for r in TR['rows'] if r['tok']=='NVDA' and r['tx'] in swap_tx)
print('swap NVDA via events %.4f via transfers %.4f'%(sum(x['dnvda'] for x in S),tn))
sweep_tx={x['tx'] for x in json.load(open('sweeps.json'))}  # daily sweep to two outside addresses: value leaving LPs, not an LP withdrawal
nonswap=[r for r in TR['rows'] if r['tx'] not in swap_tx]
for r in nonswap: r['t']=bts(r['blk'])
# balance path: start balance = end bal - all net flows
netN=sum((r['amt'] if r['side']=='in' else -r['amt']) for r in TR['rows'] if r['tok']=='NVDA')
netU=sum((r['amt'] if r['side']=='in' else -r['amt']) for r in TR['rows'] if r['tok']=='USDG')
N0=TR['bal_at_end']['NVDA']-netN; U0=TR['bal_at_end']['USDG']-netU
print('start balance Nov16 00:00: NVDA %.2f USDG %.2f'%(N0,U0))
ev=[(x['t'],'swap',x['dnvda'],x['dusdg'],x) for x in S]+[(r['t'],'sweep' if r['tx'] in sweep_tx else 'lp',(r['amt'] if r['side']=='in' else -r['amt']) if r['tok']=='NVDA' else 0,(r['amt'] if r['side']=='in' else -r['amt']) if r['tok']=='USDG' else 0,r) for r in nonswap]
ev.sort(key=lambda e:e[0])
print('non-swap transfers',len(nonswap),'net NVDA %.2f net USDG %.2f'%(sum(e[2] for e in ev if e[1]=='lp'),sum(e[3] for e in ev if e[1]=='lp')),'| sweep transfers',sum(e[1]=='sweep' for e in ev))
for r in sorted(nonswap,key=lambda r:-r['amt']*(150 if r['tok']=='NVDA' else 1))[:12]:
    print('  ',dt.datetime.utcfromtimestamp(r['t']).strftime('%a %m-%d %H:%M'),r['tok'],r['side'],round(r['amt'],2),r['other'][:10])
json.dump(dict(N0=N0,U0=U0),open('start.json','w'))
import pickle; pickle.dump((S,ev),open('week.pkl','wb'))
