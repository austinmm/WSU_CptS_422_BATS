# APLX — Sell-the-Open / Cover-the-Close Backtest: Full History vs 2-Month vs 1-Month

## Answers

Three independent $10,000 starts, all ending at the last completed close (2026-08-20), shorting
APLX at each regular-session open, covering at the close, and holding cash overnight:

- **Longest possible window** (listing → last close), $10,000 on **2025-09-09** →
  **$3,570.18**, a **−64.30%** total return over **239 trading days**.
- **2 months**, $10,000 on **2026-06-22** → **$27,671.89**, **+176.72%** over 43 trading days.
- **1 month**, $10,000 on **2026-07-21** → **$12,245.98**, **+22.46%** over 23 trading days.

**The headline finding is that the strategy is a loser over its full history.** The two short
windows that looked spectacular are a recent, favourable slice of a track record that otherwise
destroyed nearly two-thirds of the capital and drew down 91.36% along the way. The lifetime run
peaked at just **$10,735.06** — barely 7% above its starting stake, reached on 2025-11-21 — and
bottomed at **$927.68** on 2026-05-21.

All figures are before trading costs. At a crude 10 bps round-trip friction per day the lifetime
result falls further, to **$2,802.97 (−71.97%)**.

---

## Why the longest window can't go back further

APLX (Tradr 2X Long APLD Daily ETF) **did not exist before it listed**. Inception was 2025-09-08 and
the first trade was **2025-09-09**, which Yahoo confirms via `firstTradeDate` = 2025-09-09 09:30 ET.
Both Yahoo (`range=max`) and Nasdaq return exactly **239 daily bars, 2025-09-09 through 2026-08-20**,
and they agree with each other on all of them.

That 239-session span is the longest honest window. No pre-listing APLX price has been synthesised,
and no 2x-APLD proxy has been substituted — a synthetic 2x series is a different product with
different NAV mechanics, fees, and gap behaviour, and quoting it as "APLX history" would be fiction.

Today is Friday 2026-08-21 and the US regular session has not opened, so there is no 2026-08-21 bar.
**Listing day 2025-09-09 is included** in the lifetime window; see the caveat about first-day
liquidity below.

---

## Setup

| Item | Value |
|---|---|
| Ticker | APLX — Tradr 2X Long APLD Daily ETF (200% daily leverage on Applied Digital, NASDAQ: APLD) |
| Listing | Cboe US (BTS), first trade 2025-09-09 |
| Lifetime window | 2025-09-09 → 2026-08-20 (239 trading days) |
| 2-month window | 2026-06-22 → 2026-08-20 (43 trading days) |
| 1-month window | 2026-07-21 → 2026-08-20 (23 trading days) |
| Starting capital | $10,000.00, independently, in each window |
| Position | 100% of capital shorted at the open, fully covered at the close, cash overnight, compounded daily |
| Daily return | `r = (Open − Close) / Open` |

### Data, verification, and the 3:1 split

- **Primary:** Yahoo Finance chart API, `interval=1d&range=max` (`yahoo-aplx-max.json`, 239 bars).
- **Independent verification:** Nasdaq historical API (`nasdaq-aplx-max.json`, 239 rows).
- **All 239 lifetime days were cross-checked on both open and close.** 233 matched to the last
  decimal; the other 6 differ by at most 8.0 × 10⁻⁶ relative (e.g. Yahoo 12.4310 vs Nasdaq 12.4309),
  which is rounding of the split adjustment described below, not a disagreement about price.
  **0 genuine mismatches.**
- Yahoo's `adjclose` equals `close` on every bar, so there is no dividend adjustment layered on top.
- No bar had a null or zero open/close, so nothing was skipped.
- **Regression guard:** the `max` series was compared bar-for-bar against the earlier `2mo` snapshot
  used for the previous report — 43 overlapping bars, **0 differences** — and the script asserts
  that the 2-month and 1-month endings still come out to $27,671.89 and $12,245.98. Both hold.

