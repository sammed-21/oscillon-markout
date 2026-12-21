"""Four PNGs from data/final.json and data/results.json, in the house style:
warm paper, serif titles, burnt orange for the subject (Metric), cobalt for the benchmark (Uniswap v3)."""
import os, glob, json, datetime as dt
H = os.path.dirname(os.path.abspath(__file__)); J = lambda f: json.load(open(os.path.join(H, 'data', f)))
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, matplotlib.dates as md
from matplotlib import font_manager as fm
F, R = J('final.json'), J('results.json')

# palette
PAPER, STONE, ORANGE, TERRA, INK, SLATE, RULE, COBALT = '#FAF8F5', '#F3EFEA', '#C2410C', '#EA580C', '#1C1917', '#78716C', '#E7E5E4', '#2563EB'
# fonts: Georgia (titles), Inter (labels), Menlo (numbers); fall back quietly if a machine lacks them
for p in glob.glob(os.path.expanduser('~/Library/Fonts/Inter_18pt-*.ttf')) + glob.glob('/Library/Fonts/Inter_18pt-*.ttf'): fm.fontManager.addfont(p)
have = {f.name for f in fm.fontManager.ttflist}
pick = lambda *names: next((n for n in names if n in have), 'DejaVu Sans')
SERIF, SANS, MONO = pick('Georgia', 'DejaVu Serif'), pick('Inter 18pt', 'Inter', 'Helvetica', 'DejaVu Sans'), pick('Menlo', 'DejaVu Sans Mono')
plt.rcParams.update({'font.family': SANS, 'font.size': 14, 'text.color': INK, 'axes.edgecolor': SLATE, 'axes.linewidth': .8, 'axes.labelcolor': SLATE,
                     'xtick.color': SLATE, 'ytick.color': SLATE, 'xtick.labelcolor': INK, 'axes.facecolor': PAPER, 'figure.facecolor': PAPER, 'savefig.facecolor': PAPER,
                     'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True, 'grid.color': RULE, 'grid.linewidth': 1, 'axes.axisbelow': True})

U = lambda d, h=0, m=0: dt.datetime(2026, 11, d, h, m); D = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc).replace(tzinfo=None)
SRC = 'Data: Robinhood Chain events, Metric 0xbc64…eedc and Uniswap v3 0.05% 0xd4eb…14a3; Hyperliquid xyz:NVDA candles.'
NAMES = (('metric', 'Metric', ORANGE), ('v3', 'Uniswap v3', COBALT)); pc = lambda v, d=1: f'{v:+.{d}f}%'.replace('-', '−')

def head(f, t, s):
    """Orange marker bar, serif title, sans subtitle, hairline above the source line."""
    f.add_artist(plt.Line2D([.04, .085], [.975, .975], color=ORANGE, lw=4, transform=f.transFigure, solid_capstyle='butt'))
    f.text(.04, .95, t, fontsize=24, family=SERIF, color=INK, va='top')
    f.text(.04, .875, s, fontsize=14, color=SLATE, va='top')
    f.add_artist(plt.Line2D([.04, .96], [.055, .055], color=RULE, lw=1, transform=f.transFigure))
    f.text(.04, .02, SRC, fontsize=10.5, color=SLATE)

# 1 scale
f, ax = plt.subplots(1, 3, figsize=(16, 8)); f.subplots_adjust(left=.05, right=.97, top=.72, bottom=.12, wspace=.22); w = R['week']
for a, (t, g, fmt) in zip(ax, (('Traded in the week', lambda r: r['vol'] / 1e6, '${:.1f}M'), ('Average money in the pool', lambda r: r['tvl'] / 1e6, '${:.2f}M'), ('Volume per $1 in the pool', lambda r: r['turn'], '${:.0f}'))):
    a.set_facecolor(STONE)
    for i, (k, n, c) in enumerate(NAMES): v = g(w[k]); a.bar(i, v, width=.5, color=c); a.text(i, v, fmt.format(v), ha='center', va='bottom', fontsize=19, family=MONO, fontweight='bold', color=INK)
    a.set_xticks([0, 1], ['Metric', 'Uniswap v3'], fontsize=15); a.set_yticks([]); a.grid(False); [a.spines[s].set_visible(False) for s in ('left', 'bottom')]
    a.tick_params(axis='x', length=0, pad=8); a.set_title(t, loc='left', fontsize=16, family=SERIF, color=INK, pad=22); a.set_xlim(-.6, 1.6); a.set_ylim(0, max(g(w[k]) for k, _, _ in NAMES) * 1.18)
head(f, 'The normal pool did nine times the volume on three times the money', 'NVDA/USDG on Robinhood Chain, Mon Nov 16 to Tue morning Nov 24, 2026'); f.savefig(f'{H}/1_scale.png', dpi=110); plt.close(f)

# 2 horizon
f, a = plt.subplots(figsize=(16, 9)); f.subplots_adjust(left=.08, right=.86, top=.78, bottom=.13); hs = (0, 60, 300, 900); X = range(4)
for k, n, c in NAMES:
    q = [F['net'][f'before_mon_{h}'] for h in hs]; y = [r[f'{k}_bp'] for r in q]
    a.fill_between(X, [r[f'{k}_ci'][0] for r in q], [r[f'{k}_ci'][1] for r in q], color=c, alpha=.12, lw=0); a.plot(X, y, color=c, lw=2.5, marker='o', ms=9, mec=PAPER, mew=2)
    for i, v in zip(X, y): a.annotate(f'{v:+.1f}'.replace('-', '−'), (i, v), xytext=(0, 13), textcoords='offset points', ha='center', fontsize=14, family=MONO, color=INK)
    a.text(3.08, y[-1], n, fontsize=16, fontweight='bold', color=INK, va='center')
a.axhline(0, color=INK, lw=1); a.set_xticks(list(X), ['At the trade', '1 minute later', '5 minutes later', '15 minutes later'], fontsize=15); a.set_ylabel('What LPs kept, bp of volume')
a.tick_params(length=0); a.spines['left'].set_visible(False)
head(f, "Before Monday, Metric's edge lasted. The normal pool's faded", 'Every trade Nov 16 to Sun Nov 22, 8 pm ET, re-valued at the 24/7 price later on. After fees taken by others. Shading: 95% range.'); f.savefig(f'{H}/2_edge_after_trade.png', dpi=110); plt.close(f)

# 3 path
def paths(a, lw):
    for k, n, c in NAMES: p = F['path'][k]; a.plot([D(q[0]) for q in p], [q[2] for q in p], color=c, lw=lw)
f, a = plt.subplots(figsize=(16, 9)); f.subplots_adjust(left=.08, right=.84, top=.78, bottom=.11); a.axvspan(U(20, 21), U(23, 1), color=STONE, zorder=0); paths(a, 2.2); a.axhline(0, color=INK, lw=1)
for k, n, c in NAMES: p = F['path'][k][-1]; a.text(D(p[0]) + dt.timedelta(hours=3), p[2], f'{n}\n{pc(p[2])}', fontsize=16, fontweight='bold', color=INK, va='center')
a.text(U(21, 23), 9.2, 'Weekend', ha='center', color=SLATE, family=SERIF, style='italic'); a.annotate('Mon 13:55 UTC:\nNVDA jumps 17%', xy=(U(23, 13, 55), -1.2), xytext=(U(22, 3), -2.6), ha='center', color=INK, arrowprops=dict(arrowstyle='-', color=SLATE))
a.set_ylabel("LPs vs holding, % of the pool's average size"); a.yaxis.set_major_formatter(lambda v, _: pc(v, 0) if v else '0'); a.xaxis.set_major_formatter(md.DateFormatter('%a %d')); a.set_ylim(-11, 10.5); a.set_yticks([-10, -5, 0, 5, 10])
a.tick_params(length=0); a.spines['left'].set_visible(False)
head(f, 'One jump reversed the ranking', 'LPs against simply holding what they put in, from Mon Nov 16. After fees taken by others. Times UTC.'); f.savefig(f'{H}/3_lp_vs_hold.png', dpi=110); plt.close(f)

# cover (1500 x 600, X's article header ratio)
f = plt.figure(figsize=(15, 6))
f.add_artist(plt.Line2D([.06, .11], [.86, .86], color=ORANGE, lw=5, transform=f.transFigure, solid_capstyle='butt'))
f.text(.06, .80, 'propAMM vs normal AMM', fontsize=34, family=SERIF, color=INK, va='top')
f.text(.06, .68, 'Two NVDA pools, one week: LPs vs just holding', fontsize=17, color=SLATE, va='top')
a = f.add_axes([.06, .08, .66, .52]); a.set_facecolor(PAPER); paths(a, 3.2); a.axhline(0, color=SLATE, lw=1.2)
a.set_xticks([]); a.set_yticks([]); a.grid(False); [s.set_visible(False) for s in a.spines.values()]
for k, n, c in NAMES: p = F['path'][k][-1]; a.text(D(p[0]) + dt.timedelta(hours=4), p[2], f'{n} {pc(p[2])}', fontsize=24, fontweight='bold', color=INK, va='center', clip_on=False)
f.savefig(f'{H}/cover.png', dpi=100)
