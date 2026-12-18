"""Follow-up checks: day-level ranges, price where the ranking flips, jump frequency, what 'kept quoting' might have cost. -> data/extra.json"""
import math, itertools, io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from analyze import *
X = {}; V3 = [x for x in V3 if x['t'] < END]; lastt = AT[-1] - 60; BIG = max((x for x in MS if G0 - 5 <= x['t'] <= G0 + 5), key=lambda x: abs(x['u']))
# fees: at the trade price vs at the end price
f0 = sum(x['fu'] + x['fn']*x['p'] for x in V3); fe = sum(x['fu'] + x['fn']*px(END) for x in V3); X['fee'] = dict(flat=R['week']['v3']['vol']*.0005, at_trade=f0*.75, at_end=fe*.75); print('fees', X['fee'])
# percentages on starting value
m, v = R['week']['metric'], R['week']['v3']; Va = mN0*px(START) + mU0; Vv = N0*px(START) + U0; print('start value metric %.0f gap %.2f%% | v3 %.0f gap %.2f%%' % (Va, m['vs_hold']/Va*100, Vv, v['vs_hold']/Vv*100))
# vs holding at any end price: linear in P
def line(nm):
    if nm == 'v3': return sum(x['n'] - x['fn']/4 for x in V3), sum(x['u'] - x['fu']/4 for x in V3)
    s = [e for e in MF if e[1] == 'sweep']; return sum(x['n'] for x in MS) + sum(e[2] for e in s), sum(x['u'] for x in MS) + sum(e[3] for e in s)
(a, b), (c, d) = line('metric'), line('v3'); Tm, Tv = m['tvl'], v['tvl']
X['flip_usd'] = (d - b)/(a - c); X['flip_pct'] = (d/Tv - b/Tm)/(a/Tm - c/Tv); X['zero_metric'] = -b/a; X['zero_v3'] = -d/c
print('slope', a, c, 'equal in $ at', X['flip_usd'], 'equal in % of size at', X['flip_pct'], 'metric=hold at', X['zero_metric'], 'v3=hold at', X['zero_v3'])
for P in (135, px(END)): print(P, 'metric', a*P + b, (a*P+b)/Tm*100, 'v3', c*P + d, (c*P+d)/Tv*100, 'lead', a*P + b - c*P - d)
print('big fill at trade %.0f, 5m %.0f, end %.0f; week without it %.0f' % (BIG['n']*BIG['p'] + BIG['u'], BIG['n']*px(BIG['t']+300) + BIG['u'], BIG['n']*px(END) + BIG['u'], m['vs_hold'] - BIG['n']*px(END) - BIG['u']))
# by day
H = {}
for nm, S in (('v3', V3), ('metric', MS)):
    for x in S:
        if x['t'] < SUN: q = H.setdefault(min(int(x['t']//86400), int(utc(22)//86400)), [0.]*4); i = 2*(nm == 'metric'); q[i] += x['n']*px(x['t']+300) + x['u'] - ((x['fu'] + x['fn']*x['p'])/4 if nm == 'v3' else 0); q[i+1] += abs(x['u'])
mt = mcut(START, SUN, 1)[0]/sum(q[3] for q in H.values())
for k, q in sorted(H.items()): print(dt.datetime.fromtimestamp(k*86400, dt.timezone.utc).date(), 'metric %.1f v3 %.1f diff %.1f' % ((q[2]/q[3]-mt)*1e4, q[0]/q[1]*1e4, (q[2]/q[3]-mt-q[0]/q[1])*1e4))
ks = list(H)
D = []
for s in itertools.combinations_with_replacement(ks, len(ks)):      # every possible resample, with its probability
    w = math.factorial(len(ks))
    for k in set(s): w //= math.factorial(s.count(k))
    z = [sum(t) for t in zip(*(H[k] for k in s))]; D.append(((z[2]/z[3]-mt-z[0]/z[1])*1e4, w))
D.sort(); tot = sum(w for _, w in D)
def pc(q):
    c = 0
    for x, w in D:
        c += w
        if c >= q*tot: return x
X['day_ci'] = [pc(.025), pc(.975)]; print('day-level 95%', X['day_ci'], 'days', len(ks))
# jump frequency: opening gaps, NVDA daily
y = J('yahoo_nvda_10y.json')['chart']['result'][0]; q = y['indicators']['quote'][0]; T = [(t, o, c, h, l) for t, o, c, h, l in zip(y['timestamp'], q['open'], q['close'], q['high'], q['low']) if o and c]
g = [(dt.datetime.fromtimestamp(T[i][0], dt.timezone.utc).date().isoformat(), T[i][1]/T[i-1][2]-1) for i in range(1, len(T))]; print('days', len(g), g[0][0], g[-1][0])
for th in (.05, .08, .1, .15, .17): z = [r for r in g if abs(r[1]) >= th]; print('gap >=', th, len(z), 'up', sum(r[1] > 0 for r in z), [(r[0], round(r[1]*100, 1)) for r in z][-30:])
X['gaps'] = {str(th): sum(abs(r[1]) >= th for r in g) for th in (.05, .08, .1, .15)}; X['gap_days'] = len(g); X['gap_from'] = g[0][0]; X['gap_to'] = g[-1][0]
# break-even
e = sum(x['n']*px(x['t']+300) + x['u'] for x in MS if x['t'] < SUN) - mcut(START, SUN, 1)[0]; days = (SUN - START)/86400; f = -(BIG['n']*px(BIG['t']+300) + BIG['u']); print('earned', e, 'in days', days, 'cost', f, 'break-even every', f/e*days, 'days')
X['breakeven_days'] = f/e*days
# if Metric had kept quoting
q = [p for p in mpath if p[0] <= G0][-1]; n = mN0 + sum(e[2] for e in MEV if e[0] <= G0 + 2); u = mU0 + sum(e[3] for e in MEV if e[0] <= G0 + 2); gp = R['gap']['v3']; V = n*px(G0) + u
print('metric after the fill: NVDA %.0f USDG %.0f value %.0f | after gap' % (n, u, V)); gv = [x for x in V3 if G0 <= x['t'] < G1]
print('v3 gap vs hold', gp['vs_hold'], gp['vs_hold']/gp['tvl']*100, '% -> scaled', gp['vs_hold']/gp['tvl']*V, 'edge scaled', gp['net']/gp['tvl']*V, 'fee only scaled', sum(x['fu']+x['fn']*x['p'] for x in gv)*.75/gp['tvl']*V)
up = [x for x in gv if x['n'] < 0]; print('v3 sold', sum(x['n'] for x in up), 'bought', sum(x['n'] for x in gv if x['n'] > 0))
X['kept_quoting'] = gp['vs_hold']/gp['tvl']*V; X['metric_gap_value'] = V; X['edge_scaled'] = gp['net']/gp['tvl']*V
# path of v3 vs hold inside the gap, first 5/10/30 minutes
for mnt in (5, 10, 20, 35, 60, 94):
    w = [x for x in gv if x['t'] < G0 + mnt*60]; P = px(min(G0 + mnt*60, G1)); print(mnt, 'min: price %.1f v3 vs hold %.0f vol %.1fM net NVDA %.0f' % (P, sum(x['n']*P + x['u'] - (x['fu'] + x['fn']*P)/4 for x in w), sum(abs(x['u']) for x in w)/1e6, sum(x['n'] for x in w)))
json.dump(X, open('extra.json', 'w'), indent=1)
