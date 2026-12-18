<!--
X ARTICLE. Title field: Is a propAMM better than a normal AMM? Two NVDA pools, one brutal week
Header image: cover.png
To paste: open this file's Markdown preview (Cmd+Shift+V), select all, copy, paste into the X article body.
Then upload each PNG where a line says INSERT IMAGE, and delete that line.
-->

A propAMM gave its LPs better trades than Uniswap seven days running. Then NVDA jumped 17% in five minutes, and its LPs finished the week 2.6% behind just holding. Uniswap's finished 2.2% ahead.

Which pool was "better" comes down to one number: where NVDA ended. It ended at $163. Below about $157, the same trades would have made the propAMM the winner.

The two pools are on Robinhood Chain and trade the same pair, NVDA against USDG. One is a propAMM: Metric, which sets its price from an outside feed. The other is a normal AMM: Uniswap v3 with a 0.05% fee, where the price only moves when someone trades.

We replayed both through the same week, Monday Nov 16 to Tuesday morning Nov 24. NVDA fell 24% in five days, then came the jump on Monday Nov 23.

## TL;DR

- **Better trades: Metric, until Monday.** Five minutes after each trade, Metric's LPs were still up 8.4 bp of volume. The normal pool's were down 2.0 bp.
- **Better week: the normal pool.** Its LPs finished $40.3k ahead of just holding. Metric's finished $15.1k behind.
- **The end price picked the winner.** Value the same trades at $135, close to NVDA's price before the jump, and Metric's LPs are $79k ahead while the normal pool's are $58k behind.
- **One trade cost more than a week of edge.** Metric's LPs earned $7.4k before the jump, measured five minutes after each trade. A single $99,000 trade then cost them $13.6k.
- **Most volume: the normal pool, by far.** $85.7M against $9.3M.


## 1. Nine times the volume

**INSERT IMAGE: 1_scale.png**

The normal pool traded $85.7M over the week and Metric traded $9.3M. The normal pool was also bigger, at $1.80M on average against $0.58M. Per dollar in the pool, it still did three times the trading: $48 against $16.

That matters because LPs earn on volume. Valued at the moment of each trade, after the fees other parties take, the two pools kept almost the same amount per dollar traded over the full week: 4.1 bp for Metric and 4.0 bp for the normal pool. With three times the volume per dollar, the normal pool earned 1.88% on its average size, and Metric earned 0.65%.

Metric did best when Nasdaq was shut. Over the weekend it handled 35% of the two pools' combined volume, against 12% from Monday to Friday's close. It kept 7.3 bp per dollar traded that weekend, and the normal pool kept 2.5 bp.


## 2. Whose edge lasted?

A trade can look good when it happens and bad five minutes later, if the trader knew where the price was going. So we valued every trade again 1, 5 and 15 minutes later.

**INSERT IMAGE: 2_edge_after_trade.png**

Up to Sunday 8 pm ET, Metric's edge held. It was +6.3 bp at the trade and +8.4 bp five minutes later. The normal pool went from +4.3 bp to −2.0 bp: the price moved against its LPs by more than the fee they earned.

The five-minute difference is 10.4 bp, with a 95% range of 7.7 to 13.3. Metric was ahead on each of the seven days before Monday, both at the trade and five minutes later.

This is what propAMMs promise. A normal AMM's price is stale until someone trades against it, and that someone is often an arbitrageur. Metric moves its price first.


## 3. Then one jump undid it

**INSERT IMAGE: 3_lp_vs_hold.png**

This chart compares each pool's LPs with someone who just held the same tokens. The two lines are almost mirror images. At Friday's close Metric was 7.0% ahead and the normal pool 8.9% behind.

- **The normal pool buys on the way down and sells on the way up.** NVDA came back to nearly where it started ($165.77 to $163.36), so that loss reversed and LPs kept the fees. They ended $40.3k ahead, of which $32.9k was fees, valued at the end price.
- **Metric's pool was a net seller on both moves.** Traders bought NVDA from the pool during the fall, which helped LPs, and bought more just before the jump, which hurt them. They ended $15.1k behind. (That's 2.6% of the pool's average size, or 3.0% of its starting value: the gap between −4.1% and −1.1% in our first piece on this pool.)

