import os as _os; _os.chdir(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'data'))
import json, sys, time, requests
from concurrent.futures import ThreadPoolExecutor
RPC="https://rpc.mainnet.chain.robinhood.com"
lo,hi,step=int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3])
bl=list(range(lo,hi+1,step))+[hi]
def fetch(blks):
    for t in range(12):
        try:
            r=requests.post(RPC,json=[{"jsonrpc":"2.0","id":i,"method":"eth_getBlockByNumber","params":[hex(b),False]} for i,b in enumerate(blks)],timeout=120).json()
            return {blks[x['id']]:int(x['result']['timestamp'],16) for x in r}
        except Exception: time.sleep(1+t)
    raise RuntimeError
out={}
with ThreadPoolExecutor(2) as ex:
    for d in ex.map(fetch,[bl[i:i+10] for i in range(0,len(bl),10)]): out.update(d)
json.dump(sorted(out.items()),open('anchors.json','w')); print(len(out))
