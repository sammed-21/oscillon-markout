TITLE
What a propAMM LP actually held through NVDA's gap

HEADER IMAGE
0_lp_vs_hold.png

---

[ZEA NAME/HANDLE]'s 42-day markout of Metric ([ZEA LINK]) showed propAMM LPs keep more edge per trade than passive AMM LPs. He also flagged the part a markout can't see: what an LP actually holds when the price gaps. This piece measures that half, for one pool through one very bad week.

The pool is Metric's NVDA/USDG on Robinhood Chain. In the week of Nov 16, NVDA's 24/7 price fell 24% from Monday to Friday's close, then jumped 17% in five minutes on Monday morning, Nov 23.

The edge held up: the pool tracked the 24/7 price within 9.4 bp (median) and earned LPs +$5,869 at the trade. The inventory didn't. Over the week, LPs ended behind simply holding the same tokens: −3.65% against −1.08%.

We rebuilt every swap from raw chain data: 25,430 swaps and $9.3M of volume, Monday Nov 16 to Tuesday morning Nov 24. Code and data: [REPO LINK]

TL;DR

- Over the week, LPs trailed holding by $12.9k: pricing +$5.9k, inventory −$18.8k.
- The per-trade edge is the markout half, and it agrees with the propAMM case: positive on 7 of 8 days, 6.3 bp of volume.
- The inventory half is where LPs lost. Between Sunday 8 pm ET and the jump, traders bought a net 1,405 NVDA from the pool at $131 to $140. Minutes later it was worth $159.
- It isn't one-directional. During the slide, traders bought NVDA from the pool on the way down, and LPs beat holding by $42k.
- At the jump minute the pool filled one $99k order, then executed no swaps for 94 minutes.
- Weekends stay LP-positive: six in a row, +$18,051 on $25.9M.


1. LPs VS JUST HOLDING

[Image: 0_lp_vs_hold.png]

Each bar compares the LP result with holding what the pool held at the start of that period, with deposits and withdrawals excluded:

- The slide, Mon Nov 16 to Fri close (NVDA −24%): LPs −18.9%, holding −27.3%. LPs did $42k better.
- The weekend, Fri close to Sun 8 pm ET: LPs +4.5%, holding +2.9%. LPs did $9k better.
- The jump, Sun 8 pm ET to Tue morning (NVDA +22%): LPs +7.6%, holding +12.5%. LPs did $33k worse.
- The whole week: LPs −3.65%, holding −1.08%. LPs did $12.9k worse.

The periods are measured separately, so they don't add up to the week.

What decided each period was which way the pool's inventory moved before the price did. In the slide, traders bought a net 1,245 NVDA from the pool on the way down, which cushioned LPs. On Monday it went the other way: between Sunday 8 pm and the jump, traders bought a net 1,405 NVDA from the pool at $131 to $140. Minutes later that NVDA was worth $159.

2. WHY THAT'S SURPRISING: THE POOL TRACKED THE MARKET

[Image: 1_week.png]

Every blue dot is a Metric trade; the grey line is Hyperliquid's 24/7 NVDA perp. Through a 24% slide and a 31% day, the dots sit on the line.

The median gap between the pool's trade price and the 24/7 price was 9.4 bp for the week, and 13.2 bp during Friday's −14% session.

[Image: 3_daily_pricing.png]

We valued every swap at the 24/7 price at the moment it happened. LPs gained on 7 of 8 days, +$5,869 in total. Only $1,215 of that was fees; the rest was pricing.

So this is not a stale-price story. The pool didn't hand out bad prices. It ended up holding the wrong side of the move.


3. THE JUMP MINUTE

[Image: 2_jump_minute.png]

At 13:55:46 UTC on Monday, as NVDA started to jump, one buyer took 709.5 NVDA from the pool for $99,000, at $139.53 each.

That price was inside the 24/7 market's range for that minute ($135.91 to $143.66). The perp closed the minute at $143.66 and reached $159 five minutes later. Against our estimate of the 24/7 price at that second (interpolated inside the minute), LPs gave up about $1,900 on this fill.

Then no swap executed for 94 minutes, through the steepest part of the move and the Nasdaq open. In those 94 minutes the pool logged 19 LP withdrawals, against about one in a normal two-hour window.

Trading resumed at 15:29:33. The same receiving address bought 582 NVDA for $99,000 at $170.10, inside that minute's 24/7 range.

We can't tell from the chain alone whether swaps were paused or simply not routed. That question is for the Metric team.


4. SIX WEEKENDS, SIX POSITIVE RESULTS

[Image: 4_six_weekends.png]

On the Nov 20 weekend, NVDA went from a $125.53 Friday close to $133.17 by Sunday 8 pm ET (+6.1%). The pool took in 6,473 swaps and $1.94M of volume, and LPs finished +$8,499: +$1,855 from pricing and +$6,644 from the net 528 NVDA the pool took in before the price recovered.

Across all six weekends since launch: +$18,051 on $25.9M of weekend volume, about 7 bp.


WHAT THIS DOES AND DOESN'T SHOW

- Over the week, LPs trailed holding by $12.9k: pricing +$5.9k, inventory −$18.8k. Good per-trade pricing did not offset the inventory.
- One week can't tell you whether that's structural. The same mechanics helped LPs by $42k during the slide.
- Our per-trade edge is measured at the instant of each trade against Hyperliquid's perp. [ZEA NAME]'s markouts use [HIS REFERENCE AND HORIZONS], so the bp figures aren't directly comparable.
- It covers one pool: NVDA/USDG on Robinhood Chain. [IF ZEA'S STOCK POOL IS NVDAB ON BNB CHAIN: His NVDAB figures are a different token on a different chain.]
- It does not compare this pool with a passive AMM over the same days. That needs the same measurement on a passive NVDA pool, which is our next study.
- LP results are marked to market at the 24/7 price, not realized profit. They include fees and exclude LP deposits and withdrawals.
- The 24/7 reference is Hyperliquid's xyz:NVDA perp: 1-minute candles from Nov 20 18:06 UTC, 5-minute before that. Per-trade numbers before Friday afternoon are approximate.


METHOD

- Swaps: every Swap event from Metric's NVDA/USDG pool (0xbc6426cdbce142dfbff33303dc0923509f61eedc), read from Robinhood Chain's public RPC. Swap amounts match the token transfers to the cent ($525,788.01 USDG both ways).
- Pool balance: rebuilt from every NVDA and USDG transfer in and out of the pool, anchored to its on-chain balance at the end of the window. Swap transfers are separated from LP deposits and withdrawals by transaction.
- LP vs holding: pool value change minus deposits and withdrawals, against holding the tokens the pool held at the start of each period. The difference splits exactly into pricing (each swap against the 24/7 price at that moment) and inventory (swap flows marked to the period's end price).
- Weekend: Friday 4 pm ET to Sunday 8 pm ET, marked at the close of the first 15-minute candle after Sunday 8 pm.

Everything here re-runs from the repo: [REPO LINK]. If you find a mistake, tell us.
