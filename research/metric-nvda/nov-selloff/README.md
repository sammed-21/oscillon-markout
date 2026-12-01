# Metric NVDA/USDG through NVDA's Nov 16–24, 2026 week

On-chain reconstruction of every swap in Metric's NVDA/USDG pool on Robinhood Chain
(`0xbc6426cdbce142dfbff33303dc0923509f61eedc`), marked against Hyperliquid's 24/7 `xyz:NVDA` perp.

## Re-run

Python 3.11, `requests` and `matplotlib`. Every script reads and writes `data/`.

```
# 1. Fetch (network; already done, outputs are in data/)
python3 scan.py 115340614 121989925 swaps.json        # Swap events, Nov 16 00:00 UTC -> block 121989925
python3 transfers.py 115340614 121989925              # NVDA + USDG transfers in/out of the pool, end balances
python3 anchors.py 115340614 121989925 1000           # block timestamps every 1,000 blocks (logs carry none)
python3 sweeps.py 121989924                           # the pool's daily sweep events since deploy -> sweeps.json
# Hyperliquid candles: POST https://api.hyperliquid.xyz/info {"type":"candleSnapshot","req":{"coin":"xyz:NVDA","interval":"1m"|"5m"|"15m",...}}
#   -> data/hl_1m.json, hl_5m.json, hl_15m.json (Hyperliquid keeps only the latest 5,000 candles per interval)
#   pulled 2026-11-24 ~05:44 UTC: 1m covers Nov 20 18:06 -> Nov 24 05:25 UTC, 5m from Nov 6 20:50, 15m from Oct 15.
#   These candles have since expired from the API; the committed files (hashes in data/SHA256SUMS) are the only copy.
# Hourly perp premium over oracle: POST {"type":"fundingHistory","coin":"xyz:NVDA",...} -> data/hl_funding.json (pulled 2026-12-01)

# 2. Analyse (offline)
python3 week.py      # reconciles swap events with token transfers; rebuilds starting balance; writes week.pkl
python3 week2.py     # pool value path every 5 minutes -> series.json
python3 week3.py     # per-day and per-window stats (pricing, median gap, weekend LP result) -> week_stats.json
python3 periods.py   # LP vs holding per period, split into pricing + inventory -> periods.json
python3 charts.py "$PWD"   # the five PNGs

# 3. Check (independent of everything above)
python3 verify.py            # recomputes every number in X_article.md from the raw files and asserts it; checks data/SHA256SUMS
python3 verify.py --chain    # also re-reads from the chain: swap counts (week and weekend), the gap, both fills, sweeps,
                             # and pool balances (balanceOf at a recent block rolled back to the end block and to Sun 8 pm)
```

## Definitions

- **Pricing (at trade):** each swap's token change valued at the 24/7 price at that moment, `ΔNVDA·p + ΔUSDG`. Positive = LPs got a better price than the market. Fees are inside it.
- **LP vs holding:** pool value change minus LP deposits and withdrawals, against holding the tokens the pool held at the period start. Difference = pricing + inventory + sweeps, where inventory = `Σ ΔNVDA·(p_end − p)` and sweeps are the swept tokens marked at `p_end`. Percentages are of pool value at the period start.
- **Fee collection ("sweep"):** event `0x0f4f965b…`, emitted by Metric's factory `collectPoolFees(pool)` (selector `0x17de3c7e`), which a keeper calls about once a day for 32 pools. It pays the protocol's 15% and the curator's 5% share of the spread (api.metric.xyz pool metadata) to `0x5478de68…` (75%, a Safe; Metric by elimination) and `0x53f0ace6…` (25%, the curator's `adminFeeDestination` per the API). Counted as a cost to LPs when it happens ($2,053 in the week). Started Nov 3 with a $2,623 catch-up. Six-weekend figures are trading results before it.
- **Sunday 8 pm ET mark:** close of the first 15-minute candle after it, in every period and weekend.
- **Weekend LP result:** swap flows from Friday 4 pm ET to Sunday 8 pm ET, valued at the close of the first 15-minute candle after Sunday 8 pm ET.
- **Swap event layout** (`0x97348197…`): `[uint256 unknown][int128 pool ΔNVDA, 1e18][int128 pool ΔUSDG, 1e6][int128 a USD field, 1e18 — fee-like but undocumented; Metric charges no separate fee, so it is not used][int128 unused]`.

## Known limits

- The 24/7 price is interpolated inside each candle: 1-minute from Nov 20 18:06 UTC, 5-minute before. Per-trade figures before that are approximate.
- Swap timestamps are interpolated between block anchors about 100 seconds apart.
- Non-swap, non-sweep transfers are treated as LP deposits and withdrawals.
- Pool balance is anchored to its on-chain balance at block 121989924, read when that was the latest block; the public RPC serves no historical state, so mid-window balances can't be spot-checked against `balanceOf` without an archive node.
- The cause of the 94-minute gap without swaps on Nov 23 (13:55:46 to 15:29:33 UTC) is not visible on-chain.

Earlier weekends (Oct 16 – Nov 13) are rebuilt in `../` (`scan.py`, `analyze.py`).
