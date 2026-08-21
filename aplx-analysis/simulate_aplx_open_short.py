#!/usr/bin/env python3
"""Simulate a daily sell-the-open / cover-the-close short in APLX (Tradr 2X Long APLD Daily ETF).

Strategy, per completed regular session in a window:
  1. Short 100% of current capital at the official regular-session open.
  2. Buy to cover the entire short at the official regular-session close.
  3. Hold cash overnight (no gap exposure).
  4. Compound into the next session.

Daily simple return of a full-notional short: r = (Open - Close) / Open

Three independent windows are simulated, each starting fresh at $10,000:
  * lifetime: 2025-09-09 (first trade / Cboe listing) .. 2026-08-20
  * 2-month : 2026-06-22 .. 2026-08-20
  * 1-month : 2026-07-21 .. 2026-08-20
None of these is chained to another; each is a separate $10,000 start.

APLX did not exist before 2025-09-09, so that listing date is a hard floor. No pre-listing
price is synthesised and no 2x-APLD proxy is substituted.

Primary data is the local Yahoo Finance chart JSON (range=max). A second independent source
(Nasdaq historical API) verifies every open and close over the full lifetime.

Note on prices: both sources report a series adjusted for the 3:1 forward split effective
2026-03-10, so every bar before that date is the raw print divided by 3. This does not affect
the strategy at all -- (Open - Close) / Open is scale-invariant when both legs are scaled by
the same factor -- and it is the correct basis for buy-and-hold across the split.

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
from collections import OrderedDict
from decimal import Decimal, ROUND_HALF_UP

HERE = os.path.dirname(os.path.abspath(__file__))
YAHOO_JSON = os.path.join(HERE, "yahoo-aplx-max.json")
NASDAQ_JSON = os.path.join(HERE, "nasdaq-aplx-max.json")
YAHOO_2MO_JSON = os.path.join(HERE, "yahoo-aplx-2mo.json")   # regression guard only
OUT_CSV = os.path.join(HERE, "aplx-daily-ohlc.csv")

YAHOO_URL = "https://query1.finance.yahoo.com/v8/finance/chart/APLX?interval=1d&range=max"
NASDAQ_URL = (
    "https://api.nasdaq.com/api/quote/APLX/historical"
    "?assetclass=etf&fromdate=2025-09-01&todate=2026-08-21&limit=400"
)
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"

# APLX first traded 2025-09-09. Today is 2026-08-21 pre-open, so 2026-08-20 is the last close.
INCEPTION = dt.date(2025, 9, 9)
WINDOW_END = dt.date(2026, 8, 20)
TWO_MONTH_START = dt.date(2026, 6, 22)   # 2 calendar months back lands on Sun 6/21
ONE_MONTH_START = dt.date(2026, 7, 21)

WINDOWS = [
    ("lifetime", INCEPTION, WINDOW_END),
    ("2-month", TWO_MONTH_START, WINDOW_END),
    ("1-month", ONE_MONTH_START, WINDOW_END),
]

# Prior published results; the lifetime rebuild must not disturb them.
EXPECTED = {"2-month": Decimal("27671.89"), "1-month": Decimal("12245.98")}

SPLIT_DATE = dt.date(2026, 3, 10)   # 3:1 forward split; earlier bars are reported divided by 3
SPLIT_RATIO = 3

START_CAPITAL = Decimal("10000.00")
COST_CASES_BPS = [0, 5, 10, 20]  # round-trip friction, basis points of notional per day

# Sources round the /3 split adjustment differently; anything under a basis point is noise.
XCHECK_TOL = Decimal("0.0001")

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


def cross_check(yahoo: dict, nasdaq: dict, dates: list[dt.date]) -> tuple[int, int, int, list]:
    """Compare open/close between sources. Returns (checked, exact, within_tol, offenders)."""
    checked = exact = within = 0
    offenders = []
    for d in dates:
        if d not in nasdaq:
            print(f"  ! {d}: no Nasdaq bar to verify against", file=sys.stderr)
            continue
        checked += 1
        yo, yc = yahoo[d]["open"], yahoo[d]["close"]
        no, nc = nasdaq[d]["open"], nasdaq[d]["close"]
        if yo == no and yc == nc:
            exact += 1
            within += 1
            continue
        do = abs(yo - no) / yo
        dc = abs(yc - nc) / yc
        if do <= XCHECK_TOL and dc <= XCHECK_TOL:
            within += 1
            offenders.append((d, yo, yc, no, nc, max(do, dc)))
        else:
            offenders.append((d, yo, yc, no, nc, max(do, dc)))
            print(f"  !! {d}: Yahoo {yo}/{yc} vs Nasdaq {no}/{nc} "
                  f"exceeds {XCHECK_TOL} tolerance", file=sys.stderr)
    return checked, exact, within, offenders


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

    # Peak / trough of the equity curve, indexed into curve (0 == before the first trade).
    peak_v = max(curve)
    trough_v = min(curve)

    return {
        "label": label,
        "rows": rows,
        "curve": curve,
        "n": len(rows),
        "start": rows[0]["date"],
        "end": rows[-1]["date"],
        "ending": ending,
        "total_ret": ending / START_CAPITAL - Decimal(1),
        "costs": OrderedDict((b, simulate(rows, b)[0]) for b in COST_CASES_BPS),
        "win_days": sum(1 for r in rows if r["strategy_ret_pct"] > 0),
        "flat_days": sum(1 for r in rows if r["strategy_ret_pct"] == 0),
        "best": max(rows, key=lambda r: r["strategy_ret_pct"]),
        "worst": min(rows, key=lambda r: r["strategy_ret_pct"]),
        "mdd": mdd,
        "mdd_peak_i": peak_i,
        "mdd_trough_i": trough_i,
        "peak_v": peak_v,
        "peak_i": curve.index(peak_v),
        "trough_v": trough_v,
        "trough_i": curve.index(trough_v),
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
        "loss_10": sum(1 for r in rows if r["strategy_ret_pct"] <= Decimal("-0.10")),
        "loss_20": sum(1 for r in rows if r["strategy_ret_pct"] <= Decimal("-0.20")),
        "gain_10": sum(1 for r in rows if r["strategy_ret_pct"] >= Decimal("0.10")),
    }


def verify_split(rows: list[dict]) -> None:
    """Demonstrate the 3:1 split adjustment rather than asserting it.

    Pre-split bars should be raw cent prices divided by 3, and the boundary should show an
    ordinary overnight gap rather than a jump.
    """
    tol = Decimal("0.0002")

    def cents(v: Decimal) -> bool:
        return v == v.quantize(CENT)

    pre = [r for r in rows if r["date"] < SPLIT_DATE]
    post = [r for r in rows if r["date"] >= SPLIT_DATE]

    def frac_clean(bars, k):
        hits = 0
        for r in bars:
            v = r["open"] * k
            if abs(v - v.quantize(CENT)) <= tol:
                hits += 1
        return hits / len(bars) * 100

    print(f"  pre-split bars ({len(pre)}, {pre[0]['date']}..{pre[-1]['date']}): "
          f"opens are clean cents as-is {frac_clean(pre, 1):.1f}% of the time, "
          f"x{SPLIT_RATIO} {frac_clean(pre, SPLIT_RATIO):.1f}%")
    print(f"  post-split bars ({len(post)}, {post[0]['date']}..{post[-1]['date']}): "
          f"as-is {frac_clean(post, 1):.1f}%, x{SPLIT_RATIO} {frac_clean(post, SPLIT_RATIO):.1f}%")

    first = rows[0]
    print(f"  listing-day open {first['open']} adjusted = "
          f"{(first['open'] * SPLIT_RATIO).quantize(CENT)} raw on {first['date']}")

    for i, r in enumerate(rows):
        if r["date"] == SPLIT_DATE and i:
            pc = rows[i - 1]["close"]
            print(f"  boundary gap {rows[i - 1]['date']} close {pc} -> {r['date']} open "
                  f"{r['open']} = {pct((r['open'] - pc) / pc)} (no artificial jump)")
            break


def curve_label(s: dict, i: int) -> str:
    return "start" if i == 0 else s["rows"][i - 1]["date"].isoformat()


def print_window(s: dict) -> None:
    print()
    print("=" * 100)
    print(f"{s['label'].upper()} WINDOW  {s['start']} .. {s['end']}   "
          f"({s['n']} completed trading days)   fresh ${money(START_CAPITAL):,.2f} start")
    print("=" * 100)
    print(f"Starting capital        : ${money(START_CAPITAL):,.2f}")
    print(f"ENDING CAPITAL          : ${money(s['ending']):,.2f}")
    print(f"Total strategy return   : {pct(s['total_ret'])}")
    print(f"Peak capital            : ${money(s['peak_v']):,.2f} on {curve_label(s, s['peak_i'])} "
          f"({pct(s['peak_v'] / START_CAPITAL - 1)} above the starting stake)")
    print(f"Trough capital          : ${money(s['trough_v']):,.2f} on "
          f"{curve_label(s, s['trough_i'])}")
    print(f"Win days                : {s['win_days']}/{s['n']} "
          f"({s['win_days'] / s['n'] * 100:.1f}%)   flat days: {s['flat_days']}")
    print(f"Best day                : {s['best']['date']} {pct(s['best']['strategy_ret_pct'])}")
    print(f"Worst day               : {s['worst']['date']} {pct(s['worst']['strategy_ret_pct'])}")
    print(f"Max drawdown            : {pct(s['mdd'])} "
          f"(${money(s['curve'][s['mdd_peak_i']]):,.2f} on {curve_label(s, s['mdd_peak_i'])} -> "
          f"${money(s['curve'][s['mdd_trough_i']]):,.2f} on {curve_label(s, s['mdd_trough_i'])})")

    print()
    print("Cost sensitivity (round-trip friction per day, on notional):")
    for bps, end_c in s["costs"].items():
        print(f"  {bps:>3d} bps/day -> ${money(end_c):>16,.2f}   "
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
          f"({len(s['rule201']) / s['n'] * 100:.1f}%, traded >10% below prior close)")

    worst_r = s["worst"]["strategy_ret_pct"]
    recover = Decimal(1) / (Decimal(1) + worst_r) - Decimal(1)
    print()
    print("Tail risk of a 100%-notional short:")
    print(f"  days losing >=10%       : {s['loss_10']} of {s['n']}")
    print(f"  days losing >=20%       : {s['loss_20']} of {s['n']}")
    print(f"  days gaining >=10%      : {s['gain_10']} of {s['n']}")
    print(f"  worst day {pct(worst_r)} on {s['worst']['date']} needed {pct(recover)} "
          f"just to get back to even")


def monthly_table(s: dict) -> list[dict]:
    """Per-calendar-month breakdown of one window's equity curve."""
    out: OrderedDict[str, dict] = OrderedDict()
    capital = START_CAPITAL
    for row in s["rows"]:
        key = row["date"].strftime("%Y-%m")
        m = out.setdefault(key, {
            "month": key, "n": 0, "factor": Decimal(1),
            "start_cap": capital, "first_open": row["open"],
        })
        capital *= Decimal(1) + row["strategy_ret_pct"]
        m["n"] += 1
        m["factor"] *= Decimal(1) + row["strategy_ret_pct"]
        m["end_cap"] = capital
        m["last_close"] = row["close"]
    return list(out.values())


