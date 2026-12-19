"""Inventory split: how much of each pool's loss vs holding came within 5 minutes of the trade (flow that saw the move coming)
and how much came later (the market moving on whatever the pool held). Plus how often NVDA's 24/7 price moved fast. -> data/split.json"""
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from analyze import *
V3 = [x for x in V3 if x['t'] < END]; O = {}; PE = px(END); h = 300
for nm, S, tk in (('v3', V3, R['week']['v3']['take_end']), ('metric', MS, R['week']['metric']['take_end'])):
    at = sum(x['n']*x['p'] + x['u'] for x in S); p5 = [px(min(x['t'] + h, END)) for x in S]
    soon = sum(x['n']*(q - x['p']) for x, q in zip(S, p5)); later = sum(x['n']*(PE - q) for x, q in zip(S, p5))
    O[nm] = dict(at=at, soon=soon, later=later, take=tk, total=at + soon + later - tk); print(nm, {k: round(v) for k, v in O[nm].items()})
    for lab, a, b in (('before', START, SUN), ('monday', SUN, END)):
        w = [(x, q) for x, q in zip(S, p5) if a <= x['t'] < b]; print('  ', lab, 'at', round(sum(x['n']*x['p'] + x['u'] for x, q in w)), 'soon', round(sum(x['n']*(q - x['p']) for x, q in w)), 'later', round(sum(x['n']*(PE - q) for x, q in w)))
# fast moves in the 24/7 price: 5-minute candles, open to close, Nov 6 20:50 -> Nov 24
c = sorted((k, float(v['o']), float(v['c']), float(v['h']), float(v['l'])) for k, v in C5.items()); days = (c[-1][0] - c[0][0]) / 86400
mv = [abs(cl / o - 1) for _, o, cl, hi, lo in c]; rg = [hi / lo - 1 for _, o, cl, hi, lo in c]
O['fast'] = dict(days=days, n=len(c), **{f'ge{int(t*100)}': sum(m >= t for m in mv) for t in (.01, .02, .03, .05, .1)}, **{f'range_ge{int(t*100)}': sum(r >= t for r in rg) for t in (.01, .02, .03, .05, .1)})
print('5m candles', c[0][0], dt.datetime.fromtimestamp(c[0][0], dt.timezone.utc), 'days %.1f' % days, O['fast'])
big = [(dt.datetime.fromtimestamp(k, dt.timezone.utc).strftime('%a %m-%d %H:%M'), round((cl/o-1)*100, 1)) for k, o, cl, hi, lo in c if abs(cl/o-1) >= .02]; print(big)
# Metric's 5-minute result for trades in candles that moved 1%+ vs the rest (before Monday and all)
mvk = {k: abs(cl/o-1) for k, o, cl, hi, lo in c}
for lab, a, b in (('week', START, END), ('before', START, SUN)):
    for nm, S in (('metric', MS), ('v3', V3)):
        g = defaultdict(lambda: [0., 0.])
        for x in S:
            if a <= x['t'] < b and x['t'] + 300 < AT[-1] - 60:
                m = mvk.get(int(x['t']) - int(x['t']) % 300, 0); k = 'fast' if m >= .01 else 'calm'; g[k][0] += x['n']*px(x['t'] + 300) + x['u']; g[k][1] += abs(x['u'])
        print(lab, nm, {k: (round(v[0]), round(v[1]/1e3), round(v[0]/v[1]*1e4, 1)) for k, v in g.items()})
json.dump(O, open('split.json', 'w'), indent=1)
