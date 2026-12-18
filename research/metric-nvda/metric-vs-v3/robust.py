"""Robustness: later markouts by period, hourly block bootstrap, one-fill sensitivity, end-price sensitivity, LP behaviour. -> data/robust.json"""
import random, io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from analyze import *
O = {}; lastt = AT[-1] - 60
BIG = max((x for x in MS if G0 - 5 <= x['t'] <= G0 + 5), key=lambda x: abs(x['u'])); print('big fill', BIG)
groups = dict(week=(START, END), before_mon=(START, SUN), slide=(START, utc(20, 21)), weekend=(utc(20, 21), SUN), m1=(utc(20, 18, 6), SUN), monday=(SUN, END))
O['mk'] = {}
for g, (a, b) in groups.items():
    O['mk'][g] = {}
    for nm, S in (('v3', V3), ('metric', MS)):
        row = {}
        for h in (0, 10, 60, 300, 900, 3600):
            w = [x for x in S if a <= x['t'] < b and x['t'] + h < lastt]; row[h] = sum(x['n'] * px(x['t'] + h) + x['u'] for x in w) / sum(abs(x['u']) for x in w) * 1e4
        O['mk'][g][nm] = row; print(g, nm, {k: round(v, 2) for k, v in row.items()})
h = 300; w = [x for x in MS if x is not BIG and x['t'] + h < lastt]; print('metric 5m ex big fill bp', sum(x['n']*px(x['t']+h)+x['u'] for x in w)/sum(abs(x['u']) for x in w)*1e4)
def boot(a, b, n=4000):
    H = defaultdict(lambda: [0.]*4)
    vt = R['week']['v3']; 
    mr = R['week']['metric']['take'] / 1.0
    for x in V3:
        if a <= x['t'] < b: q = H[int(x['t']//3600)]; q[0] += x['n']*x['p'] + x['u'] - (x['fu'] + x['fn']*x['p'])/4; q[1] += abs(x['u'])
    for x in MS:
        if a <= x['t'] < b: q = H[int(x['t']//3600)]; q[2] += x['n']*x['p'] + x['u']; q[3] += abs(x['u'])
    mt = mcut(a, b, 1)[0] / sum(q[3] for q in H.values())      # collections spread over volume
    ks = list(H); random.seed(1); D = []
    for _ in range(n):
        s = [H[random.choice(ks)] for _ in ks]; z = [sum(c) for c in zip(*s)]; D.append((z[2]/z[3] - mt - z[0]/z[1]) * 1e4)
    D.sort(); return [D[int(n*.025)], D[n//2], D[int(n*.975)]]
for g, (a, b) in groups.items():
    if g != 'm1': O['boot_' + g] = boot(a, b); print('boot metric - v3, bp', g, [round(z, 2) for z in O['boot_' + g]])
m = R['week']['metric']; bg = BIG['n']*BIG['p'] + BIG['u']; O['big_fill_pr'] = bg; O['metric_net_bp_ex_big'] = (m['net'] - bg)/(m['vol'] - abs(BIG['u']))*1e4; print('ex big', bg, O['metric_net_bp_ex_big'])
# gap window trades marked at the end of the week
w = [x for x in V3 if G0 <= x['t'] < G1]; O['gap_end'] = sum(x['n']*px(END) + x['u'] for x in w) - sum(x['fu'] + x['fn']*px(END) for x in w)/4; print('gap trades marked at week end', O['gap_end'], 'P gap', px(G0), px(G1), 'end', px(END))
# before Sunday 8pm -> v3 inventory in overnight
for lab, a, b in (('pre-gap', SUN, G0 + 1), ('post', G1, END)):
    for nm, S in (('v3', V3), ('metric', MS)):
        q = [x for x in S if a <= x['t'] < b]; print(lab, nm, len(q), 'vol', sum(abs(x['u']) for x in q), 'dN', sum(x['n'] for x in q), 'at', sum(x['n']*x['p'] + x['u'] for x in q), 'at end px', sum(x['n']*px(END) + x['u'] for x in q))
wk = [r for r in LIQ if r[1] >= LO]; O['liq_events'] = len(wk); mb = {}; jit = 0
for r in wk:
    if r[0] == 'mint': mb[(r[4], r[5], r[6], r[7])] = r[1]
    elif mb.get((r[4], r[5], r[6], r[7]), -9) == r[1]: jit += 1
O['jit'] = jit; print('liq events in week', len(wk), 'mints', sum(r[0] == 'mint' for r in wk), 'same-block mint+burn', jit)
tot = U0 + N0*px(START); tops = sorted(((lambda a: a[0] + a[1]*px(END))(amounts(L, lo, hi, s)), o, lo, hi) for (o, lo, hi), L in pos.items() if L)[::-1]; print('top positions now', [(round(v), o[:8], round(1e12/1.0001**lo, 1), round(1e12/1.0001**hi, 1)) for v, o, lo, hi in tops[:8]], 'n', len(tops))
W = sum(v for v, *_ in tops); inr = sum(v for v, o, lo, hi in tops if tickp(lo) <= s < tickp(hi)); print('in range share at end', inr / W, W)
# size
for nm, S in (('v3', V3), ('metric', MS)):
    print(nm, 'vol share by size', {f'{a}-{b}': round(sum(abs(x['u']) for x in S if a <= abs(x['u']) < b)/sum(abs(x['u']) for x in S), 2) for a, b in ((0, 100), (100, 1000), (1000, 1e4), (1e4, 1e9))}, {f'{a}-{b}': round(sum(x['n']*x['p'] + x['u'] for x in S if a <= abs(x['u']) < b)/sum(abs(x['u']) for x in S if a <= abs(x['u']) < b)*1e4, 1) for a, b in ((0, 100), (100, 1000), (1000, 1e4), (1e4, 1e9))})
json.dump(O, open('robust.json', 'w'), indent=1)
