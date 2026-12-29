# Article 3 brief: LP losses around the Nasdaq open in tokenized-stock pools

Status: pre-registration. Decisions dated 2026-12-29 were made before any Article 3 result. Sections marked FIXED were written before any Article 3 result was computed.
Nothing here may be changed after results are seen without a dated note explaining why.

## The question
When, relative to the Nasdaq open, do LPs in tokenized-stock pools lose money, and are the
fills just before the daily pause more toxic than other fills?

## Hypotheses (FIXED, from the original brief)
- H1: LP losses (5-min markouts) cluster in the hour before the Nasdaq open.
- H2: fills in the last 15 min before a pause have worse 5-min markouts than all other fills.
- Falsified if: the effect's 95% interval (bootstrap by day) includes zero, or the placebo
  (same analysis around a random time each day) shows the same pattern.

## Scope
- IN: every Metric tokenized-stock pool on Robinhood Chain, from each pool's first swap to
  2026-12-16 (before the 2026-12-17 priority-fee ordering change). Uniswap NVDA pool as comparison.
- OUT (later articles): Aerodrome; before/after the ordering change; Flowdesk's Ethereum pools; H3.
- **Universe (FIXED 2026-12-29):** stock/USDG Metric pools (one side an official Robinhood stock token,
  matched by address against api.robinhood.com/rhj/assets; the other side USDG) with >= 1,000 swaps
  before 2026-12-17 00:00 UTC. Pools outside Metric's API are included. -> 75 pools, 12 tickers,
  1,105,620 swaps, 47 not in the API.
  Robustness: the same with >= 10,000 swaps (18 pools, 907,299 swaps).
  A curator column (who runs each pool) is added before step 5.
- **End (FIXED 2026-12-29):** 2026-12-16 23:59:59 UTC = last block 139,895,843
  (block 139,895,844 is the first with a timestamp at or after 2026-12-17 00:00 UTC).
- **Folder:** research/metric-stocks/.

## Valuation rule (FIXED 2026-12-29, before any Article 3 result)

Background: each Robinhood stock token carries an on-chain multiplier (ERC-8056 `uiMultiplier()`,
changes logged by `UIMultiplierUpdated`). One token = multiplier x underlying shares. In Nov 2026
both NVDA pools traded the token at about the per-share price (median gap to the perp: Uniswap
+1.6 bp, Metric midpoint +0.4 bp) although the multiplier implied +7.75 bp.

1. **Main valuation: 1 token = 1 share x the Hyperliquid perp price**, for dividend multipliers.
   Same as Articles 1 and 2, so the three articles are comparable.
2. **Splits are not tested; they are always applied.** If a multiplier change comes from a split
   (Robinhood corporate-actions type FORWARD_SPLIT / REVERSE_SPLIT, or a change by a whole-number
   ratio), the token is valued at split ratio x the post-split share price. The per-share price
   is the wrong unit there. (Known case: SNDK x8 effective 2026-11-20 14:30 UTC; confirm its type.)
3. **The market test, per token and per multiplier period** (the time between two multiplier
   changes, cut to the study window):
   - g = median signed gap, in bp, between the pool's price and the perp at the same second,
     using 1-minute candles where available.
     Pool price: Metric = midpoint of the median gap of pool sells and the median gap of pool buys;
     Uniswap = pool price after each swap.
   - mu = the dividend part of the multiplier, in bp (log of multiplier / split ratio).
   - If |g| <= |g - mu| (closer to 0 than to mu): the market prices per share -> keep rule 1.
   - Otherwise: the market prices the multiplier -> value that token in that period at
     multiplier x perp.
   - Undecidable cases keep rule 1 and are flagged in the article (FIXED 2026-12-29):
     - mu < 3 bp (the two answers are too close to tell apart);
     - fewer than 200 pool buys or fewer than 200 pool sells in that token-period;
     - g's 95% interval (bootstrap by whole day) overlaps both 0 and mu.
4. **Always also report the multiplier valuation** for every headline number, so readers can
   see the conclusions hold either way (as in the Articles 1-2 check: max shift 0.4 bp / $0.4k).
5. Known caveat: g also contains any perp premium over the underlying (funding/basis), so a
   persistent perp premium would bias g. Report g per period so readers can see it.


## Method (one step at a time; stop after each for review)
1. universe.py: all Metric stock pools (address, tokens, first swap). No filtering.  -- DONE, decisions pending
2. fetch_candles.py: Hyperliquid 1m/5m/15m candles per ticker, raw with hashes, coverage table.
   + multiplier history per token (on-chain events) and the valuation test above.
3. calendar.py: Nasdaq trading days, open/close in UTC (DST), holidays, early closes.
4. Refactor the pipeline to many pools; Article 1/2 numbers must reproduce exactly.
5. pauses.py: gaps with no swaps near the open, per pool per day; I choose the threshold.
6. Markouts per swap at the trade, +1, +5, +15 min. Tests on 3 swaps checked by hand.
7. Event time: LP P&L per $1M of pool value in 5-min buckets, -180 to +180 min around the open.
8. Inference: bootstrap whole days (4,000 times) + placebo at random times.
9. Robustness: exclude Nov 23; per pool; +1 and +15 min; pause threshold +-5 min; multiplier valuation.
10. verify.py section for Article 3 (same rules as before) + 3 on-chain spot checks.

## Facts from Metric's team (may be mentioned publicly)
- Guards (Velocity Guard, StopLoss) target manipulation, not volatility.
- Curators pause pools around the Nasdaq open every trading day; the Nov 23 94-minute gap was this.
