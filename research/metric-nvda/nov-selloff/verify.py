"""Independent check of every number in X_article.md.

Reads only the raw files in data/ (and ../data/ for the five earlier weekends). Shares no code with
week.py / week2.py / week3.py / periods.py: block times, the 24/7 reference price, pool balances and every
period are recomputed here from scratch, and each published figure is one assertion.

    python3 verify.py            # offline: hash check + recompute + assert
    python3 verify.py --chain    # also re-check the on-chain spot facts against Robinhood Chain's public RPC
    python3 verify.py --hashes   # (re)write data/SHA256SUMS after a deliberate data refresh

Three kinds of check:
  1. numeric: each recomputed figure against the value the article states, with a tolerance no wider than the
     article's rounding (a tolerance that could hide a sign error fails on its own);
  2. text: the recomputed figure, formatted the way the article prints it, must appear in X_article.md verbatim,
     so the article can't drift from the data;
  3. --chain: facts re-read from Robinhood Chain, independent of every file in data/.
"""
import json, os, sys, bisect, hashlib, statistics, datetime as dt
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, 'data'); D0 = os.path.join(HERE, '..', 'data')
J = lambda *p: json.load(open(os.path.join(*p)))
utc = lambda y, m, d, h=0, mi=0, s=0: int(dt.datetime(y, m, d, h, mi, s, tzinfo=dt.timezone.utc).timestamp())
fails = []; n_ok = 0
ART = open(os.path.join(HERE, 'X_article.md')).read()
def chk(name, got, want, tol):
    global n_ok
    ok = abs(got - want) <= tol and (want == 0 or tol < abs(want))   # tolerance must never be able to flip a sign
    print(f"{'ok  ' if ok else 'FAIL'} {name:<62} got {got:>14,.4f}   article {want:>12,}")
    if ok: n_ok += 1
    else: fails.append(name)

# ---------- 0. raw-data hashes ----------
RAW = [os.path.join('data', f) for f in ('swaps.json', 'transfers.json', 'sweeps.json', 'anchors.json', 'hl_1m.json', 'hl_5m.json', 'hl_15m.json', 'hl_funding.json', 'yahoo_1d.json')] + \
      [os.path.join('..', 'data', f) for f in ('sw1016.json', 'sw1023.json', 'sw1030.json', 'sw1106.json', 'sw1113.json', 'hl15m.json', 'yahoo_nvda.json')]
sha = lambda p: hashlib.sha256(open(os.path.join(HERE, p), 'rb').read()).hexdigest()
SUMS = os.path.join(D, 'SHA256SUMS')
if '--hashes' in sys.argv:
    open(SUMS, 'w').write(''.join(f'{sha(p)}  {p}\n' for p in RAW)); print('wrote', SUMS); sys.exit(0)
print('== raw data hashes')
if os.path.exists(SUMS):
    for line in open(SUMS):
        h, p = line.split(); chk(f'sha256 {p}', float(sha(p) == h), 1, 0)
else: print('  no data/SHA256SUMS yet (run with --hashes)')

