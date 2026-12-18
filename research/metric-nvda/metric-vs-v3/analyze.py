"""Metric vs a passive Uniswap v3 pool (0.05%), NVDA/USDG, Robinhood Chain, Nov 16 00:00 -> Nov 24 05:25 UTC 2026.
Same method for both pools: each swap valued at Hyperliquid's 24/7 price at that moment; fees taken by others subtracted.
    python3 analyze.py   -> data/results.json, data/paths.json"""
import os, json, gzip, bisect, statistics as st, datetime as dt
from collections import defaultdict
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')); N = '../../nov-selloff/data/'
J = lambda p: json.load(open(p))
utc = lambda d, h=0, m=0, s=0: int(dt.datetime(2026, 11, d, h, m, s, tzinfo=dt.timezone.utc).timestamp())
A = J(N + 'anchors.json'); AB = [a for a, _ in A]; AT = [t for _, t in A]
def bt(b):
    i = min(bisect.bisect_right(AB, b) - 1, len(AB) - 2); return AT[i] + (AT[i+1] - AT[i]) * (b - AB[i]) / (AB[i+1] - AB[i])
C1 = {c['t']//1000: c for c in J(N + 'hl_1m.json')}; C5 = {c['t']//1000: c for c in J(N + 'hl_5m.json')}; C15 = {c['t']//1000: c for c in J(N + 'hl_15m.json')}
def px(t):
    for C, w in ((C1, 60), (C5, 300)):
        s = int(t) - int(t) % w
        if s in C: o, c = float(C[s]['o']), float(C[s]['c']); return o + (c - o) * (t - s) / w
    raise KeyError(t)
SUN = utc(23, 1); mark = lambda t: float(C15[SUN]['c']) if t == SUN else px(t)
START, END = utc(16), AT[-1] - 1
END = int(max(bt(r['blk']) for r in J(N + 'transfers.json')['rows']))      # same end as the first study
# ---- v3: replay
LIQ = json.load(gzip.open('v3_liq.json.gz', 'rt')); SWP = json.load(gzip.open('v3_swaps.json.gz', 'rt')); META = J('v3_meta.json')
last = [m for m in META if m[0] == 'lastswap'][0]; LO = AB[0]
Q = 2**96; tickp = lambda t: 1.0001 ** (t / 2)                              # sqrt price at a tick
pos = defaultdict(int)
for k, b, li, tx, ow, lo, hi, L, a0, a1 in LIQ:
    if b < LO: pos[(ow, lo, hi)] += int(L) if k == 'mint' else -int(L)
assert min(pos.values()) >= 0
net = defaultdict(int)
for (o, lo, hi), L in pos.items(): net[lo] += L; net[hi] -= L
def amounts(L, lo, hi, s):                                                  # principal of one position, (USDG, NVDA)
    a, b = tickp(lo), tickp(hi); s = min(max(s, a), b); return L * (1/s - 1/b) / 1e6, L * (s - a) / 1e18
def principal(s):
    U = NV = 0.
    for (o, lo, hi), L in pos.items():
        if L: u, n = amounts(L, lo, hi, s); U += u; NV += n
    return U, NV
EV = [(r[1], r[2], 0, r) for r in LIQ if r[1] >= LO] + [(r[0], r[1], 1, r) for r in SWP]; EV.sort(key=lambda e: e[:2])
s = int(last[4]) / Q; U0, N0 = principal(s); st0 = (U0, N0); U, NV = U0, N0
V3 = []; FLOW = []; path = []; nxt = START; liq_ok = liq_bad = 0; cum = 0
def active(tk): return sum(L for (o, lo, hi), L in pos.items() if lo <= tk < hi)
import bisect as bs
keys = sorted(net); pref = None
def rebuild():
    global keys, pref; keys = sorted(k for k in net if net[k]); pref = []; c = 0
    for k in keys: c += net[k]; pref.append(c)
rebuild(); tick0 = None
for b, li, isw, r in EV:
    t = bt(b)
    while nxt <= t: path.append((nxt, U, NV)); nxt += 300
    if not isw:
        k, _, _, tx, ow, lo, hi, L, a0, a1 = r; L = int(L); g = 1 if k == 'mint' else -1
        if L == 0: continue
        pos[(ow, lo, hi)] += g * L; net[lo] += g * L; net[hi] -= g * L; pref = None
        U += g * int(a0) / 1e6; NV += g * int(a1) / 1e18; FLOW.append((t, g * int(a1) / 1e18, g * int(a0) / 1e6, tx, ow, lo, hi, L))
    else:
        tx, sd, rc, a0, a1, sp, L, tk = r[2:]; u, n = int(a0) / 1e6, int(a1) / 1e18
        if pref is None: rebuild()
        i = bs.bisect_right(keys, tk) - 1; got = pref[i] if i >= 0 else 0
        if got == int(L): liq_ok += 1
        else: liq_bad += 1
        fu, fn = (u * .0005, 0.) if u > 0 else (0., n * .0005)              # gross 5 bp fee, in the token paid in
        U += u - fu; NV += n - fn
        V3.append(dict(t=t, n=n, u=u, p=px(t), fu=fu, fn=fn, tx=tx, L=int(L), sp=1e12 / (int(sp) / Q) ** 2, li=li, b=b))
        s = int(sp) / Q
U1, N1 = principal(s)
print('liquidity check: swaps matching the pool\'s own number', liq_ok, 'not', liq_bad)
print('principal end: tracked %.2f USDG %.4f NVDA | from positions %.2f %.4f' % (U, NV, U1, N1))
# ---- Metric
MS = [dict(t=bt(x['blk']), n=x['dnvda'], u=x['dusdg'], tx=x['tx']) for x in sorted(J(N + 'swaps.json'), key=lambda x: (x['blk'], x['li']))]
for x in MS: x['p'] = px(x['t'])
mtx = {x['tx'] for x in MS}; swp = {x['tx'] for x in J(N + 'sweeps.json')}; TR = J(N + 'transfers.json'); MF = []
for r in TR['rows']:
    if r['tx'] in mtx: continue
    g = 1 if r['side'] == 'in' else -1; MF.append((bt(r['blk']), 'sweep' if r['tx'] in swp else 'lp', g*r['amt'] if r['tok'] == 'NVDA' else 0., g*r['amt'] if r['tok'] == 'USDG' else 0.))
MEV = sorted([(x['t'], 'swap', x['n'], x['u']) for x in MS] + MF, key=lambda e: e[0])
mN1, mU1 = TR['bal_at_end']['NVDA'], TR['bal_at_end']['USDG']; mN0 = mN1 - sum(e[2] for e in MEV); mU0 = mU1 - sum(e[3] for e in MEV)
mpath = []; n_, u_ = mN0, mU0; nxt = START
for e in MEV:
    while nxt <= e[0]: mpath.append((nxt, u_, n_)); nxt += 300
    n_ += e[2]; u_ += e[3]
# ---- periods
G0, G1 = utc(23, 13, 55, 46), utc(23, 15, 29, 33)
PER = dict(week=(START, END), slide=(START, utc(20, 21)), weekend=(utc(20, 21), SUN), jump=(SUN, END), gap=(G0, G1), **{f'd{d}': (utc(d), min(END, utc(d + 1))) for d in range(16, 25)})
def tvl(P, a, b):
    v = [q[1] + q[2] * px(q[0]) for q in P if a <= q[0] < b]; return sum(v) / len(v)
def stats(S, P, a, b, cut):
    w = [x for x in S if a <= x['t'] < b]; Pe = mark(b); vol = sum(abs(x['u']) for x in w); g = sum(x['n'] * x['p'] + x['u'] for x in w)
    c = cut(a, b, Pe); T = tvl(P, a, b)
    return dict(n=len(w), vol=vol, gross=g, take=c[0], net=g - c[0], gross_bp=g / vol * 1e4, net_bp=(g - c[0]) / vol * 1e4, inv=sum(x['n'] * (Pe - x['p']) for x in w),
                take_end=c[1], gap_bp=st.median(abs(-x['u'] / x['n'] / x['p'] - 1) * 1e4 for x in w if x['n']), dN=sum(x['n'] for x in w), tvl=T, net_pct=(g - c[0]) / T * 100, turn=vol / T, med=st.median(abs(x['u']) for x in w))
def v3cut(a, b, Pe): w = [x for x in V3 if a <= x['t'] < b]; return sum(x['fu'] + x['fn'] * x['p'] for x in w) / 4, sum(x['fu'] + x['fn'] * Pe for x in w) / 4
def mcut(a, b, Pe): w = [e for e in MF if e[1] == 'sweep' and a <= e[0] < b]; return -sum(e[2] * px(e[0]) + e[3] for e in w), -sum(e[2] * Pe + e[3] for e in w)
R = {}
for k, (a, b) in PER.items():
    v = stats(V3, path, a, b, v3cut); m = None
    if any(a < x['t'] < b - 1e-6 and x['t'] > a + 1 for x in MS) and k != 'gap': m = stats(MS, mpath, a, b, mcut)
    R[k] = dict(v3=v, metric=m)
    for nm, r in (('v3', v), ('metric', m)):
        if r: r['vs_hold'] = r['gross'] + r['inv'] - r['take_end']; print(f"{k:8s}{nm:7s} n {r['n']:6d} vol {r['vol']/1e6:6.2f}M gross {r['gross']:8.0f} {r['gross_bp']:5.2f}bp take {r['take']:7.0f} net {r['net']:8.0f} {r['net_bp']:5.2f}bp | TVL {r['tvl']/1e3:7.0f}k turn {r['turn']:6.1f}x net/TVL {r['net_pct']:6.3f}% | inv {r['inv']:9.0f} vsHold {r['vs_hold']:9.0f} dN {r['dN']:8.1f} gap {r['gap_bp']:.1f} med ${r['med']:.0f}")
# fee vs adverse selection, v3
fee = sum(x['fu'] + x['fn'] * x['p'] for x in V3); R['v3_fee_gross'] = fee; R['v3_exfee'] = R['week']['v3']['gross'] - fee
print('v3 gross fee %.0f, pricing before fee %.0f' % (fee, R['v3_exfee']))
# later markouts: value the same trades at the 24/7 price h seconds later
R['markout'] = {}
for h in (0, 60, 300, 900, 3600):
    o = {}
    for nm, S, tk in (('v3', V3, R['week']['v3']['take']), ('metric', MS, R['week']['metric']['take'])):
        w = [x for x in S if x['t'] + h < AT[-1] - 60]; o[nm] = (sum(x['n'] * px(x['t'] + h) + x['u'] for x in w), sum(abs(x['u']) for x in w))
        o[nm] = dict(usd=o[nm][0], bp=o[nm][0] / o[nm][1] * 1e4)
    R['markout'][h] = o; print('markout', h, {k: (round(v['usd']), round(v['bp'], 2)) for k, v in o.items()})
# tx overlap
vt = {x['tx'] for x in V3}; both = vt & mtx
R['both_tx'] = len(both); R['both_metric_vol'] = sum(abs(x['u']) for x in MS if x['tx'] in both); R['both_v3_vol'] = sum(abs(x['u']) for x in V3 if x['tx'] in both)
opp = 0; ma = defaultdict(float); va = defaultdict(float)
for x in MS: ma[x['tx']] += x['n']
for x in V3: va[x['tx']] += x['n']
R['both_opposite'] = sum(ma[t] * va[t] < 0 for t in both)
print('tx in both', len(both), 'opposite', R['both_opposite'], R['both_metric_vol'], R['both_v3_vol'])
R['start'] = dict(v3=dict(U=U0, N=N0), metric=dict(U=mU0, N=mN0)); R['liq_check'] = [liq_ok, liq_bad]; R['n_liq'] = len(LIQ)
R['principal_diff'] = [U - U1, NV - N1]
print('start', R['start'], 'P0', px(START))
json.dump(R, open('results.json', 'w'), indent=1); json.dump(dict(v3=path, metric=mpath), open('paths.json', 'w'))
