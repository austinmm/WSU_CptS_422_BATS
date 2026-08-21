#!/usr/bin/env python3
"""Simulate a daily sell-the-open / cover-the-close short in APLX (Tradr 2X Long APLD Daily ETF).

Strategy, per completed regular session in the window:
  1. Short 100% of current capital at the official regular-session open.
  2. Buy to cover the entire short at the official regular-session close.
  3. Hold cash overnight (no gap exposure).
  4. Compound into the next session.

Daily simple return of a full-notional short: r = (Open - Close) / Open

Primary data is the local Yahoo Finance chart JSON. A second independent source
(Nasdaq historical API) is used to verify every open/close in the window.

Usage:
    python3 simulate_aplx_open_short.py                # use cached local data
    python3 simulate_aplx_open_short.py --refetch      # re-download both sources first
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.request
import zoneinfo
from decimal import Decimal, ROUND_HALF_UP

HERE = os.path.dirname(os.path.abspath(__file__))
YAHOO_JSON = os.path.join(HERE, "yahoo-aplx-2mo.json")
NASDAQ_JSON = os.path.join(HERE, "nasdaq-aplx-historical.json")
OUT_CSV = os.path.join(HERE, "aplx-daily-ohlc.csv")

YAHOO_URL = "https://query1.finance.yahoo.com/v8/finance/chart/APLX?interval=1d&range=2mo"
NASDAQ_URL = (
    "https://api.nasdaq.com/api/quote/APLX/historical"
    "?assetclass=etf&fromdate=2026-06-01&todate=2026-08-21&limit=120"
)
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"

# Completed regular sessions only. Today is 2026-08-21 pre-open, so it is excluded.
WINDOW_START = dt.date(2026, 7, 21)
WINDOW_END = dt.date(2026, 8, 20)

START_CAPITAL = Decimal("10000.00")
COST_CASES_BPS = [0, 5, 10, 20]  # round-trip friction, basis points of notional per day

NY = zoneinfo.ZoneInfo("America/New_York")
CENT = Decimal("0.01")


# --------------------------------------------------------------------------- data


def _price(x) -> Decimal | None:
    """Yahoo stores prices as float32; round away the binary noise, keep sub-penny prints."""
    if x is None:
        return None
    d = Decimal(repr(float(x))).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    return d if d > 0 else None


def download(url: str, path: str) -> bool:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read()
        json.loads(body)
        with open(path, "wb") as fh:
            fh.write(body)
        return True
    except (urllib.error.URLError, urllib.error.HTTPError, ValueError, OSError) as exc:
        print(f"  ! refetch failed for {os.path.basename(path)}: {exc}", file=sys.stderr)
        return False


def load_yahoo(path: str) -> tuple[dict[dt.date, dict], bool]:
    """Return {date: bar} plus a flag for whether adjclose matches close on every bar."""
    with open(path) as fh:
        result = json.load(fh)["chart"]["result"][0]

    quote = result["indicators"]["quote"][0]
    adj = result["indicators"]["adjclose"][0]["adjclose"]

    bars: dict[dt.date, dict] = {}
    adj_clean = True
    for i, ts in enumerate(result["timestamp"]):
        date = dt.datetime.fromtimestamp(ts, NY).date()
        o, h, l, c = (_price(quote[k][i]) for k in ("open", "high", "low", "close"))
        if o is None or c is None:
            print(f"  ! skipping {date}: null/zero open or close", file=sys.stderr)
            continue
        a = _price(adj[i])
        if a is None or a != c:
            adj_clean = False
        bars[date] = {
            "open": o,
            "high": h,
            "low": l,
            "close": c,
            "volume": quote["volume"][i],
        }
    return bars, adj_clean


def load_nasdaq(path: str) -> dict[dt.date, dict]:
    if not os.path.exists(path):
        return {}
    with open(path) as fh:
        payload = json.load(fh)
    rows = (payload.get("data") or {}).get("tradesTable", {}).get("rows") or []

    def num(s):
        return _price(str(s).replace("$", "").replace(",", "").strip())

    out: dict[dt.date, dict] = {}
    for row in rows:
        date = dt.datetime.strptime(row["date"], "%m/%d/%Y").date()
        o, c = num(row["open"]), num(row["close"])
        if o is None or c is None:
            continue
        out[date] = {"open": o, "close": c}
    return out


def cross_check(yahoo: dict, nasdaq: dict, dates: list[dt.date]) -> tuple[int, int]:
    """Compare open/close between sources over the simulation window."""
    checked = mismatched = 0
    for d in dates:
        if d not in nasdaq:
            print(f"  ! {d}: no Nasdaq bar to verify against", file=sys.stderr)
            continue
        checked += 1
        if yahoo[d]["open"] != nasdaq[d]["open"] or yahoo[d]["close"] != nasdaq[d]["close"]:
            mismatched += 1
            print(
                f"  ! {d}: Yahoo {yahoo[d]['open']}/{yahoo[d]['close']} != "
                f"Nasdaq {nasdaq[d]['open']}/{nasdaq[d]['close']}",
                file=sys.stderr,
            )
    return checked, mismatched


# ---------------------------------------------------------------------- simulation


def simulate(rows: list[dict], cost_bps: int = 0) -> tuple[Decimal, list[Decimal]]:
    """Compound a full-notional daily short. Returns (ending capital, equity curve)."""
    cost = Decimal(cost_bps) / Decimal(10_000)
    capital = START_CAPITAL
    curve = [capital]
    for row in rows:
        r = (row["open"] - row["close"]) / row["open"] - cost
        capital *= Decimal(1) + r
        curve.append(capital)
    return capital, curve


def max_drawdown(curve: list[Decimal]) -> tuple[Decimal, int, int]:
    """Largest peak-to-trough decline of the equity curve, as a fraction."""
    peak = curve[0]
    peak_i = trough_i = 0
    worst = Decimal(0)
    best_peak_i = best_trough_i = 0
    for i, v in enumerate(curve):
        if v > peak:
            peak, peak_i = v, i
        dd = (peak - v) / peak
        if dd > worst:
            worst, best_peak_i, best_trough_i = dd, peak_i, i
    return worst, best_peak_i, best_trough_i


def money(d: Decimal) -> Decimal:
    return d.quantize(CENT, rounding=ROUND_HALF_UP)


def pct(d: Decimal, places: str = "0.01") -> str:
    return f"{(d * 100).quantize(Decimal(places), rounding=ROUND_HALF_UP)}%"


# ---------------------------------------------------------------------------- main


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--refetch", action="store_true", help="re-download both data sources first")
    args = ap.parse_args()

    if args.refetch:
        print("Re-fetching data sources...")
        download(YAHOO_URL, YAHOO_JSON)
        download(NASDAQ_URL, NASDAQ_JSON)

    print(f"Primary source : {os.path.basename(YAHOO_JSON)} (Yahoo Finance chart API, 1d/2mo)")
    yahoo, adj_clean = load_yahoo(YAHOO_JSON)
    nasdaq = load_nasdaq(NASDAQ_JSON)
    print(f"Verify source  : {os.path.basename(NASDAQ_JSON)} (Nasdaq historical API)")
    print(f"Bars loaded    : Yahoo {len(yahoo)}, Nasdaq {len(nasdaq)}")
    print(f"adjclose == close on every Yahoo bar: {adj_clean} "
          f"(=> no split/dividend adjustment, raw prints are usable)")

    dates = sorted(d for d in yahoo if WINDOW_START <= d <= WINDOW_END)
    if not dates:
        print("No bars in window.", file=sys.stderr)
        return 1

    latest = max(yahoo)
    if latest > WINDOW_END:
        print(f"Excluded in-progress/after-window bar(s) at or after {WINDOW_END + dt.timedelta(days=1)}")

    checked, mismatched = cross_check(yahoo, nasdaq, dates)
    print(f"Cross-check    : {checked}/{len(dates)} window days verified, {mismatched} mismatch(es)")

    rows = []
    for d in dates:
        bar = yahoo[d]
        o, c = bar["open"], bar["close"]
        rows.append({
            "date": d,
            "open": o,
            "high": bar["high"],
            "low": bar["low"],
            "close": c,
            "volume": bar["volume"],
            "intraday_chg_pct": (c - o) / o,
            "strategy_ret_pct": (o - c) / o,
        })

    # Equity curve at zero cost, recorded per day for the CSV.
    capital = START_CAPITAL
    for row in rows:
        capital *= Decimal(1) + row["strategy_ret_pct"]
        row["capital_after_close"] = money(capital)

    with open(OUT_CSV, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow([
            "date", "open", "high", "low", "close", "volume",
            "intraday_chg_pct", "strategy_ret_pct", "capital_after_close",
        ])
        for row in rows:
            w.writerow([
                row["date"].isoformat(),
                f"{row['open'].normalize():f}",
                f"{row['high'].normalize():f}" if row["high"] is not None else "",
                f"{row['low'].normalize():f}" if row["low"] is not None else "",
                f"{row['close'].normalize():f}",
                row["volume"],
                f"{row['intraday_chg_pct'] * 100:.4f}",
                f"{row['strategy_ret_pct'] * 100:.4f}",
                f"{row['capital_after_close']:.2f}",
            ])
    print(f"Wrote CSV      : {OUT_CSV} ({len(rows)} rows)")

    ending, curve = simulate(rows, 0)
    ending_m = money(ending)
    total_ret = ending / START_CAPITAL - Decimal(1)

    print()
    print("=" * 96)
    print(f"WINDOW {dates[0]} .. {dates[-1]}   ({len(rows)} completed trading days)")
    print("=" * 96)
    print(f"{'date':<12}{'open':>9}{'close':>9}{'intraday %':>13}{'strategy %':>13}{'capital':>15}")
    print("-" * 96)
    for row in rows:
        print(
            f"{row['date'].isoformat():<12}"
            f"{float(row['open']):>9.3f}{float(row['close']):>9.3f}"
            f"{float(row['intraday_chg_pct']) * 100:>12.2f}%"
            f"{float(row['strategy_ret_pct']) * 100:>12.2f}%"
            f"{float(row['capital_after_close']):>15,.2f}"
        )
    print("-" * 96)

    best = max(rows, key=lambda r: r["strategy_ret_pct"])
    worst = min(rows, key=lambda r: r["strategy_ret_pct"])
    mdd, peak_i, trough_i = max_drawdown(curve)
    win_days = sum(1 for r in rows if r["strategy_ret_pct"] > 0)

    def curve_date(i: int) -> str:
        return "start" if i == 0 else rows[i - 1]["date"].isoformat()

    print(f"Starting capital        : ${money(START_CAPITAL):,.2f}")
    print(f"ENDING CAPITAL          : ${ending_m:,.2f}")
    print(f"Total strategy return   : {pct(total_ret)}")
    print(f"Win days                : {win_days}/{len(rows)} ({win_days / len(rows) * 100:.1f}%)")
    print(f"Best day                : {best['date']} {pct(best['strategy_ret_pct'])}")
    print(f"Worst day               : {worst['date']} {pct(worst['strategy_ret_pct'])}")
    print(f"Max drawdown            : {pct(mdd)} "
          f"(${money(curve[peak_i]):,.2f} on {curve_date(peak_i)} -> "
          f"${money(curve[trough_i]):,.2f} on {curve_date(trough_i)})")

    print()
    print("Cost sensitivity (round-trip friction per day, on notional):")
    for bps in COST_CASES_BPS:
        end_c, _ = simulate(rows, bps)
        print(f"  {bps:>3d} bps/day -> ${money(end_c):>12,.2f}   "
              f"({pct(end_c / START_CAPITAL - Decimal(1))})")

    print()
    first_open = rows[0]["open"]
    last_close = rows[-1]["close"]
    bh_ret = (last_close - first_open) / first_open
    bh_end = START_CAPITAL * (Decimal(1) + bh_ret)
    print("Comparisons over the same window:")
    print(f"  Buy & hold (first open {first_open} -> last close {last_close}): "
          f"${money(bh_end):,.2f}  ({pct(bh_ret)})")

    long_cap = START_CAPITAL
    long_curve = [long_cap]
    for row in rows:
        long_cap *= Decimal(1) + row["intraday_chg_pct"]
        long_curve.append(long_cap)
    print(f"  Long open->close, compounded daily (inverse of strategy):        "
          f"${money(long_cap):,.2f}  ({pct(long_cap / START_CAPITAL - Decimal(1))})")

    overnight_cap = START_CAPITAL
    for i, row in enumerate(rows):
        if i == 0:
            continue
        gap = (row["open"] - rows[i - 1]["close"]) / rows[i - 1]["close"]
        overnight_cap *= Decimal(1) + gap
    print(f"  Overnight only, close->next open (the leg this strategy avoids): "
          f"${money(overnight_cap):,.2f}  ({pct(overnight_cap / START_CAPITAL - Decimal(1))})")

    print()
    print("Overnight gap profile (the exposure this strategy sits out):")
    gaps = [
        (row["date"], (row["open"] - rows[i - 1]["close"]) / rows[i - 1]["close"])
        for i, row in enumerate(rows)
        if i > 0
    ]
    abs_gaps = sorted(abs(g) for _, g in gaps)
    mean_abs = sum(abs_gaps) / len(abs_gaps)
    mid = len(abs_gaps) // 2
    median_abs = (
        abs_gaps[mid] if len(abs_gaps) % 2
        else (abs_gaps[mid - 1] + abs_gaps[mid]) / 2
    )
    big = sum(1 for g in abs_gaps if g > Decimal("0.05"))
    up = max(gaps, key=lambda t: t[1])
    down = min(gaps, key=lambda t: t[1])
    print(f"  overnight transitions   : {len(gaps)}")
    print(f"  mean abs gap            : {pct(mean_abs)}")
    print(f"  median abs gap          : {pct(median_abs)}")
    print(f"  gaps > 5% abs           : {big} of {len(gaps)}")
    print(f"  largest up gap          : {up[0]} {pct(up[1])}")
    print(f"  largest down gap        : {down[0]} {pct(down[1])}")
    mean_intraday = sum(abs(r["intraday_chg_pct"]) for r in rows) / len(rows)
    print(f"  mean abs intraday move  : {pct(mean_intraday)}")

    # Reg SHO Rule 201: triggered when a security trades 10% below its prior close.
    triggers = [
        (row["date"], (row["low"] - rows[i - 1]["close"]) / rows[i - 1]["close"])
        for i, row in enumerate(rows)
        if i > 0 and row["low"] is not None
        and (row["low"] - rows[i - 1]["close"]) / rows[i - 1]["close"] <= Decimal("-0.10")
    ]
    print(f"  Rule 201 trigger days   : {len(triggers)} of {len(rows)} "
          f"(traded >10% below prior close)")
    for d, v in triggers:
        print(f"      {d} {pct(v)}")

    print()
    print(f"$10,000.00 -> ${ending_m:,.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
