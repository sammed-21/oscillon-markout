import json, sys, os, requests, statistics
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
RPC="https://rpc.mainnet.chain.robinhood.com"
W={ # weekend: (file, fri close yahoo, chart fri close, sunday-8pm-ET unix (first 15m candle start), fri 4pm ET unix)
 '2026-10-16':('data/sw1016.json',214.13,214.00,1792368000,1792180800),
 '2026-10-23':('data/sw1023.json',210.96,210.96,1792972800,1792785600),
 '2026-10-30':('data/sw1030.json',204.64,204.80,1793581200,1793390400),
 '2026-11-06':('data/sw1106.json',186.64,None,1794186000,1793998800),
 '2026-11-13':('data/sw1113.json',162.85,None,1794790800,1794603600)}
C={x['t']//1000:x for x in json.load(open('data/hl15m.json'))}
def ref(t):  # linear open->close inside the 15m candle containing t
    s=t-t%900; x=C[s]; o,c=float(x['o']),float(x['c']); return o+(c-o)*(t-s)/900
cache=json.load(open('data/blockts.json')) if os.path.exists('data/blockts.json') else {}
import time
def fetch(blks):
    for t in range(12):
        try:
            r=requests.post(RPC,json=[{"jsonrpc":"2.0","id":i,"method":"eth_getBlockByNumber","params":[hex(b),False]} for i,b in enumerate(blks)],timeout=120).json()
            return {str(blks[x['id']]):int(x['result']['timestamp'],16) for x in r}
        except Exception: time.sleep(1+t)
    raise RuntimeError('blockts')
out={}
for wk,(f,fri,fri_chart,t_end,t_fri) in W.items():
    if not os.path.exists(f): continue
    r=json.load(open(f))
    need=sorted({x['blk'] for x in r if str(x['blk']) not in cache})
    with ThreadPoolExecutor(2) as ex:
        for d in ex.map(fetch,[need[i:i+10] for i in range(0,len(need),10)]): cache.update(d)
    json.dump(cache,open('data/blockts.json','w'))
    P_end=float(C[t_end]['c'])
    at=inv=0; gaps=[]; per_addr=defaultdict(float); loss_n=0
    for x in r:
        t=cache[str(x['blk'])]; p=ref(t)
        a=x['dnvda']*p+x['dusdg']; at+=a; inv+=x['dnvda']*(P_end-p)
        gaps.append(abs((-x['dusdg']/x['dnvda'])/p-1)*1e4 if x['dnvda'] else 0)
        per_addr[x['recipient']]+=a
    nN=sum(x['dnvda'] for x in r); nU=sum(x['dusdg'] for x in r)
    losses=sorted((v for v in per_addr.values() if v<0))
    gross=sum(losses)
    out[wk]=dict(n=len(r),vol=sum(abs(x['dusdg']) for x in r),net_nvda=nN,net_usdg=nU,P_end=P_end,fri=fri,fri_chart=fri_chart,
        gap=P_end/fri-1,gap_chart=(P_end/fri_chart-1) if fri_chart else None,lp_net=nN*P_end+nU,at_trade=at,inventory=inv,
        med_gap_bp=statistics.median(gaps),gross_loss=gross,n_loss_addr=len(losses),
        top1=losses[0]/gross if losses else 0,top5=sum(losses[:5])/gross if losses else 0,top10=sum(losses[:10])/gross if losses else 0,
        first_ts=min(cache[str(x['blk'])] for x in r),last_ts=max(cache[str(x['blk'])] for x in r))
json.dump(out,open('results.json','w'),indent=1)
for k,v in out.items(): print(k,{a:(round(b,4) if isinstance(b,float) else b) for a,b in v.items()})
