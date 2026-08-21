# APLX — Sell-the-Open / Cover-the-Close Backtest: 2-Month vs 1-Month

## Answers

Two independent $10,000 starts, both ending at the last completed close (2026-08-20), shorting APLX
at each regular-session open, covering at the close, and holding cash overnight:

- **Started 2 months ago** — $10,000 on **2026-06-22** → **$27,671.89**, a **+176.72%** total return
  over 43 trading days.
- **Started 1 month ago** — $10,000 on **2026-07-21** → **$12,245.98**, a **+22.46%** total return
  over 23 trading days.

Both figures are before trading costs. At a crude 10 bps round-trip friction per day they become
**$26,528.73 (+165.29%)** and **$11,968.39 (+19.68%)**.

The 1-month run is a **fresh $10,000 start**, not the tail of the 2-month equity curve. On
2026-07-21 the 2-month run was already sitting on $22,596.71.

---

## Setup

| Item | Value |
|---|---|
| Ticker | APLX — Tradr 2X Long APLD Daily ETF (200% daily leverage on Applied Digital, NASDAQ: APLD) |
| Listing | Cboe US (BTS), first trade ~2025-09-09 |
| Window A | 2026-06-22 → 2026-08-20 (43 trading days) |
| Window B | 2026-07-21 → 2026-08-20 (23 trading days) |
| Starting capital | $10,000.00, independently, in each window |
| Position | 100% of capital shorted at the open, fully covered at the close, cash overnight, compounded daily |
| Daily return | `r = (Open − Close) / Open` |

Two calendar months back from 2026-08-21 lands on Sunday 2026-06-21, so the first available session
is 2026-06-22 — which is also where Yahoo's `range=2mo` series begins.

Today is Friday 2026-08-21 and the US regular session has not opened, so **no 2026-08-21 bar exists
and none was used**. The last bar carries a Yahoo `regularMarketTime` of 2026-08-20 16:00:01 ET,
confirming a completed session.

### Data and verification

- **Primary:** Yahoo Finance chart API, `interval=1d&range=2mo` (`yahoo-aplx-2mo.json`, 43 bars).
- **Independent verification:** Nasdaq historical API (`nasdaq-aplx-historical.json`, 57 bars
  covering 2026-06-01 onward), fetched separately.
- **All 43 days of the 2-month window were cross-checked on both open and close, with 0
  mismatches.** This covers every day of both windows.
- Yahoo's `adjclose` equals `close` on every one of the 43 bars, so there is no split or dividend
  adjustment and the raw prints are the correct ones to trade against.
- No bar had a null or zero open/close, so nothing was skipped.

Data: [`aplx-daily-ohlc.csv`](./aplx-daily-ohlc.csv) — all 43 in-window bars, with both equity
curves side by side (`capital_1mo` is blank before 2026-07-21).
Script: [`simulate_aplx_open_short.py`](./simulate_aplx_open_short.py) — runs both windows in one
invocation, stdlib only, `--refetch` to re-download both sources.

---

## Side-by-side comparison

Each window starts independently at $10,000.

| Metric | 2-month | 1-month |
|---|---:|---:|
| Window | 2026-06-22 → 2026-08-20 | 2026-07-21 → 2026-08-20 |
| Trading days | 43 | 23 |
| **Ending capital (0 bps)** | **$27,671.89** | **$12,245.98** |
| **Total return (0 bps)** | **+176.72%** | **+22.46%** |
| Ending capital (10 bps/day) | $26,528.73 | $11,968.39 |
| Total return (10 bps/day) | +165.29% | +19.68% |
| Buy and hold (first open → last close) | $3,129.54 (−68.70%) | $8,807.50 (−11.93%) |
| Long open→close, compounded | $2,433.69 (−75.66%) | $6,347.07 (−36.53%) |
| Overnight only (close → next open) | $12,859.25 (+28.59%) | $13,876.47 (+38.76%) |
| Win rate | 28/43 (65.1%) | 13/23 (56.5%) |
| Best day | 2026-07-29, +25.54% | 2026-07-29, +25.54% |
| Worst day | 2026-08-03, −18.41% | 2026-08-03, −18.41% |
| Max drawdown | −29.53% | −29.53% |

