"""Step 3: markout curve, volume-weighted bp of volume by horizon, for
  (a) before Sun Nov 22 8 pm ET, (b) full week, (c) full week without the 13:55:46 $99k fill.

Main line (D2): swaps-only markout on the SAME swaps at every horizon (those with all six horizons).
Check: per-horizon version (every swap that has that horizon).
Fee collections (curve decision, Dec 30): a separate flat line per group = fees collected in the group's window,
in bp of the group's volume. Swaps-only + fee line must reproduce Article 2 (+6.3 bp at the trade, +8.4 bp at +5m
before Monday; -6.0 bp at +5m for the week).
Writes out/curve.json and markout_curve.png.
"""
import os, json, math
from common import *

SW = swaps(); F = big_fill(SW)
def price(name, t): return px_15(t) if name in COARSE else (px_fine(t) if t < FINE_LAST else None)
for x in SW: x['m'] = {n: (None if price(n, x['t'] + h) is None else x['dnvda'] * price(n, x['t'] + h) + x['dusdg']) for n, h in HORIZONS}

# window end and fee collections exactly as Article 2 defines them
TR = J(A1, 'transfers.json'); SWEEP = {x['tx'] for x in J(A1, 'sweeps.json')}
END = float(int(max(btime(r['blk']) for r in TR['rows'])))
sweeps = [(btime(r['blk']), (1 if r['side'] == 'in' else -1) * r['amt'], r['tok']) for r in TR['rows'] if r['tx'] in SWEEP]
fees = lambda a, b: sum(q * (px_fine(t) if tok == 'NVDA' else 1) for t, q, tok in sweeps if a <= t < b)

GROUPS = {'a': ('(a) before Sun 8 pm ET', WEEK0, SUN, lambda x: True),
          'b': ('(b) full week', WEEK0, END, lambda x: True),
          'c': ('(c) week without the $99k fill', WEEK0, END, lambda x: x is not F)}
NAMES = [n for n, _ in HORIZONS]
res = {}
for k, (label, a, b, keep) in GROUPS.items():
    xs = [x for x in SW if a <= x['t'] < b and keep(x)]
    fixed = [x for x in xs if all(x['m'][n] is not None for n in NAMES)]
    V = sum(x['usd'] for x in fixed)
    main = {n: sum(x['m'][n] for x in fixed) / V * 1e4 for n in NAMES}
    per = {}
    for n in NAMES:
        ys = [x for x in xs if x['m'][n] is not None]; per[n] = sum(x['m'][n] for x in ys) / sum(x['usd'] for x in ys) * 1e4
    usd = {n: sum(x['m'][n] for x in fixed) for n in NAMES}
    fee_usd = fees(a, b)
    res[k] = dict(label=label, swaps=len(xs), fixed=len(fixed), volume=V, main_bp=main, main_usd=usd, per_horizon_bp=per,
                  fee_usd=fee_usd, fee_bp=fee_usd / V * 1e4)

print(f'window end (Article 2 definition): {iso(END)} UTC; fee collections in window: {sum(1 for t, *_ in sweeps if WEEK0 <= t < END)} transfers')
print(f'\n{"":<34}' + ''.join(f'{n:>9}' for n in NAMES) + f'{"fees":>9}')
for k, r in res.items():
    print(f'{r["label"]:<34}' + ''.join(f'{r["main_bp"][n]:>+9.2f}' for n in NAMES) + f'{r["fee_bp"]:>+9.2f}   bp  ({r["fixed"]:,} of {r["swaps"]:,} swaps, ${r["volume"]:,.0f})')
    print(f'{"   $":<34}' + ''.join(f'{r["main_usd"][n]:>9,.0f}' for n in NAMES) + f'{r["fee_usd"]:>9,.0f}')

fails = []
def chk(name, got, want, tol):
    ok = abs(got - want) <= tol; fails.append(name) if not ok else None
    print(f"{'ok  ' if ok else 'FAIL'} {name:<66} got {got:>9.2f}  want {want:>6}")
