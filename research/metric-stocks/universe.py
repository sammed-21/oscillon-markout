"""Step 1: every Metric pool that trades a Robinhood stock token, from the chain, with no filtering; then the
pre-registered universe rule from BRIEF.md (stock/USDG, >= 1,000 swaps before 2026-12-17 00:00 UTC).

    python3 universe.py --fetch   download everything into data/ (about 20 minutes, public RPC)
    python3 universe.py           build universe.json / universe.csv from data/ and run the checks

Sources, and why each one:
  - Metric's factory events: the factory logs every pool it creates (event 0x4b36a0dd..., topic1 = pool,
    topic2 = token0, topic3 = token1). This is the full list; Metric's API lists only some pools.
  - Robinhood's asset registry (api.robinhood.com/rhj/assets): the official stock-token addresses. Robinhood's
    docs say to match by address, because anyone can deploy a token with the same name.
  - Metric's API (api.metric.xyz): only used to mark which pools it lists.
  - Metric's swap event 0x97348197... (same as Article 1).
"""
import os, sys, json, gzip, csv, time, datetime as dt, urllib.request, urllib.error, concurrent.futures as cf

H = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(H, 'data')
RPC = 'https://rpc.mainnet.chain.robinhood.com'
FACTORY = '0x2a53833cc95548cf52c7b159110e22d3a9018f32'
CREATED = '0x4b36a0ddce54edb36597ee7d496df06c53fe875aba9d7257534a38d5177899aa'
SWAP = '0x9734819749a91fc3be03ea83205f924ee08479bd3f0da48efc91d94d050cac1e'
USDG = '0x5fc5360d0400a0fd4f2af552add042d716f1d168'
CUT = int(dt.datetime(2026, 12, 17, tzinfo=dt.timezone.utc).timestamp())   # 2026-12-17 00:00 UTC, exclusive
MIN_SWAPS, MIN_SWAPS_ROBUST = 1_000, 10_000
STEP = 100_000                                                             # RPC limit for getLogs with an address filter
p = lambda *a: os.path.join(D, *a)


def rpc(method, params):
    for k in range(8):                                                     # retry with back-off on rate limits
        try:
            q = urllib.request.Request(RPC, json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params}).encode(),
                                       {'content-type': 'application/json', 'User-Agent': 'research-script'})
            r = json.load(urllib.request.urlopen(q, timeout=60))
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError):
            time.sleep(2 ** k); continue
        if 'error' in r: raise RuntimeError(r['error'])
        return r['result']
    raise RuntimeError('RPC gave up')


def logs(flt, lo, hi, threads=3):
    """All logs matching flt in [lo, hi], in 100k-block windows; a window that errors is split in two."""
    def get(a, b):
        try: return rpc('eth_getLogs', [dict(flt, fromBlock=hex(a), toBlock=hex(b))])
        except RuntimeError:
            if a == b: raise
            m = (a + b) // 2; return get(a, m) + get(m + 1, b)
    rng = [(a, min(hi, a + STEP - 1)) for a in range(lo, hi + 1, STEP)]
    with cf.ThreadPoolExecutor(threads) as ex: out = [l for r in ex.map(lambda x: get(*x), rng) for l in r]
    return sorted(out, key=lambda l: (int(l['blockNumber'], 16), int(l['logIndex'], 16)))


def http_json(url):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'research-script'}), timeout=60))


def abi_string(h):
    if not h or h == '0x': return None
    b = bytes.fromhex(h[2:])
    if len(b) >= 64:
        n = int.from_bytes(b[32:64], 'big'); return b[64:64 + n].decode('utf8', 'replace')
    return b.rstrip(b'\0').decode('utf8', 'replace')                       # some tokens return bytes32