Two things in that table are worth pausing on.

**The best day, worst day and max drawdown are identical across both windows.** That is not a bug.
Both windows end on the same date and share their entire second half, and the most extreme days
(+25.54% on 07-29, −18.41% on 08-03) and the deepest drawdown episode (07-29 peak → 08-04 trough)
all fall inside the shared 1-month segment. Percentage drawdown is scale-invariant, so the same
episode reads as −29.53% whether capital was $31,335.42 (2-month path) or $13,867.25 (1-month path)
at the peak.

**The win rate is the real difference:** 65.1% over two months versus 56.5% over one. The extra 20
days at the front were far more favourable to a short, which is exactly what drives the gap in
returns.

### Full cost sensitivity

| Friction | 2-month | 1-month |
|---|---:|---:|
| 0 bps/day | $27,671.89 (+176.72%) | $12,245.98 (+22.46%) |
| 5 bps/day | $27,094.43 (+170.94%) | $12,106.43 (+21.06%) |
| 10 bps/day | $26,528.73 (+165.29%) | $11,968.39 (+19.68%) |
| 20 bps/day | $25,431.74 (+154.32%) | $11,696.82 (+16.97%) |

---

## Why the two results differ

The 2-month path decomposes cleanly into the 20 days before the 1-month window and the 23 days
inside it:

| Leg | Dates | Days | $10k becomes | Return | Growth factor |
|---|---|---:|---:|---:|---:|
| **A** | 2026-06-22 → 2026-07-20 | 20 | $22,596.71 | +125.97% | 2.259671 |
| **B** | 2026-07-21 → 2026-08-20 | 23 | $12,245.98 | +22.46% | 1.224598 |
| **A × B** | 2026-06-22 → 2026-08-20 | 43 | **$27,671.89** | **+176.72%** | **2.767189** |

2.259671 × 1.224598 = 2.767189 exactly, so the 2-month result *is* the 1-month result multiplied by
what happened in June and early July. Leg B is literally the 1-month run. Had Leg A been flat, the
2-month window would have ended at $12,245.98 — the 1-month number.

**In one sentence:** the 2-month window returned nearly eight times as much because its first 20
days caught APLX in the steepest part of its collapse, when opens fell from $33.04 to $11.74 and the
short won 75% of days, whereas the 1-month window began after that decline had already happened and
traded a choppy, directionless range.

Leg A detail:

| Leg A metric | Value |
|---|---:|
| Win rate | 15/20 (75.0%) — vs 13/23 (56.5%) in Leg B |
| Buy and hold | $3,286.92 (−67.13%), open 33.04 → close 10.86 |
| Long open→close | $3,834.35 (−61.66%) |
| At 10 bps/day | $22,165.66 (+121.66%) |
| Max drawdown | −13.40% |

Leg A was a one-directional collapse: APLX lost 67.13% of its value in 20 sessions, and crucially it
did so *during the day*, which is precisely what this strategy monetises. Leg B was a chop — APLX
opened Leg B at $11.74 and closed the window at $10.34, down only 11.93% overall, with violent
two-sided swings in between (three separate days of ±18% or worse).

The honest reading is that this strategy's headline 2-month number is a **trend artifact**. It made
most of its money shorting a leveraged ETF that was in freefall. That is not evidence of a
persistent open-to-close edge; it is evidence that shorting into a crash works while the crash lasts.
The 1-month window, which excludes the crash, is the more sober sample — and it returned +22.46%
with a −29.53% interior drawdown, on 23 observations.

---

## Day-by-day, 2-month path

`cap 2mo` is the equity curve from $10,000 on 2026-06-22. `cap 1mo` is a separate $10,000 that only
starts on 2026-07-21.