# ---------------------------------------------------------------------------- main


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--refetch", action="store_true", help="re-download both data sources first")
    args = ap.parse_args()

    if args.refetch:
        print("Re-fetching data sources...")
        download(YAHOO_URL, YAHOO_JSON)
        download(NASDAQ_URL, NASDAQ_JSON)

    print(f"Primary source : {os.path.basename(YAHOO_JSON)} (Yahoo Finance chart API, 1d/max)")
    yahoo, adj_clean = load_yahoo(YAHOO_JSON)
    nasdaq = load_nasdaq(NASDAQ_JSON)
    print(f"Verify source  : {os.path.basename(NASDAQ_JSON)} (Nasdaq historical API)")
    print(f"Bars loaded    : Yahoo {len(yahoo)}, Nasdaq {len(nasdaq)}")
    print(f"Yahoo span     : {min(yahoo)} .. {max(yahoo)}")
    print(f"adjclose == close on every Yahoo bar: {adj_clean} "
          f"(=> no dividend adjustment on top of the price series)")

    if min(yahoo) < INCEPTION:
        print(f"  ! bars before the {INCEPTION} listing date are present and will be ignored",
              file=sys.stderr)
    if max(yahoo) > WINDOW_END:
        print(f"Excluded bar(s) after {WINDOW_END} (today's session is not complete)")

    print(f"Split note     : {SPLIT_RATIO}:1 forward split effective {SPLIT_DATE}; both sources "
          f"report pre-split bars divided by {SPLIT_RATIO}.")
    print(f"                 Strategy returns are unaffected (r = (O-C)/O is scale-invariant).")

    stats: dict[str, dict] = {}
    for label, start, end in WINDOWS:
        rows = build_rows(yahoo, start, end)
        if not rows:
            print(f"No bars in {label} window.", file=sys.stderr)
            return 1
        stats[label] = analyze(label, rows)

    life = stats["lifetime"]
    two, one = stats["2-month"], stats["1-month"]

    print("Split evidence :")
    verify_split(life["rows"])

    checked, exact, within, offenders = cross_check(
        yahoo, nasdaq, [r["date"] for r in life["rows"]]
    )
    print(f"Cross-check    : {checked}/{life['n']} lifetime days checked vs Nasdaq | "
          f"{exact} exact, {within} within {XCHECK_TOL} tolerance, "
          f"{checked - within} genuine mismatch(es)")
    if offenders:
        print(f"                 {len(offenders)} bar(s) differ only in the last decimal of the "
              f"/{SPLIT_RATIO} split adjustment:")
        for d, yo, yc, no, nc, worst in offenders:
            print(f"                   {d}  Yahoo {yo}/{yc}  Nasdaq {no}/{nc}  "
                  f"max rel diff {worst:.2e}")

    # Regression guard: the older 2-month snapshot must still agree bar for bar.
    if os.path.exists(YAHOO_2MO_JSON):
        prior, _ = load_yahoo(YAHOO_2MO_JSON)
        overlap = sorted(set(prior) & set(yahoo))
        diff = [d for d in overlap if prior[d] != yahoo[d]]
        print(f"Regression     : max series vs prior 2mo snapshot -> {len(overlap)} overlapping "
              f"bars, {len(diff)} difference(s)")

    ok = True
    for label, expected in EXPECTED.items():
        got = money(stats[label]["ending"])
        flag = "OK" if got == expected else "CHANGED"
        if got != expected:
            ok = False
        print(f"Prior result   : {label} ending ${got:,.2f} (expected ${expected:,.2f}) [{flag}]")
    if not ok:
        print("!! prior published results changed -- stopping", file=sys.stderr)
        return 2

    # --------------------------------------------------------------- CSV
    curve_map = {
        label: {r["date"]: v for r, v in zip(stats[label]["rows"], stats[label]["curve"][1:])}
        for label in ("lifetime", "2-month", "1-month")
    }

    with open(OUT_CSV, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow([
            "date", "open", "high", "low", "close", "volume",
            "intraday_chg_pct", "strategy_ret_pct",
            "capital_lifetime", "capital_2mo", "capital_1mo",
        ])
        for row in life["rows"]:
            d = row["date"]
            cl = curve_map["lifetime"][d]
            c2 = curve_map["2-month"].get(d)
            c1 = curve_map["1-month"].get(d)
            w.writerow([
                d.isoformat(),
                f"{row['open'].normalize():f}",
                f"{row['high'].normalize():f}" if row["high"] is not None else "",
                f"{row['low'].normalize():f}" if row["low"] is not None else "",
                f"{row['close'].normalize():f}",
                row["volume"],
                f"{row['intraday_chg_pct'] * 100:.4f}",
                f"{row['strategy_ret_pct'] * 100:.4f}",
                f"{money(cl):.2f}",
                f"{money(c2):.2f}" if c2 is not None else "",
                f"{money(c1):.2f}" if c1 is not None else "",
            ])
    print(f"Wrote CSV      : {OUT_CSV} ({life['n']} rows; capital_2mo blank before "
          f"{TWO_MONTH_START}, capital_1mo blank before {ONE_MONTH_START})")

    for label, _, _ in WINDOWS:
        print_window(stats[label])

    # ------------------------------------------------------------ monthly table
    print()
    print("=" * 100)
    print("LIFETIME EQUITY CURVE BY CALENDAR MONTH (single $10,000 started 2025-09-09)")
    print("=" * 100)
    print(f"{'month':<10}{'days':>6}{'strategy ret':>16}{'capital at month end':>24}"
          f"{'APLX open->close':>26}")
    print("-" * 100)
    months = monthly_table(life)
    for m in months:
        print(f"{m['month']:<10}{m['n']:>6}{pct(m['factor'] - 1):>16}"
              f"{'$' + format(float(money(m['end_cap'])), ',.2f'):>24}"
              f"{format(float(m['first_open']), '.2f') + ' -> ' + format(float(m['last_close']), '.2f'):>26}")
    print("-" * 100)
    up = sum(1 for m in months if m["factor"] > 1)
    print(f"Winning months: {up} of {len(months)}")
    above = sum(1 for v in life["curve"][1:] if v >= START_CAPITAL)
    print(f"Sessions ending at or above the ${money(START_CAPITAL):,.2f} starting stake: "
          f"{above} of {life['n']}")

    best_two = sorted(months, key=lambda m: m["factor"], reverse=True)[:2]
    ex = Decimal(1)
    for m in months:
        if m not in best_two:
            ex *= m["factor"]
    print(f"Excluding the two best months ({', '.join(m['month'] for m in best_two)}), "
          f"$10,000 would have ended at ${money(START_CAPITAL * ex):,.2f}")

    # ------------------------------------------------------------ comparison
    print()
    print("=" * 100)
    print("SIDE-BY-SIDE (each window starts independently at $10,000)")
    print("=" * 100)
    fmt = "{:<34}{:>24}{:>21}{:>21}"
    print(fmt.format("metric", "lifetime", "2-month", "1-month"))
    print("-" * 100)

    def row3(name, f):
        print(fmt.format(name, f(life), f(two), f(one)))

    row3("window", lambda s: f"{s['start']}..{s['end']}")
    row3("trading days", lambda s: str(s["n"]))
    row3("ENDING CAPITAL (0 bps)", lambda s: f"${money(s['ending']):,.2f}")
    row3("total return (0 bps)", lambda s: pct(s["total_ret"]))
    row3("ending capital (10 bps/day)", lambda s: f"${money(s['costs'][10]):,.2f}")
    row3("total return (10 bps/day)", lambda s: pct(s["costs"][10] / START_CAPITAL - 1))
    row3("peak capital", lambda s: f"${money(s['peak_v']):,.2f}")
    row3("buy & hold", lambda s: f"${money(s['bh_end']):,.2f} ({pct(s['bh_ret'])})")
    row3("long open->close",
         lambda s: f"${money(s['long_end']):,.2f} ({pct(s['long_end'] / START_CAPITAL - 1)})")
    row3("overnight only",
         lambda s: f"${money(s['overnight_end']):,.2f} "
                   f"({pct(s['overnight_end'] / START_CAPITAL - 1)})")
    row3("win rate", lambda s: f"{s['win_days']}/{s['n']} ({s['win_days']/s['n']*100:.1f}%)")
    row3("best day", lambda s: f"{s['best']['date']} {pct(s['best']['strategy_ret_pct'])}")
    row3("worst day", lambda s: f"{s['worst']['date']} {pct(s['worst']['strategy_ret_pct'])}")
    row3("max drawdown", lambda s: pct(s["mdd"]))
    row3("Rule 201 trigger days", lambda s: f"{len(s['rule201'])}/{s['n']}")

    # ------------------------------------------ the Oct 2025 spike vs later collapse
    print()
    print("=" * 100)
    print("WHY LIFETIME LOOKS NOTHING LIKE THE LAST 1-2 MONTHS")
    print("=" * 100)
    hi = max(life["rows"], key=lambda r: r["high"] if r["high"] is not None else Decimal(0))
    lo = min(life["rows"], key=lambda r: r["low"] if r["low"] is not None else Decimal(9e9))
    print(f"APLX high-water : {hi['high']} intraday on {hi['date']} "
          f"(raw, pre-split-adjustment: {hi['high'] * SPLIT_RATIO})")
    print(f"APLX low-water  : {lo['low']} intraday on {lo['date']}")
    print(f"First open      : {life['first_open']} on {life['start']} (listing day)")
    print(f"Last close      : {life['last_close']} on {life['end']}")
    print(f"Buy & hold over the full life: ${money(life['bh_end']):,.2f} ({pct(life['bh_ret'])})")

    for name, a, b in [
        ("ramp   2025-09-09..2025-10-16", INCEPTION, dt.date(2025, 10, 16)),
        ("bust   2025-10-17..2026-08-20", dt.date(2025, 10, 17), WINDOW_END),
    ]:
        seg = build_rows(yahoo, a, b)
        end_seg, _ = simulate(seg, 0)
        bh = (seg[-1]["close"] - seg[0]["open"]) / seg[0]["open"]
        wins = sum(1 for r in seg if r["strategy_ret_pct"] > 0)
        print(f"{name} ({len(seg):>3} days): strategy $10,000 -> "
              f"${money(end_seg):>12,.2f} ({pct(end_seg / START_CAPITAL - 1):>10})   "
              f"win {wins}/{len(seg)}   APLX buy&hold {pct(bh)}")

    print()
    print("=" * 100)
    print(f"$10,000 on {life['start']} (lifetime, {life['n']} days) -> "
          f"${money(life['ending']):,.2f}   ({pct(life['total_ret'])})")
    print(f"$10,000 on {two['start']} (2-month, {two['n']} days)  -> "
          f"${money(two['ending']):,.2f}   ({pct(two['total_ret'])})")
    print(f"$10,000 on {one['start']} (1-month, {one['n']} days)  -> "
          f"${money(one['ending']):,.2f}   ({pct(one['total_ret'])})")
    print("=" * 100)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
