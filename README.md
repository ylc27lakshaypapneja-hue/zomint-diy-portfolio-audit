# 242 of 913 r/mutualfunds Posts — Self-Reported Indian DIY Portfolios (Audit for Zomint)

A zero-login, public-data audit of **242 self-reported Indian DIY mutual fund portfolios** (`26.5%` of `913` Indian posts in the window; `55` at Zomint's `≥ ₹25K/mo SIP` or `≥ ₹5L corpus` threshold vs. `187` below) plus **7,834 analyzed comments** (`Sep 18 – Dec 17, 2026`), paired with **27 live AMFI/MFAPI Direct vs. Regular NAV benchmarks** (as of Dec 17, 2026).

---

## Verified Dataset & Funnel (`Sep 18 – Dec 17, 2026`)
- **Posts (via Arctic Shift public archive):** `1,470` raw posts → `534` removed/deleted/image-only excluded, `3` US-only excluded, `20` double-posts removed → **`913` deduplicated Indian threads**
- **Comments (same 91-day window via Arctic Shift):** `8,198` raw comments → `364` AutoModerator, deleted, and blank comments excluded → **`7,834` analyzed comments** across `1,242` threads
- **Self-Reported DIY Portfolios (`≥ 2` explicitly named Indian funds):** **`242` portfolios** (unverified holdings posted by anonymous Redditors)
- **Zomint Threshold Cohort (`Stated SIP ≥ ₹25K/mo` OR `Stated Corpus/Lump Sum ≥ ₹5L`):** **`55` portfolios** (`22.7%`, median SIP `₹43,000/mo`, median corpus `₹17.98L`) vs. **`187` below threshold**
- **Live AMFI/MFAPI Benchmarks:** `27` pinned official Direct Plan Growth + Regular Plan Growth scheme pairs (`api.mfapi.in`, latest NAV Dec 16–17, 2026)

## Method & Statistical Guardrails
- **Self-reported & self-selected:** Every holding is self-reported by anonymous Redditors on an English-speaking, Direct-plan-skewed DIY forum — not a representative survey of Indian investors.
- **Small sample error bars:** At 95% confidence, shares on `n = 242` carry roughly **±6 pp** of error and shares on `n = 55` carry roughly **±13 pp** (exact Wilson 95% intervals shown on every stat).
- **ICP vs. Rest significance (two-proportion z-test, `p < 0.05`):**
  - **Statistically significant:** `5+ funds` (`49.1%` vs. `33.2%`, `p = 0.031`), `Large/Index + Flexi-Cap stack` (`56.4%` vs. `35.8%`, `p = 0.006`), `Any structural overlap` (`80.0%` vs. `63.6%`, `p = 0.023`).
  - **Not significantly different (widespread in both groups):** `6+ funds` (`29.1%` vs. `19.8%`, `p = 0.142`), `Same-bucket redundancy` (`45.5%` vs. `43.3%`, `p = 0.779`), `0% dedicated Global` (`87.3%` vs. `89.8%`, `p = 0.589`), `0% Gold/Silver` (`65.5%` vs. `71.1%`, `p = 0.421`), `100% pure equity` (`56.4%` vs. `46.0%`, `p = 0.176`).
- **Median vs. Tails (`n = 55` ICP vs. `n = 187` below threshold):** Median fund count is **4 in both cohorts** (mean `4.76` vs. `4.16`). The divergence sits in the tails: `42.2%` (`79/187`) below threshold hold a lean 2–3 funds vs. `25.5%` (`14/55`) in the ICP, while `49.1%` of the ICP hold 5+ (`p = 0.031`) and `29.1%` hold 6+ vs. `19.8%` (`p = 0.142`, n.s.).
- **Advisors vs. Named Advisory Brands:** The category conversation is happening without Zomint or Bekifaayati: `25` threads explicitly discuss advisors (`12` regular-vs-direct debate, `10` questioning/leaving a traditional MFD, `3` seeking an advisor) and `55` portfolios sit at Zomint's threshold, yet both `Zomint` and `Bekifaayati` have **`0` mentions** across `913` posts + `7,834` comments. Case-insensitive patterns searched: `zo[\s.-]*mint(?:\.(?:com|in))?` (`zomint`, `zo mint`, `zo-mint`, `zomint.com`, `zomint.in`) and `be[\s.-]*kifa?a?yati|kifa?a?yat` (`bekifaayati`, `be kifaayati`, `bekifayati`, `kifaayat`) — also verified as `0` across all `1,470` raw posts and `8,198` raw comments (`shavir` and `aman mittal` also return `0`). Across all `476` brand mentions, DIY platforms account for `461` (`Groww 176`, `Zerodha/Coin 92`, `INDmoney 87`, `MF Central 52`, `ET Money 22`, `Kuvera 17`, `Paytm Money 15`), while all non-DIY advisory & distributor brands combined total just **`15` (~3.2%)**: `PowerUp Money 10` (9 in comments), `NJ Wealth 3`, `Dezerv 1` (0 in comments), `Scripbox 1` (1 in comments), and `0` each for `Zomint`, `Bekifaayati`, `Fisdom`, `1 Finance`, and `Wealthy`.

## Rebuild & Run Locally

```bash
python3 scripts/fetch_reddit.py
python3 scripts/fetch_comments.py
python3 scripts/fetch_mfapi.py
python3 scripts/build_data.py
python3 -m http.server 8781
# Open http://localhost:8781
```

---
Built independently by Lakshay Papneja (`lakshaypapneja6@gmail.com` · `lakshaypapneja.me`). Not affiliated with Zomint or Bekifaayati.
