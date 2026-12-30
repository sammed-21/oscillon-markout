"""Step 2: per-swap LP markouts at 0, +5m, +15m, +1h, +4h, +24h (USD and bp of notional). No curve yet.

LP markout of a swap at horizon h = dNVDA * P(t+h) + dUSDG   (dX = into the pool; > 0 means LPs gained)
  bp = markout / |dUSDG| * 1e4.   h = 0 is Article 1's "pricing" for that swap.
Prices: 0..1h Article 1's 1m/5m (missing if t+h falls in the partial 05:25 candle or past it);
        4h, 24h the complete 15m candles (E1: main), 1h candles as a check.
Swap times: Article 1's interpolation (E2), checked against exact block times for a sample.
Writes out/markouts.csv (derived, regenerable).
"""
import os, csv, statistics as st
from common import *
from fetch_block_times import sample, OUT as BT

SW = swaps(); F = big_fill(SW)
def price(name, t):
    if name in COARSE: return px_15(t)
    return px_fine(t) if t < FINE_LAST else None
def markout(x, name, h, t=None, pf=price):
    p = pf(name, (x['t'] if t is None else t) + h)
    return None if p is None else x['dnvda'] * p + x['dusdg']
for x in SW: x['m'] = {n: markout(x, n, h) for n, h in HORIZONS}

os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
with open(os.path.join(HERE, 'out', 'markouts.csv'), 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['blk', 'li', 'tx', 't_unix', 'dnvda', 'dusdg', 'notional_usd'] + [f'm_{n}_usd' for n, _ in HORIZONS] + [f'm_{n}_bp' for n, _ in HORIZONS])
    for x in SW: w.writerow([x['blk'], x['li'], x['tx'], f"{x['t']:.3f}", x['dnvda'], x['dusdg'], x['usd']] + ['' if x['m'][n] is None else f"{x['m'][n]:.6f}" for n, _ in HORIZONS] + ['' if x['m'][n] is None else f"{x['m'][n] / x['usd'] * 1e4:.4f}" for n, _ in HORIZONS])
print(f'wrote out/markouts.csv: {len(SW):,} rows')

fails = []
def chk(name, got, want, tol):
    ok = abs(got - want) <= tol; fails.append(name) if not ok else None
    print(f"{'ok  ' if ok else 'FAIL'} {name:<70} got {got:>12,.2f}  want {want:>10,}")

print('\n== reproduce published numbers')
chk('Article 1: week pricing (sum of 0 markouts), $', sum(x['m']['0'] for x in SW), 5869, 0.5)
chk('Article 1: week pricing, bp of volume', sum(x['m']['0'] for x in SW) / sum(x['usd'] for x in SW) * 1e4, 6.3, 0.05)
# Article 2's numbers subtract the fee collections (sweeps) made inside the window; add them to reproduce
SWEEP = {x['tx'] for x in J(A1, 'sweeps.json')}; TR = J(A1, 'transfers.json')
sweeps = [(btime(r['blk']), (1 if r['side'] == 'in' else -1) * r['amt'], r['tok']) for r in TR['rows'] if r['tx'] in SWEEP]
def a2(a, b, n, with_sweeps):
    xs = [x for x in SW if a <= x['t'] < b]; v = sum(x['usd'] for x in xs); s = sum(x['m'][n] for x in xs)
    if with_sweeps: s += sum(q * (px_fine(t) if tok == 'NVDA' else 1) for t, q, tok in sweeps if a <= t < b)
    return s / v * 1e4
for n, want in (('0', 6.3), ('5m', 8.4)):
    chk(f'Article 2: before Monday, {n}, bp (swaps + fee collections)', a2(WEEK0, SUN, n, True), want, 0.051)
    print(f'      same, swaps only (no fee collections): {a2(WEEK0, SUN, n, False):+.2f} bp')
chk('Article 2: full week, 5m, bp (swaps + fee collections)', a2(WEEK0, FINE_LAST, '5m', True), -6.0, 0.051)
chk('Article 2: $99k fill at the trade, $k', F['m']['0'] / 1e3, -1.9, 0.05)
chk('Article 2: $99k fill 5 min later, $k', F['m']['5m'] / 1e3, -13.6, 0.05)

