# Overnight backtest prompt (user picks stock and dates)

Give this whole block to another AI. It must ask for the stock and dates (or read them if the user already typed them), then run the backtest. Do not hardcode a ticker.

```text
You are running an OVERNIGHT US-stock backtest. The USER chooses the stock and the dates. You never pick them.

STEP 1 — GET THE INPUTS
If the user already named a ticker and dates in this chat, use those.
Otherwise ask exactly these four questions and WAIT for answers before doing anything else:
  1. Stock ticker? (example: APLX, APLD, SPY)
  2. Start date? (YYYY-MM-DD)
  3. End date? (YYYY-MM-DD, last completed regular session)
  4. Starting cash in USD? (default 10000 if they skip this)

Call those values STOCK, START DATE, END DATE, STARTING CASH.
Do not change STOCK or the dates. If any of 1–3 is missing, ask again. Do not invent a default ticker or window.

STEP 2 — STRATEGY (Fidelity, Pacific Time)
This is NOT a short. The trader owns (or just bought) the shares.
- 6:30 AM PT = US regular open (9:30 AM America/New_York). SELL 100% at the official Open.
- Cash during the regular session (6:30 AM–1:00 PM PT).
- 12:40 PM PT = Fidelity deadline to SEND an On-the-Close buy (3:40 PM ET). The buy FILLS at the official Close, 1:00 PM PT / 4:00 PM ET.
- Overnight they are LONG until the next 6:30 AM PT open, then they sell again.

Use official regular-session Open and Close only. No premarket, no after-hours.
Do NOT treat 12:40 PM as the fill price. On-Close entered at 12:40 PM PT still executes at 4:00 PM ET. Daily OHLC is correct. If you cannot get Open, stop.
Early-close days: use that day’s official Close and note them.
If STOCK did not trade the full window, start at first trade and say so. Do not invent prices.

STEP 3 — MATH
Start with STARTING CASH at the first Open on START DATE (they sell immediately).
Each night i (close_i → open_{i+1}):
  r = (Open_{i+1} - Close_i) / Close_i
  cash *= (1 + r)
Use every completed regular session from START DATE through END DATE inclusive. If END DATE is today and cash session is not closed, drop that day and say so.

STEP 4 — REPORT
Headline: STARTING CASH in STOCK on START DATE → $X on END DATE, return %, N overnight holds, N trading days.

Also:
1. Month-end equity if >40 days; otherwise day-by-day. Best/worst night.
2. Win rate, max drawdown, peak, trough.
3. Same window, fresh STARTING CASH each: buy-and-hold (first Open → last Close); daytime short r = (Open-Close)/Open; 10 bps round-trip friction per cycle.
4. Data source (Yahoo daily is fine) + second source if possible. Null/zero bars skipped.
5. Assumptions: not short so no borrow; no PDT/margin/spread; fills at official Open and Close. Fidelity On-Open in by ~6:15 AM PT; On-Close by 12:40 PM PT; min 100 shares; Nasdaq often rejects those types — if STOCK is Nasdaq-listed, say they’d market-sell 6:30 AM PT and market-buy ~12:58 PM PT, which will not match official prints.
6. One sentence: this wins if STOCK gaps up more than down; down gaps lose. Not advice.
```