print('\n== swaps-only + fee line reproduces Article 2')
chk('(a) at the trade: swaps-only + fees, bp', res['a']['main_bp']['0'] + res['a']['fee_bp'], 6.3, 0.051)
chk('(a) +5m: swaps-only + fees, bp', res['a']['main_bp']['5m'] + res['a']['fee_bp'], 8.4, 0.051)
chk('(b) +5m: swaps-only + fees, bp (Article 2 uses all 25,430 swaps here)', (sum(x['m']['5m'] for x in SW) + res['b']['fee_usd']) / sum(x['usd'] for x in SW) * 1e4, -6.0, 0.051)
chk('(b) at the trade, all swaps, $ (Article 1 pricing)', sum(x['m']['0'] for x in SW), 5869, 0.5)
print('\n== check: fixed set vs per-horizon version (largest difference per group, bp)')
for k, r in res.items():
    d = max(abs(r['main_bp'][n] - r['per_horizon_bp'][n]) for n in NAMES)
    print(f'  {r["label"]:<34} max |fixed - per-horizon| = {d:.3f} bp  (at {max(NAMES, key=lambda n: abs(r["main_bp"][n] - r["per_horizon_bp"][n]))})')
print('\n== check: +4h / +24h with 1h candles instead of 15m (E1: report gaps > 1 bp)')
for k, (label, a, b, keep) in GROUPS.items():
    fixed = [x for x in SW if a <= x['t'] < b and keep(x) and all(x['m'][n] is not None for n in NAMES)]; V = sum(x['usd'] for x in fixed)
    for n, h in HORIZONS:
        if n not in COARSE: continue
        alt = sum(x['dnvda'] * px_60(x['t'] + h) + x['dusdg'] for x in fixed) / V * 1e4; g = res[k]['main_bp'][n] - alt
        res[k].setdefault('check_1h_bp', {})[n] = alt
        print(f'  {label:<34} {n:>3}: 15m {res[k]["main_bp"][n]:+.2f}  1h {alt:+.2f}  gap {g:+.2f} bp{"   <-- above 1 bp" if abs(g) > 1 else ""}')
print(f'\n{len(fails)} failed' if fails else '\nall checks pass')
os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
json.dump(res, open(os.path.join(HERE, 'out', 'curve.json'), 'w'), indent=1)

# ---------------- chart (house style: paper, orange subject, cobalt comparison, Georgia titles) ----------------
import glob, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
PAPER, STONE, ORANGE, TERRA, INK, SLATE, RULE, COBALT = '#FAF8F5', '#F3EFEA', '#C2410C', '#EA580C', '#1C1917', '#78716C', '#E7E5E4', '#2563EB'
for p in glob.glob(os.path.expanduser('~/Library/Fonts/Inter_18pt-*.ttf')) + glob.glob('/Library/Fonts/Inter_18pt-*.ttf'): fm.fontManager.addfont(p)
have = {f.name for f in fm.fontManager.ttflist}; pick = lambda *n: next((x for x in n if x in have), 'DejaVu Sans')
SERIF, SANS, MONO = pick('Georgia', 'DejaVu Serif'), pick('Inter 18pt', 'Inter', 'Helvetica', 'DejaVu Sans'), pick('Menlo', 'DejaVu Sans Mono')
plt.rcParams.update({'font.family': SANS, 'font.size': 14, 'text.color': INK, 'axes.edgecolor': SLATE, 'axes.labelcolor': SLATE, 'xtick.color': SLATE, 'ytick.color': SLATE,
                     'xtick.labelcolor': INK, 'axes.facecolor': PAPER, 'figure.facecolor': PAPER, 'savefig.facecolor': PAPER, 'axes.spines.top': False,
                     'axes.spines.right': False, 'axes.grid': True, 'grid.color': RULE, 'axes.axisbelow': True})
