# Inside 242 Real Indian DIY Portfolios — Independent Public Audit for Zomint

A zero-login, public-data audit of **242 real Indian DIY mutual fund portfolios** (including **55 Zomint-ICP portfolios** at `≥ ₹25K/mo SIP` or `≥ ₹5L corpus`) collected from `r/mutualfunds` over a bounded 91-day window (`Sep 18 – Dec 17, 2026`), cross-referenced against **27 live AMFI/MFAPI Direct vs. Regular NAV benchmarks** (updated Dec 17, 2026).

Built specifically around Zomint’s three core product verticals (**Portfolio Review**, **Global Investing**, **Gold & Silver**) and its **Bekifaayati → Zomint** organic growth funnel.

---

## Verified Dataset & Funnel (`Sep 18 – Dec 17, 2026`)
- **Raw `r/mutualfunds` pull (via Arctic Shift public archive):** `1,470` posts
- **Excluded:** `534` removed/deleted/image-only posts, `3` US-only (`401k`/Vanguard) posts, `20` duplicate double-posts
- **Deduplicated Indian Discussion Corpus:** **`913` threads** (used for help-seeking triggers, platform share-of-voice, and the 25-thread Regular/Advisor ledger)
- **Audited Structured DIY Portfolios (`≥ 2` explicitly named Indian mutual funds):** **`242` portfolios**
- **Zomint ICP Cohort (`Explicit Monthly SIP ≥ ₹25,000` OR `Explicit Current Corpus / Lump Sum ≥ ₹5,00,000`):** **`55` portfolios (`22.7%`)** — median stated SIP **`₹43,000/mo`**, median stated corpus **`₹17.98L`**
- **Live AMFI/MFAPI Benchmarks:** `27` pinned official Direct Plan Growth + Regular Plan Growth scheme pairs (`api.mfapi.in`, latest NAV Dec 16–17, 2026)

## Headline Verified Findings (All 242 vs. Zomint ICP 55)
- **6+ Fund Clutter:** `21.9%` → **`29.1%`** in Zomint ICP (mean funds rises from `4.29` → `4.76`)
- **Same-Bucket Equity Redundancy:** `43.8%` → **`45.5%`** (e.g., `HDFC Flexi Cap + Parag Parikh Flexi Cap` [14], `Bandhan Small Cap + Invesco India Smallcap` [12])
- **Large/Index + Flexi-Cap Stack:** `40.5%` → **`56.4%`** in Zomint ICP
- **0% Dedicated Global Fund:** `89.3%` → **`87.3%`** (even as `Motilal Oswal Nasdaq 100 FoF` delivered `+28.78%` 3Y CAGR vs. `UTI Nifty 50 Index` `+7.20%`)
- **0% Gold / Silver Hedge:** `69.8%` → **`65.5%`** (even as `SBI Gold Fund` delivered `+25.32%` 3Y CAGR)
- **100% Pure Equity (0 Debt/Hybrid & 0 Gold/Silver):** `48.3%` → **`56.4%`** in Zomint ICP
- **Organic Brand Whitespace across 913 Threads:** `Groww (81)`, `Zerodha Coin (38)`, `INDmoney (19)`, `MF Central (11)` … **`Zomint (0)`**

## Method & Sampling Guardrails
- `r/mutualfunds` is self-selected (skews younger, salaried, Direct-plan DIY) and is not a representative survey of all Indian investors.
- Parag Parikh Flexi Cap (`54.5%` penetration) embeds ~11–13% international equity inside an Indian Flexi Cap; we disclose this transparently rather than overstating the global gap.
- Every verbatim quote links directly to its original public `r/mutualfunds` thread.
- The Section 5 interactive calculator clearly separates empirical AMFI NAV spreads from illustrative behavioral-drag scenarios.

## Rebuild & Run Locally

```bash
python3 scripts/fetch_reddit.py
python3 scripts/fetch_mfapi.py
python3 scripts/build_data.py
python3 -m http.server 8780
# Open http://localhost:8780
```

---
Built independently by Lakshay Papneja (`lakshaypapneja6@gmail.com` · `lakshaypapneja.me`). Not affiliated with Zomint or Bekifaayati.