# ---------- 1. raw inputs ----------
SW = sorted(J(D, 'swaps.json'), key=lambda x: (x['blk'], x['li']))
TR = J(D, 'transfers.json'); A = J(D, 'anchors.json'); AB = [a for a, _ in A]; AT = [t for _, t in A]
C1 = {c['t'] // 1000: c for c in J(D, 'hl_1m.json')}; C5 = {c['t'] // 1000: c for c in J(D, 'hl_5m.json')}
C15 = {c['t'] // 1000: c for c in J(D, 'hl_15m.json')}

def btime(b):                      # block -> unix time, linear between anchors ~1,000 blocks apart
    i = min(bisect.bisect_right(AB, b) - 1, len(AB) - 2)
    return AT[i] + (AT[i + 1] - AT[i]) * (b - AB[i]) / (AB[i + 1] - AB[i])
def px(t):                         # 24/7 reference: open->close inside the 1m candle, else the 5m candle
    for C, w in ((C1, 60), (C5, 300)):
        s = int(t) - int(t) % w
        if s in C: o, c = float(C[s]['o']), float(C[s]['c']); return o + (c - o) * (t - s) / w
    raise KeyError(t)
SUN = utc(2026, 11, 23, 1); P_SUN = float(C15[SUN]['c'])     # Sun 8 pm ET mark: close of the first 15m candle after it
mark = lambda t: P_SUN if t == SUN else px(t)

for x in SW: x['t'] = btime(x['blk']); x['ref'] = px(x['t']); x['fill'] = -x['dusdg'] / x['dnvda']
sgn = lambda r: 1 if r['side'] == 'in' else -1
swap_tx = {x['tx'] for x in SW}
SWEEP = {x['tx'] for x in J(D, 'sweeps.json')}   # fee collection (factory.collectPoolFees): protocol + curator share, a cost to LPs

# ---------- 2. swaps reconcile with token transfers ----------
print('== swaps vs transfers')
ev_tx = defaultdict(lambda: [0., 0.]); tr_tx = defaultdict(lambda: [0., 0.])
for x in SW: ev_tx[x['tx']][0] += x['dnvda']; ev_tx[x['tx']][1] += x['dusdg']
for r in TR['rows']: tr_tx[r['tx']][r['tok'] == 'USDG'] += sgn(r) * r['amt']
mism = sum(1 for t in ev_tx if abs(ev_tx[t][0] - tr_tx[t][0]) > 1e-9 or abs(ev_tx[t][1] - tr_tx[t][1]) > 0.005)
chk('swap events', len(SW), 25430, 0)
chk('swap transactions', len(ev_tx), 25419, 0)
chk('swap transactions whose event amounts != transfers', mism, 0, 0)
VOL = sum(abs(x['dusdg']) for x in SW)
chk('volume, $M', VOL / 1e6, 9.3, 0.05)

# ---------- 3. pricing (at trade), fees, gap to the 24/7 price ----------
print('== pricing')
at = lambda w: sum(x['dnvda'] * x['ref'] + x['dusdg'] for x in w)
win = lambda a, b: [x for x in SW if a <= x['t'] < b]
gap = lambda w: statistics.median(abs(x['fill'] / x['ref'] - 1) * 1e4 for x in w)
chk('week pricing, $', at(SW), 5869, 0.5)
chk('week pricing, bp of volume', at(SW) / VOL * 1e4, 6.3, 0.05)
days = [at(win(utc(2026, 11, d), utc(2026, 11, d + 1))) for d in range(16, 24)]
chk('days with positive pricing (of 8)', sum(v > 0 for v in days), 7, 0)
chk('median gap trade vs 24/7 price, week, bp', gap(SW), 9.4, 0.05)
chk('median gap, Fri Nov 20 14:30-21:00 UTC session, bp', gap(win(utc(2026, 11, 20, 14, 30), utc(2026, 11, 20, 21))), 13.2, 0.05)

# ---------- 4. pool balances and LP vs holding per period ----------
print('== LP vs holding')
EV = [(x['t'], 'swap', x['dnvda'], x['dusdg']) for x in SW]
for r in TR['rows']:
    if r['tx'] not in swap_tx:
        EV.append((btime(r['blk']), 'sweep' if r['tx'] in SWEEP else 'lp', sgn(r) * r['amt'] if r['tok'] == 'NVDA' else 0., sgn(r) * r['amt'] if r['tok'] == 'USDG' else 0.))
EV.sort(key=lambda e: e[0])
netN = sum(sgn(r) * r['amt'] for r in TR['rows'] if r['tok'] == 'NVDA'); netU = sum(sgn(r) * r['amt'] for r in TR['rows'] if r['tok'] == 'USDG')
N0, U0 = TR['bal_at_end']['NVDA'] - netN, TR['bal_at_end']['USDG'] - netU
END = int(EV[-1][0])
def period(a, b):
    N = N0 + sum(e[2] for e in EV if e[0] < a); U = U0 + sum(e[3] for e in EV if e[0] < a)
    Pa, Pb = mark(a), mark(b); Va = N * Pa + U; dep = pr = inv = sw = sw_t = 0.; hN, hU = N, U
    for t, kind, dn, du in (e for e in EV if a <= e[0] < b):
        p = px(t)
        if kind == 'swap': pr += dn * p + du; inv += dn * (Pb - p)
        elif kind == 'lp': dep += dn * p + du; hN += dn; hU += du
        else: sw += dn * Pb + du; sw_t += dn * p + du
        N += dn; U += du
    Vb = N * Pb + U; lp = Vb - Va - dep; hold = hN * Pb + hU - Va - dep
    return dict(Pa=Pa, Pb=Pb, Va=Va, Vb=Vb, dep=dep, lp=lp, hold=hold, pr=pr, inv=inv, sw=sw, sw_t=sw_t)
R = {k: period(*v) for k, v in dict(slide=(utc(2026, 11, 16), utc(2026, 11, 20, 21)), weekend=(utc(2026, 11, 20, 21), SUN),
                                     jump=(SUN, END), week=(utc(2026, 11, 16), END)).items()}
for k, r in R.items():
    chk(f'{k}: identity (LP - hold) - (pricing + inventory + sweeps), $', (r['lp'] - r['hold']) - (r['pr'] + r['inv'] + r['sw']), 0, 0.01)
chk('pool value chains slide end -> weekend start, $', R['slide']['Vb'] - R['weekend']['Va'], 0, 0.01)
chk('pool value chains weekend end -> jump start, $', R['weekend']['Vb'] - R['jump']['Va'], 0, 0.01)
pct = lambda r, k: r[k] / r['Va'] * 100
for k, lpw, hw, dk in (('slide', -19.2, -27.3, 40.8), ('weekend', 3.9, 2.5, 8.1), ('jump', 8.0, 12.9, -33.2)):
    chk(f'{k}: LPs %', pct(R[k], 'lp'), lpw, 0.05); chk(f'{k}: holding %', pct(R[k], 'hold'), hw, 0.05)
    chk(f'{k}: LPs vs holding, $k', (R[k]['lp'] - R[k]['hold']) / 1e3, dk, 0.05)
chk('week: LPs %', pct(R['week'], 'lp'), -4.1, 0.05); chk('week: holding %', pct(R['week'], 'hold'), -1.1, 0.05)
chk('week: LPs vs holding, $k', (R['week']['lp'] - R['week']['hold']) / 1e3, -15.1, 0.05)
chk('week: pricing, $k', R['week']['pr'] / 1e3, 5.9, 0.05)
chk('week: inventory, $k', R['week']['inv'] / 1e3, -18.8, 0.05)
chk('week: swept out, $k (marked at period end)', -R['week']['sw'] / 1e3, 2.1, 0.05)
chk('week: swept out, $ (valued when swept)', -R['week']['sw_t'], 2053, 0.5)
chk('week: sweeps', len({r['tx'] for r in TR['rows'] if r['tx'] in SWEEP}), 8, 0)
chk('weekend: swept out, $', -R['weekend']['sw'], 438, 0.5)
chk('slide: NVDA 24/7 move, %', (R['slide']['Pb'] / R['slide']['Pa'] - 1) * 100, -24, 0.5)
chk('jump: NVDA 24/7 move, %', (R['jump']['Pb'] / R['jump']['Pa'] - 1) * 100, 23, 0.5)
chk('slide: net NVDA bought from pool', -sum(x['dnvda'] for x in win(utc(2026, 11, 16), utc(2026, 11, 20, 21))), 1245, 0.5)
chk('slide: LP net deposits, $k', R['slide']['dep'] / 1e3, 166, 0.5)
chk('weekend: LP net deposits, $k', R['weekend']['dep'] / 1e3, 76, 0.5)
chk('jump: pool value at start, $k', R['jump']['Va'] / 1e3, 671, 0.5)

# ---------- 5. the Nov 20 weekend ----------
print('== Nov 20 weekend')
w = win(utc(2026, 11, 20, 21), SUN); nN = sum(x['dnvda'] for x in w)
yq = J(D, 'yahoo_1d.json')['chart']['result'][0]; YC = {dt.datetime.utcfromtimestamp(t).strftime('%m-%d'): c for t, c in zip(yq['timestamp'], yq['indicators']['quote'][0]['close'])}
chk('weekend swaps', len(w), 6473, 0); chk('weekend volume, $M', sum(abs(x['dusdg']) for x in w) / 1e6, 1.94, 0.005)
chk('weekend LP result, $', nN * P_SUN + sum(x['dusdg'] for x in w), 8499, 0.5)
chk('weekend pricing, $', at(w), 1855, 0.5)
chk('weekend inventory, $', sum(x['dnvda'] * (P_SUN - x['ref']) for x in w), 6644, 0.5)
chk('weekend net NVDA into pool', nN, 528, 0.5)
b_ = [x for x in w if x['dnvda'] > 0]; s_ = [x for x in w if x['dnvda'] < 0]
chk('weekend NVDA bought by pool', sum(x['dnvda'] for x in b_), 7708, 0.5)
chk('weekend avg 24/7 price of pool buys', sum(x['dnvda'] * x['ref'] for x in b_) / sum(x['dnvda'] for x in b_), 130.27, 0.005)
chk('weekend NVDA sold by pool', -sum(x['dnvda'] for x in s_), 7179, 0.5)
chk('weekend avg 24/7 price of pool sells', sum(x['dnvda'] * x['ref'] for x in s_) / sum(x['dnvda'] for x in s_), 130.99, 0.005)
chk('Nasdaq Fri Nov 20 close', YC['11-20'], 125.53, 0.005); chk('Sun 8 pm ET 24/7 mark', P_SUN, 133.17, 0.005)
chk('Fri close -> Sun 8 pm, %', (P_SUN / YC['11-20'] - 1) * 100, 6, 0.5)
chk('Nasdaq Fri Nov 20 day, %', (YC['11-20'] / YC['11-19'] - 1) * 100, -14, 0.5)
chk('Nasdaq Mon Nov 23 day, %', (YC['11-23'] / YC['11-20'] - 1) * 100, 31, 0.5)

# ---------- 6. Monday: before the jump, the jump fill, the gap, the resume ----------
print('== Monday Nov 23')
fills = [x for x in SW if abs(x['dusdg'] - 99000) < 0.01]; f1, f2 = fills[0], fills[-1]
pre = win(SUN, f1['t'])
chk('overnight swaps before the jump fill: net NVDA bought', -sum(x['dnvda'] for x in pre), 695.6, 0.05)
chk('  lowest fill price', min(x['fill'] for x in pre), 131, 0.5); chk('  highest fill price', max(x['fill'] for x in pre), 138, 0.5)
chk('jump fill: NVDA', -f1['dnvda'], 709.5, 0.05); chk('jump fill: USDG', f1['dusdg'], 99000, 0.01); chk('jump fill: price', f1['fill'], 139.53, 0.005)
chk('overnight + jump fill: net NVDA', -sum(x['dnvda'] for x in pre) - f1['dnvda'], 1405, 0.5)
chk('  their inventory at the Tuesday mark, $k', sum(x['dnvda'] * (R['jump']['Pb'] - x['ref']) for x in pre + [f1]) / 1e3, -36.0, 0.05)
post = [x for x in SW if x['blk'] > f1['blk']]
chk('  swaps after the resume: inventory, $k', sum(x['dnvda'] * (R['jump']['Pb'] - x['ref']) for x in post) / 1e3, 4.6, 0.05)
chk('Tuesday-morning mark', R['jump']['Pb'], 163.36, 0.005)
m = C1[utc(2026, 11, 23, 13, 55)]
chk('13:55 minute low', float(m['l']), 135.91, 0.005); chk('13:55 minute high = close', float(m['h']), 143.66, 0.005)
chk('jump fill: LPs gave up vs 24/7 price at that second, $', -(f1['dnvda'] * f1['ref'] + f1['dusdg']), 1900, 50)
o0, o5 = float(C1[utc(2026, 11, 23, 13, 55)]['o']), float(C1[utc(2026, 11, 23, 14, 0)]['o'])
chk('13:55 open -> 14:00 open, %', (o5 / o0 - 1) * 100, 17, 0.5); chk('14:00 open', o5, 159, 1)
chk('swaps strictly between the two $99k fills', sum(1 for x in SW if f1['blk'] < x['blk'] < f2['blk']), 0, 0)
lp_tx = defaultdict(list)
for r in TR['rows']:
    if r['tx'] not in swap_tx and r['tx'] not in SWEEP: lp_tx[r['tx']].append(r)
wd = sorted((min(r['blk'] for r in rs), btime(min(r['blk'] for r in rs))) for rs in lp_tx.values() if all(r['side'] == 'out' for r in rs))
chk('LP withdrawal transactions in the gap', sum(1 for b, _ in wd if f1['blk'] < b < f2['blk']), 19, 0)
L = f2['t'] - f1['t']; t, cnt = utc(2026, 11, 16), []
while t + L <= END:
    if not (t < f2['t'] and t + L > f1['t']): cnt.append(sum(1 for _, tw in wd if t <= tw < t + L))
    t += L
chk('gap length, minutes (block-time interpolation)', L / 60, 94, 0.5)
chk('withdrawals per other 94-min window, median', statistics.median(cnt), 2, 0)
chk('withdrawals per other 94-min window, max', max(cnt), 13, 0)
chk('resume fill: NVDA', -f2['dnvda'], 582, 0.05); chk('resume fill: price', f2['fill'], 170.10, 0.005)
m2 = C1[int(f2['t']) - int(f2['t']) % 60]
chk('resume fill inside its minute range', float(float(m2['l']) <= f2['fill'] <= float(m2['h'])), 1, 0)
chk('both fills: same swap recipient', float(f1['recipient'] == f2['recipient']), 1, 0)

# ---------- 7. six weekends ----------
print('== six weekends')
W0 = {'sw1016.json': 1792368000, 'sw1023.json': 1792972800, 'sw1030.json': 1793581200, 'sw1106.json': 1794186000, 'sw1113.json': 1794790800}
H0 = {c['t'] // 1000: c for c in J(D0, 'hl15m.json')}; tot, vol = 0., 0.
for f, tend in W0.items():
    s = J(D0, f); pe = float(H0[tend]['c'])
    v = sum(x['dnvda'] for x in s) * pe + sum(x['dusdg'] for x in s); tot += v; vol += sum(abs(x['dusdg']) for x in s)
    chk(f'weekend {f[2:6]}: LP result positive', float(v > 0), 1, 0)
tot += nN * P_SUN + sum(x['dusdg'] for x in w); vol += sum(abs(x['dusdg']) for x in w)
chk('six weekends: LP result, $', tot, 18051, 0.5); chk('six weekends: volume, $M', vol / 1e6, 25.9, 0.05)
chk('six weekends: bp of volume', tot / vol * 1e4, 7, 0.05)
SWL = J(D, 'sweeps.json')
chk('first sweep (Nov 3 catch-up), $', SWL[0]['usd'], 2623, 0.5)
chk('every sweep split 75/25', float(all(abs(x['split'] - 0.75) < 1e-6 for x in SWL)), 1, 0)
WK = [(1793998800, 1794186000), (1794603600, 1794790800), (utc(2026, 11, 20, 21), SUN)]
chk('sweeps inside the last three weekend windows, $', sum(x['usd'] for x in SWL if any(a <= x['t'] < b for a, b in WK)), 1000, 10)
chk('no sweeps inside the first three weekend windows', float(not any(x['t'] < 1793390400 + 200000 for x in SWL)), 1, 0)

# ---------- 8. reference-price sensitivity: perp oracle instead of perp trades ----------
print('== oracle price instead of perp trade price')
PM = {x['time'] // 3600000 * 3600: float(x['premium']) for x in J(D, 'hl_funding.json')}   # hourly perp premium over oracle
def opx(t):                        # oracle estimate: trade-candle price with the premium of the hour containing t removed
    h = int(t) // 3600 * 3600 + 3600; return px(t) / (1 + PM[h])
OPR = sum(x['dnvda'] * opx(x['t']) + x['dusdg'] for x in SW)
OPe = R['week']['Pb']; OINV = sum(x['dnvda'] * (OPe - opx(x['t'])) for x in SW)
chk('oracle basis: week pricing, $k', OPR / 1e3, 6.5, 0.05); chk('oracle basis: week pricing, bp', OPR / VOL * 1e4, 7.0, 0.05)
chk('oracle basis: week inventory, $k', OINV / 1e3, -19.5, 0.05)
chk('oracle basis: LPs vs holding unchanged (same start/end marks), $', (OPR + OINV + R['week']['sw']) - (R['week']['lp'] - R['week']['hold']), 0, 0.01)
chk('perp premium over oracle that week, median bp', statistics.median(v for h, v in PM.items() if utc(2026, 11, 16) <= h <= END + 3600) * 1e4, 5, 0.5)

# ---------- 9. every recomputed figure, formatted as printed, must appear in the article ----------
print('== figures as printed in X_article.md')
k1 = lambda v: f'${abs(v) / 1e3:.1f}k'; k0 = lambda v: f'${abs(v) / 1e3:.0f}k'; d0 = lambda v: f'${abs(v):,.0f}'; d2 = lambda v: f'${v:,.2f}'
pc = lambda v, n=1: ('−' if v < 0 else '+') + f'{abs(v):.{n}f}%'; n0 = lambda v: f'{abs(v):,.0f}'; bp = lambda v: f'{v:.1f} bp'
def txt(name, s):
    global n_ok
    ok = s in ART
    print(f"{'ok  ' if ok else 'FAIL'} {'text: ' + name:<62} looks for  {s}")
    if ok: n_ok += 1
    else: fails.append('text: ' + name)
dk = lambda k: R[k]['lp'] - R[k]['hold']
for k, lab in (('slide', 'slide'), ('weekend', 'weekend'), ('jump', 'jump')):
    txt(f'{lab} line', f"LPs {pc(pct(R[k], 'lp'))}, holding {pc(pct(R[k], 'hold'))}. LPs did {k1(dk(k))} {'better' if dk(k) > 0 else 'worse'}.")
txt('week line', f"LPs {pc(pct(R['week'], 'lp'))}, holding {pc(pct(R['week'], 'hold'))}. LPs did {k1(dk('week'))} worse.")
txt('week headline', f"{pc(pct(R['week'], 'lp'))} against {pc(pct(R['week'], 'hold'))}")
txt('week decomposition', f"trailed holding by {k1(dk('week'))}: pricing +{k1(R['week']['pr'])}, inventory −{k1(R['week']['inv'])}")
txt('week gap without sweeps', f"the week's gap is {k1(dk('week') - R['week']['sw'])} instead of {k1(dk('week'))}")
txt('slide NVDA move', f"NVDA {pc((R['slide']['Pb'] / R['slide']['Pa'] - 1) * 100, 0)}"); txt('jump NVDA move', f"NVDA {pc((R['jump']['Pb'] / R['jump']['Pa'] - 1) * 100, 0)}")
txt('weekend NVDA move', f"NVDA {pc((R['weekend']['Pb'] / R['weekend']['Pa'] - 1) * 100, 0)}")
txt('LP deposits', f"(a net {k0(R['slide']['dep'])}) and over the weekend ({k0(R['weekend']['dep'])}), so the pool went into Monday worth {k0(R['jump']['Va'])}")
txt('fee collection in the week', f"{d0(R['week']['sw_t'])} over the week"); txt('fee collection, rounded', f"{k1(R['week']['sw'])} of fees collected for Metric")
txt('swaps and volume', f"{len(SW):,} swaps and ${VOL / 1e6:.1f}M of volume"); txt('swap txs', f"All {len(ev_tx):,} swap transactions match")
txt('pricing $', f"+{d0(at(SW))}"); txt('pricing bp', f"{bp(at(SW) / VOL * 1e4)} of volume"); txt('median gap', f"within {bp(gap(SW))} (median)")
txt('Friday gap', bp(gap(win(utc(2026, 11, 20, 14, 30), utc(2026, 11, 20, 21))))); txt('positive days', f"{sum(v > 0 for v in days)} of 8 days")
txt('weekend swaps/volume', f"{len(w):,} swaps and ${sum(abs(x['dusdg']) for x in w) / 1e6:.2f}M")
txt('weekend trading result', f"+{d0(nN * P_SUN + sum(x['dusdg'] for x in w))}: +{d0(at(w))} from pricing and +{d0(sum(x['dnvda'] * (P_SUN - x['ref']) for x in w))} from inventory")
txt('weekend buys', f"bought {n0(sum(x['dnvda'] for x in b_))} NVDA over the weekend at an average 24/7 price of {d2(sum(x['dnvda'] * x['ref'] for x in b_) / sum(x['dnvda'] for x in b_))}")
txt('weekend sells', f"sold {n0(-sum(x['dnvda'] for x in s_))} at {d2(sum(x['dnvda'] * x['ref'] for x in s_) / sum(x['dnvda'] for x in s_))}")
txt('weekend net NVDA', f"net {n0(nN)} NVDA"); txt('weekend fee collection', f"After the {d0(-R['weekend']['sw'])} of fees collected that weekend, LPs finished {k1(dk('weekend'))} ahead")
txt('Fri close -> Sun', f"{d2(YC['11-20'])} Friday close to {d2(P_SUN)} by Sunday 8 pm ET ({pc((P_SUN / YC['11-20'] - 1) * 100, 0)})")
txt('overnight NVDA', f"traders bought {n0(-sum(x['dnvda'] for x in pre))} NVDA overnight at ${min(x['fill'] for x in pre):.0f} to ${max(x['fill'] for x in pre):.0f}")
txt('jump fill', f"{-f1['dnvda']:.1f} more in one fill at {d2(f1['fill'])}"); txt('Tuesday mark', f"Tuesday morning's {d2(R['jump']['Pb'])}")
txt('1,405 NVDA cost', f"those {n0(-sum(x['dnvda'] for x in pre) - f1['dnvda'])} NVDA cost LPs {k1(sum(x['dnvda'] * (R['jump']['Pb'] - x['ref']) for x in pre + [f1]))}")
txt('after the jump', f"Trades after the jump won back {k1(sum(x['dnvda'] * (R['jump']['Pb'] - x['ref']) for x in post))}")
txt('jump minute range', f"({d2(float(m['l']))} to {d2(float(m['h']))})"); txt('five minutes later', f"opened at {d2(o5)} five minutes later")
txt('fill give-up', f"about ${round(-(f1['dnvda'] * f1['ref'] + f1['dusdg']), -2):,.0f} on this fill")
txt('gap withdrawals', f"logged {sum(1 for b, _ in wd if f1['blk'] < b < f2['blk'])} LP withdrawals"); txt('baseline', f"the median was {statistics.median(cnt):.0f}, and the busiest had {max(cnt)}")
txt('resume fill', f"{-f2['dnvda']:.0f} NVDA for $99,000 at {d2(f2['fill'])}")
txt('six weekends', f"+{d0(tot)} on ${vol / 1e6:.1f}M of weekend volume, about {tot / vol * 1e4:.0f} bp")
txt('catch-up sweep', f"{d0(SWL[0]['usd'])} catch-up"); txt('oracle line', f"pricing is +{k1(OPR)} and inventory −{k1(OINV)}")
for f in (f1, f2): txt(f"tx hash {f['tx'][:10]}", f['tx'])
# window-boundary sensitivity (stated in the article)
def lvh(a, b, Pb):                 # LP minus holding over [a, b) = swaps + fee collections marked at Pb
    return sum(dn * Pb + du for t, k, dn, du in EV if a <= t < b and k != 'lp')
f15 = [x for x in SW if SUN <= x['t'] < SUN + 900]
txt('first 15 min after Sun 8 pm: NVDA bought', f"{n0(-sum(x['dnvda'] for x in f15))} of them in the first 15 minutes after Sunday 8 pm ET")
txt('first 15 min: their share of the jump loss', f"which alone accounts for {k1(sum(x['dnvda'] * (R['jump']['Pb'] - x['ref']) for x in f15))} of the jump's loss")
chk('weekend barely changes with the line at 8:15 pm, $k', (dk('weekend') - lvh(utc(2026, 11, 20, 21), SUN + 900, P_SUN)) / 1e3, 0.1, 0.05)
txt('line at 8:15 pm', f"the jump shows −{k1(lvh(SUN + 900, END, R['jump']['Pb']))} and the weekend +{k1(lvh(utc(2026, 11, 20, 21), SUN + 900, P_SUN))}")
chk('jump LP vs hold from the identity = period result, $', lvh(SUN, END, R['jump']['Pb']) - dk('jump'), 0, 0.01)
last_swap = SW[-1]['t']
txt('end at last swap', f"Ending at the last swap instead ({dt.datetime.utcfromtimestamp(last_swap):%H:%M}, {d2(px(last_swap))}) makes the week −{k1(lvh(utc(2026, 11, 16), last_swap, px(last_swap)))}")
txt('window end', f"{dt.datetime.utcfromtimestamp(EV[-1][0]):%H:%M:%S} UTC, marked at {d2(R['week']['Pb'])}")

# ---------- 10. on-chain spot checks (optional, needs network) ----------
if '--chain' in sys.argv:
    print('== on-chain (Robinhood Chain public RPC)')
    import requests
    def rpc(m, p):
        for i in range(6):
            try:
                r = requests.post('https://rpc.mainnet.chain.robinhood.com', json={'jsonrpc': '2.0', 'id': 1, 'method': m, 'params': p}, timeout=60).json()
                return r['result']
            except Exception:
                if i == 5: raise
    POOL = '0xbc6426cdbce142dfbff33303dc0923509f61eedc'
    SWAP = '0x9734819749a91fc3be03ea83205f924ee08479bd3f0da48efc91d94d050cac1e'; WD = '0xf53d04bdbda6d88dd536895ec533833d3e09d0cbe2474fae32a368c5f83fc610'
    bt = lambda b: int(rpc('eth_getBlockByNumber', [hex(b), False])['timestamp'], 16)
    chk('jump fill block time = 13:55:46 UTC', float(bt(f1['blk']) == utc(2026, 11, 23, 13, 55, 46)), 1, 0)
    chk('resume fill block time = 15:29:33 UTC', float(bt(f2['blk']) == utc(2026, 11, 23, 15, 29, 33)), 1, 0)
    logs = []
    for s in range(f1['blk'] + 1, f2['blk'], 10000):
        logs += rpc('eth_getLogs', [{'address': POOL, 'fromBlock': hex(s), 'toBlock': hex(min(f2['blk'] - 1, s + 9999))}])
    chk('on-chain swap events in the gap', sum(l['topics'][0] == SWAP for l in logs), 0, 0)
    chk('on-chain LP withdrawal events in the gap', sum(l['topics'][0] == WD for l in logs), 19, 0)
    chk('on-chain LP deposit events in the gap', sum(l['topics'][0] == '0xa55772434bee2a347743b1e8086fa44bac69a060e124ec92ab6b9cc7fc5268af' for l in logs), 4, 0)
    chk('on-chain: every other pool event in the gap is a fee collection', sum(l['topics'][0] not in (WD, SWAP, '0xa55772434bee2a347743b1e8086fa44bac69a060e124ec92ab6b9cc7fc5268af', '0x0f4f965b9381ad88a8ce70d51b86e6162cbebbdfa906901cb34fe0858b30b596') for l in logs), 0, 0)
    SWP = '0x0f4f965b9381ad88a8ce70d51b86e6162cbebbdfa906901cb34fe0858b30b596'
    sl = rpc('eth_getLogs', [{'address': POOL, 'topics': [SWP], 'fromBlock': hex(115340614), 'toBlock': hex(121989924)}])
    for x in [y for y in J(D, 'sweeps.json') if 115340614 <= y['blk'] <= 121989924][:1]:
        tx = rpc('eth_getTransactionByHash', [x['tx']])['input']
        chk('fee collection calls collectPoolFees(pool) (selector 0x17de3c7e + pool address)', float('17de3c7e000000000000000000000000' + POOL[2:] in tx), 1, 0)
    chk('on-chain sweep events in the window = data/sweeps.json', float({l['transactionHash'] for l in sl} == {x['tx'] for x in J(D, 'sweeps.json') if 115340614 <= x['blk'] <= 121989924}), 1, 0)
    for f in (f1, f2):
        r = rpc('eth_getTransactionReceipt', [f['tx']])
        chk(f"fill {f['tx'][:10]} succeeded, sent via {r['to'][:8]}", float(r['status'] == '0x1'), 1, 0)
    n = 0
    for s in range(115340614, 121989925, 50000):
        n += len(rpc('eth_getLogs', [{'address': POOL, 'topics': [SWAP], 'fromBlock': hex(s), 'toBlock': hex(min(121989924, s + 49999))}]))
    chk('on-chain swap events, blocks 115340614-121989924', n, 25430, 0)
    def block_at(t):               # first block with timestamp >= t
        lo, hi = 115340614, 121989924
        while lo < hi:
            mid = (lo + hi) // 2
            if bt(mid) < t: lo = mid + 1
            else: hi = mid
        return lo
    bF, bS = block_at(utc(2026, 11, 20, 21)), block_at(SUN)
    nw = sum(len(rpc('eth_getLogs', [{'address': POOL, 'topics': [SWAP], 'fromBlock': hex(s), 'toBlock': hex(min(bS - 1, s + 49999))}])) for s in range(bF, bS, 50000))
    chk('on-chain swap events, Fri 21:00 -> Sun 8 pm ET (exact block times)', nw, 6473, 0)
    # Pool balance: the public RPC keeps state only for recent blocks, so read balanceOf at a recent block H and roll it
    # back through every NVDA/USDG transfer in or out of the pool after the block in question, fetched fresh here.
    TOK = {'NVDA': ('0xd0601ce157db5bdc3162bbac2a2c8af5320d9eec', 1e18), 'USDG': ('0x5fc5360d0400a0fd4f2af552add042d716f1d168', 1e6)}
    TT = '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef'; PT = '0x' + '0' * 24 + POOL[2:]
    H = int(rpc('eth_blockNumber', []), 16) - 200   # a recent block whose state the public RPC still serves
    def flows(tok, lo, hi):        # list of (block, signed amount) for transfers in/out of the pool, lo <= block <= hi
        a, dec = TOK[tok]; out = []; step = 200000; b = lo
        while b <= hi:
            e = min(hi, b + step - 1)
            try:
                for sgn_, tp in ((1, [TT, None, PT]), (-1, [TT, PT])):
                    out += [(int(l['blockNumber'], 16), sgn_ * int(l['data'], 16) / dec) for l in rpc('eth_getLogs', [{'address': a, 'topics': tp, 'fromBlock': hex(b), 'toBlock': hex(e)}])]
                b = e + 1
            except Exception:
                step //= 4
                if step < 1000: raise
        return out
    for tok, (a, dec) in TOK.items():
        balH = int(rpc('eth_call', [{'to': a, 'data': '0x70a08231' + PT[2:]}, hex(H)]), 16) / dec
        fl = flows(tok, bS, H)
        end_chain = balH - sum(v for b, v in fl if b > TR['end_block'])
        sun_chain = balH - sum(v for b, v in fl if b >= bS)
        sun_rebuilt = TR['bal_at_end'][tok] - sum(sgn(r) * r['amt'] for r in TR['rows'] if r['tok'] == tok and r['blk'] >= bS)
        tol = 1e-6 if tok == 'NVDA' else 0.01
        chk(f'{tok} balance at end block: balanceOf now, rolled back = anchor', end_chain - TR['bal_at_end'][tok], 0, tol)
        chk(f'{tok} balance at Sun 8 pm ET: balanceOf now, rolled back = rebuilt', sun_chain - sun_rebuilt, 0, tol)

print(f'\n{n_ok} checks passed, {len(fails)} failed' + ('' if not fails else ':\n  ' + '\n  '.join(fails)))
sys.exit(1 if fails else 0)
