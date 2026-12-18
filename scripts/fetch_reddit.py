#!/usr/bin/env python3
"""
Fetch recent public posts from r/mutualfunds via the Arctic Shift public Reddit archive API.
Saves raw posts into data/raw_reddit_posts.json for deterministic downstream parsing.
"""

import json
import os
import time
import datetime
import requests

API_URL = "https://arctic-shift.photon-reddit.com/api/posts/search"
OUT_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "raw_reddit_posts.json")

# Target window: 90 days ending 2026-12-18T00:00:00Z (or latest available)
# Start from 2026-09-18 00:00:00 UTC to 2026-12-18 23:59:59 UTC
START_UTC = int(datetime.datetime(2026, 9, 18, 0, 0, 0, tzinfo=datetime.timezone.utc).timestamp())
END_UTC = int(datetime.datetime(2026, 12, 18, 23, 59, 59, tzinfo=datetime.timezone.utc).timestamp())

KEEP_FIELDS = [
    "id",
    "created_utc",
    "title",
    "selftext",
    "link_flair_text",
    "score",
    "num_comments",
    "permalink",
    "is_self",
    "url",
]


def fetch_posts(subreddit: str, start_utc: int, end_utc: int, max_pages: int = 80):
    all_posts = []
    seen_ids = set()
    before = end_utc

    headers = {"User-Agent": "zomint-diy-portfolio-audit/1.0 (public research)"}

    for page in range(1, max_pages + 1):
        params = {
            "subreddit": subreddit,
            "before": before,
            "after": start_utc,
            "limit": 100,
            "sort": "desc",
        }
        for attempt in range(4):
            try:
                resp = requests.get(API_URL, params=params, headers=headers, timeout=20)
                if resp.status_code == 200:
                    break
                print(f"  HTTP {resp.status_code} on page {page}, retrying...")
                time.sleep(1.5 * (attempt + 1))
            except Exception as exc:
                print(f"  Error on page {page}: {exc}, retrying...")
                time.sleep(1.5 * (attempt + 1))
        else:
            print(f"Failed page {page} after retries, stopping.")
            break

        batch = resp.json().get("data") or []
        if not batch:
            print(f"Page {page}: empty batch, done.")
            break

        added = 0
        min_ts = before
        for p in batch:
            pid = p.get("id")
            ts = int(p.get("created_utc", 0))
            if ts < min_ts:
                min_ts = ts
            if pid and pid not in seen_ids:
                seen_ids.add(pid)
                all_posts.append({k: p.get(k) for k in KEEP_FIELDS})
                added += 1

        dt_str = datetime.datetime.fromtimestamp(min_ts, datetime.timezone.utc).strftime("%Y-%m-%d %H:%M")
        if page % 5 == 0 or page == 1 or len(batch) < 100:
            print(f"Page {page:02d}: +{added} posts (total {len(all_posts)}), oldest={dt_str} UTC")

        if len(batch) < 100 or min_ts <= start_utc:
            break
        # Step back 1 second to avoid getting stuck on identical timestamps
        before = min_ts - 1 if min_ts < before else before - 60
        time.sleep(0.35)

    return all_posts


def main():
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    print(f"Fetching r/mutualfunds posts from {START_UTC} to {END_UTC}...")
    posts = fetch_posts("mutualfunds", START_UTC, END_UTC, max_pages=90)
    posts.sort(key=lambda x: x["created_utc"], reverse=True)

    meta = {
        "subreddit": "r/mutualfunds",
        "source_api": API_URL,
        "fetched_at_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "window_start_utc": START_UTC,
        "window_end_utc": END_UTC,
        "total_raw_posts": len(posts),
    }

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump({"meta": meta, "posts": posts}, f, ensure_ascii=False, indent=2)

    non_removed = [
        p for p in posts
        if (p.get("selftext") or "").strip() not in ("", "[removed]", "[deleted]")
    ]
    print(f"\nSaved {len(posts)} raw posts to {OUT_PATH}")
    print(f"Non-removed text posts: {len(non_removed)}")


if __name__ == "__main__":
    main()
