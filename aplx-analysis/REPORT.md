# APLX — Sell-the-Open / Cover-the-Close Backtest, Last Month

## Answer

**$10,000.00 would have ended at $12,245.98** — a **+22.46%** total return over the 23 completed
trading sessions from **2026-07-21 through 2026-08-20**, shorting APLX at each regular-session open,
covering at each regular-session close, and holding cash overnight.

That is *before* any trading costs. With a crude 10 bps round-trip friction charge each day, the
ending value drops to **$11,968.39 (+19.68%)**.

---

## Setup

| Item | Value |
|---|---|
| Ticker | APLX — Tradr 2X Long APLD Daily ETF (200% daily leverage on Applied Digital, NASDAQ: APLD) |
| Listing | Cboe US (BTS), first trade ~2025-09-09 |
| Window | 2026-07-21 → 2026-08-20 inclusive |
| Trading days | 23 |
| Starting capital | $10,000.00 |
| Position | 100% of capital shorted at the open, fully covered at the close, cash overnight, compounded daily |
| Daily return | `r = (Open − Close) / Open` |

Today is Friday 2026-08-21 and the US regular session has not opened, so **no 2026-08-21 bar exists
and none was used**. The last bar in the data is 2026-08-20 with a Yahoo `regularMarketTime` of
2026-08-20 16:00:01 ET, confirming it is a completed session.

### Data and verification

- **Primary:** Yahoo Finance chart API, `interval=1d&range=2mo` (`yahoo-aplx-2mo.json`, 43 bars).
- **Independent verification:** Nasdaq historical API (`nasdaq-aplx-historical.json`), fetched
  separately during this analysis.
- **All 23 window days were cross-checked open and close, with 0 mismatches** between the two
  sources.
- Yahoo's `adjclose` equals `close` on every one of the 43 bars, so there is no split or dividend
  adjustment in play and the raw prints are the correct ones to trade against.
- No bar in the window had a null or zero open/close, so nothing was skipped.

Cleaned window data: [`aplx-daily-ohlc.csv`](./aplx-daily-ohlc.csv).
Script: [`simulate_aplx_open_short.py`](./simulate_aplx_open_short.py) (`python3 simulate_aplx_open_short.py`,
stdlib only; add `--refetch` to re-download both sources).

---

## Day-by-day

| Date | Open | Close | Intraday % | Strategy % | Capital after close |
|---|---:|---:|---:|---:|---:|
| 2026-07-21 | 11.740 | 12.610 | +7.41% | −7.41% | $9,258.94 |
| 2026-07-22 | 12.000 | 12.570 | +4.75% | −4.75% | $8,819.14 |
| 2026-07-23 | 11.920 | 12.430 | +4.28% | −4.28% | $8,441.81 |
| 2026-07-24 | 12.000 | 10.175 | −15.21% | +15.21% | $9,725.67 |
| 2026-07-27 | 10.950 | 9.570 | −12.60% | +12.60% | $10,951.38 |
| 2026-07-28 | 9.815 | 9.730 | −0.87% | +0.87% | $11,046.22 |
| 2026-07-29 | 9.750 | 7.260 | −25.54% | **+25.54%** | $13,867.25 |
| 2026-07-30 | 8.620 | 10.200 | +18.33% | −18.33% | $11,325.46 |
| 2026-07-31 | 11.610 | 9.750 | −16.02% | +16.02% | $13,139.87 |
| 2026-08-03 | 9.450 | 11.190 | +18.41% | **−18.41%** | $10,720.47 |
| 2026-08-04 | 11.540 | 12.560 | +8.84% | −8.84% | $9,772.90 |
| 2026-08-05 | 12.410 | 11.460 | −7.66% | +7.66% | $10,521.03 |
| 2026-08-06 | 10.310 | 10.670 | +3.49% | −3.49% | $10,153.66 |
| 2026-08-07 | 11.260 | 10.925 | −2.98% | +2.98% | $10,455.75 |
| 2026-08-10 | 10.990 | 10.800 | −1.73% | +1.73% | $10,636.51 |
| 2026-08-11 | 11.410 | 11.180 | −2.02% | +2.02% | $10,850.92 |
| 2026-08-12 | 13.200 | 12.280 | −6.97% | +6.97% | $11,607.20 |
| 2026-08-13 | 12.290 | 11.890 | −3.25% | +3.25% | $11,984.97 |
| 2026-08-14 | 11.910 | 12.350 | +3.69% | −3.69% | $11,542.20 |
| 2026-08-17 | 12.330 | 12.330 | 0.00% | 0.00% | $11,542.20 |
| 2026-08-18 | 11.580 | 10.250 | −11.49% | +11.49% | $12,867.86 |
| 2026-08-19 | 10.170 | 10.050 | −1.18% | +1.18% | $13,019.69 |
| 2026-08-20 | 9.760 | 10.340 | +5.94% | −5.94% | **$12,245.98** |

