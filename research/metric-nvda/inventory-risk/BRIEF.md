# Rerun brief: how long does LP inventory risk last after a trade?

## Why
Article 1/2 graded each Metric trade with markouts up to 15 min (+8.4 bp at 5 min before Monday),
yet LPs ended $15.1k behind holding. Gee (CTO, LunarBase) pointed out: "the markout stops at
5 minutes, the inventory doesn't." This rerun measures what happens after 5 minutes.

## Data (reuse, don't re-download)
- Metric NVDA/USDG pool 0xbc6426cdbce142dfbff33303dc0923509f61eedc, Robinhood Chain,
  swaps from Article 1 (25,430, window Mon Nov 16 00:00 UTC to Tue Nov 24 05:25:48 UTC).
- Reference: Hyperliquid xyz:NVDA perp candles already in the repo (1m from Nov 20 18:06 UTC,
  5m/15m before). Valuation: 1 token = 1 share (as published); multiplier version as a check.
- Article 1/2 numbers must still reproduce before anything new is trusted.

## What to measure
1. Long-horizon markouts: for every swap, LP markout (USD and bp of notional) at the trade,
   +5m, +15m, +1h, +4h, +24h. If a horizon runs past the end of available price data, mark
   it missing; never extrapolate. Report how many swaps have each horizon.
2. Markout curve: volume-weighted average markout by horizon, for (a) before Sunday Nov 22
   8 pm ET, (b) the full week, (c) excluding the 13:55:46 UTC Nov 23 $99k fill.
3. Inventory lots (FIFO): treat each swap that changes the pool's NVDA holding as a lot.
   Later opposite-direction swaps offset the oldest open lots first. For each lot record:
   open time, size, time to 50% offset, time to 100% offset (or still open at window end).
4. Inventory half-life: median time to 50% offset, overall and for lots above $10k notional.
5. Lot P&L until flat: P&L of each lot from its open to when it is offset (at the offsetting
   trades' prices), split into: edge at the trade + price move while held. Lots still open at
   the window end are marked at the end price and flagged.
6. Residual: total "price move while held" P&L; show the share from the 10 largest lots and
   from the $99k fill alone.

## Checks
- Sum of lot P&L (incl. open lots marked at end) must reconcile with Article 1's
  pricing + inventory total. Show the difference; it should be ~0 apart from fee collection.
- Hand-check: I will verify one small lot and the $99k fill's lot by hand. Print their details.
- Note the daily curator pause around the Nasdaq open: lots can't be offset while the pool is paused.

## Output
- One chart: markout (bp) vs horizon (log scale: 0, 5m, 15m, 1h, 4h, 24h), lines for (a)/(b)/(c).
- One table: half-life overall and for big lots; residual share from the top 10 lots and the $99k fill.
- A 5-line plain-English summary I can send to Gee. No numbers that verify can't reproduce.

## Decisions (Dec 30, 2026) — fixed before any result
- D1: (b). Fetch Hyperliquid xyz:NVDA 15m and 1h candles from the window start to at least
  2026-11-25 06:00 UTC, save raw with SHA-256 hashes, use them only for +4h and +24h. Done first.
  (Reason: the repo's candles all end Nov 24 05:25 UTC, so +24h was missing for every swap after
  Nov 23 05:25, including the $99k fill and the jump. On Dec 30 Hyperliquid no longer served 1m/5m
  for Nov 24+; 15m and 1h were still available.)
- D2: (c). Main curve on the same swaps at every horizon; per-horizon version as a check.
- D3: Each swap gets only its own edge (exact reconciliation to Article 1: edges = pricing $5,869,
  price moves = inventory −$18.8k, remainder = fee collection).
- D4: Survival-curve (Kaplan–Meier) median as the main half-life, plus the median over closed lots
  and the count of lots never offset.
- D5: Big lot = $10k notional at the fill price; also report the top 10% of lots by size.
- D6: Folder research/metric-nvda/inventory-risk/
- Lots start from zero on Nov 16; pre-window holdings and LP deposits/withdrawals are not lots.
  State this in the summary.
- Detect pauses from swap gaps; don't assume a daily pause (this replaces the brief's "daily curator
  pause" note, which came from Article 3 pools, not this pool in November).

## Order
fetch candles → step 0 (both checkers pass) → step 1 (horizon coverage table) → … one step at a time.