print('\n== E1: 15m (main) vs 1h (check) prices at +4h and +24h')
for n, h in HORIZONS:
    if n not in COARSE: continue
    d = [(px_15(x['t'] + h) / px_60(x['t'] + h) - 1) * 1e4 for x in SW]
    big = sum(abs(v) > 1 for v in d)
    alt = sum(x['dnvda'] * px_60(x['t'] + h) + x['dusdg'] for x in SW); main = sum(x['m'][n] for x in SW); V = sum(x['usd'] for x in SW)
    q = sorted(abs(v) for v in d)
    print(f'  {n:>3}: |price gap| median {st.median(q):.2f} bp, 95th pct {q[int(.95 * len(q))]:.2f} bp, max {q[-1]:.2f} bp; '
          f'swaps with gap > 1 bp: {big:,} of {len(d):,}')
    print(f'       week total markout: 15m ${main:,.0f} ({main / V * 1e4:+.2f} bp)  vs  1h ${alt:,.0f} ({alt / V * 1e4:+.2f} bp)  diff ${main - alt:,.0f} ({(main - alt) / V * 1e4:+.2f} bp)')

print('\n== E1 follow-up: where 1m/5m prices also exist, how far is each coarse price from the fine one?')
for n, h in HORIZONS:
    if n not in COARSE: continue
    xs = [x for x in SW if x['t'] + h < FINE_LAST]; V = sum(x['usd'] for x in xs)
    for lab, pf in (('15m', px_15), ('1h', px_60)):
        d = sorted(abs(pf(x['t'] + h) / px_fine(x['t'] + h) - 1) * 1e4 for x in xs)
        tot = sum(x['dnvda'] * (pf(x['t'] + h) - px_fine(x['t'] + h)) for x in xs)
        print(f'  {n:>3}, {lab:>3} vs fine ({len(xs):,} swaps): per swap median {st.median(d):.2f} bp, 95th pct {d[int(.95 * len(d))]:.2f}, max {d[-1]:.2f};'
              f'  total markout diff ${tot:+,.0f} ({tot / V * 1e4:+.2f} bp)')
# which swaps carry the 24h 15m-vs-1h difference
d24 = sorted(SW, key=lambda x: -abs(x['dnvda'] * (px_15(x['t'] + 86400) - px_60(x['t'] + 86400))))
tot24 = sum(x['dnvda'] * (px_15(x['t'] + 86400) - px_60(x['t'] + 86400)) for x in SW)
top = sum(x['dnvda'] * (px_15(x['t'] + 86400) - px_60(x['t'] + 86400)) for x in d24[:10])
print(f'  24h 15m-vs-1h total diff ${tot24:+,.0f}; the 10 largest swap contributions: ${top:+,.0f}')
for x in d24[:3]: print(f'     {iso(x["t"])} -> +24h {iso(x["t"] + 86400)}  NVDA {x["dnvda"]:+.1f}  15m {px_15(x["t"] + 86400):.2f}  1h {px_60(x["t"] + 86400):.2f}')

print('\n== E2: interpolated vs exact block times')
if not os.path.exists(BT): print('  data/block_times_check.json missing: run fetch_block_times.py')
else:
    T = {int(k): v for k, v in J(BT).items()}; rnd, big = sample(SW)
    for label, idx in (('random 200', rnd), ('>= $10k', big)):
        xs = [SW[i] for i in idx]; err = sorted(x['t'] - T[x['blk']] for x in xs); ae = sorted(abs(e) for e in err)
        print(f'  {label} ({len(xs)} swaps): error interp - exact, s: min {err[0]:+.2f}  median {st.median(err):+.2f}  max {err[-1]:+.2f}; '
              f'|error| median {st.median(ae):.2f}, 95th pct {ae[int(.95 * len(ae))]:.2f}, max {ae[-1]:.2f}')
        # exact block time is a whole second; the swap happened somewhere inside it, so +0.5 s is the midpoint
        for n, h in (('0', 0), ('5m', 300)):
            a = sum(x['m'][n] for x in xs); b = sum(markout(x, n, h, T[x['blk']] + 0.5) for x in xs); v = sum(x['usd'] for x in xs)
            pc = sorted(abs(markout(x, n, h, T[x['blk']] + 0.5) - x['m'][n]) / x['usd'] * 1e4 for x in xs)
            print(f'      {n:>2}: total ${a:,.0f} -> ${b:,.0f} (change ${b - a:+,.0f}, {(b - a) / v * 1e4:+.2f} bp of their volume); '
                  f'per-swap |change| median {st.median(pc):.2f} bp, max {pc[-1]:.2f} bp')
    print(f'  $99k fill: interpolated {iso(F["t"])}, exact {iso(T[F["blk"]])}; '
          f'0: ${F["m"]["0"]:,.0f} -> ${markout(F, "0", 0, T[F["blk"]] + .5):,.0f};  5m: ${F["m"]["5m"]:,.0f} -> ${markout(F, "5m", 300, T[F["blk"]] + .5):,.0f}')
print(f'\n{len(fails)} failed' if fails else '\nall checks pass')
