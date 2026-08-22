# Follow-up: add the 2-month window and compare it to 1-month

Same strategy, same $10,000 start, two start dates, both ending at the last completed close (2026-08-20).

## Windows
Today is 2026-08-21 pre-open. Last completed bar is 2026-08-20.

1. **Two months ago → now:** 2026-06-22 through 2026-08-20 inclusive.
   (Two calendar months back from 2026-08-21 is ~2026-06-21, a Sunday; first trading day is 2026-06-22. Yahoo 2mo range already starts there.)
2. **One month ago → now:** 2026-07-21 through 2026-08-20 inclusive (already computed).

Both start at **$10,000 independently** on their first day. Do not chain them. The 1-month run is not the second half of the 2-month equity curve; it is a fresh $10k start on 2026-07-21.

## Strategy (unchanged)
Each day: short 100% of capital at official Open, cover at official Close, cash overnight, compound.
`r = (Open - Close) / Open`

## What to change
Update `/workspace/aplx-analysis/simulate_aplx_open_short.py` to run **both** windows in one invocation.

Outputs:
- `/workspace/aplx-analysis/aplx-daily-ohlc.csv` — **all available bars** in the 2-month file that fall in 2026-06-22..2026-08-20, with columns for:
  - date, open, high, low, close, volume
  - strategy return that day
  - `capital_2mo` — equity curve from $10k on 2026-06-22 (blank/empty before that start; all rows in this file are in-window)
  - `capital_1mo` — equity curve from a fresh $10k on 2026-07-21 (empty/blank on days before 2026-07-21)
- Keep source JSON snapshots.
- Rewrite `/workspace/aplx-analysis/REPORT.md` so the lead answers **both** ending values, then a comparison.

## Report must lead with
Two one-line answers:
- Started 2 months ago ($10k on 2026-06-22): ending value and total return
- Started 1 month ago ($10k on 2026-07-21): ending value and total return

Then a comparison table covering, for each window:
- n trading days
- ending capital / total return (0 bps and 10 bps friction)
- buy-and-hold over that window (first open → last close)
- long open-to-close
- overnight-only
- win rate, best day, worst day, max drawdown of that window's equity curve

Include:
- Day-by-day table for the **2-month** path (all days), with a visual break or marker at 2026-07-21 where the 1-month start begins
- A short "first month vs second month" split of the 2-month equity curve: what $10k became from 2026-06-22 through 2026-07-20 close, vs from 2026-07-21 through 2026-08-20. This is how to explain why 2-month and 1-month results differ: the 2-month start also lived through June 22–July 20, when APLX was still in a large downtrend (opens ~33 → ~11).
- Same assumptions / "real results would be worse" caveats as before; don't delete them
- Reproducibility snippet that prints both ending values from the CSV

Verify every 2-month window day against Nasdaq (already have `nasdaq-aplx-historical.json`; refetch if the Nasdaq file does not cover June 22). Yahoo URL already has range=2mo.

Do not modify files outside `/workspace/aplx-analysis/`. Do not git commit.

Run the script and make REPORT.md match the script output to the cent.