**Both sources report a series adjusted for a 3:1 forward split effective 2026-03-10**, so every bar
before that date is the raw print divided by 3. I verified this rather than assuming it: pre-split
prices become exact cents when multiplied by 3 (2025-09-09's open of 9.2567 is the raw $27.77 ÷ 3;
the 2025-10-16 intraday high of 60.00 is a raw $180.00), the pattern stops cleanly at 2026-03-10, and
the split boundary shows a perfectly ordinary −0.24% overnight gap rather than an artificial jump.

This does not affect the strategy. `r = (Open − Close) / Open` is scale-invariant: dividing both legs
of the same day by 3 leaves the daily return identical, so the equity curve is the same whether you
use adjusted or raw prints. Split-adjusted prices are also the correct basis for buy-and-hold across
the split. All prices quoted in this report are the adjusted ones.

Data: [`aplx-daily-ohlc.csv`](./aplx-daily-ohlc.csv) — all 239 lifetime bars with `capital_lifetime`,
`capital_2mo` (blank before 2026-06-22), and `capital_1mo` (blank before 2026-07-21).
Script: [`simulate_aplx_open_short.py`](./simulate_aplx_open_short.py) — all three windows in one
invocation, stdlib only, `--refetch` to re-download both sources.

---

## Side-by-side comparison

Each window starts independently at $10,000; none is chained to another.

| Metric | Lifetime | 2-month | 1-month |
|---|---:|---:|---:|
| Window | 2025-09-09 → 2026-08-20 | 2026-06-22 → 2026-08-20 | 2026-07-21 → 2026-08-20 |
| Trading days | 239 | 43 | 23 |
| **Ending capital (0 bps)** | **$3,570.18** | **$27,671.89** | **$12,245.98** |
| **Total return (0 bps)** | **−64.30%** | **+176.72%** | **+22.46%** |
| Ending capital (10 bps/day) | $2,802.97 | $26,528.73 | $11,968.39 |
| Total return (10 bps/day) | −71.97% | +165.29% | +19.68% |
| Peak capital | $10,735.06 | $31,335.42 | $13,867.25 |
| Buy and hold | $11,170.29 (+11.70%) | $3,129.54 (−68.70%) | $8,807.50 (−11.93%) |
| Long open→close | $1,128.60 (−88.71%) | $2,433.69 (−75.66%) | $6,347.07 (−36.53%) |
| Overnight only | $98,974.60 (+889.75%) | $12,859.25 (+28.59%) | $13,876.47 (+38.76%) |
| Win rate | 121/239 (50.6%) | 28/43 (65.1%) | 13/23 (56.5%) |
| Best day | 2025-12-15, +36.05% | 2026-07-29, +25.54% | 2026-07-29, +25.54% |
| Worst day | 2025-09-22, −44.56% | 2026-08-03, −18.41% | 2026-08-03, −18.41% |
| Max drawdown | **−91.36%** | −29.53% | −29.53% |
| Rule 201 trigger days | 84/239 (35.1%) | 18/43 (41.9%) | 6/23 (26.1%) |

The lifetime win rate of **50.6%** is the tell. Over 239 sessions the strategy is a coin flip, and a
coin flip compounded at this volatility loses badly.

### Lifetime cost sensitivity

| Friction | Lifetime | 2-month | 1-month |
|---|---:|---:|---:|
| 0 bps/day | $3,570.18 (−64.30%) | $27,671.89 (+176.72%) | $12,245.98 (+22.46%) |
| 5 bps/day | $3,163.50 (−68.37%) | $27,094.43 (+170.94%) | $12,106.43 (+21.06%) |
| 10 bps/day | $2,802.97 (−71.97%) | $26,528.73 (+165.29%) | $11,968.39 (+19.68%) |
| 20 bps/day | $2,200.08 (−78.00%) | $25,431.74 (+154.32%) | $11,696.82 (+16.97%) |

---

## Lifetime equity curve highlights

