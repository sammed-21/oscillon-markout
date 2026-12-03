# Metric NVDA/USDG weekend LP result (rebuild)

Pool: `0xbc6426cdbce142dfbff33303dc0923509f61eedc` (Robinhood Chain). Weekend = Fri 4 pm ET to Sun 8 pm ET.

Run from this folder:

```
python3 scan.py <from_block> <to_block> data/swXXXX.json   # Swap events (block ranges in analyze.py comments / below)
python3 analyze.py                                         # writes results.json
```

| Weekend | Blocks [from, to) |
|---|---|
| 2026-10-16 | 90346884 – 92177709 |
| 2026-10-23 | 96200691 – 97984803 |
| 2026-10-30 | 101990391 – 103818189 |
| 2026-11-06 | 107879840 – 109658896 |
| 2026-11-13 | 113650577 – 115373589 |

Swap event `0x97348197…` data, packed: `[uint256 unknown][int128 pool ΔNVDA (1e18)][int128 pool ΔUSDG (1e6)][int128 fee in USD (1e18), already inside ΔUSDG][int128 unused, always 0]`.
Reference price: Hyperliquid `xyz:NVDA` 15m candles (`data/hl15m.json`); Sunday price = close of first candle after 8 pm ET.
At-trade / inventory split interpolates inside 15m candles, so it is approximate; LP net is exact.
`results.json` uses `recipient` for the per-address fields; recipients are routers, so those fields are not trader attribution.
