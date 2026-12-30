"""Fetch Hyperliquid xyz:NVDA 15m and 1h candles for the inventory-risk rerun (decision D1, Dec 30).

Hyperliquid's candleSnapshot only serves the most recent 5,000 candles per interval: on Dec 30 the 1m and
5m candles for Nov 24+ were already gone, 15m and 1h were not. So the raw responses are saved byte-for-byte
(no re-formatting, so the hashes stay stable) and fingerprinted in data/SHA256SUMS.

Range: window start Mon Nov 16 00:00 UTC -> Wed Nov 25 06:00 UTC, so every swap in the window
(window end Nov 24 05:25:48; last swap 05:03:05) has a +24h price. These candles are used only for the +4h and +24h horizons.

    python3 fetch_candles.py           # download (refuses to overwrite existing files)
    python3 fetch_candles.py --check   # re-hash the saved files and re-run the consistency checks
"""
import json, os, sys, hashlib, urllib.request, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, 'data')
OLD15 = os.path.join(HERE, '..', 'nov-selloff', 'data', 'hl_15m.json')   # Article 1's copy (ends Nov 24 05:15)
ms = lambda *a: int(dt.datetime(*a, tzinfo=dt.timezone.utc).timestamp() * 1000)
START, END = ms(2026, 11, 16), ms(2026, 11, 25, 6)
STEP = {'15m': 900_000, '1h': 3_600_000}
FILES = {iv: os.path.join(D, f'hl_{iv}_raw.json') for iv in STEP}
SUMS = os.path.join(D, 'SHA256SUMS')

def fetch(iv):
    body = json.dumps({'type': 'candleSnapshot', 'req': {'coin': 'xyz:NVDA', 'interval': iv, 'startTime': START, 'endTime': END}}).encode()
    req = urllib.request.Request('https://api.hyperliquid.xyz/info', body, {'Content-Type': 'application/json'})
    return urllib.request.urlopen(req, timeout=60).read()

fails = []
def chk(name, ok):
    print(('ok  ' if ok else 'FAIL'), name)
    if not ok: fails.append(name)

if '--check' not in sys.argv:
    for iv, p in FILES.items():
        if os.path.exists(p): sys.exit(f'{p} exists; not overwriting')
        raw = fetch(iv); open(p, 'wb').write(raw); print('saved', p, len(raw), 'bytes')
    open(SUMS, 'w').write(''.join(f'{hashlib.sha256(open(p, "rb").read()).hexdigest()}  data/{os.path.basename(p)}\n' for p in FILES.values()))
    print('wrote', SUMS)

# ---- checks ----
for line in open(SUMS):
    h, p = line.split(); chk(f'sha256 {p}', hashlib.sha256(open(os.path.join(HERE, p), 'rb').read()).hexdigest() == h)
C = {iv: json.load(open(p)) for iv, p in FILES.items()}
iso = lambda t: dt.datetime.fromtimestamp(t / 1000, dt.timezone.utc).strftime('%Y-%m-%d %H:%M')
for iv, c in C.items():
    t = [x['t'] for x in c]
    print(f'  {iv}: {len(c)} candles, {iso(t[0])} -> {iso(t[-1])} UTC')
    chk(f'{iv}: first candle at window start', t[0] == START)
    chk(f'{iv}: last candle starts at or after Nov 25 05:30 (covers window end + 24h = Nov 25 05:25:48)', t[-1] >= ms(2026, 11, 25, 5, 30) - STEP[iv] + 1)
    chk(f'{iv}: no gaps or duplicates (every step = {STEP[iv] // 60000} min)', all(b - a == STEP[iv] for a, b in zip(t, t[1:])))
    chk(f'{iv}: all candles are xyz:NVDA at {iv}', all(x['s'] == 'xyz:NVDA' and x['i'] == iv for x in c))
    chk(f'{iv}: low <= open, close <= high', all(float(x['l']) <= min(float(x['o']), float(x['c'])) and max(float(x['o']), float(x['c'])) <= float(x['h']) for x in c))
# new 15m vs Article 1's 15m on the overlap: must be identical (same source, same candles)
old = {x['t']: x for x in json.load(open(OLD15))}
ov = [x for x in C['15m'] if x['t'] in old]
diff = [x['t'] for x in ov if any(str(x[k]) != str(old[x['t']][k]) for k in 'ohlc')]
print(f'  15m overlap with Article 1 file: {len(ov)} candles, {len(diff)} with different o/h/l/c')
# Article 1 downloaded its 15m file while the Nov 24 05:15 candle was still open (fetched ~05:25), so that one
# candle is partial there: same open, fewer trades. Every other overlapping candle must be identical.
LAST_OLD = max(old)
chk('15m: identical o/h/l/c to Article 1 file on every overlapping candle except its last', len(ov) > 0 and set(diff) <= {LAST_OLD})
if LAST_OLD in diff:
    a, b = old[LAST_OLD], next(x for x in C['15m'] if x['t'] == LAST_OLD)
    chk(f'15m: Article 1 last candle ({iso(LAST_OLD)}) was partial: same open, fewer trades than the complete one', a['o'] == b['o'] and a['n'] < b['n'])
    chk('15m: Article 1 uses its 15m file only for the Sun 8 pm mark (Nov 23 01:00), not this candle', LAST_OLD != ms(2026, 11, 23, 1))
# 1h vs 15m built up: open = first 15m open, close = last 15m close, high/low = max/min
f = {x['t']: x for x in C['15m']}; bad = 0; n = 0
for h in C['1h']:
    q = [f.get(h['t'] + i * 900_000) for i in range(4)]
    if None in q: continue
    n += 1
    bad += (q[0]['o'] != h['o'] or q[3]['c'] != h['c'] or max(float(x['h']) for x in q) != float(h['h']) or min(float(x['l']) for x in q) != float(h['l']))
print(f'  1h vs four 15m candles: {n} hours compared, {bad} mismatched')
chk('1h: every hour equals its four 15m candles (open, close, high, low)', n > 0 and bad == 0)
print(f'\n{len(fails)} failed' if fails else '\nall checks pass')
