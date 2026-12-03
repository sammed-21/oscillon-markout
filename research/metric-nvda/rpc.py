import requests, time, json
RPC="https://rpc.mainnet.chain.robinhood.com"
S=requests.Session()
def rpc(m,p,tries=8):
    for t in range(tries):
        try:
            r=S.post(RPC,json={"jsonrpc":"2.0","id":1,"method":m,"params":p},timeout=120).json()
            if "error" in r: raise RuntimeError(r["error"])
            return r["result"]
        except Exception as e:
            if t==tries-1: raise
            time.sleep(1.5*(t+1))
def ts(b): return int(rpc("eth_getBlockByNumber",[hex(b),False])["timestamp"],16)
def block_at(t):
    hi=int(rpc("eth_blockNumber",[]),16); lo=1
    while lo<hi:
        mid=(lo+hi)//2
        if ts(mid)<t: lo=mid+1
        else: hi=mid
    return lo
