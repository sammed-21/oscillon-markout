"""Independent check of X_article.md from the raw files. Shares no code with analyze.py / final.py.
    python3 verify.py            # recompute + compare + check the printed text
    python3 verify.py --chain    # also re-read spot facts from Robinhood Chain"""
import os, sys, json, gzip, statistics as st, datetime as dt
import numpy as np
from collections import defaultdict
H = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(H, 'data'); M = os.path.join(H, '..', 'nov-selloff', 'data')
J = lambda d, f: json.load(gzip.open(os.path.join(d, f), 'rt') if f.endswith('gz') else open(os.path.join(d, f)))
ART = open(os.path.join(H, 'X_article.md')).read(); ART = ART[ART.index('-->') + 3:]; ok = 0; bad = []; TEXTS = []
def chk(name, got, want, tol, text=None):
    global ok; good = abs(got - want) <= tol and (text is None or text in ART); ok += good
    if text: TEXTS.append(text)
    if not good: bad.append(name)
    print(f"{'ok  ' if good else 'FAIL'} {name:<58} {got:>14,.4f}  article {want:>12,}  {text or ''}")
utc = lambda d, h=0, m=0, s=0: dt.datetime(2026, 11, d, h, m, s, tzinfo=dt.timezone.utc).timestamp()
anc = np.array(J(M, 'anchors.json'), float); tm = lambda b: np.interp(np.asarray(b, float), anc[:, 0], anc[:, 1])
def table(f, w): c = J(M, f); return {x['t'] // 1000: (float(x['o']), float(x['c'])) for x in c}, w
T1, T5 = table('hl_1m.json', 60), table('hl_5m.json', 300)
def price(t):
    for C, w in (T1, T5):
        k = int(t // w) * w
        if k in C: o, c = C[k]; return o + (c - o) * (t - k) / w
    raise KeyError(t)
PX = lambda ts: np.array([price(t) for t in ts])
TR = J(M, 'transfers.json'); END = float(int(max(tm([r['blk'] for r in TR['rows']])))); ST, FRI, SUN = utc(16), utc(20, 21), utc(23, 1); G0, G1 = utc(23, 13, 55, 46), utc(23, 15, 29, 33)
# raw swaps -> arrays (t, NVDA in, USDG in)
raw = J(D, 'v3_swaps.json.gz'); vt = tm([r[0] for r in raw]); vu = np.array([int(r[5]) / 1e6 for r in raw]); vn = np.array([int(r[6]) / 1e18 for r in raw]); vp = PX(vt)
ms = J(M, 'swaps.json'); mt = tm([x['blk'] for x in ms]); mn = np.array([x['dnvda'] for x in ms]); mu = np.array([x['dusdg'] for x in ms]); mp = PX(mt)
cu, cn = np.where(vu > 0, vu, 0) * .0005 / 4, np.where(vn > 0, vn, 0) * .0005 / 4            # Uniswap protocol's quarter
swp = {x['tx'] for x in J(M, 'sweeps.json')}; sr = [r for r in TR['rows'] if r['tx'] in swp]; st_ = tm([r['blk'] for r in sr]); sg = np.array([(1 if r['side'] == 'in' else -1) * r['amt'] for r in sr]); isn = np.array([r['tok'] == 'NVDA' for r in sr]); sp = PX(st_)
inw = lambda t, a, b: (t >= a) & (t < b)
lastt = anc[-1, 1] - 60
def at(pool, a, b, h=0):                                # (net $, volume) with trades valued h seconds later
    if pool == 'v3': q = inw(vt, a, b) & (vt + h < lastt); return float((vn[q] * PX(vt[q] + h) + vu[q]).sum() - (cu[q] + cn[q] * vp[q]).sum()), float(abs(vu[q]).sum())
    q = inw(mt, a, b) & (mt + h < lastt); c = inw(st_, a, b); return float((mn[q] * PX(mt[q] + h) + mu[q]).sum() + np.where(isn[c], sg[c] * sp[c], sg[c]).sum()), float(abs(mu[q]).sum())
bp = lambda r: r[0] / r[1] * 1e4
def vs_hold(pool, a, b, P):
    if pool == 'v3': q = inw(vt, a, b); return float(((vn - cn)[q] * P + (vu - cu)[q]).sum())
    q = inw(mt, a, b); c = inw(st_, a, b); return float((mn[q] * P + mu[q]).sum() + np.where(isn[c], sg[c] * P, sg[c]).sum())
# ---- rebuild v3 liquidity; pool size from positions x pool price on a 5-minute grid
liq = J(D, 'v3_liq.json.gz'); ls = [m for m in J(D, 'v3_meta.json') if m[0] == 'lastswap'][0]; pos = defaultdict(int); ev = [(r[1], r[2], r) for r in liq] + [(r[0], r[1], None, r) for r in raw]; ev.sort(key=lambda e: e[:2])
grid = np.arange(ST, END, 300); size = []; gi = 0; sq = int(ls[4]) / 2**96; match = 0
def snap():
    k = [(lo, hi, float(L)) for (o, lo, hi), L in pos.items() if L]; lo, hi, L = np.array(k).T; a, b = 1.0001 ** (lo / 2), 1.0001 ** (hi / 2); s = np.clip(sq, a, b); return (L * (1 / s - 1 / b)).sum() / 1e6, (L * (s - a)).sum() / 1e18
act = None; evt = tm([e[0] for e in ev]); ntick = defaultdict(int); cur = None
for e, t in zip(ev, evt):
    while gi < len(grid) and grid[gi] <= t and e[0] >= anc[0, 0]: u, n = snap(); size.append(u + n * price(grid[gi])); gi += 1
    if e[2] is not None:
        r = e[2]; g = int(r[7]) * (1 if r[0] == 'mint' else -1); pos[(r[4], r[5], r[6])] += g; ntick[r[5]] += g; ntick[r[6]] -= g
        if cur is not None and r[5] <= cur[0] < r[6]: cur[1] += g
    else:
        r = e[3]; tk = r[9]
        if cur is None: cur = [tk, sum(L for (o, lo, hi), L in pos.items() if lo <= tk < hi)]
        elif tk != cur[0]:
            d = (tk > cur[0]) - (tk < cur[0]); lo, hi = sorted((cur[0], tk))
            cur[1] += d * sum(ntick.get(x, 0) for x in range((lo // 10 + 1) * 10, hi + 1, 10)); cur[0] = tk
        match += cur[1] == int(r[8]); sq = int(r[7]) / 2**96
size = np.array(size); tv = lambda a, b: float(size[(grid[:len(size)] >= a) & (grid[:len(size)] < b)].mean())
b_ = [(t, (1 if r['side'] == 'in' else -1) * r['amt'], r['tok'] == 'NVDA') for t, r in zip(tm([r['blk'] for r in TR['rows']]), TR['rows'])]; b_.sort(); bt = np.array([x[0] for x in b_]); bn = np.array([x[1] * x[2] for x in b_]); bu = np.array([x[1] * (not x[2]) for x in b_])
N = lambda t: TR['bal_at_end']['NVDA'] - bn[bt >= t].sum(); Us = lambda t: TR['bal_at_end']['USDG'] - bu[bt >= t].sum()
mtv = float(np.mean([N(t) * price(t) + Us(t) for t in grid])); vtv = tv(ST, END)
PE = price(END); wv, wm = at('v3', ST, END), at('metric', ST, END)
print('== scale'); chk('v3 swaps matching logged liquidity', match, len(raw), 0); chk('v3 swaps in window', int(inw(vt, ST, END).sum()), 194152, 0, '194,152 swaps'); chk('Metric swaps', len(ms), 25430, 0, '25,430 swaps')
chk('v3 volume $M', wv[1] / 1e6, 85.7, .05, '$85.7M'); chk('Metric volume $M', wm[1] / 1e6, 9.3, .05, '$9.3M'); chk('v3 size $M', vtv / 1e6, 1.80, .0055, '$1.80M'); chk('Metric size $M', mtv / 1e6, .58, .005, '$0.58M')
chk('v3 volume per $', wv[1] / vtv, 48, .5, '$48 against $16'); chk('Metric volume per $', wm[1] / mtv, 16, .5)
chk('week bp Metric', bp(wm), 4.1, .05, '4.1 bp for Metric'); chk('week bp v3', bp(wv), 4.0, .051, '4.0 bp for the normal pool'); chk('v3 earned %', wv[0] / vtv * 100, 1.88, .006, '1.88%'); chk('Metric earned %', wm[0] / mtv * 100, .65, .006, '0.65%')
we, wd = [(at(p, FRI, SUN), at(p, ST, FRI)) for p in ('metric', 'v3')], None
chk('weekend share %', we[0][0][1] / (we[0][0][1] + we[1][0][1]) * 100, 35, .5, '35% of the two pools'); chk('Mon-Fri share %', we[0][1][1] / (we[0][1][1] + we[1][1][1]) * 100, 12, .5, 'against 12%')
chk('weekend bp Metric', bp(we[0][0]), 7.3, .05, '7.3 bp'); chk('weekend bp v3', bp(we[1][0]), 2.5, .05, '2.5 bp')
print('== edge'); 
for h, a, b, ta, tb in ((0, 6.3, 4.3, '+6.3 bp at the trade', '+4.3 bp to −2.0 bp'), (300, 8.4, -2.0, '+8.4 bp five minutes later', 'down 2.0 bp')): chk(f'before Monday, {h}s, Metric', bp(at('metric', ST, SUN, h)), a, .051, ta); chk(f'before Monday, {h}s, v3', bp(at('v3', ST, SUN, h)), b, .051, tb)
chk('days Metric better at trade, Nov 16-22', sum(bp(at('metric', utc(d), utc(d + 1))) > bp(at('v3', utc(d), utc(d + 1))) for d in range(16, 23)), 7, 0, 'each of the seven days')
dy = [(utc(d), utc(d + 1) if d < 22 else SUN) for d in range(16, 23)]; rr = [(at('metric', a, b, 300), at('v3', a, b, 300)) for a, b in dy]
chk('days Metric better 5 min later', sum(bp(m) > bp(v) for m, v in rr), 7, 0, 'and five minutes later')
RR = np.array([[*m, *v] for m, v in rr]); Z = RR[np.random.default_rng(3).integers(0, 7, (40000, 7))].sum(1); q = np.percentile((Z[:, 0] / Z[:, 1] - Z[:, 2] / Z[:, 3]) * 1e4, [2.5, 97.5]); chk('day-level range low (random, +-0.4)', q[0], 8.6, .4, '8.6 to 12.6'); chk('day-level range high (random, +-0.4)', q[1], 12.6, .4)
y = J(D, 'yahoo_nvda_10y.json')['chart']['result'][0]; oc = [(o, c) for o, c in zip(y['indicators']['quote'][0]['open'], y['indicators']['quote'][0]['close']) if o and c]; gp = [abs(oc[k][0] / oc[k - 1][1] - 1) for k in range(1, len(oc))]
chk('NVDA opening gaps of 10%+', sum(x >= .10 for x in gp), 12, 0, '12 times in the last ten years'); chk('trading days', len(gp), 2518, 0, '2,518 trading days')
chk('5 min difference', bp(at('metric', ST, SUN, 300)) - bp(at('v3', ST, SUN, 300)), 10.4, .05, '10.4 bp')
def ci(h=300):                                          # hourly blocks, different generator from final.py
    X = defaultdict(lambda: np.zeros(4)); q = inw(vt, ST, SUN); g = vn[q] * PX(vt[q] + h) + vu[q] - cu[q] - cn[q] * vp[q]
    for k, x, v in zip(vt[q] // 3600, g, abs(vu[q])): X[k] += (x, v, 0, 0)
    q = inw(mt, ST, SUN)
    for k, x, v in zip(mt[q] // 3600, mn[q] * PX(mt[q] + h) + mu[q], abs(mu[q])): X[k] += (0, 0, x, v)
    A = np.array(list(X.values())); c = inw(st_, ST, SUN); tk = -np.where(isn[c], sg[c] * sp[c], sg[c]).sum() / A[:, 3].sum(); rng = np.random.default_rng(11); Z = A[rng.integers(0, len(A), (4000, len(A)))].sum(1)
    return np.percentile((Z[:, 2] / Z[:, 3] - tk - Z[:, 0] / Z[:, 1]) * 1e4, [2.5, 97.5])
lo, hi = ci(); chk('95% range low (random, +-0.4)', lo, 7.7, .4, '7.7 to 13.3'); chk('95% range high (random, +-0.4)', hi, 13.3, .4)
chk('week 5 min Metric', bp(at('metric', ST, END, 300)), -6.0, .051, '−6.0 bp for Metric'); chk('week 5 min v3', bp(at('v3', ST, END, 300)), -5.7, .051, '−5.7 bp for the normal pool')
print('== vs holding'); hv, hm = vs_hold('v3', ST, END, PE), vs_hold('metric', ST, END, PE)
chk('v3 $k', hv / 1e3, 40.3, .06, '$40.3k ahead'); chk('Metric $k', hm / 1e3, -15.1, .05, '$15.1k behind'); chk('v3 %', hv / vtv * 100, 2.2, .05, 'finished 2.2% ahead'); chk('Metric %', hm / mtv * 100, -2.6, .05, '2.6% behind')
chk('v3 LP fees at trade prices $k', 3 * float((cu + cn * vp)[inw(vt, ST, END)].sum()) / 1e3, 32.1, .051, '$32.1k at each trade'); chk('v3 LP fees $k', 3 * float((cu + cn * PE)[inw(vt, ST, END)].sum()) / 1e3, 32.9, .06, '$32.9k was fees'); PF = price(FRI)
chk('Fri close v3 %', vs_hold('v3', ST, FRI, PF) / vtv * 100, -8.9, .06, 'normal pool 8.9% behind'); chk('Fri close Metric %', vs_hold('metric', ST, FRI, PF) / mtv * 100, 7.0, .05, 'Metric was 7.0% ahead')
hs = float(N(ST) * price(ST) + Us(ST)); chk('Metric gap, % of starting value', hm / hs * 100, -3.0, .05, '3.0% of its starting value')
la = [(vs_hold(p, ST, END, 1) - vs_hold(p, ST, END, 0), vs_hold(p, ST, END, 0), z) for p, z in (('metric', mtv), ('v3', vtv))]; (a1, b1, z1), (a2, b2, z2) = la
chk('end price where the two tie, % of size', (b2 / z2 - b1 / z1) / (a1 / z1 - a2 / z2), 157, .5, 'Below about $157')
chk('start price', price(ST), 165.77, .005, '$165.77'); chk('end price', PE, 163.36, .005, '$163.36'); chk('at $135 Metric $k', vs_hold('metric', ST, END, 135) / 1e3, 79, .5, '$79k ahead'); chk('at $135 v3 $k', vs_hold('v3', ST, END, 135) / 1e3, -58, .5, '$58k behind')
i = int(np.argmin(np.where(abs(mt - G0) < 5, mn, 0))); chk('big fill NVDA', -mn[i], 709.5, .05, '709.5 NVDA for $99,000'); chk('big fill $', mu[i], 99000, .5, '$99,000'); chk('big fill at the trade $k', (mn[i] * price(mt[i]) + mu[i]) / 1e3, -1.9, .05, 'about $1.9k'); chk('break-even, days', 13604.37 / at('metric', ST, SUN, 300)[0] * (SUN - ST) / 86400, 13, .5, 'every 13 days'); chk('big fill 5 min later $k', (mn[i] * price(mt[i] + 300) + mu[i]) / 1e3, -13.6, .05, '$13.6k'); chk('Metric before Monday, 5 min $k', at('metric', ST, SUN, 300)[0] / 1e3, 7.4, .05, '$7.4k')
chk('NVDA 5 min after the big fill', price(mt[i] + 300), 158.70, .005, 'NVDA was at $158.70'); chk('printed: 709.5 x $158.70 - $99,000 ($k)', (709.5 * 158.70 - 99000) / 1e3, 13.6, .05, 'the same 709.5 NVDA had cost'); chk('printed: 709.5 x $142.23 - $99,000 ($k)', (709.5 * 142.23 - 99000) / 1e3, 1.9, .05); chk('printed: $99,000 / 709.5', 99000 / 709.5, 139.53, .005)
for h in (60, 900): chk(f'Metric ahead before Monday at {h}s (diff, bp > 0)', int(bp(at('metric', ST, SUN, h)) - bp(at('v3', ST, SUN, h)) > 0), 1, 0, 'also ahead 1 and 15 minutes')
chk('NVDA 5-min move at the jump %', (T5[0][int(utc(23, 14))][0] / T5[0][int(utc(23, 13, 55))][0] - 1) * 100, 17, .6, 'jumped 17% in five minutes'); chk('slide %', (PF / price(ST) - 1) * 100, -24, .5, 'fell 24%')
print('== the gap'); q = inw(vt, G0, G1); g = at('v3', G0, G1); PG = price(G1)
chk('Metric swaps inside the gap', int(((mt > G0 + 5) & (mt < G1 - 5)).sum()), 0, 0, 'no swaps for 94 minutes'); chk('gap minutes', (G1 - G0) / 60, 94, .5, 'the 94 minutes'); chk('v3 swaps', int(q.sum()), 25702, 0, '25,702 swaps'); chk('v3 $M', g[1] / 1e6, 16.3, .05, '$16.3M'); chk('v3 at trade $k', g[0] / 1e3, 6.5, .05, '$6.5k'); x = vs_hold('v3', G0, G1, PG); chk('v3 vs hold $k', x / 1e3, -64.4, .05, '$64.4k behind'); chk('v3 vs hold % of size', x / tv(G0, G1) * 100, -3.2, .05, '3.2% of the pool'); V_ = float(N(G0 + 5) * price(G0) + Us(G0 + 5)); chk('Metric pool value after the big fill $k', V_ / 1e3, 695, 2, "Metric's roughly $695k"); chk('scaled: behind holding $k', x / tv(G0, G1) * V_ / 1e3, -22, .5, 'about $22k behind'); chk('scaled: earned at trades $k', g[0] / tv(G0, G1) * V_ / 1e3, 2, .5, 'about $2k at'); chk('Metric NVDA sold Sun 8pm to gap', -mn[inw(mt, SUN, G0 + 5)].sum(), 1405, .5, '1,405 NVDA')
chk('fee identity: 0.05% x volume = 4 x protocol take ($k)', abs(0.0005 * wv[1] - 4 * float((cu + cn * vp)[inw(vt, ST, END)].sum())) / 1e3, 0, .05, 'Its fee is 0.05% of each trade'); chk('printed: 3 x $10.7k = $32.1k', 3 * 10.7, 32.1, .001, 'three times the protocol'); chk('printed: 0.05% x $85.7M x 3/4 ($k)', .0005 * 85.7e3 * .75, 32.1, .05)
chk('Uniswap protocol take $k', float((cu + cn * vp)[inw(vt, ST, END)].sum()) / 1e3, 10.7, .05, '$10.7k'); chk('Metric + curator take $k', -float(np.where(isn, sg * sp, sg)[inw(st_, ST, END)].sum()) / 1e3, 2.1, .05, '$2.1k')
print('== second mentions and the first piece')
chk('TL;DR: 5 min, Metric', bp(at('metric', ST, SUN, 300)), 8.4, .051, 'still up 8.4 bp'); chk('Metric, % of average size', hm / mtv * 100, -2.6, .05, '2.6% of the pool')
chk('slide, again', (PF / price(ST) - 1) * 100, -24, .5, 'a 24% fall'); chk('$135 is close to the price just before the jump (13:50 UTC)', price(utc(23, 13, 50)), 135, 1.5, 'at $135, close to')
chk('10%+ gaps, again', sum(x >= .10 for x in gp), 12, 0, 'opened 10% or more'); chk('95% range, again', hi, 13.3, .4, '95% range of 7.7')
P1 = json.load(open(os.path.join(M, 'periods.json')))['week']; chk('first piece: LPs % (its periods.json)', P1['lp_pct'], -4.1, .05, 'between −4.1%'); chk('first piece: holding %', P1['hodl_pct'], -1.1, .05, 'and −1.1% in our first piece')
chk('first piece gap = this gap', P1['diff'] - hm, 0, 1)
print('== where a propAMM still loses')
i = int(np.argmin(np.where(abs(mt - G0) < 5, mn, 0))); chk('big fill price', -mu[i] / mn[i], 139.53, .005, '$139.53 each'); chk('market price at that second', mp[i], 142.23, .005, '$142.23')
def split(pool, a, b):
    if pool == 'v3': q = inw(vt, a, b); n, u, p, t = vn[q], vu[q], vp[q], vt[q]
    else: q = inw(mt, a, b); n, u, p, t = mn[q], mu[q], mp[q], mt[q]
    p5 = PX(np.minimum(t + 300, END)); return float((n * (p5 - p)).sum()), float((n * (PE - p5)).sum())
s1, s2 = split('metric', ST, END); chk('Metric: within 5 min $k', s1 / 1e3, -9.4, .05, '−$9.4k arrived within five minutes'); chk('Metric: after $k', s2 / 1e3, -9.4, .05, 'and −$9.4k after')
chk('Metric: within 5 min, before Monday $k', split('metric', ST, SUN)[0] / 1e3, 1.8, .05, 'a gain of $1.8k')
u1, u2 = split('v3', ST, END); chk('Uniswap: within 5 min $k', u1 / 1e3, -82.5, .05, '−$82.5k arrived within five minutes'); chk('Uniswap: after $k', u2 / 1e3, 89.1, .05, '+$89.1k after')
q = inw(mt, ST, END); chk('split adds up, Metric: at trade + within 5 min + after + fees = vs holding', float((mn[q] * mp[q] + mu[q]).sum()) + s1 + s2 + float(np.where(isn, sg * PE, sg)[inw(st_, ST, END)].sum()) - hm, 0, .01)
q = inw(vt, ST, END); chk('split adds up, Uniswap', float((vn[q] * vp[q] + vu[q]).sum()) + u1 + u2 - float((cu + cn * PE)[q].sum()) - hv, 0, .01)
c5 = sorted(T5[0].items()); mv = np.array([abs(c / o - 1) for _, (o, c) in c5]); chk('days of 5-minute data', (c5[-1][0] - c5[0][0]) / 86400, 17, .5, 'In 17 days')
chk('5-minute moves of 2%+', int((mv >= .02).sum()), 18, 0, '2% or more within a five-minute window 18 times'); chk('5-minute moves of 3%+', int((mv >= .03).sum()), 5, 0, '3% or more 5 times')
fast = lambda t: np.array([abs(T5[0][int(x // 300 * 300)][1] / T5[0][int(x // 300 * 300)][0] - 1) >= .01 if int(x // 300 * 300) in T5[0] else False for x in t])
q = inw(mt, ST, END); chk('Metric volume in fast windows %', abs(mu[q][fast(mt[q])]).sum() / abs(mu[q]).sum() * 100, 2, .5, 'Metric did only 2% of its volume'); q = inw(vt, ST, END); chk('Uniswap volume in fast windows %', abs(vu[q][fast(vt[q])]).sum() / abs(vu[q]).sum() * 100, 27, .5, 'Uniswap did 27%')
if '--chain' in sys.argv:
    print('== chain'); from rpc import rpc
    P = '0xd4eb21209c4d6093f80b5b84f5c45cc093ea14a3'; F = '0x1f7d7550b1b028f7571e69a784071f0205fd2efa'; z = lambda a: '0' * 24 + a; call = lambda to, d: int(rpc('eth_call', [{'to': to, 'data': d}, 'latest']), 16)
    chk('official factory returns this pool', call(F, '0x1698ee82' + z('5fc5360d0400a0fd4f2af552add042d716f1d168') + z('d0601ce157db5bdc3162bbac2a2c8af5320d9eec') + hex(500)[2:].zfill(64)) == int(P, 16), 1, 0); chk('fee, 1e-6', call(P, '0xddca3f43'), 500, 0, 'Uniswap v3 with a 0.05% fee')
    sl = rpc('eth_call', [{'to': P, 'data': '0x3850c7bd'}, 'latest'])[2:]; chk('feeProtocol (4 and 4 = a quarter each way)', int(sl[320:384], 16), 68, 0); SW = '0xc42079f94a6350d7e6235f29174924f928cc2ac818eb64fed8004e115fbcca67'
    for b in (115400000, 117000000, 118600000, 120500000, 121520000, 121900000):
        L = rpc('eth_getLogs', [{'address': P, 'topics': [SW], 'fromBlock': hex(b), 'toBlock': hex(b + 4999)}]); w = [r for r in raw if b <= r[0] < b + 5000]
        same = {(int(l['blockNumber'], 16), int(l['logIndex'], 16), int(l['data'][2:66], 16) % 2**256) for l in L} == {(r[0], r[1], int(r[5]) % 2**256) for r in w}; chk(f'swaps in blocks {b}+5000 identical ({len(w)})', same, 1, 0)
# ---- every number in the article must be checked above, or be a definition listed here
import re
DEFS = ['INSERT IMAGE: 1_scale', 'INSERT IMAGE: 2_edge', 'INSERT IMAGE: 3_lp', '## 1.', '## 2.', '## 3.', '## 4.', '## 5.', '1. **Lag', '2. **Traders', '3. **Plain', '(1 and 2)', '(3)', 'Uniswap v3 with a 0.05% fee',  # fee is checked on chain with --chain
        'Nov 16 to Tuesday morning Nov 24', 'Monday Nov 23', 'Sunday 8 pm ET', '13:55:46 UTC', '1, 5 and 15 minutes', 'Nov 20, 18:06 UTC', '5-minute candles', '1-minute after',
        'five-minute window', 'five-minute windows that moved 1% or more', 'resampled whole hours 4,000 times', 'from Nov 6', 'Nov 2016 to Nov 2026', 'sections 1 and 3', 'section 5', 'Robinhood Chain',
        'Monday Nov 16', 'ended at $163', 'Below about $157', 'Two pools', 'two pools', '24/7', 'v3', 'every 13 days', 'All 109 checks', 'Nov 16 to Sun Nov 22']
spans = [(m.start(), m.end()) for t in TEXTS + DEFS for m in re.finditer(re.escape(t), ART)]
loose = [m.group() for m in re.finditer(r'(?<![0-9A-Za-z])\$?[−+-]?\d(?:[\d,]*\d)?(?:\.\d+)?', ART[:ART.index('## Method')]) if not any(a <= m.start() and m.end() <= b for a, b in spans)]
chk('numbers in the article that no check covers (' + ', '.join(loose) + ')', len(loose), 0, 0)
print(f'\n{ok} passed, {len(bad)} failed', bad); sys.exit(bool(bad))