# x: log10(seconds); "at the trade" (0 s) has no log position, so it sits one step left of 5m behind an axis break
XS = {n: (math.log10(h) if h else 1.85) for n, h in HORIZONS}; LBL = {'0': 'At the\ntrade', '5m': '5 min', '15m': '15 min', '1h': '1 hour', '4h': '4 hours', '24h': '24 hours'}
STY = {'a': (COBALT, '-', 'Before Sun 8 pm ET'), 'b': (ORANGE, '-', 'Full week'), 'c': (TERRA, (0, (5, 2)), 'Full week without the $99k fill')}
f, ax = plt.subplots(figsize=(16, 9)); f.subplots_adjust(left=.08, right=.80, top=.78, bottom=.14)
for k, (c, ls, name) in STY.items():
    r = res[k]; X = [XS[n] for n in NAMES]; Y = [r['main_bp'][n] for n in NAMES]
    ax.plot(X, Y, color=c, ls=ls, lw=2.5, marker='o', ms=8, mec=PAPER, mew=2, zorder=3)
    ax.plot([XS['0'], XS['24h']], [r['fee_bp']] * 2, color=c, ls=':', lw=1.5, zorder=2)
# end labels, nudged apart so they never overlap (min 4.4 bp between label centres)
ends = sorted(((res[k]['main_bp']['24h'], k) for k in STY), reverse=True); ly = []
for v, k in ends: ly.append(min(v, ly[-1] - 4.4) if ly else v)
for (v, k), y in zip(ends, ly):
    ax.text(XS['24h'] + .08, y, f'{STY[k][2]}\n{v:+.1f} bp'.replace('-', '−'), fontsize=14, color=INK, va='center', fontweight='bold')
for n in NAMES[:-1]:                       # direct labels on the full-week line only (selective)
    v = res['b']['main_bp'][n]; ax.annotate(f'{v:+.1f}'.replace('-', '−'), (XS[n], v), xytext=(0, -20), textcoords='offset points', ha='center', fontsize=13, family=MONO, color=INK)
fl = res['b']['fee_bp']; ax.text(XS['0'], -24, f'Dotted lines: fees collected for Metric,\n{fl:+.1f} bp of volume (week), {res["a"]["fee_bp"]:+.1f} bp (before Sun).\nThey are not in the swap lines.'.replace('-', '−'), fontsize=12, color=SLATE, va='top', linespacing=1.4)
ax.axhline(0, color=INK, lw=1); ax.set_xticks([XS[n] for n in NAMES], [LBL[n] for n in NAMES], fontsize=14)
ax.set_xlim(1.65, 5.05); ax.set_ylabel('What LPs kept, bp of volume (swaps only)'); ax.tick_params(length=0); ax.spines['left'].set_visible(False)
ax.text((XS['0'] + XS['5m']) / 2, ax.get_ylim()[0], '//', ha='center', va='center', color=SLATE, fontsize=14, clip_on=False)
f.add_artist(plt.Line2D([.04, .085], [.975, .975], color=ORANGE, lw=4, transform=f.transFigure, solid_capstyle='butt'))
f.text(.04, .95, 'How long the inventory risk lasts after a trade', fontsize=24, family=SERIF, color=INK, va='top')
f.text(.04, .875, 'Metric NVDA/USDG, Nov 16 to Nov 24, 2026. Each swap re-valued at the 24/7 price later on. Horizon on a log scale.',
       fontsize=14, color=SLATE, va='top')
f.add_artist(plt.Line2D([.04, .96], [.055, .055], color=RULE, lw=1, transform=f.transFigure))
f.text(.04, .02, 'Data: Robinhood Chain events, Metric 0xbc64…eedc; Hyperliquid xyz:NVDA candles (1m/5m to 1h, 15m for 4h and 24h).', fontsize=10.5, color=SLATE)
f.savefig(os.path.join(HERE, 'markout_curve.png'), dpi=110); plt.close(f)
print('wrote markout_curve.png, out/curve.json')
