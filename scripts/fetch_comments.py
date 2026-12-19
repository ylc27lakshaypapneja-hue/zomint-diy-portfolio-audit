#!/usr/bin/env python3
"""
Resume-capable fetcher for ALL public comments in r/mutualfunds across the exact 91-day
audit window (Sep 18 – Dec 18, 2026) via Arctic Shift API.
Saves to data/raw_reddit_comments.json and prints exact post + comment mention counts
for Zomint, Dezerv, Scripbox, Groww, INDmoney, Zerodha Coin, Kuvera, etc.
"""

import datetime
import json
import os
import re
import subprocess
import time

API_URL = "https://arctic-shift.photon-reddit.com/api/comments/search"
DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
OUT_PATH = os.path.join(DATA_DIR, "raw_reddit_comments.json")

START_ISO = "2026-09-18T00:00:00Z"
START_UTC = int(datetime.datetime(2026, 9, 18, 0, 0, 0, tzinfo=datetime.timezone.utc).timestamp())
END_UTC = int(datetime.datetime(2026, 12, 18, 23, 59, 59, tzinfo=datetime.timezone.utc).timestamp())
UA = "zomint-diy-portfolio-audit/1.0 (public research)"


def curl_batch(before_utc: int):
    before_iso = datetime.datetime.fromtimestamp(before_utc, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    url = f"{API_URL}?subreddit=mutualfunds&after={START_ISO}&before={before_iso}&limit=100&sort=desc"
    for attempt in range(4):
        try:
            out = subprocess.check_output(
                ["curl", "-sL", "--max-time", "20", "-A", UA, url],
                stderr=subprocess.DEVNULL,
            ).decode("utf-8", "ignore")
            data = json.loads(out)
            if isinstance(data, dict) and "data" in data:
                return data["data"] or []
        except Exception:
            pass
        time.sleep(1.5 * (attempt + 1))
    return []


def main():
    existing = []
    if os.path.exists(OUT_PATH):
        try:
            existing = json.load(open(OUT_PATH, encoding="utf-8")).get("comments", [])
        except Exception:
            existing = []

    seen = {c["id"] for c in existing if c.get("id")}
    all_comments = list(existing)
    before = min((c["created_utc"] for c in all_comments), default=END_UTC) - 1 if all_comments else END_UTC
    print(f"Resuming from {len(all_comments)} cached comments, before={datetime.datetime.fromtimestamp(before, datetime.timezone.utc).strftime('%Y-%m-%d %H:%M')} UTC", flush=True)

    empty_streak = 0
    for page in range(1, 250):
        batch = curl_batch(before)
        if not batch:
            empty_streak += 1
            if empty_streak >= 2:
                print(f"Empty batch x2 at page {page}, stopping.", flush=True)
                break
            time.sleep(2.0)
            continue
        empty_streak = 0
        min_ts = before
        added = 0
        for c in batch:
            cid = c.get("id")
            ts = int(c.get("created_utc", 0))
            if ts < min_ts:
                min_ts = ts
            if cid and cid not in seen:
                seen.add(cid)
                all_comments.append({
                    "id": cid,
                    "link_id": (c.get("link_id") or "").replace("t3_", ""),
                    "created_utc": ts,
                    "body": c.get("body") or "",
                    "score": c.get("score", 0),
                })
                added += 1
        if page % 15 == 0 or page == 1 or len(batch) < 100:
            dt_str = datetime.datetime.fromtimestamp(min_ts, datetime.timezone.utc).strftime("%Y-%m-%d %H:%M")
            print(f"Page {page:03d}: +{added} (total {len(all_comments)}), oldest={dt_str} UTC", flush=True)
        if len(batch) < 100 or min_ts <= START_UTC:
            break
        before = min_ts - 1 if min_ts < before else before - 60
        time.sleep(0.25)

    meta = {
        "subreddit": "r/mutualfunds",
        "source_api": API_URL,
        "fetched_at_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "window_start_utc": START_UTC,
        "window_end_utc": END_UTC,
        "total_comments": len(all_comments),
    }
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump({"meta": meta, "comments": all_comments}, f, ensure_ascii=False)
    print(f"\nSaved {len(all_comments)} total comments -> {OUT_PATH}", flush=True)

    # Count brand mentions across comments (excluding AutoModerator / deleted)
    valid_c = [c for c in all_comments if (c.get("body") or "").strip() not in ("", "[removed]", "[deleted]")]
    print(f"Non-removed comments: {len(valid_c)}")
    brands = [
        ("Groww", r"\bgroww\b"),
        ("Zerodha Coin", r"\b(zerodha|coin\s+by\s+zerodha|zerodha\s+coin)\b|\bcoin\b(?=.*(?:app|sip|mf|fund|direct|demat))"),
        ("INDmoney", r"\bindmoney\b|\bind\s*money\b"),
        ("MF Central", r"\bmf\s*central\b|\bmfcentral\b"),
        ("Kuvera", r"\bkuvera\b"),
        ("Paytm Money", r"\bpaytm\s*money\b"),
        ("ET Money", r"\bet\s*money\b|\betmoney\b"),
        ("NJ Wealth", r"\bnj\s*(?:wealth|e-?wealth|india)\b"),
        ("Dezerv", r"\bdezerv\b"),
        ("Scripbox", r"\bscripbox\b"),
        ("PowerUp Money", r"\bpowerup\b|\bpower\s*up\s*money\b"),
        ("Zomint", r"\bzomint\b"),
    ]
    for name, pat in brands:
        rx = re.compile(pat, re.I)
        hits = [c for c in valid_c if rx.search(c["body"])]
        threads = len({c["link_id"] for c in hits})
        print(f"  {name:16s}: {len(hits):4d} comments across {threads:3d} threads")


if __name__ == "__main__":
    main()