| Date | Open | Close | Intraday % | Strategy % | cap 2mo | cap 1mo |
|---|---:|---:|---:|---:|---:|---:|
| 2026-06-22 | 33.040 | 30.670 | −7.17% | +7.17% | $10,717.31 | — |
| 2026-06-23 | 27.010 | 30.630 | +13.40% | −13.40% | $9,280.93 | — |
| 2026-06-24 | 30.450 | 26.160 | −14.09% | +14.09% | $10,588.49 | — |
| 2026-06-25 | 28.300 | 24.860 | −12.16% | +12.16% | $11,875.57 | — |
| 2026-06-26 | 23.210 | 22.860 | −1.51% | +1.51% | $12,054.65 | — |
| 2026-06-29 | 23.680 | 21.170 | −10.60% | +10.60% | $13,332.40 | — |
| 2026-06-30 | 21.000 | 20.660 | −1.62% | +1.62% | $13,548.26 | — |
| 2026-07-01 | 19.110 | 18.560 | −2.88% | +2.88% | $13,938.19 | — |
| 2026-07-02 | 18.570 | 16.030 | −13.68% | +13.68% | $15,844.65 | — |
| 2026-07-06 | 17.330 | 16.320 | −5.83% | +5.83% | $16,768.09 | — |
| 2026-07-07 | 15.140 | 13.700 | −9.51% | +9.51% | $18,362.94 | — |
| 2026-07-08 | 13.360 | 14.270 | +6.81% | −6.81% | $17,112.17 | — |
| 2026-07-09 | 15.540 | 15.100 | −2.83% | +2.83% | $17,596.68 | — |
| 2026-07-10 | 14.980 | 14.010 | −6.48% | +6.48% | $18,736.12 | — |
| 2026-07-13 | 13.220 | 11.860 | −10.29% | +10.29% | $20,663.59 | — |
| 2026-07-14 | 12.510 | 11.530 | −7.83% | +7.83% | $22,282.32 | — |
| 2026-07-15 | 11.730 | 11.980 | +2.13% | −2.13% | $21,807.42 | — |
| 2026-07-16 | 11.100 | 9.890 | −10.90% | +10.90% | $24,184.63 | — |
| 2026-07-17 | 9.090 | 9.340 | +2.75% | −2.75% | $23,519.48 | — |
| 2026-07-20 | 10.450 | 10.860 | +3.92% | −3.92% | $22,596.71 | — |
| ***— 1-month run starts here, fresh $10,000 —*** | | | | | | |
| 2026-07-21 | 11.740 | 12.610 | +7.41% | −7.41% | $20,922.16 | $9,258.94 |
| 2026-07-22 | 12.000 | 12.570 | +4.75% | −4.75% | $19,928.36 | $8,819.14 |
| 2026-07-23 | 11.920 | 12.430 | +4.28% | −4.28% | $19,075.72 | $8,441.81 |
| 2026-07-24 | 12.000 | 10.175 | −15.21% | +15.21% | $21,976.82 | $9,725.67 |
| 2026-07-27 | 10.950 | 9.570 | −12.60% | +12.60% | $24,746.50 | $10,951.38 |
| 2026-07-28 | 9.815 | 9.730 | −0.87% | +0.87% | $24,960.81 | $11,046.22 |
| 2026-07-29 | 9.750 | 7.260 | −25.54% | **+25.54%** | $31,335.42 | $13,867.25 |
| 2026-07-30 | 8.620 | 10.200 | +18.33% | −18.33% | $25,591.81 | $11,325.46 |
| 2026-07-31 | 11.610 | 9.750 | −16.02% | +16.02% | $29,691.78 | $13,139.87 |
| 2026-08-03 | 9.450 | 11.190 | +18.41% | **−18.41%** | $24,224.73 | $10,720.47 |
| 2026-08-04 | 11.540 | 12.560 | +8.84% | −8.84% | $22,083.55 | $9,772.90 |
| 2026-08-05 | 12.410 | 11.460 | −7.66% | +7.66% | $23,774.07 | $10,521.03 |
| 2026-08-06 | 10.310 | 10.670 | +3.49% | −3.49% | $22,943.93 | $10,153.66 |
| 2026-08-07 | 11.260 | 10.925 | −2.98% | +2.98% | $23,626.55 | $10,455.75 |
| 2026-08-10 | 10.990 | 10.800 | −1.73% | +1.73% | $24,035.01 | $10,636.51 |
| 2026-08-11 | 11.410 | 11.180 | −2.02% | +2.02% | $24,519.51 | $10,850.92 |
| 2026-08-12 | 13.200 | 12.280 | −6.97% | +6.97% | $26,228.44 | $11,607.20 |
| 2026-08-13 | 12.290 | 11.890 | −3.25% | +3.25% | $27,082.09 | $11,984.97 |
| 2026-08-14 | 11.910 | 12.350 | +3.69% | −3.69% | $26,081.58 | $11,542.20 |
| 2026-08-17 | 12.330 | 12.330 | 0.00% | 0.00% | $26,081.58 | $11,542.20 |
| 2026-08-18 | 11.580 | 10.250 | −11.49% | +11.49% | $29,077.13 | $12,867.86 |
| 2026-08-19 | 10.170 | 10.050 | −1.18% | +1.18% | $29,420.22 | $13,019.69 |
| 2026-08-20 | 9.760 | 10.340 | +5.94% | −5.94% | **$27,671.89** | **$12,245.98** |

