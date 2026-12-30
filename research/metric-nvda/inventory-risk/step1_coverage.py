"""Step 1: how many swaps have a price at each horizon? (no markouts yet)

A horizon is available if a candle covers t+h. Nothing is extrapolated.
  0, 5m, 15m, 1h : Article 1's fine prices (1m, else 5m).
       strict  = t+h before 05:25:00 Nov 24 (drops the partial last 1m/5m candle)
       lenient = any candle covers t+h (what Article 1 does for the end mark)
  4h, 24h        : the complete 15m candles fetched Dec 30 (D1).
Groups: (a) before Sun 8 pm ET, (b) full week, (c) week without the 13:55:46 $99k fill.
"""
from common import *

SW = swaps(); F = big_fill(SW)
print(f'swaps {len(SW):,}   first {iso(SW[0]["t"])}   last {iso(SW[-1]["t"])} UTC')
print(f'$99k fill: {iso(F["t"])} UTC  blk {F["blk"]}  NVDA {F["dnvda"]:.1f}  USDG {F["dusdg"]:,.2f}')

def has(x, name, h, rule):
    t = x['t'] + h
    if name in COARSE: return px_15(t) is not None
    if px_fine(t) is None: return False
    return rule == 'lenient' or t < FINE_LAST

G = {'(a) before Sun 8pm ET': [x for x in SW if x['t'] < SUN], '(b) full week': SW, '(c) week w/o $99k fill': [x for x in SW if x is not F]}
for rule in ('strict', 'lenient'):
    print(f'\n== {rule} rule for 0 / 5m / 15m / 1h')
    print(f'{"group":<26}{"swaps":>8}' + ''.join(f'{n:>8}' for n, _ in HORIZONS) + f'{"all six":>9}{"$ vol all six":>16}{"of vol":>8}')
    for g, xs in G.items():
        cnt = [sum(has(x, n, h, rule) for x in xs) for n, h in HORIZONS]
        full = [x for x in xs if all(has(x, n, h, rule) for n, h in HORIZONS)]
        v, vf = sum(x['usd'] for x in xs), sum(x['usd'] for x in full)
        print(f'{g:<26}{len(xs):>8,}' + ''.join(f'{c:>8,}' for c in cnt) + f'{len(full):>9,}{vf:>16,.0f}{vf / v * 100:>7.2f}%')

# which swaps fall out, and why
print('\n== swaps missing a horizon (strict rule), by horizon')
for n, h in HORIZONS:
    miss = [x for x in SW if not has(x, n, h, 'strict')]
    if miss: print(f'  {n:>4}: {len(miss):>4} swaps, ${sum(x["usd"] for x in miss):>10,.0f}, trade times {iso(miss[0]["t"])} -> {iso(miss[-1]["t"])}')
print(f'  $99k fill has every horizon (strict): {all(has(F, n, h, "strict") for n, h in HORIZONS)}')

# data-quality facts about the fine candles the horizons rely on
m1 = sum(1 for x in SW for n, h in HORIZONS if n not in COARSE and x['t'] + h >= min(C1) and interp(C1, 60, x['t'] + h) is None and has(x, n, h, 'lenient'))
print(f'\nprice look-ups inside the 1m period that fell back to 5m (missing 1m candle): {m1}')
print(f'1m candles {len(C1)}  span {iso(min(C1))} -> {iso(max(C1))};  gaps in 1m: {sum(1 for a, b in zip(sorted(C1), sorted(C1)[1:]) if b - a != 60)}')
print(f'5m candles {len(C5)}  span {iso(min(C5))} -> {iso(max(C5))};  gaps in 5m: {sum(1 for a, b in zip(sorted(C5), sorted(C5)[1:]) if b - a != 300)}')

# check that the strict 0 horizon still reproduces Article 1's pricing number before going further
at0 = sum(x['dnvda'] * px_fine(x['t']) + x['dusdg'] for x in SW)
at0s = sum(x['dnvda'] * px_fine(x['t']) + x['dusdg'] for x in SW if x['t'] < FINE_LAST)
print(f'\nhorizon 0, all swaps (Article 1 rule): ${at0:,.2f}   (Article 1: $5,869)')
print(f'horizon 0, strict rule only:          ${at0s:,.2f}   difference ${at0 - at0s:,.2f}')
