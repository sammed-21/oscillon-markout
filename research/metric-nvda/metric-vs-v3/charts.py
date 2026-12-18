"""Four PNGs from data/final.json and data/results.json."""
import os, json, datetime as dt
H = os.path.dirname(os.path.abspath(__file__)); J = lambda f: json.load(open(os.path.join(H, 'data', f)))
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, matplotlib.dates as md
F, R = J('final.json'), J('results.json')
SURF, INK, INK2, MUTED, GRID, AXIS, BLUE, ORG = '#fcfcfb', '#0b0b0b', '#52514e', '#898781', '#e1e0d9', '#c3c2b7', '#2a78d6', '#eb6834'
plt.rcParams.update({'font.size': 14, 'axes.edgecolor': AXIS, 'axes.labelcolor': INK2, 'xtick.color': INK2, 'ytick.color': INK2, 'axes.facecolor': SURF, 'figure.facecolor': SURF, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': .8, 'axes.axisbelow': True})
U = lambda d, h=0, m=0: dt.datetime(2026, 11, d, h, m); D = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc).replace(tzinfo=None)
SRC = 'Data: Robinhood Chain events, Metric 0xbc64…eedc and Uniswap v3 0.05% 0xd4eb…14a3; Hyperliquid xyz:NVDA candles.'
def head(f, t, s): f.text(.04, .955, t, fontsize=21, fontweight='bold', color=INK, va='top'); f.text(.04, .89, s, fontsize=14, color=INK2, va='top'); f.text(.04, .02, SRC, fontsize=10.5, color=MUTED)
NAMES = (('metric', 'Metric', BLUE), ('v3', 'Uniswap v3', ORG)); pc = lambda v, d=1: f'{v:+.{d}f}%'.replace('-', '−')
# 1 scale
f, ax = plt.subplots(1, 3, figsize=(16, 8)); f.subplots_adjust(left=.05, right=.97, top=.74, bottom=.12, wspace=.22); w = R['week']
for a, (t, g, fm) in zip(ax, (('Traded in the week', lambda r: r['vol'] / 1e6, '${:.1f}M'), ('Average money in the pool', lambda r: r['tvl'] / 1e6, '${:.2f}M'), ('Volume per $1 in the pool', lambda r: r['turn'], '${:.0f}'))):
    for i, (k, n, c) in enumerate(NAMES): v = g(w[k]); a.bar(i, v, width=.5, color=c); a.text(i, v, fm.format(v), ha='center', va='bottom', fontsize=19, fontweight='bold', color=INK)
    a.set_xticks([0, 1], ['Metric', 'Uniswap v3'], fontsize=15); a.set_yticks([]); a.grid(False); a.spines['left'].set_visible(False); a.set_title(t, loc='left', fontsize=16, color=INK, pad=22); a.set_xlim(-.6, 1.6)
head(f, 'The normal pool did nine times the volume on three times the money', 'NVDA/USDG on Robinhood Chain, Mon Nov 16 to Tue morning Nov 24, 2026'); f.savefig(f'{H}/1_scale.png', dpi=110); plt.close(f)
# 2 horizon
f, a = plt.subplots(figsize=(16, 9)); f.subplots_adjust(left=.08, right=.86, top=.8, bottom=.13); hs = (0, 60, 300, 900); X = range(4)
for k, n, c in NAMES:
    q = [F['net'][f'before_mon_{h}'] for h in hs]; y = [r[f'{k}_bp'] for r in q]
    a.fill_between(X, [r[f'{k}_ci'][0] for r in q], [r[f'{k}_ci'][1] for r in q], color=c, alpha=.14, lw=0); a.plot(X, y, color=c, lw=2.5, marker='o', ms=9)
    for i, v in zip(X, y): a.annotate(f'{v:+.1f}'.replace('-', '−'), (i, v), xytext=(0, 12), textcoords='offset points', ha='center', fontsize=14, color=INK)
    a.text(3.08, y[-1], n, fontsize=16, fontweight='bold', color=INK, va='center')
a.axhline(0, color=INK2, lw=1.2); a.set_xticks(list(X), ['At the trade', '1 minute later', '5 minutes later', '15 minutes later'], fontsize=15); a.set_ylabel('What LPs kept, bp of volume')
head(f, "Before Monday, Metric's edge lasted. The normal pool's faded", 'Every trade Nov 16 to Sun Nov 22, 8 pm ET, re-valued at the 24/7 price later on. After fees taken by others. Shading: 95% range.'); f.savefig(f'{H}/2_edge_after_trade.png', dpi=110); plt.close(f)
# 3 path
def paths(a, lw):
    for k, n, c in NAMES: p = F['path'][k]; a.plot([D(q[0]) for q in p], [q[2] for q in p], color=c, lw=lw)
f, a = plt.subplots(figsize=(16, 9)); f.subplots_adjust(left=.08, right=.84, top=.8, bottom=.11); a.axvspan(U(20, 21), U(23, 1), color='#efeee9', zorder=0); paths(a, 2.2); a.axhline(0, color=INK2, lw=1.2)
for k, n, c in NAMES: p = F['path'][k][-1]; a.text(D(p[0]) + dt.timedelta(hours=3), p[2], f'{n}\n{pc(p[2])}', fontsize=16, fontweight='bold', color=INK, va='center')
a.text(U(21, 23), 9.2, 'Weekend', ha='center', color=INK2); a.annotate('Mon 13:55 UTC:\nNVDA jumps 17%', xy=(U(23, 13, 55), -1.2), xytext=(U(22, 3), -2.6), ha='center', color=INK, arrowprops=dict(arrowstyle='-', color=MUTED))
a.set_ylabel("LPs vs holding, % of the pool's average size"); a.yaxis.set_major_formatter(lambda v, _: pc(v, 0) if v else '0'); a.xaxis.set_major_formatter(md.DateFormatter('%a %d')); a.set_ylim(-11, 10.5); a.set_yticks([-10, -5, 0, 5, 10])
head(f, 'One jump reversed the ranking', 'LPs against simply holding what they put in, from Mon Nov 16. After fees taken by others. Times UTC.'); f.savefig(f'{H}/3_lp_vs_hold.png', dpi=110); plt.close(f)
# cover
f = plt.figure(figsize=(15, 6)); a = f.add_axes([.06, .08, .68, .84]); paths(a, 3.2); a.axhline(0, color=AXIS, lw=1.5); a.set_xticks([]); a.set_yticks([]); a.grid(False); [s.set_visible(False) for s in a.spines.values()]
for k, n, c in NAMES: p = F['path'][k][-1]; a.text(D(p[0]) + dt.timedelta(hours=4), p[2], f'{n} {pc(p[2])}', fontsize=25, fontweight='bold', color=INK, va='center', clip_on=False)
f.savefig(f'{H}/cover.png', dpi=100)