| Point | Value |
|---|---|
| Start | $10,000.00 before the 2025-09-09 open |
| **Peak** | **$10,735.06** on 2025-11-21 |
| **Trough** | **$927.68** on 2026-05-21 |
| End | **$3,570.18** on 2026-08-20 |
| **Max drawdown** | **−91.36%** ($10,735.06 on 2025-11-21 → $927.68 on 2026-05-21) |
| Best day | 2025-12-15, **+36.05%** (opened 24.8333, closed 15.8800) |
| Worst day | 2025-09-22, **−44.56%** (opened 16.5733, closed 23.9587) |
| Win rate | 121 wins, 117 losses, 1 flat, out of 239 |

The peak is the damning detail: across 239 sessions this strategy's **best moment was 7.35% above
where it started**, and it closed at or above its $10,000 starting stake on **only 2 of 239
sessions** — 2025-11-20 and 2025-11-21. It fell below $10,000 on day one and, apart from that
two-day window, never got back.

### Tail risk of a 100% notional short

| Lifetime | Count |
|---|---:|
| Days losing ≥10% | 38 of 239 |
| Days losing ≥20% | 12 of 239 |
| Days gaining ≥10% | 48 of 239 |

The worst day, **−44.56% on 2025-09-22**, required a **+80.38%** gain just to return to even. That is
the arithmetic that kills this strategy: a full-notional short in a 2x leveraged single-stock ETF has
unbounded loss potential, and APLX rose 44.56% between an open and a close on a day barely two weeks
after listing. A single +100% open-to-close day would have wiped the account out entirely. None
occurred, but nothing about the design prevents one.

---

## Lifetime path by calendar month

A single $10,000 started on 2025-09-09. `APLX open→close` is the month's first open and last close.

| Month | Days | Strategy return | Capital at month end | APLX open → close |
|---|---:|---:|---:|---:|
| 2025-09 | 16 | −56.96% | $4,304.11 | 9.26 → 20.65 |
| 2025-10 | 23 | +30.34% | $5,609.87 | 20.47 → 42.92 |
| 2025-11 | 19 | +15.96% | $6,505.46 | 45.00 → 23.90 |
| 2025-12 | 22 | +15.36% | $7,504.40 | 21.71 → 16.95 |
| 2026-01 | 20 | −44.29% | $4,180.96 | 18.00 → 29.03 |
| 2026-02 | 19 | −22.90% | $3,223.35 | 27.91 → 16.30 |
| 2026-03 | 22 | −10.36% | $2,889.30 | 15.00 → 10.93 |
| 2026-04 | 21 | −31.08% | $1,991.26 | 11.53 → 20.94 |
| 2026-05 | 20 | −47.88% | $1,037.86 | 20.78 → 35.30 |
| 2026-06 | 21 | +68.42% | $1,747.97 | 34.73 → 20.66 |
| 2026-07 | 22 | +119.16% | $3,830.78 | 19.11 → 9.75 |
| 2026-08 | 14 | −6.80% | $3,570.18 | 9.45 → 10.34 |

Five winning months out of twelve. The two enormous ones — July and June 2026, +119.16% and +68.42%
— are precisely the months the 2-month and 1-month windows are made of. **Excluding those two
months, $10,000 would have ended at $967.26**, down 90.3%. The entire recent run of good results is
two months out of twelve.

---

## Why lifetime looks nothing like the last 1–2 months

**In one sentence:** the recent windows caught APLX in a sustained intraday downtrend, while the full
history is dominated by the September–October 2025 launch ramp — when APLX rocketed from a $9.26
listing open to a $60.00 intraday high on 2025-10-16 (a raw, pre-split $180.00) and shorting every
open lost 57.74% in 28 sessions — plus the relentless volatility drag of compounding a full-notional
short through a security whose average absolute intraday move is 8.71%.

Splitting the lifetime at the 2025-10-16 top:

| Segment | Days | Strategy: $10k → | Win rate | APLX buy-and-hold |
|---|---:|---:|---:|---:|
| Ramp, 2025-09-09 → 2025-10-16 | 28 | $4,225.97 (−57.74%) | 9/28 | +440.26% |
| Bust, 2025-10-17 → 2026-08-20 | 211 | $8,448.19 (−15.52%) | 112/211 | −77.51% |

Two things stand out.

**The ramp was lethal.** APLX gained 440% in 28 sessions and the short won only 9 of them, losing
more than half the stake before the fund was six weeks old. That alone caps everything that follows.

**The bust still lost money.** This is the more important and less intuitive result. Over the
following 211 sessions APLX fell 77.51% — exactly the environment this strategy is supposed to
harvest — and shorting every open *still* lost 15.52%. Volatility drag is why. Compounding a
100%-notional position through daily swings averaging 8.71% in absolute terms bleeds capital
regardless of direction, because a 44.56% loss needs an 80.38% gain to undo.

The clinching evidence is that **both directions lost over the lifetime**: long open→close finished
at −88.71% and short open→close at −64.30%. These are not mirror images — they are two sides of the
same drag, and both are negative. Anyone reading the 2-month +176.72% as an edge should note that
the identical rule applied from listing day turned $10,000 into $3,570.18.

### Where APLX's return actually lived

| Window | Buy and hold | = Long open→close | × Overnight only |
|---|---:|---:|---:|
| Lifetime | +11.70% | −88.71% | +889.75% |
| 2-month | −68.70% | −75.66% | +28.59% |
| 1-month | −11.93% | −36.53% | +38.76% |

Over the full life, a listing-day buyer who simply held is **up 11.70%** (9.2567 open → 10.34 close)
despite the fund having round-tripped from $9 to $60 and back. But that entire return, and much more,
was earned **overnight**: holding only close-to-open compounded to +889.75%, while holding only
open-to-close lost 88.71%. The two multiply back to buy-and-hold (0.11286 × 9.89746 ≈ 1.11703).

This is a real and persistent structural feature across all three windows — APLX bleeds during
regular hours and recovers overnight. It is also the reason this strategy *should* work in theory.
That it loses anyway over 239 sessions is a statement about compounding and position sizing, not
about the direction of the drift. A smaller, fixed-fraction short would have monetised the same drift
without the ruinous variance; the 100%-notional design specified here does not.

### Overnight gaps

| Gap metric | Lifetime (238) | 2-month (42) | 1-month (22) |
|---|---:|---:|---:|
| Mean absolute gap | 5.39% | 5.45% | 5.17% |
| Median absolute gap | 4.32% | 5.33% | 3.29% |
| Gaps > 5% absolute | 107 of 238 | 22 of 42 | 9 of 22 |
| Largest up gap | +49.21% (2025-10-10) | +18.73% (2026-07-30) | +18.73% (2026-07-30) |
| Largest down gap | −14.63% (2026-02-18) | −11.93% (2026-06-23) | −10.03% (2026-08-06) |
| Mean absolute intraday move | 8.71% | 7.65% | 7.94% |

Sitting out overnight is deliberate, and over the lifetime it was clearly the right side to avoid
being short: 107 of 238 overnight transitions moved more than 5%, including a **+49.21% gap on
2025-10-10** that would have destroyed an overnight short outright. The strategy correctly dodges
that risk — and still loses, because the intraday leg it does hold is nearly as violent.

---

## Does this only work when the stock is going down?

**Each day, yes. Over a stretch of days, no.**

The short wins a given session if and only if that session's close is below its open. It does **not**
automatically win because APLX is in a downtrend, because last week's close is lower, or because
buy-and-hold is negative. Overnight drops are invisible to this design (it is in cash). A crash that
happens as a gap-down, then a bounce into the close, **loses** for the short.

The bust segment is the proof: from 2025-10-17 through 2026-08-20 APLX fell **77.51%** and shorting
every open still lost **15.52%**. "Wait until it's going down" is not a sufficient fix.

What the lifetime numbers actually say:

| Fact | Number |
|---|---|
| Win rate (close &lt; open) | 121 / 239 = **50.6%** — a coin flip |
| Average *daily* short return | **+0.26%** (there *was* a small open-to-close fade) |
| Daily standard deviation | **11.43%** |
| Sum of those daily returns, not compounded | +61% |
| Same returns compounded at 100% notional | **−64.30%** |

So the rule is not "it only works in bear markets." It is: there was a slight positive average fade,
and 100% notional in 11% daily volatility turned that into ruin. A −44.56% day (2025-09-22) needs
+80.38% just to get back to even. That is why both the full-size short **and** the full-size long
lost over the lifetime.

Naive filters on this same 239-day file (cash on skipped days, still 100% on taken days):

| Rule | Days taken | Ending $10k | Max DD |
|---|---:|---:|---:|
| Original (short every open) | 239 | $3,570 (−64%) | −91% |
| Short only if prior close &lt; 20-day SMA ("downtrend") | 124 | $4,120 (−59%) | −89% |
| Short only after a gap-up open (fade overnight strength) | 134 | $13,891 (+39%) | −82% |
| Short only after a gap-down open | 103 | $2,860 (−71%) | −82% |
| Skip the 28-day listing ramp | 211 | $8,448 (−16%) | −91% |

The gap-up fade is the one filter that matches the structural story (APLX tended to gap up overnight
and is the leg this design already sits out). It improved the point estimate and still had an 82%
drawdown at full size. The SMA-downtrend filter **did not** save it. Other splits of 239 days of one
ticker are easy to overfit and should not be treated as a found edge.

### What actually makes it safer (and what does not "win more")

**Safer and "win more" fight each other.** The 1-month and 2-month jackpots came from 100% notional
in a crash. That is the opposite of safer.

Position size on *every* day, same 239 sessions, no other filter:

| Notional each day | $10k becomes | Total return | Max drawdown |
|---|---:|---:|---:|
| 100% (original) | $3,570 | −64.30% | −91.36% |
| 50% | $9,129 | −8.71% | −62.11% |
| **25%** | **$10,563** | **+5.63%** | **−34.63%** |
| 10% | $10,466 | +4.66% | −14.44% |

The only change that turned the lifetime path from a wipeout into a small gain with a survivable
drawdown was **using a fraction of capital, not all of it**. Win rate is unchanged (still ~51%).
You do not win more days. You stop letting one +44% open-to-close rally against the short take most
of the account.

Gap-up fade at 25% notional ended at **$13,025 (+30%)** with a **−27%** drawdown on this sample.
That is still one ticker, 11 months, no costs, and not a live edge.

What does **not** make this safer:

- Switching to "only short when the stock looks like it's going down." Already tested; still lost.
- Holding overnight to "win more." Overnight-only was +890% in sample with a −58% drawdown and a
  **+49%** gap. That is a different, larger risk, and it is the risk this strategy was designed to
  avoid. One 2x ETF's launch year is not a reason to start holding it overnight.
- Using a 2x single-stock ETF as the vehicle if the goal is safety. APLD itself is already violent;
  APLX doubles the daily move and the left tail.
- Stops inferred from daily bars. The model only sees open and close. A stop based on the high/low
  would have been hit on days like 2026-07-30 (short 8.62, traded to 10.54) and is not something this
  file can honestly optimize.

Practical constraints that already cap how "refined" this can get on Fidelity: no on-open short,
Rule 201 the morning after 84 of these 239 days, locates, PDT at $10k, and auction slippage. Those
do not go away if the rule is prettier.

**Not investment advice.** 239 sessions of one listing is enough to show that 100% notional is
unsafe. It is not enough to claim a filtered, smaller-size version will keep working.

---

## "Wouldn't lots of stocks 100x with sell-open / buy-close over enough time?"

No. That result shows up when you **already know which names died**, or when you mix this rule up
with the **overnight** hold (buy close, sell next open). It does not show up on ordinary stocks you
short every day at full size.

Same $10,000, 100% notional short at the open and cover at the close, daily bars through 2026-08-20:

