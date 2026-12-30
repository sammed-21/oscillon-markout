"""E2 check: exact on-chain block times for a random sample of 200 swaps + every swap of $10k notional or more.

Sample: random.Random(20261230).sample over all 25,430 swaps (seed = decision date, fixed before any result).
Saves {block: unix time} from eth_getBlockByNumber to data/block_times_check.json and appends its hash to
data/SHA256SUMS. Refuses to overwrite.

    python3 fetch_block_times.py
"""
import json, os, sys, time, hashlib, random, urllib.request
from common import swaps, D

RPC = 'https://rpc.mainnet.chain.robinhood.com'   # rejects Python's default User-Agent (HTTP 403), so send a generic one
OUT = os.path.join(D, 'block_times_check.json'); SUMS = os.path.join(D, 'SHA256SUMS')
SEED, N_RANDOM, BIG = 20261230, 200, 10_000

def sample(SW):
    rnd = random.Random(SEED).sample(range(len(SW)), N_RANDOM)
    big = [i for i, x in enumerate(SW) if x['usd'] >= BIG]
    return sorted(rnd), big

def rpc(method, params):
    body = json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params}).encode()
    err = None
    for k in range(8):
        try:
            r = json.loads(urllib.request.urlopen(urllib.request.Request(RPC, body, {'Content-Type': 'application/json', 'User-Agent': 'curl/8.0'}), timeout=30).read())
            if 'result' in r and r['result']: return r['result']
            err = r
        except Exception as e: err = e
        time.sleep(1.5 * 2 ** k)
    sys.exit(f'rpc failed: {method} {params}: {err!r}')

if __name__ == '__main__':
    if os.path.exists(OUT): sys.exit(f'{OUT} exists; not overwriting')
    SW = swaps(); rnd, big = sample(SW)
    blocks = sorted({SW[i]['blk'] for i in rnd + big})
    print(f'{len(rnd)} random + {len(big)} big swaps -> {len(blocks)} blocks')
    out = {}
    for j, b in enumerate(blocks):
        out[str(b)] = int(rpc('eth_getBlockByNumber', [hex(b), False])['timestamp'], 16); time.sleep(0.15)
        if j % 50 == 0: print(' ', j, b, out[str(b)])
    open(OUT, 'w').write(json.dumps(out, sort_keys=True))
    open(SUMS, 'a').write(f'{hashlib.sha256(open(OUT, "rb").read()).hexdigest()}  data/block_times_check.json\n')
    print('saved', OUT)
