# Metric vs a normal AMM: NVDA/USDG, Nov 16–24, 2026

Metric (`0xbc6426cdbce142dfbff33303dc0923509f61eedc`) against Uniswap v3 0.05% (`0xd4eb21209c4d6093f80b5b84f5c45cc093ea14a3`) on Robinhood Chain. Metric data, Hyperliquid candles and block times come from `../nov-selloff/data`.

```
python3 fetch.py             # v3 events from the public RPC (already done, about 7 minutes)
python3 analyze.py           # replay both pools -> data/results.json
python3 final.py             # later markouts with 95% ranges, LP vs holding path -> data/final.json
python3 robust.py            # extra sensitivity checks -> data/robust.json
python3 split.py             # inventory split (within 5 min vs after), fast-move counts -> data/split.json
python3 extra.py             # day-level ranges, tie price, jump frequency, 'kept quoting' estimate -> data/extra.json
python3 charts.py            # the PNGs
python3 verify.py --chain    # recompute every headline number from raw files, separately, and check the article text
```

Needs Python 3.11, `requests`, `matplotlib`, `numpy`. Definitions and limits are in `X_article.md`.