---

## Performance summary

| Metric | Value |
|---|---|
| Starting capital | $10,000.00 |
| **Ending capital** | **$12,245.98** |
| **Total return** | **+22.46%** |
| Winning days | 13 of 23 (56.5%) |
| Best day | 2026-07-29, +25.54% |
| Worst day | 2026-08-03, −18.41% |
| Max drawdown of equity curve | **−29.53%** ($13,867.25 on 2026-07-29 → $9,772.90 on 2026-08-04) |

The drawdown is the honest headline risk here: the equity curve peaked at $13,867.25 after the
2026-07-29 collapse, then gave back nearly 30% over the next three sessions on two violent
open-to-close rallies (2026-07-30 +18.33% and 2026-08-03 +18.41%). The strategy was also underwater
for its first three days, bottoming at $8,441.81 on 2026-07-23 before any of the gains arrived. A
+22.46% month with a −29.53% interior drawdown on 23 observations is not a demonstration of edge; it
is a small sample of a very high-variance instrument.

### Cost sensitivity

Round-trip friction charged as a flat percentage of notional each day (crude proxy for spread plus
auction slippage):

| Friction | Ending value | Total return |
|---|---:|---:|
| 0 bps/day (headline) | $12,245.98 | +22.46% |
| 5 bps/day | $12,106.43 | +21.06% |
| 10 bps/day | $11,968.39 | +19.68% |
| 20 bps/day | $11,696.82 | +16.97% |

Even 20 bps/day — 23 round trips, roughly 4.6% of notional cumulatively — leaves the result
positive. That is because the raw intraday drift over this window was large relative to plausible
friction. It would not be true in a quieter month.

---

## Comparisons over the same window

| Approach | Ending value | Return |
|---|---:|---:|
| **This strategy** (short open → close, cash overnight) | **$12,245.98** | **+22.46%** |
| Buy and hold (first open 11.74 → last close 10.34) | $8,807.50 | −11.93% |
| Long open → close, compounded daily (exact inverse of this strategy) | $6,347.07 | −36.53% |
| Overnight only, close → next open (the leg this strategy sits out) | $13,876.47 | +38.76% |

The decomposition is the interesting part. Buy-and-hold lost 11.93%, but that modest number hides
two enormous offsetting components: APLX bled −36.53% during regular trading hours while gaining
+38.76% overnight. The intraday and overnight legs multiply back to the buy-and-hold result
(0.6347 × 1.3876 ≈ 0.8807).

So over this particular month, essentially all of APLX's damage happened between the open and the
close, and essentially all of its recovery happened while the market was shut. The strategy's return
comes entirely from capturing one side of that split. Whether that split is a durable structural
feature of a 2x leveraged single-stock ETF or a one-month artifact cannot be established from 23
observations, and this backtest does not attempt to.

---

## Overnight gaps

Holding cash overnight is a deliberate design choice, not an incidental one. Over the 22 overnight
transitions inside the window:

- Mean absolute gap: **5.17%**; median absolute gap: **3.29%**
- **9 of 22 gaps exceeded 5%** in absolute terms
- Largest up gap: **+18.73%** into 2026-07-30; largest down gap: **−10.03%** into 2026-08-06
- Mean absolute intraday (open→close) move: 7.94%