| Name | First day | Days | This short | Buy and hold |
|---|---|---:|---:|---:|
| SPY | 1993-01-29 | 8,447 | **$3,616 (0.36×)** | $173,441 (17.3×) |
| QQQ | 1999-03-10 | 6,905 | $5,040 (0.50×) | 13.9× |
| IWM | 2000-05-26 | 6,597 | $10,236 (1.02×) | 6.5× |
| AAPL | 1990-01-02 | 9,226 | $63 (0.01×) | 989× |
| NVDA | 1999-01-22 | 6,937 | $19 (~0×) | 4,957× |
| TSLA | 2010-06-29 | 4,061 | $461 (0.05×) | 272× |
| APLD | 2022-04-13 | 1,092 | $343 (0.03×) | 6.1× |
| TQQQ | 2010-02-11 | 4,156 | $69 (0.01×) | 346× |
| SQQQ | 2010-02-11 | 4,156 | $126,046 (**12.6×**) | ~0× |
| APLX | 2025-09-09 | 239 | $3,570 (0.36×) | 1.12× |

The famous names did the opposite of 100× for this short: they 100×–5,000× **if you were long**.
Shorting them every open went to approximately zero. The one big winner in that table is **SQQQ**, a
3× inverse Nasdaq ETF that decayed toward zero in a 16-year bull market — shorting a product that
was designed to die. That is still 12.6× with a −59% drawdown, not 100×, and it required holding a
full-size short through every bear-market bounce.

Where people get the 100× story:

1. **Hindsight on the names that died.** If you only keep stocks that later went to zero, of course
   a daily short looks like a money printer. You do not get to know that list in 1999. NVDA is in
   the same universe as the ones that died.
2. **Mixing this up with overnight.** Almost all of SPY's 17.3× since 1993 was earned **from close
   to next open** (overnight-only: 13.6×). Long open-to-close was only 1.28× in 33 years. Short
   open-to-close was 0.36×. The well-documented "intraday is weak" fact is real; it is **not** the
   same as "shorting the day 100×s."
3. **Crash windows and 2×/3× products.** APLX's last two months (+177%) and SQQQ's lifetime are this
   class. They are path-dependent jackpots, not a general law of stocks.
4. **Tiny size on a huge basket.** A 0.1% sleeve in 1,000 names does not blow up when one name
   doubles against you. That is a different strategy than $10k, 100% in one ticker. Even then the
   market-wide version is roughly "short SPY during the day," which lost money for 33 years.

**Over enough time, compounding a full-size short on a name that tends to go up is how you get
wiped out, not 100×.** Time helps a positive-drift long. It punishes a 100% short that is wrong on
average, because the up days are larger than the down days and a stock can rise more than 100%
open-to-close (APLD did −56% to this short on 2022-07-19).

---

## APLX vs APLD from listing day ($10,000 on 2025-09-09)

**What “sell at the open, buy at the close” actually is depends on what you start with.**

Same two orders, 239 days, APLX:

| You start with | What you are during the day | What you are overnight | $10k becomes |
|---|---|---|---:|
| **Cash** (short the open, buy to cover at the close) | short | cash | **$3,570** |
| **Shares** (sell *your* APLX at the open, buy it back at the close) | cash / flat | long | **$98,975** |

The $3,570 number is **not** overnight. Overnight is the share-owner version: you dump the stock for the regular session and own it again from close until the next open.

Same 239 sessions through 2026-08-20. APLX opened 9.2567 and closed 10.34. APLD opened 14.77 and
closed 28.65. They moved the same open-to-close direction on 237 of 239 days; APLX's daily move was
about 2× APLD's.

