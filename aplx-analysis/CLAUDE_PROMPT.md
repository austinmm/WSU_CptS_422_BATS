# Task: Simulate APLX sell-open / buy-close strategy for the last month

You are doing the heavy analysis. Write a reproducible Python script, run it, and produce a clear written report.

## Instrument
- Ticker: **APLX** (Tradr 2X Long APLD Daily ETF)
- Confirmed: 200% daily leverage on Applied Digital (NASDAQ: APLD)
- Listed Cboe, first trade ~Sep 2025

## Strategy to simulate
For each completed US equity trading day in the last month:
1. At the official **regular-session Open**, **SELL** (short) a full position using 100% of current capital.
2. Just before / at the official **regular-session Close**, **BUY** to cover the entire short.
3. Hold **cash overnight** (no overnight / gap exposure).
4. Compound: next day shorts 100% of updated capital.

Starting capital: **$10,000.00 USD** on the first trading day of the window, before the open trade.

Daily simple return for a full-notional short:
`r = (Open - Close) / Open`
`capital_end = capital_start * (1 + r)`

Equivalent: shares = capital / Open; PnL = shares * (Open - Close).

## Window
Today is **Friday 2026-08-21**. Markets have not opened yet (early morning US).
Use the last ~1 calendar month of **completed** regular sessions:
**2026-07-21 through 2026-08-20 inclusive**.

If you independently fetch data and the last bar is a partial/in-progress 2026-08-21 session, **exclude** it.

## Data
Primary local file already fetched from Yahoo Finance chart API:
`/workspace/aplx-analysis/yahoo-aplx-2mo.json`

Also independently re-fetch (do not blindly trust one source):
- Yahoo: `https://query1.finance.yahoo.com/v8/finance/chart/APLX?interval=1d&range=2mo`
- Optionally Stooq or another public OHLC source if reachable

Use official daily **Open** and **Close** (not adjusted close unless you verify they match unadjusted for this ETF; splits are unlikely but check).
Skip any bar with null/zero open or close.

Write a cleaned CSV of the simulation window to:
`/workspace/aplx-analysis/aplx-daily-ohlc.csv`

## Assumptions (state them in the report)
- No commissions, borrow fees, locate costs, or margin interest
- No bid-ask spread; fills at official open and close prints
- No short-sale restrictions / HTB borrow unavailability
- No PDT / buying-power / locate constraints
- 100% notional short each day (no extra leverage on top of the ETF's 2x)
- Ignore taxes
- This is a backtest of a tactical short-the-open / cover-the-close idea, NOT advice

Also compute a **cost-sensitivity** case: subtract 10 bps round-trip (0.10% of notional) each day as a crude spread/friction estimate, and optionally 5 bps and 20 bps.

## Required outputs
1. Python script: `/workspace/aplx-analysis/simulate_aplx_open_short.py`
2. Report: `/workspace/aplx-analysis/REPORT.md`

Report must include:
- One-sentence answer: ending value of $10,000
- Window, number of trading days, data source
- Day-by-day table: date, open, close, intradaily change %, strategy return %, capital after close
- Total strategy return %, max drawdown of the equity curve, best/worst day
- Comparison: buy-and-hold from first open to last close over the same window
- Comparison: long open-to-close (the inverse of this strategy)
- Assumptions and why real results would be worse (borrow on a leveraged single-stock ETF, wide spreads, open/close auction slippage)
- Note on overnight gaps: this strategy **avoids** them; mention that APLX often gaps and that is a feature of the design

Do not modify unrelated repo files (this is a class BATS project). Keep all artifacts under `/workspace/aplx-analysis/`.

Be precise with money: report ending value to the cent, and show the calculation is reproducible from the CSV.