def fetch():
    os.makedirs(D, exist_ok=True); head = int(rpc('eth_blockNumber', []), 16)
    # 1. every event the factory ever emitted (address filter, from block 1)
    fl = logs({'address': FACTORY}, 1, head); json.dump({'head': head, 'logs': fl}, open(p('factory_logs.json'), 'w'))
    pools = [dict(pool='0x' + l['topics'][1][26:], token0='0x' + l['topics'][2][26:], token1='0x' + l['topics'][3][26:],
                  blk=int(l['blockNumber'], 16), tx=l['transactionHash']) for l in fl if l['topics'][0] == CREATED]
    print('factory events', len(fl), 'pool creations', len(pools))
    # 2. each token's symbol, name, decimals, read from the token contract
    def call(a, d):
        try: return rpc('eth_call', [{'to': a, 'data': d}, 'latest'])
        except RuntimeError: return None
    toks = {}
    for t in sorted({x[k] for x in pools for k in ('token0', 'token1')}):
        dec = call(t, '0x313ce567')
        toks[t] = dict(symbol=abi_string(call(t, '0x95d89b41')), name=abi_string(call(t, '0x06fdde03')),
                       decimals=int(dec, 16) if dec and dec != '0x' else None)
    json.dump(toks, open(p('tokens.json'), 'w'), indent=1)
    # 3. snapshots of Robinhood's registry and Metric's API (all pages)
    json.dump(http_json('https://api.robinhood.com/rhj/assets'), open(p('robinhood_assets.json'), 'w'))
    api, off = [], 0
    while off is not None:
        r = http_json(f'https://api.metric.xyz/public/v1/evm/4663/metadata?offset={off}'); api += r['data']
        off = r.get('nextOffset') if r['data'] and len(api) < r['total'] else None
    json.dump(api, open(p('metric_api_pools.json'), 'w'))
    # 4. every swap in every pool that holds an official stock token
    official = official_tokens()
    stock = [x['pool'] for x in pools if x['token0'] in official or x['token1'] in official]
    lo = min(x['blk'] for x in pools if x['pool'] in stock)
    sw = logs({'address': stock, 'topics': [SWAP]}, lo, head)
    rows = [[l['address'].lower(), int(l['blockNumber'], 16), int(l['logIndex'], 16), l['transactionHash'],
             l['topics'][1], l['topics'][2], l['data']] for l in sw]
    json.dump(dict(head=head, lo=lo, topic=SWAP, cols=['pool', 'blk', 'li', 'tx', 'topic1', 'topic2', 'data'], rows=rows),
              gzip.open(p('swaps_all.json.gz'), 'wt'))
    print('stock pools', len(stock), 'swaps', len(rows))
    # 5. block timestamps needed: pool creations, first/last swaps, and the block at the cut
    ts = {}
    def bts(b):
        if b not in ts: ts[b] = int(rpc('eth_getBlockByNumber', [hex(b), False])['timestamp'], 16)
        return ts[b]
    a, b = lo, head                                                        # binary search: first block with time >= CUT
    while a < b:
        m = (a + b) // 2
        if bts(m) < CUT: a = m + 1
        else: b = m
    bts(a - 1)
    need = {x['blk'] for x in pools if x['pool'] in stock}
    first, last = {}, {}
    for r in rows: first.setdefault(r[0], r[1]); last[r[0]] = r[1]
    for blk in sorted(need | set(first.values()) | set(last.values())): bts(blk)
    json.dump(dict(cut_block=a, ts={str(k): v for k, v in sorted(ts.items())}), open(p('block_ts.json'), 'w'), indent=0)
    print('cut block', a)


def official_tokens():
    A = json.load(open(p('robinhood_assets.json')))['assets']
    return {d['contractAddress'].lower(): a['tokenSymbol'] for a in A for d in a['deployments'] if d['chainId'] == 4663}


