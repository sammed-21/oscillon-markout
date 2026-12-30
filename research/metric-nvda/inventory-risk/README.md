# Inventory-risk rerun (Metric NVDA/USDG, Nov 16–24, 2026)

How long does LP inventory risk last after a trade? Brief and fixed decisions: [BRIEF.md](BRIEF.md).
Reuses Article 1's raw files in `../nov-selloff/data/` unchanged.

## Data notes
- **New candles.** `data/hl_15m_raw.json` and `data/hl_1h_raw.json` were fetched from Hyperliquid on Dec 30, 2026
  (Nov 16 00:00 → Nov 25 06:00 UTC) and saved byte-for-byte; hashes in `data/SHA256SUMS`. They are used only for
  the +4h and +24h horizons. `python3 fetch_candles.py --check` re-verifies them.
- **Nov 24 05:15 15m candle differs from Article 1's copy.** Article 1 downloaded its 15m file while that candle
  was still open (~05:25, before the 05:30 close): same open, 724 trades instead of 964. Article 1 uses its 15m
  file only for the Sun 8 pm mark (Nov 23 01:00), so no published number depends on it. Article 1's file stays
  unchanged (published and hashed); this rerun uses the complete candle. The other 789 overlapping candles are
  identical.
- **Article 1's last 1m and 5m candles (Nov 24 05:25) are also partial** (both hold the same 72 trades). The last
  swap is at 05:03:05, so no swap's horizon up to +1h that has data lands in them.
- **Swap times** are Article 1's linear interpolation between block anchors, so the published pricing number
  reproduces exactly. Example of its error: the $99k fill (block 121,457,862) interpolates to 13:55:48; the chain
  says 13:55:46.
