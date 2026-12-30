"""Shared inputs for the inventory-risk rerun. Reads Article 1's raw files (unchanged) + the new 15m/1h candles.

Prices are Article 1's method, copied: swap time = linear between block anchors; 24/7 reference = linear
open->close inside the 1m candle, else the 5m candle ("fine" prices). New for the rerun: +4h and +24h come
from the complete 15m candles fetched Dec 30 (decision D1), same open->close interpolation.
"""
import json, os, bisect, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
A1 = os.path.join(HERE, '..', 'nov-selloff', 'data'); D = os.path.join(HERE, 'data')
J = lambda *p: json.load(open(os.path.join(*p)))
utc = lambda y, m, d, h=0, mi=0, s=0: int(dt.datetime(y, m, d, h, mi, s, tzinfo=dt.timezone.utc).timestamp())
iso = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime('%a %b %d %H:%M:%S')

WEEK0 = utc(2026, 11, 16)                 # window start, Mon Nov 16 00:00 UTC
SUN = utc(2026, 11, 23, 1)                # Sun Nov 22 8 pm ET = Nov 23 01:00 UTC (split (a))
FINE_LAST = utc(2026, 11, 24, 5, 25)      # Article 1's last 1m and 5m candles start here and are partial
                                          # (both hold the same 72 trades: downloaded during minute 05:25)
HORIZONS = [('0', 0), ('5m', 300), ('15m', 900), ('1h', 3600), ('4h', 14400), ('24h', 86400)]
COARSE = {'4h', '24h'}                    # D1: 15m candles used only for these

A = J(A1, 'anchors.json'); AB = [a for a, _ in A]; AT = [t for _, t in A]
C1 = {c['t'] // 1000: c for c in J(A1, 'hl_1m.json')}
C5 = {c['t'] // 1000: c for c in J(A1, 'hl_5m.json')}
C15 = {c['t'] // 1000: c for c in J(D, 'hl_15m_raw.json')}
C60 = {c['t'] // 1000: c for c in J(D, 'hl_1h_raw.json')}

def btime(b):
    i = min(bisect.bisect_right(AB, b) - 1, len(AB) - 2)
    return AT[i] + (AT[i + 1] - AT[i]) * (b - AB[i]) / (AB[i + 1] - AB[i])

def interp(C, w, t):                      # None if no candle covers t
    s = int(t) - int(t) % w
    if s not in C: return None
    o, c = float(C[s]['o']), float(C[s]['c']); return o + (c - o) * (t - s) / w

def px_fine(t):                           # Article 1's px: 1m, else 5m
    p = interp(C1, 60, t)
    return p if p is not None else interp(C5, 300, t)

px_15 = lambda t: interp(C15, 900, t)
px_60 = lambda t: interp(C60, 3600, t)

def swaps():
    SW = sorted(J(A1, 'swaps.json'), key=lambda x: (x['blk'], x['li']))
    for x in SW: x['t'] = btime(x['blk']); x['fill'] = -x['dusdg'] / x['dnvda']; x['usd'] = abs(x['dusdg'])
    return SW

def big_fill(SW):                         # the first $99k fill (Mon Nov 23 13:55:46 UTC), as Article 1 finds it
    return [x for x in SW if abs(x['dusdg'] - 99000) < 0.01][0]