A 2x daily leveraged single-stock ETF on a volatile name gaps hard and often, and those gaps were
strongly positive over this window (+38.76% cumulatively). A short that carried overnight would have
been destroyed by exactly the moves this design sidesteps. The flip side is that the same discipline
would have forfeited the gains in any month where APLX gapped down persistently — the strategy is
not "avoiding risk," it is choosing to hold only intraday risk and to be flat for the other ~17.5
hours of each day.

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
advice**, and 23 sessions is far too short a sample to establish that any edge exists.

## Why real results would be worse

1. **Execution against auction prints is the biggest fiction.** The model fills the entire position
   at the official open and the official close. In reality you either participate in the opening and
   closing auctions — where a meaningful market-on-open or market-on-close order in a thin ETF moves
   the print against you — or you cross the spread near those times and get a worse level. Every
   basis point of that comes straight off the top, 23 times over.

2. **Spreads on APLX are wide.** Daily volume in the window ran roughly 0.7M–2.9M shares on a
   sub-$15 ETF. Quoted spreads on leveraged single-stock ETFs are routinely several cents, which on
   a $10 instrument is tens of basis points per round trip. The 10 and 20 bps sensitivity cases
   above are plausible, not conservative.

3. **Borrow and locates.** A day-trade short that is flat at the close typically avoids the
   overnight borrow fee, since stock-loan charges are generally assessed on settled overnight short
   balances — so this specific design does dodge much of the carry cost. But you still need an
   available locate every single morning, and leveraged single-stock ETFs on hot names are exactly
   the securities that go hard-to-borrow or unavailable without warning. A single morning where no
   locate exists breaks the compounding chain, and brokers may charge locate fees regardless of
   whether the position is held overnight.

4. **Short-sale circuit breakers.** After a security falls 10% below its prior close, Rule 201
   restricts short sales to prices above the national best bid for the remainder of that day and all
   of the next. **APLX traded more than 10% below its prior close on 6 of the 23 days in this
   window** (2026-07-24, 07-27, 07-29, 08-06, 08-18 and 08-19, the worst being −27.75% on 07-29).
   On the mornings following those days, an at-the-open short could not simply hit the bid — it
   would have to rest above it and might not fill at all, precisely on the days this strategy most
   wanted the position.

5. **Margin, buying power, and PDT.** Twenty-three consecutive day trades on a margin account
   require pattern-day-trader status and a $25,000 minimum equity balance — more than the $10,000
   the simulation starts with. At $10,000 of starting capital this specific backtest is not
   executable as written in a US margin account.

6. **Path risk within the day.** The model only sees the open and close. The intraday highs show
   what the position actually endured: on 2026-07-30 the short was opened at 8.62 and the stock
   traded to 10.535 before closing at 10.20. A real short carrying that mark faces margin calls and
   the behavioral pressure to cover at the worst moment, neither of which a two-price-per-day model
   can represent.

---

## Reproducibility

```
$ cd /workspace/aplx-analysis
$ python3 simulate_aplx_open_short.py
...
Cross-check    : 23/23 window days verified, 0 mismatch(es)
Starting capital        : $10,000.00
ENDING CAPITAL          : $12,245.98
Total strategy return   : 22.46%
```

The result is recomputable from the CSV alone, without the script's internals:

```python
import csv
from decimal import Decimal

cap = Decimal("10000")
for r in csv.DictReader(open("aplx-daily-ohlc.csv")):
    o, c = Decimal(r["open"]), Decimal(r["close"])
    cap *= 1 + (o - c) / o
print(round(cap, 2))     # -> 12245.98
```

Money is carried in `Decimal` throughout the script and rounded to the cent only for display, so the
compounded chain does not accumulate float error. Prices are taken from the sources at four decimal
places to strip Yahoo's float32 representation noise while preserving genuine sub-penny auction
prints such as the 10.175 close on 2026-07-24.

Files in this directory:

- `simulate_aplx_open_short.py` — the simulation, runnable with no third-party dependencies
- `aplx-daily-ohlc.csv` — cleaned 23-row window data with per-day returns and the equity curve
- `yahoo-aplx-2mo.json` — primary source snapshot
- `nasdaq-aplx-historical.json` — independent verification source snapshot
- `run-output.txt` — captured console output of the run backing every number above