| Rule | APLX | APLD | APLD − APLX |
|---|---:|---:|---:|
| **Short open→close, 100%** | **$3,570.18 (−64.30%)** | **$7,335.04 (−26.65%)** | **+$3,764.86** |
| Short open→close, 25% | $10,563.00 (+5.63%) | $10,004.14 (+0.04%) | −$558.86 |
| Long open→close, 100% | $1,128.60 (−88.71%) | $6,017.32 (−39.83%) | +$4,888.72 |
| Overnight only | $98,974.60 (+889.75%) | $32,235.98 (+222.36%) | −$66,738.62 |
| Buy and hold | $11,170.29 (+11.70%) | $19,397.43 (+93.97%) | +$8,227.14 |

The daily short still lost in **both**. APLD only lost less: you keep $7,335 instead of $3,570.
Buy-and-hold APLD is the comparison that actually made money ($19,397 vs $11,170). Overnight is
where 2× leverage *helped* (APLX $98,975 vs APLD $32,236) — that is the opposite of this strategy.

Month-end capital of the **100% short** (one $10k started 2025-09-09):

| Month | APLX | APLD | Difference |
|---|---:|---:|---:|
| 2025-09 | $4,304.11 | $6,453.38 | +$2,149 |
| 2025-10 | $5,609.87 | $7,430.81 | +$1,821 |
| 2025-11 | $6,505.46 | $7,941.96 | +$1,437 |
| 2025-12 | $7,504.40 | $8,434.20 | +$930 |
| 2026-01 | $4,180.96 | $6,453.06 | +$2,272 |
| 2026-02 | $3,223.35 | $6,096.47 | +$2,873 |
| 2026-03 | $2,889.30 | $6,125.96 | +$3,237 |
| 2026-04 | $1,991.26 | $5,269.51 | +$3,278 |
| 2026-05 | $1,037.86 | $3,924.47 | +$2,887 |
| 2026-06 | $1,747.97 | $5,127.27 | +$3,379 |
| 2026-07 | $3,830.78 | $7,621.86 | +$3,791 |
| 2026-08 | **$3,570.18** | **$7,335.04** | **+$3,765** |

Both shorts peaked 2025-11-21 (APLX $10,735, APLD $10,183) and bottomed 2026-05-21 (APLX $928,
APLD $3,687).

---

## Assumptions

This backtest assumes all of the following, none of which hold exactly in practice:

- No commissions, borrow fees, locate costs, or margin interest
- No bid-ask spread; fills at the official opening and closing auction prints
- No short-sale restrictions and no hard-to-borrow unavailability
- No pattern-day-trader, buying-power, or locate constraints
- 100% notional short each day, with no additional leverage layered on top of the ETF's own 2x
- Taxes ignored entirely
- Fills are always available in full size at the print

It is a backtest of a tactical short-the-open / cover-the-close idea. **It is not investment advice.**

## Why real results would be worse

1. **Listing-day and early liquidity are unreliable.** 2025-09-09 is included in the lifetime window,
   and it traded just 168,300 shares — against a lifetime range of 69,600 to 4,428,800. A brand-new
   ETF's first opening auction is thin and its early spreads are wide, so the first few days' open
   and close prints are the least trustworthy in the series and the least likely to be executable in
   size. The lifetime result depends on them.

2. **Execution against auction prints is the biggest fiction.** The model fills the entire position
   at the official open and the official close. In reality you either participate in the auctions —
   where a meaningful market-on-open or market-on-close order in a thin ETF moves the print against
   you — or you cross the spread near those times and get a worse level. Over 239 sessions that is
   478 executions, and every basis point compounds against you.

3. **Spreads on APLX are wide.** Quoted spreads on leveraged single-stock ETFs are routinely several
   cents, which on a $10–$50 instrument is tens of basis points per round trip. The 10 and 20 bps
   sensitivity cases are plausible, not conservative — and they make the lifetime loss worse, not
   better (−71.97% and −78.00%).

4. **Borrow and locates.** A day-trade short that is flat at the close typically avoids the overnight
   borrow fee, since stock-loan charges are generally assessed on settled overnight short balances —
   so this design does dodge much of the carry cost. But you still need an available locate every
   single morning across 239 mornings, and a leveraged single-stock ETF that gains 440% in its first
   28 sessions is exactly the security that goes hard-to-borrow or unavailable without warning. One
   morning without a locate breaks the chain, and brokers may charge locate fees regardless.