A single trade did much of the damage at Metric. At 13:55:46 UTC on Monday, someone bought 709.5 NVDA for $99,000. At that moment it cost LPs about $1.9k. Five minutes later, the same trade had cost them $13.6k. Everything Metric's LPs had earned up to Sunday night, measured the same way, was $7.4k.

Count Monday in, and the five-minute result is negative for both pools: −6.0 bp for Metric and −5.7 bp for the normal pool. The jump hurt everyone who was quoting.


## 4. Was it better to stop trading?

After that $99,000 trade, Metric executed no swaps for 94 minutes. The normal pool kept going, with 25,702 swaps and $16.3M of volume in that window.

Its LPs earned $6.5k at the moment of those trades. But they were selling NVDA all the way up, and by the end of the 94 minutes those trades had left them $64.4k behind holding, or 3.2% of the pool.

What if Metric had kept quoting? We can't replay its price feed, so this is only a rough guide: scale the normal pool's result to Metric's roughly $695k, and its LPs would have earned about $2k at the trades and ended the window about $22k behind holding. Metric updates its price faster, so the real figure could be smaller. On that estimate, stopping helped LPs.

The expensive part for them was the 1,405 NVDA sold between Sunday 8 pm ET and the gap, before trading stopped. We can't see from the chain why it stopped.


## So, which is better?

**Before the jump, Metric quoted better.** That held through a 24% fall and a weekend. But a market maker has to be judged on its worst minutes too.

**So the useful question is how often a jump like this happens.** Metric's LPs earned $7.4k in the week before it, and one trade cost $13.6k. At that rate, the edge pays only if a trade like that comes less than about once every 13 days.

NVDA has opened 10% or more away from its previous close 12 times in the last ten years, about once a year. Two of those were this November. That points in Metric's favor, but only roughly: opening gaps aren't the same as five-minute jumps, this was an unusually busy week, and smaller jumps cost money too.

**On the whole week, the normal pool was the better place to have money.** That's because NVDA came back, not because it quoted better.

For Metric, two things would change the picture: more volume per dollar in the pool, and smaller fills when the price starts to run.


## What this doesn't show

- **It's one week, one token and two pools.** A calm week or a steady trend could rank them differently.
- **We split the data at Sunday night after seeing the jump.** That flatters Metric's "before" numbers, so the full-week numbers are above too.
- **"Normal" doesn't mean hands-off.** Uniswap v3 LPs choose price ranges and many adjust them often. Our figure is the average across all of them. Individual LPs did better or worse.
- **The reference price is one market.** We used Hyperliquid's 24/7 NVDA perp: 5-minute candles until Friday Nov 20, 18:06 UTC, and 1-minute after. Values at the trade are less exact before then, for both pools.
- **These are mark-to-market results.** They leave out gas and the cost of hedging.


## Method

- **Metric pool:** 0xbc6426cdbce142dfbff33303dc0923509f61eedc, 25,430 swaps. Fees collected for Metric and the pool's curator ($2.1k) are taken off the LP result.
- **Normal pool:** 0xd4eb21209c4d6093f80b5b84f5c45cc093ea14a3, from Uniswap's official v3 factory, 194,152 swaps. Uniswap's protocol takes a quarter of the fee ($10.7k), which is taken off too. LPs' share of the fees is $32.1k at each trade's price and $32.9k at the end price, because some fees are paid in NVDA.
- **Rebuilding the normal pool:** we replayed every deposit and withdrawal since it was created. Our liquidity matched the figure the pool logged on every one of its swaps.
- **Pool size:** the average of 5-minute snapshots, at the 24/7 price. Percentages in sections 1 and 3 use this average; the 3.2% in section 4 uses the average over the 94 minutes.
- **LPs vs holding:** every token the pool gained or lost through trades, valued at the 24/7 price, minus fees taken by others. Deposits and withdrawals don't count as gains or losses.
- **95% ranges:** we resampled whole hours 4,000 times, so busy hours count as one event and not thousands. Resampling whole days instead gives 8.6 to 12.6, but with only seven days that range is less reliable, so we use the wider one.
- **Opening gaps:** Yahoo daily prices, Nov 2016 to Nov 2026, 2,518 trading days.
- **Checks:** verify.py recomputes the headline numbers from the raw files with separate code and compares them with this text. All 76 checks pass, including spot checks against the chain.

[Code and data on GitHub](https://github.com/sammed-21/oscillon-markout/tree/main/research/metric-nvda/metric-vs-v3). If you find a mistake, tell us.
