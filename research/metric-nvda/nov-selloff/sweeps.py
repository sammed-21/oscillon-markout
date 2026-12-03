import os as _os; _os.chdir(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'data'))
"""Fee collection: event 0x0f4f965b..., emitted when anyone calls Metric's factory collectPoolFees(pool) (selector 0x17de3c7e;
factory 0x2a53833c...). A keeper calls it about once a day for 32 pools in one Multicall3 transaction. It pays out the protocol's
and the curator's share of the spread (15% and 5% on this pool, per api.metric.xyz metadata), hence the 75/25 split; the curator's
fee address 0x53f0ace6... is confirmed by the API, 0x5478de68... (a Safe) is by elimination Metric's fee receiver.
LPs never hold these fees, so the analysis counts a collection as a cost to LPs, not an LP withdrawal.
Event data: [NVDA to 75% addr, 1e18][USDG to 75% addr, 1e6][NVDA to 25%][USDG to 25%].
python3 sweeps.py <to_block>   -> sweeps.json (every sweep since deploy, valued at the Hyperliquid 15m close)"""
import json, sys
sys.path.insert(0, _os.path.dirname(_os.getcwd()))
from rpc import rpc, ts
POOL = '0xbc6426cdbce142dfbff33303dc0923509f61eedc'; T = '0x0f4f965b9381ad88a8ce70d51b86e6162cbebbdfa906901cb34fe0858b30b596'
head = int(sys.argv[1]); logs = []
for s in range(1, head + 1, 5_000_000):
    logs += rpc('eth_getLogs', [{'address': POOL, 'topics': [T], 'fromBlock': hex(s), 'toBlock': hex(min(head, s + 4_999_999))}])
C = {x['t'] // 1000: x for f in ('../../data/hl15m.json', 'hl_15m.json') for x in json.load(open(f))}
out = []
for l in logs:
    b = int(l['blockNumber'], 16); t = ts(b); w = [int(l['data'][2 + i:66 + i], 16) for i in range(0, len(l['data']) - 2, 64)]
    n, usd = (w[0] + w[2]) / 1e18, (w[1] + w[3]) / 1e6; s = t - t % 900; p = float(C[s]['c']) if s in C else None
    out.append(dict(blk=b, t=t, tx=l['transactionHash'], nvda=n, usdg=usd, p=p, usd=n * p + usd if p else None,
                    split=w[0] / (w[0] + w[2]) if w[0] + w[2] else None))
json.dump(out, open('sweeps.json', 'w'), indent=1); print(len(out), 'sweeps')