def build():
    fl = json.load(open(p('factory_logs.json')))['logs']; toks = json.load(open(p('tokens.json')))
    official = official_tokens(); api = {x['poolAddress'].lower() for x in json.load(open(p('metric_api_pools.json')))}
    B = json.load(open(p('block_ts.json'))); CUTB = B['cut_block']; ts = {int(k): v for k, v in B['ts'].items()}
    iso = lambda b: dt.datetime.fromtimestamp(ts[b], dt.timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
    S = json.load(gzip.open(p('swaps_all.json.gz'), 'rt')); rows = S['rows']
    pools = [dict(pool='0x' + l['topics'][1][26:], token0='0x' + l['topics'][2][26:], token1='0x' + l['topics'][3][26:],
                  blk=int(l['blockNumber'], 16)) for l in fl if l['topics'][0] == CREATED]
    ok = True
    def check(name, cond, detail=''):
        nonlocal ok; ok &= bool(cond); print(('ok   ' if cond else 'FAIL ') + name, detail)
    print('== checks')
    check('every pool created once', len({x['pool'] for x in pools}) == len(pools), f'({len(pools)} pools)')
    check('no duplicate swaps (tx, log index)', len({(r[3], r[2]) for r in rows}) == len(rows), f'({len(rows):,} swaps)')
    check('cut block is the first at/after 2026-12-17 00:00 UTC', ts[CUTB] >= CUT > ts[CUTB - 1], f'(block {CUTB:,}: {iso(CUTB)}, previous {iso(CUTB - 1)})')
    nm = [a for a, t in toks.items() if (t['name'] or '').endswith('• Robinhood Token')]
    check('every token named "... • Robinhood Token" is in the official registry', all(a in official for a in nm), f'({len(nm)} tokens)')
    # Article 1 reproduction: same pool, same block window -> the same 25,430 swaps
    A1 = '0xbc6426cdbce142dfbff33303dc0923509f61eedc'
    mine = {(r[3], r[2]) for r in rows if r[0] == A1 and 115340614 <= r[1] <= 121989925}
    a1 = json.load(open(os.path.join(H, '..', 'metric-nvda', 'nov-selloff', 'data', 'swaps.json')))
    check("Article 1's NVDA pool, Article 1's window: 25,430 swaps", len(mine) == 25430, f'(got {len(mine):,})')
    check("... and the same (tx, log index) set as Article 1's file", mine == {(x['tx'], x['li']) for x in a1})
    if not ok: sys.exit('checks failed: fix the data before using it')
    # one row per stock pool
    st = {}
    for r in rows:
        s = st.setdefault(r[0], dict(n=0, n_cut=0, first=r[1], last=r[1])); s['n'] += 1; s['last'] = r[1]; s['n_cut'] += r[1] < CUTB
    out = []
    for x in pools:
        if x['token0'] not in official and x['token1'] not in official: continue
        s = st.get(x['pool']); usdg = USDG in (x['token0'], x['token1']); n = s['n_cut'] if s else 0
        out.append(dict(pool=x['pool'], pair=f"{toks[x['token0']]['symbol']}/{toks[x['token1']]['symbol']}",
                        stock=official.get(x['token0']) or official.get(x['token1']), token0=x['token0'], token1=x['token1'],
                        created=iso(x['blk']), in_metric_api=x['pool'] in api, swaps_before_cut=n, swaps_all=s['n'] if s else 0,
                        first_swap=iso(s['first']) if s else '', last_swap=iso(s['last']) if s else '',
                        in_universe=usdg and n >= MIN_SWAPS, in_robust=usdg and n >= MIN_SWAPS_ROBUST))
    out.sort(key=lambda o: -o['swaps_before_cut'])
    json.dump(dict(cut_block=CUTB, last_block=CUTB - 1, rule=f'stock/USDG, >= {MIN_SWAPS} swaps before 2026-12-17 00:00 UTC',
                   pools=out), open(os.path.join(H, 'universe.json'), 'w'), indent=1)
    with open(os.path.join(H, 'universe.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    # raw swaps of universe pools, one file per pool (each well under GitHub's 100 MB limit)
    os.makedirs(p('swaps'), exist_ok=True); U = {o['pool'] for o in out if o['in_universe']}
    for pool in U:
        json.dump(dict(pool=pool, topic=SWAP, cols=S['cols'][1:], rows=[r[1:] for r in rows if r[0] == pool]),
                  gzip.open(p('swaps', pool + '.json.gz'), 'wt'))
    u = [o for o in out if o['in_universe']]; r = [o for o in out if o['in_robust']]
    print('== result')
    print(f'pool creations {len(pools)}, holding a stock token {len(out)}, with a swap before the cut {sum(o["swaps_before_cut"] > 0 for o in out)}')
    print(f'universe: {len(u)} pools, {sum(o["swaps_before_cut"] for o in u):,} swaps, {len({o["stock"] for o in u})} tickers, '
          f'{sum(not o["in_metric_api"] for o in u)} not in Metric API')
    print(f'robust:   {len(r)} pools, {sum(o["swaps_before_cut"] for o in r):,} swaps')


if __name__ == '__main__':
    fetch() if '--fetch' in sys.argv else build()