The 2-month curve peaked at **$31,335.42** on 2026-07-29 and gave back to **$22,083.55** by
2026-08-04 — the −29.53% drawdown, the same three-session episode that hit the 1-month curve.

---

## The intraday / overnight split

The decomposition is the most interesting structural finding, and it holds in both windows.

| Window | Buy and hold | = Long open→close | × Overnight only |
|---|---:|---:|---:|
| 2-month | −68.70% | −75.66% | +28.59% |
| 1-month | −11.93% | −36.53% | +38.76% |

In both windows APLX bled during regular trading hours and recovered part of it overnight. Over the
1-month window the effect is stark: buy-and-hold's modest −11.93% hides a −36.53% intraday loss
against a +38.76% overnight gain (0.6347 × 1.3876 ≈ 0.8807). The strategy's return comes entirely
from capturing one side of that split.

Whether this open-to-close drag is a durable structural feature of a 2x daily-reset leveraged
single-stock ETF or an artifact of two specific months cannot be settled with 43 observations, and
this backtest does not attempt to.

### Overnight gaps

Holding cash overnight is a deliberate design choice. Gap profile in each window:

| Gap metric | 2-month (42 transitions) | 1-month (22 transitions) |
|---|---:|---:|
| Mean absolute gap | 5.45% | 5.17% |
| Median absolute gap | 5.33% | 3.29% |
| Gaps > 5% absolute | 22 of 42 | 9 of 22 |
| Largest up gap | +18.73% (2026-07-30) | +18.73% (2026-07-30) |
| Largest down gap | −11.93% (2026-06-23) | −10.03% (2026-08-06) |
| Mean absolute intraday move | 7.65% | 7.94% |

A 2x leveraged single-stock ETF on a volatile name gaps hard and often — more than half the
overnight transitions in the 2-month window exceeded 5%, and those gaps were net positive in both
windows. A short carrying overnight would have been repeatedly hit by exactly the moves this design
sidesteps. The flip side is that the same discipline forfeits the gains in any period where APLX
gaps down persistently. The strategy is not "avoiding risk," it is choosing to hold only intraday
risk and to be flat for the other ~17.5 hours of each day.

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

It is a backtest of a tactical short-the-open / cover-the-close idea. **It is not investment
advice.** Forty-three sessions — of which twenty are a single directional collapse — is far too
short a sample to establish that any edge exists.

## Why real results would be worse

