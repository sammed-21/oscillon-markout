"""Net-of-fees results by horizon with hourly-block 95% intervals, and the LP-vs-holding path. -> data/final.json"""
import random, io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from analyze import *
lastt = AT[-1] - 60; F = {'net': {}, 'path': {}}
BIG = max((x for x in MS if G0 - 5 <= x['t'] <= G0 + 5), key=lambda x: abs(x['u']))
def rows(S, a, b, h): return [x for x in S if a <= x['t'] < b and x['t'] + h < lastt]
for g, (a, b) in dict(week=(START, END), before_mon=(START, SUN), monday=(SUN, END)).items():
    for h in (0, 60, 300, 900):
        H = defaultdict(lambda: [0.]*4); ex = 0
        for x in rows(V3, a, b, h): q = H[int(x['t']//3600)]; q[0] += x['n']*px(x['t']+h) + x['u'] - (x['fu'] + x['fn']*x['p'])/4; q[1] += abs(x['u'])
        for x in rows(MS, a, b, h): q = H[int(x['t']//3600)]; q[2] += x['n']*px(x['t']+h) + x['u']; q[3] += abs(x['u'])
        z = [sum(c) for c in zip(*H.values())]; tk = mcut(a, b, 1)[0]; mt = tk/z[3]; T = tvl(path, a, b), tvl(mpath, a, b)
        ks = list(H); random.seed(7); D = []; DV = []; DM = []; DC = []
        for _ in range(4000):
            y = [sum(c) for c in zip(*(H[random.choice(ks)] for _ in ks))]; DV.append(y[0]/y[1]*1e4); DM.append((y[2]/y[3] - mt)*1e4); D.append(DM[-1] - DV[-1]); DC.append(((y[2] - tk)/T[1] - y[0]/T[0])*100)
        ci = lambda v: [sorted(v)[100], sorted(v)[3900]]
        F['net'][f'{g}_{h}'] = r = dict(v3_usd=z[0], metric_usd=z[2]-tk, v3_bp=z[0]/z[1]*1e4, metric_bp=(z[2]/z[3]-mt)*1e4, diff=((z[2]/z[3]-mt) - z[0]/z[1])*1e4, diff_ci=ci(D), v3_ci=ci(DV), metric_ci=ci(DM), v3_pct=z[0]/T[0]*100, metric_pct=(z[2]-tk)/T[1]*100, cap_ci=ci(DC))
        if g != 'before_mon':
            e = BIG['n']*px(BIG['t']+h) + BIG['u']; r['big'] = e; r['metric_bp_ex'] = (z[2]-tk-e)/(z[3]-99000)*1e4
        print(g, h, {k: ([round(i, 2) for i in v] if isinstance(v, list) else round(v, 2)) for k, v in r.items()})
def vh(S, cuts, nm):
    E = sorted([(x['t'], x['n'], x['u']) for x in S] + cuts); P = []; n = u = 0.; i = 0; T = R['week'][nm]['tvl']
    for t in list(range(START, END, 300)) + [END]:
        while i < len(E) and E[i][0] <= t: n += E[i][1]; u += E[i][2]; i += 1
        P.append((t, n*px(t) + u, (n*px(t) + u)/T*100))
    return P
F['path']['v3'] = vh(V3, [(x['t'], -x['fn']/4, -x['fu']/4) for x in V3], 'v3'); F['path']['metric'] = vh(MS, [(e[0], e[2], e[3]) for e in MF if e[1] == 'sweep'], 'metric')
for nm in ('v3', 'metric'):
    p = F['path'][nm]; print(nm, 'end', p[-1]); [print('  at', lab, min(p, key=lambda q: abs(q[0]-t))[1:]) for lab, t in (('Fri close', utc(20,21)), ('Sun 8pm', SUN), ('13:55', utc(23,13,55)), ('14:30', utc(23,14,30)))]
    print('  min', min(p, key=lambda q: q[1]), 'max', max(p, key=lambda q: q[1]))
fe = sum(x['fu'] + x['fn']*px(END) for x in V3); F['v3_lpfee_end'] = fe*.75; print('v3 LP fees marked at end', fe*.75, 'rest', R['week']['v3']['vs_hold'] - fe*.75)
json.dump(F, open('final.json', 'w'))
