"""Every event of the passive pool. Swaps for the week; liquidity changes (Mint/Burn) and fee settings since the pool was created.
    python3 fetch.py        -> data/v3_swaps.json.gz, data/v3_liq.json.gz, data/v3_meta.json"""
import os, json, sys, gzip
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data'))
from rpc import rpc
from concurrent.futures import ThreadPoolExecutor
P = '0xd4eb21209c4d6093f80b5b84f5c45cc093ea14a3'
LO, HI = 115340614, 121989925          # same block window as the Metric study: Nov 16 00:00 UTC -> Nov 24 05:25 UTC
T = dict(swap='0xc42079f94a6350d7e6235f29174924f928cc2ac818eb64fed8004e115fbcca67',
         mint='0x7a53080ba414158be7ec69b987b5fb7d07dee101fe85488f0853ae16239d0bde',
         burn='0x0c396cd989a39f4459b5fa1aed6a9a8dcdbc45908acfd67e028cd568da98982c',
         init='0x98636036cb66a9c19a37435efc1e90142190214e8abeb821bdba3f2990dd4c95',
         setfee='0x973d8d92bb299f4af6ce49b52a8adb85ae46b9f214c4c4fc06ac77401237b133')
s = lambda h: (lambda v: v - (1 << 256) if v >> 255 else v)(int(h, 16))
def logs(topics, lo, hi):              # halves the range when the node refuses (10k-log cap)
    try: return rpc('eth_getLogs', [{'address': P, 'topics': [topics], 'fromBlock': hex(lo), 'toBlock': hex(hi)}], tries=3 if hi > lo else 8)
    except Exception:
        if hi - lo < 50: raise
        m = (lo + hi) // 2; return logs(topics, lo, m) + logs(topics, m + 1, hi)
def scan(topics, lo, hi, step):
    R = [(b, min(hi, b + step - 1)) for b in range(lo, hi + 1, step)]; out = []
    with ThreadPoolExecutor(4) as ex:
        for i, L in enumerate(ex.map(lambda r: logs(topics, *r), R)):
            out += L
            if i % 25 == 0: print(i, '/', len(R), len(out), flush=True)
    return sorted(out, key=lambda l: (int(l['blockNumber'], 16), int(l['logIndex'], 16)))
W = lambda l: [l['data'][2:][i:i + 64] for i in range(0, len(l['data']) - 2, 64)]
base = lambda l: [int(l['blockNumber'], 16), int(l['logIndex'], 16), l['transactionHash']]
if 'liq' in sys.argv or len(sys.argv) == 1:
    L = scan([T['mint'], T['burn'], T['init'], T['setfee']], 1, HI - 1, 100000); rows = []; meta = []
    for l in L:
        k = [a for a, b in T.items() if b == l['topics'][0]][0]; w = W(l)
        if k in ('init', 'setfee'): meta.append([k] + base(l) + [int(x, 16) for x in w]); continue
        a = w[1:] if k == 'mint' else w    # liquidity, amount0, amount1
        rows.append([k] + base(l) + ['0x' + l['topics'][1][-40:], s(l['topics'][2]), s(l['topics'][3])] + [str(int(x, 16)) for x in a[:3]])
    json.dump(rows, gzip.open('v3_liq.json.gz', 'wt')); q = logs([T['swap']], LO - 9000, LO - 1); q = max(q, key=lambda l: (int(l['blockNumber'], 16), int(l['logIndex'], 16))); w = W(q)
    meta.append(['lastswap'] + base(q) + [str(int(w[2], 16)), str(int(w[3], 16))]); json.dump(meta, open('v3_meta.json', 'w')); print('liq', len(rows), meta)
if 'swaps' in sys.argv or len(sys.argv) == 1:
    L = scan([T['swap']], LO, HI - 1, 20000)
    rows = [base(l) + ['0x' + l['topics'][1][-40:], '0x' + l['topics'][2][-40:], str(s(w[0])), str(s(w[1])), str(int(w[2], 16)), str(int(w[3], 16)), s(w[4])] for l in L for w in [W(l)]]
    json.dump(rows, gzip.open('v3_swaps.json.gz', 'wt')); print('swaps', len(rows))