1. **Execution against auction prints is the biggest fiction.** The model fills the entire position
   at the official open and the official close. In reality you either participate in the opening and
   closing auctions — where a meaningful market-on-open or market-on-close order in a thin ETF moves
   the print against you — or you cross the spread near those times and get a worse level. Every
   basis point of that comes straight off the top, 43 times over in the longer window.

2. **Spreads on APLX are wide.** Daily volume ran roughly 0.7M–2.9M shares on a sub-$35 and later
   sub-$15 ETF. Quoted spreads on leveraged single-stock ETFs are routinely several cents, which on
   a $10 instrument is tens of basis points per round trip. The 10 and 20 bps sensitivity cases are
   plausible, not conservative.

3. **Borrow and locates.** A day-trade short that is flat at the close typically avoids the
   overnight borrow fee, since stock-loan charges are generally assessed on settled overnight short
   balances — so this specific design does dodge much of the carry cost. But you still need an
   available locate every single morning, and a leveraged single-stock ETF collapsing 67% in twenty
   sessions is exactly the security that goes hard-to-borrow or unavailable without warning. One
   morning without a locate breaks the compounding chain, and brokers may charge locate fees whether
   or not the position is held overnight.

4. **Short-sale circuit breakers, and they bind hard here.** After a security falls 10% below its
   prior close, Rule 201 restricts short sales to prices above the national best bid for the rest of
   that day and all of the next. **APLX traded more than 10% below its prior close on 18 of the 43
   days in the 2-month window** (6 of 23 in the 1-month window), with the worst at −27.75% on
   2026-07-29. During Leg A the trigger fired on 12 of 20 days, so for most of the crash — the
   period generating most of the profit — an at-the-open short could not simply hit the bid. It
   would have to rest above it and might not fill at all. This is the single largest reason the
   2-month number is unachievable as stated.

5. **Margin, buying power, and PDT.** Forty-three consecutive day trades on a margin account require
   pattern-day-trader status and a $25,000 minimum equity balance — more than the $10,000 the
   simulation starts with. At $10,000 of starting capital neither backtest is executable as written
   in a US margin account.

6. **Path risk within the day.** The model only sees the open and close. The intraday highs show
   what the position actually endured: on 2026-07-30 the short was opened at 8.62 and the stock
   traded to 10.535 before closing at 10.20. A real short carrying that mark faces margin calls and
   the pressure to cover at the worst moment, neither of which a two-price-per-day model represents.

---

## Reproducibility

```
$ cd /workspace/aplx-analysis
$ python3 simulate_aplx_open_short.py
...
Cross-check    : 43/43 days verified vs Nasdaq, 0 mismatch(es)
$10,000 on 2026-06-22 (2-month) -> $27,671.89   (176.72%)
$10,000 on 2026-07-21 (1-month) -> $12,245.98   (22.46%)
```

Both ending values are recomputable from the CSV alone, without the script's internals:

```python
import csv
from decimal import Decimal

cap2 = cap1 = Decimal("10000")
for r in csv.DictReader(open("aplx-daily-ohlc.csv")):
    o, c = Decimal(r["open"]), Decimal(r["close"])
    ret = (o - c) / o
    cap2 *= 1 + ret                      # 2-month: every row
    if r["date"] >= "2026-07-21":
        cap1 *= 1 + ret                  # 1-month: fresh $10k from 2026-07-21
print(round(cap2, 2), round(cap1, 2))    # -> 27671.89 12245.98
```

Money is carried in `Decimal` throughout and rounded to the cent only for display, so the compounded
chain does not accumulate float error. Prices are taken at four decimal places to strip Yahoo's
float32 representation noise while preserving genuine sub-penny auction prints such as the 10.175
close on 2026-07-24.

Files in this directory:

- `simulate_aplx_open_short.py` — both windows in one run, no third-party dependencies
- `aplx-daily-ohlc.csv` — all 43 in-window bars, per-day returns, and both equity curves
- `yahoo-aplx-2mo.json` — primary source snapshot
- `nasdaq-aplx-historical.json` — independent verification source snapshot
- `run-output.txt` — captured console output backing every number above
