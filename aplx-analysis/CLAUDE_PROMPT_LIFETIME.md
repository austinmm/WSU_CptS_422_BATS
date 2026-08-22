# Follow-up: full-history (longest possible) APLX open-short backtest

The user asked: furthest back we can go, longest time frame, and what $10k would have become.

## Hard limit
APLX (Tradr 2X Long APLD Daily ETF) **did not exist before listing**.
- Inception: 2025-09-08
- First trade / Cboe list date: **2025-09-09**
- Yahoo `firstTradeDate` = 2025-09-09 09:30 ET
- Yahoo `range=max` and Nasdaq historical both have **239** daily bars, **2025-09-09 through 2026-08-20**
- No 2026-08-21 bar (today is pre-open)
- Yahoo adjclose == close on every max bar (no split/dividend adjustment)

That 239-session span is the longest honest window. Do not invent earlier APLX prices. Do not proxy with 2x APLD before listing (that is a different product with different NAV, fees, and gaps).

## Data already saved
- `/workspace/aplx-analysis/yahoo-aplx-max.json`
- `/workspace/aplx-analysis/nasdaq-aplx-max.json` (239 rows, 2025-09-09 → 2026-08-20)

Cross-check every lifetime day open+close Yahoo vs Nasdaq. Report mismatch count.

## Strategy (unchanged)
Each completed regular session: short 100% of capital at official Open, cover at official Close, cash overnight, compound.
`r = (Open - Close) / Open`
Start **$10,000.00** independently on the first day of each window.

## Windows to run in one script invocation
1. **Lifetime / max** — 2025-09-09 → 2026-08-20 (the answer to "furthest back")
2. **2-month** — 2026-06-22 → 2026-08-20 (keep prior result)
3. **1-month** — 2026-07-21 → 2026-08-20 (keep prior result)

All three are independent $10k starts, not chained.

## Outputs
Update:
- `/workspace/aplx-analysis/simulate_aplx_open_short.py`
- `/workspace/aplx-analysis/REPORT.md`
- CSV of the **lifetime** bars: `/workspace/aplx-analysis/aplx-daily-ohlc.csv`
  Include `capital_lifetime`, `capital_2mo` (blank before 2026-06-22), `capital_1mo` (blank before 2026-07-21).

Optional extra CSV is fine if the lifetime table is huge; REPORT should not dump all 239 rows as a giant markdown table. Instead:
- Lead with lifetime ending value
- Comparison table: lifetime vs 2-month vs 1-month
- Lifetime equity curve highlights: start, end, peak capital, trough, max DD, best/worst day, win rate
- A compact **monthly** table: month, n days, month strategy return, capital at month-end (lifetime path)
- Note the Oct 2025 spike (opens/closes into the $50–$60 area around 2025-10-15/16) vs later collapse — that is why lifetime can look very different from the last 1–2 months
- Keep buy-and-hold, long open-to-close, overnight-only, 0/5/10/20 bps friction for **lifetime** (and keep 1mo/2mo figures)
- Keep assumptions / "real results would be worse" / PDT / Rule 201
- Mention listing-day 2025-09-09 is included; first-day auction/liquidity can be odd
- Reproducibility snippet for the lifetime ending value from the CSV

## Report lead
Three lines:
- Longest possible window (listing → last close): $10k → ???
- 2-month: $10k → $27,671.89 (must still match prior)
- 1-month: $10k → $12,245.98 (must still match prior)

If 1mo/2mo numbers change, stop and find the bug.

Do not modify files outside `/workspace/aplx-analysis/`. Do not git commit. Run the script; REPORT.md must match to the cent.