5. **Short-sale circuit breakers, and they bind constantly.** After a security falls 10% below its
   prior close, Rule 201 restricts short sales to prices above the national best bid for the rest of
   that day and all of the next. **APLX traded more than 10% below its prior close on 84 of the 239
   lifetime days — 35.1% of all sessions** (18 of 43 in the 2-month window, 6 of 23 in the 1-month).
   On the mornings following those days an at-the-open short could not simply hit the bid; it would
   have to rest above it and might not fill at all. Any window whose profit is concentrated in
   post-crash mornings — which is exactly what the 2-month result is — is the least achievable.

6. **Margin, buying power, and PDT.** 239 consecutive day trades on a margin account require
   pattern-day-trader status and a $25,000 minimum equity balance — more than the $10,000 the
   simulation starts with. None of these three backtests is executable as written in a US margin
   account at $10,000 of capital. Worse, the lifetime equity curve falls to $927.68, far below any
   margin minimum, so the account would have been closed out long before the recovery.

7. **Path risk within the day, and genuine ruin risk.** The model only sees the open and close. A
   full-notional short has unbounded downside: on 2025-09-22 APLX rose 44.56% from open to close, and
   the intraday high was higher still. A real short carrying that mark faces margin calls and forced
   covering at the worst possible moment, which a two-price-per-day model cannot represent.

---

## Reproducibility

```
$ cd /workspace/aplx-analysis
$ python3 simulate_aplx_open_short.py
...
Cross-check    : 239/239 lifetime days checked vs Nasdaq | 233 exact, 239 within 0.0001 tolerance, 0 genuine mismatch(es)
Regression     : max series vs prior 2mo snapshot -> 43 overlapping bars, 0 difference(s)
Prior result   : 2-month ending $27,671.89 (expected $27,671.89) [OK]
Prior result   : 1-month ending $12,245.98 (expected $12,245.98) [OK]
...
$10,000 on 2025-09-09 (lifetime, 239 days) -> $3,570.18   (-64.30%)
$10,000 on 2026-06-22 (2-month, 43 days)  -> $27,671.89   (176.72%)
$10,000 on 2026-07-21 (1-month, 23 days)  -> $12,245.98   (22.46%)
```

All three ending values are recomputable from the CSV alone, without the script's internals:

```python
import csv
from decimal import Decimal

capL = cap2 = cap1 = Decimal("10000")
for r in csv.DictReader(open("aplx-daily-ohlc.csv")):
    o, c = Decimal(r["open"]), Decimal(r["close"])
    ret = (o - c) / o
    capL *= 1 + ret                          # lifetime: every row
    if r["date"] >= "2026-06-22":
        cap2 *= 1 + ret                      # fresh $10k from 2026-06-22
    if r["date"] >= "2026-07-21":
        cap1 *= 1 + ret                      # fresh $10k from 2026-07-21
print(round(capL, 2), round(cap2, 2), round(cap1, 2))
# -> 3570.18 27671.89 12245.98
```

Money is carried in `Decimal` throughout and rounded to the cent only for display, so the compounded
chain does not accumulate float error over 239 steps. Prices are taken at four decimal places to
strip Yahoo's float32 representation noise while preserving both genuine sub-penny auction prints
(the 10.175 close on 2026-07-24) and the ÷3 split-adjusted values (9.2567 on listing day).

Files in this directory:

- `simulate_aplx_open_short.py` — all three windows in one run, no third-party dependencies
- `aplx-daily-ohlc.csv` — all 239 lifetime bars, per-day returns, and all three equity curves
- `yahoo-aplx-max.json` / `nasdaq-aplx-max.json` — lifetime source snapshots
- `yahoo-aplx-2mo.json` / `nasdaq-aplx-historical.json` — earlier snapshots, kept as regression guard
- `run-output.txt` — captured console output backing every number above
