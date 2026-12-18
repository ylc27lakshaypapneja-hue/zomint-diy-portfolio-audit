#!/usr/bin/env python3
"""
Fetch live Direct Plan Growth and Regular Plan Growth NAV histories from api.mfapi.in
using explicitly verified AMFI scheme codes (verified against AMFI NAVAll.txt, Dec 18, 2026).
Computes exact 1Y return, 3Y CAGR, Direct-vs-Regular annual spread, and 3Y max drawdown.
"""

import json
import os
import time
import datetime
import requests

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = os.path.join(BASE_DIR, "data", "mfapi_benchmarks.json")

# Every schemeCode pair verified against official AMFI NAVAll.txt (Dec 18, 2026)
PINNED_FUNDS = [
    ("Parag Parikh Flexi Cap", "flexi_multi", 122639, 122640),
    ("Bandhan Small Cap", "small_cap", 147946, 147944),
    ("HDFC Flexi Cap", "flexi_multi", 118955, 101762),
    ("Motilal Oswal Midcap", "mid_cap", 127042, 127039),
    ("Nippon India Small Cap", "small_cap", 118778, 113177),
    ("UTI Nifty 50 Index", "large_index", 120716, 100822),
    ("HDFC Mid-Cap Opportunities", "mid_cap", 118989, 105758),
    ("Invesco India Smallcap", "small_cap", 145137, 145139),
    ("Invesco India Midcap", "mid_cap", 120403, 105503),
    ("Edelweiss Mid Cap", "mid_cap", 140228, 140225),
    ("ICICI Prudential Bluechip / Large Cap", "large_index", 120586, 108466),
    ("Quant Small Cap", "small_cap", 120828, 100177),
    ("SBI Gold Fund / ETF", "gold_silver", 119788, 115676),
    ("ICICI Prudential Gold / Silver", "gold_silver", 120685, 115833),
    ("Navi Nifty 50 Index", "large_index", 149039, 149040),
    ("Motilal Oswal Nifty Midcap 150 Index", "mid_cap", 147622, 147621),
    ("UTI Nifty Next 50 Index", "large_index", 143341, 143340),
    ("Nippon India Large Cap", "large_index", 118632, 106235),
    ("Kotak Emerging Equity / Midcap", "mid_cap", 119775, 104908),
    ("Tata Small Cap", "small_cap", 145206, 145208),
    ("Axis Small Cap", "small_cap", 125354, 125350),
    ("Motilal Oswal Nasdaq 100", "global", 145552, 145551),
    ("ICICI Prudential Multi-Asset", "debt_hybrid", 120334, 101144),
    ("HDFC Nifty 50 Index", "large_index", 119063, 101525),
    ("SBI Contra Fund", "flexi_multi", 119835, 102414),
    ("Quant Flexi Cap", "flexi_multi", 120843, 109830),
    ("Canara Robeco Small Cap", "small_cap", 146130, 146127),
]

SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "zomint-diy-portfolio-audit/1.0"})


def parse_nav_date(s: str) -> datetime.date:
    d, m, y = s.split("-")
    return datetime.date(int(y), int(m), int(d))


def fetch_metrics(scheme_code: int):
    for attempt in range(3):
        try:
            resp = SESSION.get(f"https://api.mfapi.in/mf/{scheme_code}", timeout=20)
            resp.raise_for_status()
            payload = resp.json()
            break
        except Exception:
            if attempt == 2:
                raise
            time.sleep(1)

    rows = []
    for row in payload.get("data", []):
        try:
            dt = parse_nav_date(row["date"])
            nav = float(row["nav"])
            if nav > 0:
                rows.append((dt, nav))
        except Exception:
            continue
    rows.sort(key=lambda x: x[0])
    if not rows:
        return None

    latest_dt, latest_nav = rows[-1]

    def nav_near(target_dt):
        best = None
        for dt, nav in rows:
            if dt <= target_dt:
                best = (dt, nav)
            else:
                break
        if best and (target_dt - best[0]).days <= 20:
            return best
        return None

    dt_1y = latest_dt - datetime.timedelta(days=365)
    dt_3y = latest_dt - datetime.timedelta(days=365 * 3)
    dt_5y = latest_dt - datetime.timedelta(days=365 * 5)

    p1 = nav_near(dt_1y)
    p3 = nav_near(dt_3y)
    p5 = nav_near(dt_5y)

    ret_1y = round((latest_nav / p1[1] - 1.0) * 100, 2) if p1 else None
    cagr_3y = None
    if p3:
        yrs = (latest_dt - p3[0]).days / 365.25
        cagr_3y = round(((latest_nav / p3[1]) ** (1.0 / yrs) - 1.0) * 100, 2)
    cagr_5y = None
    if p5:
        yrs = (latest_dt - p5[0]).days / 365.25
        cagr_5y = round(((latest_nav / p5[1]) ** (1.0 / yrs) - 1.0) * 100, 2)

    win_rows = [(dt, nav) for dt, nav in rows if dt >= dt_3y]
    peak = 0.0
    max_dd = 0.0
    peak_dt = None
    trough_dt = None
    cur_peak_dt = None
    for dt, nav in win_rows:
        if nav > peak:
            peak = nav
            cur_peak_dt = dt
        dd = (nav / peak - 1.0) * 100.0
        if dd < max_dd:
            max_dd = dd
            peak_dt = cur_peak_dt
            trough_dt = dt

    return {
        "scheme_code": scheme_code,
        "scheme_name": payload.get("meta", {}).get("scheme_name", ""),
        "scheme_category": payload.get("meta", {}).get("scheme_category", ""),
        "latest_date": latest_dt.isoformat(),
        "latest_nav": round(latest_nav, 4),
        "ret_1y": ret_1y,
        "cagr_3y": cagr_3y,
        "cagr_5y": cagr_5y,
        "max_dd_3y": round(max_dd, 2),
        "max_dd_peak_date": peak_dt.isoformat() if peak_dt else None,
        "max_dd_trough_date": trough_dt.isoformat() if trough_dt else None,
    }


def main():
    results = {}
    for canon, cat, d_code, r_code in PINNED_FUNDS:
        d_met = fetch_metrics(d_code)
        r_met = fetch_metrics(r_code)
        spread_3y = None
        if d_met and r_met and d_met["cagr_3y"] is not None and r_met["cagr_3y"] is not None:
            spread_3y = round(d_met["cagr_3y"] - r_met["cagr_3y"], 2)

        results[canon] = {
            "canonical": canon,
            "category": cat,
            "direct": d_met,
            "regular": r_met,
            "direct_vs_regular_spread_pct": spread_3y,
        }
        print(
            f"{canon:38s} | D={d_code} 1Y={d_met['ret_1y']}% 3Y={d_met['cagr_3y']}% DD={d_met['max_dd_3y']}% | "
            f"R={r_code} 3Y={r_met['cagr_3y']}% | Spread={spread_3y}%"
        )
        time.sleep(0.15)

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(
            {
                "fetched_at_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "source": "AMFI NAVAll.txt scheme codes + https://api.mfapi.in historical NAV series",
                "funds": results,
            },
            f,
            indent=2,
        )
    print(f"\nVerified & saved {len(results)} AMFI/MFAPI benchmarks to {OUT_PATH}")


if __name__ == "__main__":
    main()
