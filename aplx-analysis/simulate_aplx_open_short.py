#!/usr/bin/env python3
"""Simulate a daily sell-the-open / cover-the-close short in APLX (Tradr 2X Long APLD Daily ETF).

Strategy, per completed regular session in a window:
  1. Short 100% of current capital at the official regular-session open.
  2. Buy to cover the entire short at the official regular-session close.
  3. Hold cash overnight (no gap exposure).
  4. Compound into the next session.

Daily simple return of a full-notional short: r = (Open - Close) / Open

Two independent windows are simulated, each starting fresh at $10,000:
  * 2-month: 2026-06-22 .. 2026-08-20
  * 1-month: 2026-07-21 .. 2026-08-20
The 1-month run is NOT the tail of the 2-month equity curve; it is a separate $10,000 start.

Primary data is the local Yahoo Finance chart JSON. A second independent source
(Nasdaq historical API) is used to verify every open/close in both windows.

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
WINDOW_END = dt.date(2026, 8, 20)
TWO_MONTH_START = dt.date(2026, 6, 22)   # 2 calendar months back lands on Sun 6/21; first session is 6/22
ONE_MONTH_START = dt.date(2026, 7, 21)

WINDOWS = [
    ("2-month", TWO_MONTH_START, WINDOW_END),
    ("1-month", ONE_MONTH_START, WINDOW_END),
]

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
    """Compare open/close between sources across the given dates."""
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


def build_rows(yahoo: dict[dt.date, dict], start: dt.date, end: dt.date) -> list[dict]:
    rows = []
    for d in sorted(d for d in yahoo if start <= d <= end):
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
    return rows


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


def analyze(label: str, rows: list[dict]) -> dict:
    """Everything the report needs about one window."""
    ending, curve = simulate(rows, 0)
    mdd, peak_i, trough_i = max_drawdown(curve)

    long_cap = START_CAPITAL
    for row in rows:
        long_cap *= Decimal(1) + row["intraday_chg_pct"]

    overnight_cap = START_CAPITAL
    gaps = []
    for i, row in enumerate(rows):
        if i == 0:
            continue
        gap = (row["open"] - rows[i - 1]["close"]) / rows[i - 1]["close"]
        gaps.append((row["date"], gap))
        overnight_cap *= Decimal(1) + gap

    abs_gaps = sorted(abs(g) for _, g in gaps)
    mid = len(abs_gaps) // 2
    median_abs = (
        abs_gaps[mid] if len(abs_gaps) % 2
        else (abs_gaps[mid - 1] + abs_gaps[mid]) / 2
    )

    first_open, last_close = rows[0]["open"], rows[-1]["close"]
    bh_ret = (last_close - first_open) / first_open

    triggers = [
        (row["date"], (row["low"] - rows[i - 1]["close"]) / rows[i - 1]["close"])
        for i, row in enumerate(rows)
        if i > 0 and row["low"] is not None
        and (row["low"] - rows[i - 1]["close"]) / rows[i - 1]["close"] <= Decimal("-0.10")
    ]

    return {
        "label": label,
        "rows": rows,
        "n": len(rows),
        "start": rows[0]["date"],
        "end": rows[-1]["date"],
        "ending": ending,
        "curve": curve,
        "total_ret": ending / START_CAPITAL - Decimal(1),
        "costs": {b: simulate(rows, b)[0] for b in COST_CASES_BPS},
        "win_days": sum(1 for r in rows if r["strategy_ret_pct"] > 0),
        "best": max(rows, key=lambda r: r["strategy_ret_pct"]),
        "worst": min(rows, key=lambda r: r["strategy_ret_pct"]),
        "mdd": mdd,
        "mdd_peak_i": peak_i,
        "mdd_trough_i": trough_i,
        "first_open": first_open,
        "last_close": last_close,
        "bh_ret": bh_ret,
        "bh_end": START_CAPITAL * (Decimal(1) + bh_ret),
        "long_end": long_cap,
        "overnight_end": overnight_cap,
        "gaps": gaps,
        "mean_abs_gap": sum(abs_gaps) / len(abs_gaps),
        "median_abs_gap": median_abs,
        "big_gaps": sum(1 for g in abs_gaps if g > Decimal("0.05")),
        "up_gap": max(gaps, key=lambda t: t[1]),
        "down_gap": min(gaps, key=lambda t: t[1]),
        "mean_abs_intraday": sum(abs(r["intraday_chg_pct"]) for r in rows) / len(rows),
        "rule201": triggers,
    }


def print_window(s: dict) -> None:
    def curve_date(i: int) -> str:
        return "start" if i == 0 else s["rows"][i - 1]["date"].isoformat()

    print()
    print("=" * 96)
    print(f"{s['label'].upper()} WINDOW  {s['start']} .. {s['end']}   "
          f"({s['n']} completed trading days)   fresh ${money(START_CAPITAL):,.2f} start")
    print("=" * 96)
    print(f"Starting capital        : ${money(START_CAPITAL):,.2f}")
    print(f"ENDING CAPITAL          : ${money(s['ending']):,.2f}")
    print(f"Total strategy return   : {pct(s['total_ret'])}")
    print(f"Win days                : {s['win_days']}/{s['n']} "
          f"({s['win_days'] / s['n'] * 100:.1f}%)")
    print(f"Best day                : {s['best']['date']} {pct(s['best']['strategy_ret_pct'])}")
    print(f"Worst day               : {s['worst']['date']} {pct(s['worst']['strategy_ret_pct'])}")
    print(f"Max drawdown            : {pct(s['mdd'])} "
          f"(${money(s['curve'][s['mdd_peak_i']]):,.2f} on {curve_date(s['mdd_peak_i'])} -> "
          f"${money(s['curve'][s['mdd_trough_i']]):,.2f} on {curve_date(s['mdd_trough_i'])})")

    print()
    print("Cost sensitivity (round-trip friction per day, on notional):")
    for bps, end_c in s["costs"].items():
        print(f"  {bps:>3d} bps/day -> ${money(end_c):>12,.2f}   "
              f"({pct(end_c / START_CAPITAL - Decimal(1))})")

    print()
    print("Comparisons over the same window:")
    print(f"  Buy & hold (first open {s['first_open']} -> last close {s['last_close']}): "
          f"${money(s['bh_end']):,.2f}  ({pct(s['bh_ret'])})")
    print(f"  Long open->close, compounded daily (inverse of strategy):        "
          f"${money(s['long_end']):,.2f}  ({pct(s['long_end'] / START_CAPITAL - Decimal(1))})")
    print(f"  Overnight only, close->next open (the leg this strategy avoids): "
          f"${money(s['overnight_end']):,.2f}  "
          f"({pct(s['overnight_end'] / START_CAPITAL - Decimal(1))})")

    print()
    print("Overnight gap profile (the exposure this strategy sits out):")
    print(f"  overnight transitions   : {len(s['gaps'])}")
    print(f"  mean abs gap            : {pct(s['mean_abs_gap'])}")
    print(f"  median abs gap          : {pct(s['median_abs_gap'])}")
    print(f"  gaps > 5% abs           : {s['big_gaps']} of {len(s['gaps'])}")
    print(f"  largest up gap          : {s['up_gap'][0]} {pct(s['up_gap'][1])}")
    print(f"  largest down gap        : {s['down_gap'][0]} {pct(s['down_gap'][1])}")
    print(f"  mean abs intraday move  : {pct(s['mean_abs_intraday'])}")
    print(f"  Rule 201 trigger days   : {len(s['rule201'])} of {s['n']} "
          f"(traded >10% below prior close)")
    for d, v in s["rule201"]:
        print(f"      {d} {pct(v)}")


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

    if max(yahoo) > WINDOW_END:
        print(f"Excluded bar(s) after {WINDOW_END} (today's session is not complete)")

    stats: dict[str, dict] = {}
    for label, start, end in WINDOWS:
        rows = build_rows(yahoo, start, end)
        if not rows:
            print(f"No bars in {label} window.", file=sys.stderr)
            return 1
        stats[label] = analyze(label, rows)

    full = stats["2-month"]["rows"]          # superset; drives the CSV
    checked, mismatched = cross_check(yahoo, nasdaq, [r["date"] for r in full])
    print(f"Cross-check    : {checked}/{len(full)} days verified vs Nasdaq, "
          f"{mismatched} mismatch(es)")

    # --------------------------------------------------------------- CSV
    _, curve_2mo = simulate(full, 0)
    curve_1mo_map = {
        r["date"]: v
        for r, v in zip(stats["1-month"]["rows"], stats["1-month"]["curve"][1:])
    }

    with open(OUT_CSV, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow([
            "date", "open", "high", "low", "close", "volume",
            "intraday_chg_pct", "strategy_ret_pct", "capital_2mo", "capital_1mo",
        ])
        for i, row in enumerate(full):
            c1 = curve_1mo_map.get(row["date"])
            w.writerow([
                row["date"].isoformat(),
                f"{row['open'].normalize():f}",
                f"{row['high'].normalize():f}" if row["high"] is not None else "",
                f"{row['low'].normalize():f}" if row["low"] is not None else "",
                f"{row['close'].normalize():f}",
                row["volume"],
                f"{row['intraday_chg_pct'] * 100:.4f}",
                f"{row['strategy_ret_pct'] * 100:.4f}",
                f"{money(curve_2mo[i + 1]):.2f}",
                f"{money(c1):.2f}" if c1 is not None else "",
            ])
    print(f"Wrote CSV      : {OUT_CSV} ({len(full)} rows, "
          f"capital_1mo blank before {ONE_MONTH_START})")

    # ------------------------------------------------- day-by-day (2-month path)
    print()
    print("=" * 96)
    print(f"DAY-BY-DAY, 2-MONTH PATH  ({full[0]['date']} .. {full[-1]['date']})")
    print("=" * 96)
    print(f"{'date':<12}{'open':>9}{'close':>9}{'intraday %':>13}{'strategy %':>13}"
          f"{'cap 2mo':>14}{'cap 1mo':>14}")
    print("-" * 96)
    for i, row in enumerate(full):
        if row["date"] == ONE_MONTH_START:
            print(f"{'':-<40} 1-MONTH RUN STARTS HERE, FRESH $10,000 {'':-<17}")
        c1 = curve_1mo_map.get(row["date"])
        print(
            f"{row['date'].isoformat():<12}"
            f"{float(row['open']):>9.3f}{float(row['close']):>9.3f}"
            f"{float(row['intraday_chg_pct']) * 100:>12.2f}%"
            f"{float(row['strategy_ret_pct']) * 100:>12.2f}%"
            f"{float(money(curve_2mo[i + 1])):>14,.2f}"
            f"{(f'{float(money(c1)):,.2f}' if c1 is not None else '-'):>14}"
        )
    print("-" * 96)

    for label, _, _ in WINDOWS:
        print_window(stats[label])

    # ------------------------------------------------------------ comparison
    two, one = stats["2-month"], stats["1-month"]
    print()
    print("=" * 96)
    print("SIDE-BY-SIDE (each window starts independently at $10,000)")
    print("=" * 96)
    fmt = "{:<44}{:>24}{:>24}"
    print(fmt.format("metric", "2-month", "1-month"))
    print("-" * 96)
    print(fmt.format("window", f"{two['start']}..{two['end']}", f"{one['start']}..{one['end']}"))
    print(fmt.format("trading days", two["n"], one["n"]))
    print(fmt.format("ENDING CAPITAL (0 bps)",
                     f"${money(two['ending']):,.2f}", f"${money(one['ending']):,.2f}"))
    print(fmt.format("total return (0 bps)", pct(two["total_ret"]), pct(one["total_ret"])))
    print(fmt.format("ending capital (10 bps/day)",
                     f"${money(two['costs'][10]):,.2f}", f"${money(one['costs'][10]):,.2f}"))
    print(fmt.format("total return (10 bps/day)",
                     pct(two['costs'][10] / START_CAPITAL - 1),
                     pct(one['costs'][10] / START_CAPITAL - 1)))
    print(fmt.format("buy & hold", f"${money(two['bh_end']):,.2f} ({pct(two['bh_ret'])})",
                     f"${money(one['bh_end']):,.2f} ({pct(one['bh_ret'])})"))
    print(fmt.format("long open->close",
                     f"${money(two['long_end']):,.2f} "
                     f"({pct(two['long_end'] / START_CAPITAL - 1)})",
                     f"${money(one['long_end']):,.2f} "
                     f"({pct(one['long_end'] / START_CAPITAL - 1)})"))
    print(fmt.format("overnight only",
                     f"${money(two['overnight_end']):,.2f} "
                     f"({pct(two['overnight_end'] / START_CAPITAL - 1)})",
                     f"${money(one['overnight_end']):,.2f} "
                     f"({pct(one['overnight_end'] / START_CAPITAL - 1)})"))
    print(fmt.format("win rate",
                     f"{two['win_days']}/{two['n']} ({two['win_days']/two['n']*100:.1f}%)",
                     f"{one['win_days']}/{one['n']} ({one['win_days']/one['n']*100:.1f}%)"))
    print(fmt.format("best day",
                     f"{two['best']['date']} {pct(two['best']['strategy_ret_pct'])}",
                     f"{one['best']['date']} {pct(one['best']['strategy_ret_pct'])}"))
    print(fmt.format("worst day",
                     f"{two['worst']['date']} {pct(two['worst']['strategy_ret_pct'])}",
                     f"{one['worst']['date']} {pct(one['worst']['strategy_ret_pct'])}"))
    print(fmt.format("max drawdown", pct(two["mdd"]), pct(one["mdd"])))

    # ------------------------------------------- first month vs second month split
    leg_a = analyze("Leg A", [r for r in full if r["date"] < ONE_MONTH_START])
    seg1_factor = leg_a["ending"] / START_CAPITAL
    seg2_factor = one["ending"] / START_CAPITAL

    print()
    print("=" * 96)
    print("WHY THE TWO WINDOWS DIFFER: splitting the 2-month path in two")
    print("=" * 96)
    print(f"Leg A  {leg_a['start']} .. {leg_a['end']}  "
          f"({leg_a['n']} days): $10,000.00 -> ${money(leg_a['ending']):,.2f}   "
          f"({pct(seg1_factor - 1)})   factor {seg1_factor:.6f}")
    print(f"Leg B  {one['start']} .. {one['end']}  "
          f"({one['n']} days): $10,000.00 -> ${money(one['ending']):,.2f}   "
          f"({pct(seg2_factor - 1)})   factor {seg2_factor:.6f}")
    print(f"Leg A x Leg B = {seg1_factor * seg2_factor:.6f}  ->  "
          f"${money(START_CAPITAL * seg1_factor * seg2_factor):,.2f}  "
          f"= the 2-month ending capital")
    print()
    print(f"Leg A win rate            : {leg_a['win_days']}/{leg_a['n']} "
          f"({leg_a['win_days'] / leg_a['n'] * 100:.1f}%)  vs Leg B "
          f"{one['win_days']}/{one['n']} ({one['win_days'] / one['n'] * 100:.1f}%)")
    print(f"Leg A buy & hold          : ${money(leg_a['bh_end']):,.2f} "
          f"({pct(leg_a['bh_ret'])})   open {leg_a['first_open']} -> close {leg_a['last_close']}")
    print(f"Leg A long open->close    : ${money(leg_a['long_end']):,.2f} "
          f"({pct(leg_a['long_end'] / START_CAPITAL - 1)})")
    print(f"Leg A @ 10 bps/day        : ${money(leg_a['costs'][10]):,.2f} "
          f"({pct(leg_a['costs'][10] / START_CAPITAL - 1)})")
    print(f"Leg A max drawdown        : {pct(leg_a['mdd'])}")
    print(f"If Leg A had been flat, the 2-month run would have ended at "
          f"${money(START_CAPITAL * seg2_factor):,.2f} (i.e. the 1-month result).")
    print(f"APLX opens: {leg_a['first_open']} on {leg_a['start']} -> "
          f"{one['rows'][0]['open']} on {one['start']} -> "
          f"{full[-1]['close']} close on {full[-1]['date']}")

    print()
    print("=" * 96)
    print(f"$10,000 on {two['start']} (2-month) -> ${money(two['ending']):,.2f}   "
          f"({pct(two['total_ret'])})")
    print(f"$10,000 on {one['start']} (1-month) -> ${money(one['ending']):,.2f}   "
          f"({pct(one['total_ret'])})")
    print("=" * 96)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
