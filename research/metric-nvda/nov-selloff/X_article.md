<!--
X ARTICLE. Title field: What a propAMM LP actually held through NVDA's gap
Header image: cover.png (5:2, crop-safe)
To paste: open this file's Markdown preview (Cmd+Shift+V), select all, copy, paste into the X article body.
Then upload each PNG where a line says INSERT IMAGE, and delete that line.
Before posting: fill the [ZEA ...] placeholders.
-->

[ZEA NAME/HANDLE]'s 42-day markout of Metric ([ZEA LINK]) showed propAMM LPs keep more edge per trade than passive AMM LPs. He also flagged the part a markout can't see: what an LP actually holds when the price gaps. This piece measures that half, for one pool through one very bad week.

The pool is Metric's NVDA/USDG on Robinhood Chain. In the week of Nov 16, NVDA's 24/7 price fell 24% from Monday to Friday's close, then jumped 17% in five minutes on Monday morning, Nov 23.

The edge held up: the pool tracked the 24/7 price within 9.4 bp (median) and earned the pool +$5,869 at the trade, before Metric's and the curator's share. The inventory didn't. Over the week, LPs ended behind simply holding the same tokens: −4.1% against −1.1%.

We rebuilt every swap from raw chain data: 25,430 swaps and $9.3M of volume, Monday Nov 16 to Tuesday morning Nov 24. [Code and data on GitHub](https://github.com/sammed-21/oscillon-markout/tree/76fb329c8a60cacc20f11be2b0d822fc6e6a1359/research/metric-nvda/nov-selloff). Every number below is re-checked by one script: run python3 verify.py --chain and it re-reads the chain itself.

## TL;DR

- Over the week, LPs trailed holding by $15.1k: pricing +$5.9k, inventory −$18.8k, and $2.1k of fees collected for Metric and the pool's curator (components rounded).
- The per-trade edge is the markout half, and it agrees with the propAMM case: positive on 7 of 8 days, 6.3 bp of volume.
- The inventory half is where LPs lost. Between Sunday 8 pm ET and the jump, traders bought 696 NVDA from the pool overnight at $131 to $138, then 709.5 more in a single $99k fill at $139.53. Marked at Tuesday morning's $163.36, those trades cost LPs $36k against holding.
- It isn't one-directional. During the slide, traders bought NVDA from the pool on the way down, and LPs beat holding by $40.8k.
- At the jump minute the pool filled that one $99k order, then executed no swaps for 94 minutes.
- Weekends stay positive on trading: six in a row, +$18,051 on $25.9M.


## 1. LPs vs just holding

**INSERT IMAGE: 0_lp_vs_hold.png**

Each bar compares the LP result with holding what the pool held at the start of that period, with LP deposits and withdrawals excluded:

- The slide, Mon Nov 16 to Fri close (NVDA −24%): LPs −19.2%, holding −27.3%. LPs did $40.8k better.
- The weekend, Fri close to Sun 8 pm ET (NVDA +6%): LPs +3.9%, holding +2.5%. LPs did $8.1k better.
- The jump, Sun 8 pm ET to Tue morning (NVDA +23%): LPs +8.0%, holding +12.9%. LPs did $33.2k worse.
- The whole week: LPs −4.1%, holding −1.1%. LPs did $15.1k worse.

Percentages are of the pool's value at the start of each period. LPs kept depositing into the slide (a net $166k) and over the weekend ($76k), so the pool went into Monday worth $671k. The periods are measured separately, so they don't add up to the week.

The weekend and jump figures depend on where the line between them is drawn. We draw it at exactly Sunday 8 pm ET. In the next 15 minutes traders bought 418 NVDA from the pool at about $133, which alone accounts for $12.8k of the jump's loss. Draw the line at 8:15 pm instead and the jump shows −$20.5k and the weekend +$7.9k. The whole-week figure doesn't depend on that line.

That $12.8k doesn't move into the weekend (which changes by only $0.1k); it drops out of both periods, because each period's holding benchmark starts from what the pool held at that moment. Only the whole-week figure captures it.

What decided each period was which way the pool's inventory moved before the price did. In the slide, traders bought a net 1,245 NVDA from the pool on the way down, which cushioned LPs. On Monday it went the other way: traders bought 696 NVDA overnight at $131 to $138, 418 of them in the first 15 minutes after Sunday 8 pm ET, and 709.5 more in one fill at $139.53. Marked at Tuesday morning's $163.36, those 1,405 NVDA cost LPs $36.0k against holding. Trades after the jump won back $4.6k.

One more line counts against LPs: fee collection. Per Metric's docs, the protocol and the pool's curator each take a share of the spread traders pay (15% and 5% on this pool); their shares build up in the pool until someone calls the factory's collectPoolFees, which happened about once a day. It came to $2,053 over the week, paid out 75/25, and LPs never held it, so it counts against them.


## 2. Why that's surprising: the pool tracked the market

**INSERT IMAGE: 1_week.png**

Every blue dot is a Metric trade; the grey line is Hyperliquid's 24/7 NVDA perp. Through a 24% slide and a +31% Monday on Nasdaq, the dots sit on the line.

The median gap between the pool's trade price and the 24/7 price was 9.4 bp for the week, and 13.2 bp during Friday's −14% session.

**INSERT IMAGE: 3_daily_pricing.png**

We valued every swap at the 24/7 price at the moment it happened. The pool gained on 7 of 8 days, +$5,869 in total, before Metric's and the curator's share. Metric charges traders no separate fee; the spread is built into each quote, so that figure already includes it.

So this is not a stale-price story. The pool didn't hand out bad prices. It ended up holding the wrong side of the move.


## 3. The jump minute

**INSERT IMAGE: 2_jump_minute.png**

At 13:55:46 UTC on Monday, as NVDA started to jump, one swap took 709.5 NVDA from the pool for $99,000, at $139.53 each (tx 0x2375a692…).

That price was inside the 24/7 market's range for that minute ($135.91 to $143.66). The perp closed the minute at $143.66 and opened at $159.59 five minutes later. Against our estimate of the 24/7 price at that second (interpolated inside the minute), LPs gave up about $1,900 on this fill.

Then no swap executed for 94 minutes, through the steepest part of the move and the Nasdaq open. In those 94 minutes the pool logged 19 LP withdrawals. In every other 94-minute window that week the median was 2, and the busiest had 13.

Trading resumed at 15:29:33 with the same order shape: 582 NVDA for $99,000 at $170.10, inside that minute's 24/7 range (tx 0x1706cb18…). Both fills went through the same contract and delivered NVDA to the same address, but were sent by different wallets.

The pool emitted nothing that looks like a pause: apart from the withdrawals and four deposits, its only event in the gap was a fee collection. Metric documents halting trades as a safe state, and this pool runs two guards that reject swaps: a Velocity Guard on fast reference-price moves, and a StopLoss on a 5% drop in a bin's value per LP share. A rejected swap leaves no event, so the chain can't show whether either fired or whether orders simply weren't routed. That question is for the Metric team.


## 4. Six weekends, six positive results

**INSERT IMAGE: 4_six_weekends.png**

On the Nov 20 weekend, NVDA went from a $125.53 Friday close to $133.17 by Sunday 8 pm ET (+6%). The pool took in 6,473 swaps and $1.94M of volume, and its trades made LPs +$8,499: +$1,855 from pricing and +$6,644 from inventory.

That inventory gain isn't the net 528 NVDA times the price move. The pool bought 7,708 NVDA over the weekend at an average 24/7 price of $130.27 and sold 7,179 at $130.99; marked at $133.17, the buys gained more than the sells gave up. After the $438 of fees collected that weekend, LPs finished $8.1k ahead of holding, the same figure as in section 1.

Across all six weekends since launch, the pool's trades made +$18,051 on $25.9M of weekend volume, about 7 bp. That's before fee collection, which started on Nov 3 with a $2,623 catch-up for earlier days, so it can't be split cleanly by weekend. Inside the last three weekend windows it came to about $1,000.


## What this does and doesn't show

- Over the week, LPs trailed holding by $15.1k: pricing +$5.9k, inventory −$18.8k, fee collection −$2.1k (components rounded). Good per-trade pricing did not offset the inventory.
- One week can't tell you whether that's structural. The same mechanics helped LPs by $40.8k during the slide.
- Fee collection is counted against LPs when it happens. Before it, the week's gap is $12.9k instead of $15.1k.
- The 24/7 reference is Hyperliquid's traded perp price, which ran a median 5 bp above its oracle price that week. Measured against the oracle instead, pricing is +$6.5k and inventory −$19.5k; LPs vs holding stays at $15.1k, because it depends only on the start and end prices.
- Our per-trade edge is measured at the instant of each trade against Hyperliquid's perp. [ZEA NAME]'s markouts use [HIS REFERENCE AND HORIZONS], so the bp figures aren't directly comparable.
- It covers one pool: NVDA/USDG on Robinhood Chain. [IF ZEA'S STOCK POOL IS NVDAB ON BNB CHAIN: His NVDAB figures are a different token on a different chain.]
- It does not compare this pool with a passive AMM over the same days. That needs the same measurement on a passive NVDA pool, which is our next study.
- LP results are marked to market at the 24/7 price, not realized profit. They include the spread, exclude LP deposits and withdrawals, and subtract the protocol's and curator's fee share.
- The 24/7 reference is Hyperliquid's xyz:NVDA perp: 1-minute candles from Nov 20 18:06 UTC, 5-minute before that. Per-trade numbers before Friday afternoon are approximate.


## Method

- Swaps: every Swap event from Metric's NVDA/USDG pool (0xbc6426cdbce142dfbff33303dc0923509f61eedc), read from Robinhood Chain's public RPC. All 25,419 swap transactions match their token transfers exactly.
- Pool balance: rebuilt from every NVDA and USDG transfer in and out of the pool, anchored to its on-chain balance at the end of the window. Swap transfers are separated from LP deposits, withdrawals and fee collections by transaction.
- LP vs holding: pool value change minus LP deposits and withdrawals, against holding the tokens the pool held at the start of each period. The difference splits exactly into pricing (each swap against the 24/7 price at that moment), inventory (swap flows marked to the period's end price) and fee collection.
- Times are UTC; the week starts Mon Nov 16 00:00. Weekend: Friday 4 pm ET to Sunday 8 pm ET. Sunday 8 pm ET is marked at the close of the first 15-minute candle after it ($133.17) everywhere in this piece, but trades after 8 pm count in the jump.
- The week ends at the last pool event we read, Tue Nov 24 05:25:48 UTC, marked at $163.36. Ending at the last swap instead (05:03, $163.79) makes the week −$16.5k.
- LP deposits and withdrawals are valued at the 24/7 price when they happen. That choice moves the LP and holding percentages, not the dollar gap between them.
- Two separate rebuilds by AI agents given only the raw data and the method, written without seeing our code or numbers, reproduced the week's pricing (+$5,869), the slide ($40.8k) and the six-weekend result. Their differences from ours came from the window choices above.
- The two $99k fills: 0x2375a692ed546b00b1838a7d4060b668eb4d58f322a6051c13381d697f70ad8b (13:55:46) and 0x1706cb1826c57f83c2823842e9c0a23580091b00789a5967480f06b3be14d696 (15:29:33).
- verify.py recomputes every number in this piece from the raw files, without the analysis code, checks each one against the text of this article, and fails if any differ. With --chain it also re-reads from the chain the swap counts, the gap, both fills, the fee collections and the pool's balances. The raw data is committed with SHA-256 hashes, because Hyperliquid only serves recent candles.

Everything here re-runs from the [repo](https://github.com/sammed-21/oscillon-markout/tree/76fb329c8a60cacc20f11be2b0d822fc6e6a1359/research/metric-nvda/nov-selloff). If you find a mistake, tell us.
