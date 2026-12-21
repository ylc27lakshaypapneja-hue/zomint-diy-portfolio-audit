#!/usr/bin/env python3
"""
Production data builder for the Zomint Indian DIY Portfolio Audit.
Reads:
  - data/raw_reddit_posts.json (90-day r/mutualfunds pull via Arctic Shift)
  - data/mfapi_benchmarks.json (live AMFI/MFAPI Direct & Regular NAV benchmarks)
Writes:
  - data/audit_data.json (verified, zero-extrapolation dataset rendered by the frontend)
"""

import json
import math
import os
import re
import datetime
from collections import Counter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_PATH = os.path.join(BASE_DIR, "data", "raw_reddit_posts.json")
MFAPI_PATH = os.path.join(BASE_DIR, "data", "mfapi_benchmarks.json")
OUT_PATH = os.path.join(BASE_DIR, "data", "audit_data.json")

# ---------------------------------------------------------------------------
# 1. India vs Non-India classification
# ---------------------------------------------------------------------------
US_ONLY_RE = re.compile(
    r'(\b401\s*\(?k\)?\b|\broth\s*ira\b|\btrad(?:itional)?\s*ira\b|\bfidelity\b|\bvanguard\b|\bschwab\b|'
    r'\bvoo\b|\bvti\b|\bvxus\b|\bfxaix\b|\bvtsax\b|\bfzrox\b|\bfskax\b|\bspaxx\b|\bswtsx\b|\bqqqm?\b|\$\s*\d|\b£\d|\b€\d)',
    re.I,
)

INDIA_STRONG_RE = re.compile(
    r'(₹|\binr\b|\brs\.?\s*\d|\blakh|\blac\b|\blacs\b|\bcrore|\b\d+\s*l\b|\bsip\b|\bsips\b|\bstp\b|\bswp\b|'
    r'\bnifty\b|\bsensex\b|\bppfas\b|\bppfc\b|\bparag\s*parikh|\bhdfc\b|\bsbi\b|\bicici\b|\bmotilal\b|'
    r'\bnippon\b|\bquant\b|\baxis\b|\bmirae\b|\bkotak\b|\buti\b|\bbandhan\b|\binvesco\b|\bedelweiss\b|'
    r'\bcanara\s*robeco|\bnavi\b|\bwhite\s*oak|\bwhiteoak\b|\bjm\s*flexi|\btata\b|\bdsp\b|\bfranklin\b|'
    r'\bhsbc\b|\bpgim\b|\baditya\s*birla|\babsl\b|\bzerodha\b|\bgroww\b|\bkuvera\b|\bindmoney\b|\bcoin\b|'
    r'\bmf\s*central|\bmfcentral|\bet\s*money|\bdezerv\b|\bscripbox\b|\belss\b|\bamfi\b|\bsebi\b|'
    r'\bcams\b|\bkfintech\b|\bltcg\b|\bstcg\b|\bdirect\s+plan|\bregular\s+plan|\bdirect\s+growth|\bmid\s*cap|\bsmall\s*cap|\bflexi\s*cap)',
    re.I,
)

# ---------------------------------------------------------------------------
# 2. Canonical Indian Mutual Fund / ETF Catalog
# ---------------------------------------------------------------------------
CATEGORY_META = {
    "large_index": {"label": "Large Cap & Broad Index", "short": "Large / Index", "color": "#0f766e"},
    "flexi_multi": {"label": "Flexi / Multi / Value / ELSS", "short": "Flexi / Multi", "color": "#0369a1"},
    "mid_cap": {"label": "Mid Cap", "short": "Mid Cap", "color": "#d97706"},
    "small_cap": {"label": "Small Cap", "short": "Small Cap", "color": "#dc2626"},
    "sectoral_thematic": {"label": "Sectoral / Thematic / Factor", "short": "Thematic", "color": "#7c3aed"},
    "global": {"label": "Dedicated Global / International", "short": "Global", "color": "#2563eb"},
    "gold_silver": {"label": "Gold & Silver", "short": "Gold / Silver", "color": "#ca8a04"},
    "debt_hybrid": {"label": "Debt / Liquid / Arbitrage / Hybrid", "short": "Debt / Hybrid", "color": "#475569"},
}

SPECIFIC_FUNDS = [
    # --- PPFAS ---
    ("Parag Parikh ELSS Tax Saver", "flexi_multi", "PPFAS",
     r'\b(?:parag\s*parik[hk]?|ppfas)\s*(?:elss|tax\s*saver)\b'),
    ("Parag Parikh Conservative Hybrid", "debt_hybrid", "PPFAS",
     r'\b(?:parag\s*parik[hk]?|ppfas)\s*(?:conservative\s*hybrid|chf)\b'),
    ("Parag Parikh Dynamic Asset Allocation", "debt_hybrid", "PPFAS",
     r'\b(?:parag\s*parik[hk]?|ppfas)\s*(?:dynamic\s*asset|daaf|daa)\b'),
    ("Parag Parikh Arbitrage", "debt_hybrid", "PPFAS",
     r'\b(?:parag\s*parik[hk]?|ppfas)\s*arbitrage\b'),
    ("Parag Parikh Liquid", "debt_hybrid", "PPFAS",
     r'\b(?:parag\s*parik[hk]?|ppfas)\s*liquid\b'),
    ("Parag Parikh Large Cap", "large_index", "PPFAS",
     r'\b(?:parag\s*parik[hk]?|ppfas)\s*large[\s-]*cap\b'),

    # --- HDFC ---
    ("HDFC Mid-Cap Opportunities", "mid_cap", "HDFC",
     r'\bhdfc\s*(?:mid[\s-]*cap(?:\s*opportunit(?:y|ies))?)\b'),
    ("HDFC Flexi Cap", "flexi_multi", "HDFC",
     r'\bhdfc\s*flexi[\s-]*cap\b'),
    ("HDFC Nifty 50 Index", "large_index", "HDFC",
     r'\bhdfc\s*(?:nifty\s*50|index\s*(?:fund\s*)?nifty\s*50|(?:bse\s*)?(?:s&p\s*)?sensex)\b'),
    ("HDFC Nifty Next 50 Index", "large_index", "HDFC",
     r'\bhdfc\s*nifty\s*next\s*50\b'),
    ("HDFC Nifty Midcap 150 Index", "mid_cap", "HDFC",
     r'\bhdfc\s*(?:nifty\s*)?mid[\s-]*cap\s*150\b'),
    ("HDFC Small Cap", "small_cap", "HDFC",
     r'\bhdfc\s*small[\s-]*cap\b'),
    ("HDFC Large Cap / Top 100", "large_index", "HDFC",
     r'\bhdfc\s*(?:large[\s-]*cap|top\s*100)\b'),
    ("HDFC Large & Mid Cap", "large_index", "HDFC",
     r'\bhdfc\s*large\s*(?:&|and)\s*mid[\s-]*cap\b'),
    ("HDFC Balanced Advantage", "debt_hybrid", "HDFC",
     r'\bhdfc\s*(?:balanced\s*advantage|baf|hybrid\s*equity|multi[\s-]*asset)\b'),
    ("HDFC Gold Fund / ETF", "gold_silver", "HDFC",
     r'\bhdfc\s*gold\b'),
    ("HDFC Silver ETF / FoF", "gold_silver", "HDFC",
     r'\bhdfc\s*silver\b'),
    ("HDFC Defence Fund", "sectoral_thematic", "HDFC",
     r'\bhdfc\s*defen[cs]e\b'),
    ("HDFC Liquid / Arbitrage / Debt", "debt_hybrid", "HDFC",
     r'\bhdfc\s*(?:liquid|arbitrage|short\s*term|ultra\s*short|corporate\s*bond|money\s*market|gilt|debt|overnight)\b'),
    ("HDFC Focused 30", "flexi_multi", "HDFC",
     r'\bhdfc\s*focused\b'),
    ("HDFC ELSS Tax Saver", "flexi_multi", "HDFC",
     r'\bhdfc\s*(?:elss|tax\s*saver)\b'),

    # --- BANDHAN ---
    ("Bandhan Small Cap", "small_cap", "Bandhan",
     r'\bbandhan\s*small[\s-]*cap\b'),
    ("Bandhan Nifty 50 Index", "large_index", "Bandhan",
     r'\bbandhan\s*nifty\s*50\b'),
    ("Bandhan Nifty Alpha 50", "sectoral_thematic", "Bandhan",
     r'\bbandhan\s*(?:nifty\s*)?alpha\s*50\b'),
    ("Bandhan Core Equity / Large & Mid", "large_index", "Bandhan",
     r'\bbandhan\s*(?:core\s*equity|large\s*(?:&|and)\s*mid)\b'),
    ("Bandhan Flexi / Multi Cap", "flexi_multi", "Bandhan",
     r'\bbandhan\s*(?:flexi|multi|focused|elss|sterling\s*value)\b'),
    ("Bandhan Mid Cap", "mid_cap", "Bandhan",
     r'\bbandhan\s*mid[\s-]*cap\b'),
    ("Bandhan Liquid / Debt / Arbitrage", "debt_hybrid", "Bandhan",
     r'\bbandhan\s*(?:liquid|arbitrage|bond|gilt|short|ultra\s*short|debt|corporate)\b'),

    # --- INVESCO ---
    ("Invesco India Midcap", "mid_cap", "Invesco",
     r'\binvesco\s*(?:india\s*)?mid[\s-]*cap\b'),
    ("Invesco India Smallcap", "small_cap", "Invesco",
     r'\binvesco\s*(?:india\s*)?small[\s-]*cap\b'),
    ("Invesco India Contra / Flexi / Large & Mid", "flexi_multi", "Invesco",
     r'\binvesco\s*(?:india\s*)?(?:contra|flexi[\s-]*cap|multi[\s-]*cap|focused|elss|large\s*(?:&|and)\s*mid)\b'),
    ("Invesco Global / Consumer Trends", "global", "Invesco",
     r'\binvesco\s*(?:india\s*)?(?:global|qqq|feeder|world)\b'),
    ("Invesco India PSU / Infra / Thematic", "sectoral_thematic", "Invesco",
     r'\binvesco\s*(?:india\s*)?(?:psu|infra|financial|esg)\b'),

    # --- MOTILAL OSWAL ---
    ("Motilal Oswal Midcap", "mid_cap", "Motilal Oswal",
     r'\bmotilal\s*(?:oswal\s*)?mid[\s-]*cap(?!\s*150)\b'),
    ("Motilal Oswal Nifty Midcap 150 Index", "mid_cap", "Motilal Oswal",
     r'\bmotilal\s*(?:oswal\s*)?(?:nifty\s*)?mid[\s-]*cap\s*150\b'),
    ("Motilal Oswal Nasdaq 100", "global", "Motilal Oswal",
     r'\bmotilal\s*(?:oswal\s*)?nasdaq\s*100|\bmon100\b'),
    ("Motilal Oswal S&P 500 Index", "global", "Motilal Oswal",
     r'\bmotilal\s*(?:oswal\s*)?s\s*&\s*p\s*500\b'),
    ("Motilal Oswal Large & Midcap", "large_index", "Motilal Oswal",
     r'\bmotilal\s*(?:oswal\s*)?large\s*(?:&|and)\s*mid[\s-]*cap\b'),
    ("Motilal Oswal Small Cap", "small_cap", "Motilal Oswal",
     r'\bmotilal\s*(?:oswal\s*)?(?:nifty\s*)?small[\s-]*cap(?:\s*250)?\b'),
    ("Motilal Oswal Microcap 250", "small_cap", "Motilal Oswal",
     r'\bmotilal\s*(?:oswal\s*)?(?:nifty\s*)?micro[\s-]*cap\s*250\b'),
    ("Motilal Oswal Flexi / Multi Cap / ELSS", "flexi_multi", "Motilal Oswal",
     r'\bmotilal\s*(?:oswal\s*)?(?:flexi[\s-]*cap|multi[\s-]*cap|focused|elss)\b'),
    ("Motilal Oswal Nifty 50 / Next 50 / 500", "large_index", "Motilal Oswal",
     r'\bmotilal\s*(?:oswal\s*)?nifty\s*(?:50\b|next\s*50|500|200)\b'),
    ("Motilal Oswal Defence / Momentum / Thematic", "sectoral_thematic", "Motilal Oswal",
     r'\bmotilal\s*(?:oswal\s*)?(?:nifty\s*india\s*defen[cs]e|defen[cs]e|momentum|enhanced\s*value|digital|manufacturing|business\s*cycle)\b'),
    ("Motilal Oswal Gold & Silver / Multi Asset", "gold_silver", "Motilal Oswal",
     r'\bmotilal\s*(?:oswal\s*)?(?:gold|silver)\b'),

    # --- NIPPON INDIA ---
    ("Nippon India Small Cap", "small_cap", "Nippon India",
     r'\bnippon\s*(?:india\s*)?small[\s-]*cap\b'),
    ("Nippon India Large Cap", "large_index", "Nippon India",
     r'\bnippon\s*(?:india\s*)?large[\s-]*cap\b'),
    ("Nippon India Growth (Mid Cap)", "mid_cap", "Nippon India",
     r'\bnippon\s*(?:india\s*)?(?:growth|mid[\s-]*cap(?:\s*150)?)\b'),
    ("Nippon India Multi Cap", "flexi_multi", "Nippon India",
     r'\bnippon\s*(?:india\s*)?(?:multi[\s-]*cap|flexi[\s-]*cap|value|elss|tax\s*saver)\b'),
    ("Nippon India Gold BeES / Gold Fund", "gold_silver", "Nippon India",
     r'\bnippon\s*(?:india\s*)?(?:etf\s*)?gold|\bgold\s*bees\b|\bgoldbees\b'),
    ("Nippon India Silver BeES / Silver Fund", "gold_silver", "Nippon India",
     r'\bnippon\s*(?:india\s*)?(?:etf\s*)?silver|\bsilver\s*bees\b|\bsilverbees\b'),
    ("Nippon India Nifty 50 / Junior BeES", "large_index", "Nippon India",
     r'\bnippon\s*(?:india\s*)?(?:nifty\s*(?:50|next\s*50|bees)|junior\s*bees)|\bnifty\s*bees\b|\bniftybees\b|\bjunior\s*bees\b|\bjuniorbees\b'),
    ("Nippon India Taiwan / US / Japan / Hang Seng", "global", "Nippon India",
     r'\bnippon\s*(?:india\s*)?(?:us\s*equity|taiwan|japan|hang\s*seng)|\bhang\s*seng\s*bees\b'),
    ("Nippon India Power / Pharma / Infra / Sectoral", "sectoral_thematic", "Nippon India",
     r'\bnippon\s*(?:india\s*)?(?:power|infra|pharma|banking|consumption|innovation)\b'),
    ("Nippon India Liquid / Arbitrage / Debt", "debt_hybrid", "Nippon India",
     r'\bnippon\s*(?:india\s*)?(?:liquid|arbitrage|money\s*market|ultra\s*short|short\s*term|gilt|balanced|multi[\s-]*asset)\b|\bliquid\s*bees\b|\bliquidbees\b'),

    # --- UTI ---
    ("UTI Nifty 50 Index", "large_index", "UTI",
     r'\buti\s*(?:nifty\s*50|nifty\s*index)\b'),
    ("UTI Nifty Next 50 Index", "large_index", "UTI",
     r'\buti\s*nifty\s*next\s*50\b'),
    ("UTI Nifty200 Momentum 30", "sectoral_thematic", "UTI",
     r'\buti\s*(?:nifty\s*200\s*)?momentum\s*30\b'),
    ("UTI Nifty Midcap 150", "mid_cap", "UTI",
     r'\buti\s*(?:nifty\s*)?mid[\s-]*cap(?:\s*150)?\b'),
    ("UTI Flexi Cap / Value / ELSS", "flexi_multi", "UTI",
     r'\buti\s*(?:flexi[\s-]*cap|value|elss|mastershare)\b'),
    ("UTI Small Cap", "small_cap", "UTI",
     r'\buti\s*small[\s-]*cap\b'),
    ("UTI Gold / Silver", "gold_silver", "UTI",
     r'\buti\s*(?:gold|silver)\b'),
    ("UTI Liquid / Arbitrage / Debt", "debt_hybrid", "UTI",
     r'\buti\s*(?:liquid|arbitrage|short|ultra\s*short|corporate|gilt|money\s*market|hybrid)\b'),

    # --- ICICI PRUDENTIAL ---
    ("ICICI Prudential Bluechip / Large Cap", "large_index", "ICICI Prudential",
     r'\bicici\s*(?:pru(?:dential)?\s*)?(?:bluechip|large[\s-]*cap|nifty\s*50|nifty\s*next\s*50|sensex)\b'),
    ("ICICI Prudential Multi-Asset", "debt_hybrid", "ICICI Prudential",
     r'\bicici\s*(?:pru(?:dential)?\s*)?multi[\s-]*asset\b'),
    ("ICICI Prudential Balanced Advantage / Equity & Debt", "debt_hybrid", "ICICI Prudential",
     r'\bicici\s*(?:pru(?:dential)?\s*)?(?:balanced\s*advantage|baf|equity\s*(?:&|and)\s*debt|equity\s*savings|all\s*seasons|liquid|arbitrage|short\s*term|gilt|corporate\s*bond|debt)\b'),
    ("ICICI Prudential Value Discovery / Flexi / Focused", "flexi_multi", "ICICI Prudential",
     r'\bicici\s*(?:pru(?:dential)?\s*)?(?:value\s*discovery|flexi[\s-]*cap|multi[\s-]*cap|focused|elss|large\s*(?:&|and)\s*mid|india\s*opportunit)\b'),
    ("ICICI Prudential Midcap", "mid_cap", "ICICI Prudential",
     r'\bicici\s*(?:pru(?:dential)?\s*)?(?:nifty\s*)?mid[\s-]*cap(?:\s*150)?\b'),
    ("ICICI Prudential Smallcap", "small_cap", "ICICI Prudential",
     r'\bicici\s*(?:pru(?:dential)?\s*)?small[\s-]*cap\b'),
    ("ICICI Prudential Gold / Silver", "gold_silver", "ICICI Prudential",
     r'\bicici\s*(?:pru(?:dential)?\s*)?(?:gold|silver)\b'),
    ("ICICI Prudential Nasdaq 100 / US Bluechip", "global", "ICICI Prudential",
     r'\bicici\s*(?:pru(?:dential)?\s*)?(?:nasdaq|us\s*bluechip|global)\b'),
    ("ICICI Prudential Thematic / Sectoral", "sectoral_thematic", "ICICI Prudential",
     r'\bicici\s*(?:pru(?:dential)?\s*)?(?:infra|commodit|energy|tech|pharma|bharat\s*22|business\s*cycle|manufacturing|innovation|psu|banking|transportation)\b'),

    # --- SBI ---
    ("SBI Gold Fund / ETF", "gold_silver", "SBI", r'\bsbi\s*gold\b'),
    ("SBI Silver ETF / FoF", "gold_silver", "SBI", r'\bsbi\s*silver\b'),
    ("SBI Contra Fund", "flexi_multi", "SBI", r'\bsbi\s*contra\b'),
    ("SBI Small Cap", "small_cap", "SBI", r'\bsbi\s*small[\s-]*cap\b'),
    ("SBI Magnum Midcap / Midcap", "mid_cap", "SBI", r'\bsbi\s*(?:magnum\s*)?mid[\s-]*cap\b'),
    ("SBI Nifty 50 / Bluechip / Large Cap", "large_index", "SBI",
     r'\bsbi\s*(?:nifty\s*(?:50|next\s*50)|bluechip|large[\s-]*cap|large\s*(?:&|and)\s*mid|sensex)\b'),
    ("SBI Flexi / Focused / ELSS / Multicap", "flexi_multi", "SBI",
     r'\bsbi\s*(?:flexi[\s-]*cap|focused|elss|long\s*term\s*equity|multi[\s-]*cap)\b'),
    ("SBI Liquid / Arbitrage / Hybrid / Debt", "debt_hybrid", "SBI",
     r'\bsbi\s*(?:liquid|arbitrage|conservative|equity\s*hybrid|balanced\s*advantage|multi[\s-]*asset|magnum\s*gilt|short\s*term|debt|savings)\b'),
    ("SBI Sectoral / Thematic", "sectoral_thematic", "SBI",
     r'\bsbi\s*(?:psu|infra|tech|energy|healthcare|consumption|automotive|banking|innovative)\b'),

    # --- QUANT ---
    ("Quant Small Cap", "small_cap", "Quant", r'\bquant\s*small[\s-]*cap\b'),
    ("Quant Mid Cap", "mid_cap", "Quant", r'\bquant\s*mid[\s-]*cap\b'),
    ("Quant Flexi Cap", "flexi_multi", "Quant", r'\bquant\s*flexi[\s-]*cap\b'),
    ("Quant Active / Multi Cap", "flexi_multi", "Quant",
     r'\bquant\s*(?:active|multi[\s-]*cap|large\s*(?:&|and)\s*mid|value|focused)\b'),
    ("Quant ELSS Tax Saver", "flexi_multi", "Quant", r'\bquant\s*(?:elss|tax\s*plan|tax\s*saver)\b'),
    ("Quant Large Cap", "large_index", "Quant", r'\bquant\s*large[\s-]*cap\b'),
    ("Quant Multi Asset / Hybrid / Liquid", "debt_hybrid", "Quant",
     r'\bquant\s*(?:multi[\s-]*asset|absolute|dynamic|liquid|gilt)\b'),
    ("Quant Momentum / Sectoral / Thematic", "sectoral_thematic", "Quant",
     r'\bquant\s*(?:momentum|infra|psu|bfsi|commodit|manufacturing|healthcare|business\s*cycle|techie)\b'),

    # --- EDELWEISS ---
    ("Edelweiss Mid Cap", "mid_cap", "Edelweiss", r'\bedelweiss\s*(?:nifty\s*)?mid[\s-]*cap(?:\s*150)?\b'),
    ("Edelweiss Small Cap", "small_cap", "Edelweiss", r'\bedelweiss\s*small[\s-]*cap\b'),
    ("Edelweiss US Technology / Global", "global", "Edelweiss",
     r'\bedelweiss\s*(?:us\s*tech|us\s*value|greater\s*china|europe|global|emerging\s*markets)\b'),
    ("Edelweiss Flexi / Large & Mid", "flexi_multi", "Edelweiss",
     r'\bedelweiss\s*(?:flexi[\s-]*cap|large\s*(?:&|and)\s*mid|multi[\s-]*cap|focused|elss|recently\s*listed)\b'),
    ("Edelweiss Gold & Silver", "gold_silver", "Edelweiss", r'\bedelweiss\s*(?:gold|silver)\b'),
    ("Edelweiss Arbitrage / Liquid / Bharat Bond", "debt_hybrid", "Edelweiss",
     r'\bedelweiss\s*(?:arbitrage|liquid|bharat\s*bond|balanced\s*advantage|money\s*market|gilt|short)\b'),

    # --- KOTAK ---
    ("Kotak Emerging Equity / Midcap", "mid_cap", "Kotak", r'\bkotak\s*(?:emerging\s*equity|mid[\s-]*cap)\b'),
    ("Kotak Flexi / Multicap / ELSS", "flexi_multi", "Kotak",
     r'\bkotak\s*(?:flexi[\s-]*cap|multi[\s-]*cap|equity\s*opportunit|elss|tax\s*saver|focused|contra)\b'),
    ("Kotak Small Cap", "small_cap", "Kotak", r'\bkotak\s*small[\s-]*cap\b'),
    ("Kotak Nifty 50 / Next 50 / Bluechip", "large_index", "Kotak",
     r'\bkotak\s*(?:nifty\s*(?:50|next\s*50)|bluechip|large[\s-]*cap)\b'),
    ("Kotak Gold / Silver", "gold_silver", "Kotak", r'\bkotak\s*(?:gold|silver)\b'),
    ("Kotak Arbitrage / Liquid / Debt / Hybrid", "debt_hybrid", "Kotak",
     r'\bkotak\s*(?:arbitrage|liquid|equity\s*arbitrage|balanced|multi[\s-]*asset|debt|bond|gilt|savings)\b'),
    ("Kotak Global / Nasdaq", "global", "Kotak", r'\bkotak\s*(?:nasdaq|global|international)\b'),

    # --- AXIS ---
    ("Axis Small Cap", "small_cap", "Axis", r'\baxis\s*small[\s-]*cap\b'),
    ("Axis Midcap", "mid_cap", "Axis", r'\baxis\s*mid[\s-]*cap\b'),
    ("Axis Bluechip / Nifty 50 / Large Cap", "large_index", "Axis",
     r'\baxis\s*(?:bluechip|large[\s-]*cap|nifty\s*(?:50|100|next\s*50)|growth\s*opportunit)\b'),
    ("Axis ELSS / Flexi / Multi Cap", "flexi_multi", "Axis",
     r'\baxis\s*(?:elss|long\s*term\s*equity|flexi[\s-]*cap|multi[\s-]*cap|focused)\b'),
    ("Axis Gold / Silver", "gold_silver", "Axis", r'\baxis\s*(?:gold|silver)\b'),
    ("Axis Global / Greater China", "global", "Axis", r'\baxis\s*(?:global|nasdaq|greater\s*china)\b'),
    ("Axis Liquid / Arbitrage / Debt / Hybrid", "debt_hybrid", "Axis",
     r'\baxis\s*(?:liquid|arbitrage|short\s*term|treasury|corporate|gilt|balanced|multi[\s-]*asset)\b'),

    # --- NAVI / ZERODHA / MIRAE / TATA / OTHERS ---
    ("Navi Nifty 50 Index", "large_index", "Navi", r'\bnavi\s*nifty\s*50\b'),
    ("Navi Nifty Next 50 / Total Market", "large_index", "Navi",
     r'\bnavi\s*nifty\s*(?:next\s*50|500|large\s*midcap|bank)\b'),
    ("Navi US Total Stock / Nasdaq 100", "global", "Navi", r'\bnavi\s*(?:us\s*total|nasdaq|vanguard|s\s*&\s*p)\b'),
    ("Navi ELSS / Flexi / Midcap", "flexi_multi", "Navi", r'\bnavi\s*(?:elss|flexi|mid[\s-]*cap)\b'),
    ("Zerodha Nifty LargeMidcap 250 Index", "large_index", "Zerodha FH",
     r'\bzerodha\s*(?:nifty\s*)?large[\s-]*mid[\s-]*cap\s*250\b'),
    ("Zerodha ELSS Tax Saver", "flexi_multi", "Zerodha FH", r'\bzerodha\s*elss\b'),
    ("Zerodha Gold / Silver ETF", "gold_silver", "Zerodha FH", r'\bzerodha\s*(?:gold|silver)|\bgoldcase\b|\bsilvercase\b'),
    ("Zerodha Liquidcase / Liquid", "debt_hybrid", "Zerodha FH", r'\bzerodha\s*liquid|\bliquidcase\b'),
    ("Mirae Asset Large Cap / Nifty", "large_index", "Mirae Asset",
     r'\bmirae\s*(?:asset\s*)?(?:large[\s-]*cap|large\s*(?:&|and)\s*mid|emerging\s*bluechip|nifty)\b'),
    ("Mirae Asset NYSE FANG+ / S&P 500 / Global", "global", "Mirae Asset",
     r'\bmirae\s*(?:asset\s*)?(?:nyse|fang|s\s*&\s*p|hang\s*seng|global|artificial\s*intelligence)|\bmafang\b|\bmahktech\b'),
    ("Mirae Asset ELSS / Flexi / Multicap", "flexi_multi", "Mirae Asset",
     r'\bmirae\s*(?:asset\s*)?(?:elss|tax\s*saver|flexi[\s-]*cap|multi[\s-]*cap|focused)\b'),
    ("Mirae Asset Midcap", "mid_cap", "Mirae Asset", r'\bmirae\s*(?:asset\s*)?mid[\s-]*cap\b'),
    ("Mirae Asset Gold / Silver", "gold_silver", "Mirae Asset", r'\bmirae\s*(?:asset\s*)?(?:gold|silver)\b'),
    ("Tata Small Cap", "small_cap", "Tata", r'\btata\s*small[\s-]*cap\b'),
    ("Tata Gold / Silver", "gold_silver", "Tata", r'\btata\s*(?:gold|silver)\b'),
    ("Tata Digital India / Sectoral", "sectoral_thematic", "Tata",
     r'\btata\s*(?:digital|india\s*pharma|resources|infra|banking|ethical|business\s*cycle|nifty\s*midcap\s*150\s*momentum)\b'),
    ("Tata Nifty 50 / Large Cap", "large_index", "Tata",
     r'\btata\s*(?:nifty\s*50|large[\s-]*cap|sensex|large\s*(?:&|and)\s*mid)\b'),
    ("Tata Mid Cap Growth", "mid_cap", "Tata", r'\btata\s*mid[\s-]*cap(?!\s*150\s*momentum)\b'),
    ("Tata Arbitrage / Liquid / Hybrid", "debt_hybrid", "Tata",
     r'\btata\s*(?:arbitrage|liquid|balanced|multi[\s-]*asset|money\s*market)\b'),
    ("WhiteOak Capital Flexi / Multi Cap", "flexi_multi", "WhiteOak",
     r'\bwhite\s*oak\s*(?:capital\s*)?(?:flexi[\s-]*cap|multi[\s-]*cap|elss|large\s*(?:&|and)\s*mid)\b'),
    ("WhiteOak Capital Mid Cap", "mid_cap", "WhiteOak", r'\bwhite\s*oak\s*(?:capital\s*)?mid[\s-]*cap\b'),
    ("WhiteOak Capital Large Cap", "large_index", "WhiteOak", r'\bwhite\s*oak\s*(?:capital\s*)?large[\s-]*cap\b'),
    ("WhiteOak Capital Multi Asset / Balanced", "debt_hybrid", "WhiteOak",
     r'\bwhite\s*oak\s*(?:capital\s*)?(?:multi[\s-]*asset|balanced)\b'),
    ("DSP Nifty 50 Equal Weight / Large Cap", "large_index", "DSP",
     r'\bdsp\s*(?:nifty\s*50|top\s*100|large[\s-]*cap|nifty\s*next\s*50)\b'),
    ("DSP Midcap", "mid_cap", "DSP", r'\bdsp\s*mid[\s-]*cap\b'),
    ("DSP Small Cap", "small_cap", "DSP", r'\bdsp\s*small[\s-]*cap\b'),
    ("DSP Flexi / ELSS / Value / Focus", "flexi_multi", "DSP",
     r'\bdsp\s*(?:flexi[\s-]*cap|elss|tax\s*saver|value|focus|india\s*t\.?i\.?g\.?e\.?r)\b'),
    ("DSP Global / World Gold / US Flexible", "global", "DSP",
     r'\bdsp\s*(?:global|world\s*gold|world\s*mining|us\s*flexible|us\s*treasury)\b'),
    ("DSP Gold / Silver", "gold_silver", "DSP", r'\bdsp\s*(?:gold|silver)\b'),
    ("DSP Multi Asset / Liquid / Arbitrage", "debt_hybrid", "DSP",
     r'\bdsp\s*(?:multi[\s-]*asset|liquid|arbitrage|dynamic|short\s*term|gilt|corporate)\b'),
    ("Canara Robeco Bluechip / Large Cap", "large_index", "Canara Robeco",
     r'\bcanara\s*(?:robeco\s*)?(?:bluechip|large[\s-]*cap|emerging\s*equit)\b'),
    ("Canara Robeco Small Cap", "small_cap", "Canara Robeco", r'\bcanara\s*(?:robeco\s*)?small[\s-]*cap\b'),
    ("Canara Robeco Flexi / ELSS / Multi Cap", "flexi_multi", "Canara Robeco",
     r'\bcanara\s*(?:robeco\s*)?(?:flexi[\s-]*cap|elss|multi[\s-]*cap|consumer)\b'),
    ("JM Flexicap", "flexi_multi", "JM Financial", r'\bjm\s*flexi[\s-]*cap\b'),
    ("JM Value / Midcap", "mid_cap", "JM Financial", r'\bjm\s*(?:mid[\s-]*cap|value|focused)\b'),
    ("HSBC Small Cap", "small_cap", "HSBC", r'\bhsbc\s*small[\s-]*cap\b'),
    ("HSBC Midcap", "mid_cap", "HSBC", r'\bhsbc\s*mid[\s-]*cap\b'),
    ("HSBC Flexi / Multi / Value / Large Cap", "flexi_multi", "HSBC",
     r'\bhsbc\s*(?:flexi[\s-]*cap|multi[\s-]*cap|value|elss|large[\s-]*cap)\b'),
    ("Franklin India Equity / Flexi / Prima / Smaller", "flexi_multi", "Franklin",
     r'\bfranklin\s*(?:india\s*)?(?:flexi[\s-]*cap|prima|smaller\s*companies|bluechip|elss|opportunit)\b'),
    ("Franklin India Feeder US Opportunities", "global", "Franklin",
     r'\bfranklin\s*(?:india\s*)?(?:feeder|us\s*opportunit)\b'),
    ("Aditya Birla Sun Life PSU / Thematic", "sectoral_thematic", "ABSL",
     r'\b(?:aditya\s*birla|absl)\s*(?:sun\s*life\s*)?(?:psu|digital|infra|pharma|manufacturing|banking)\b'),
    ("Aditya Birla Sun Life Equity / Flexi / Frontline", "flexi_multi", "ABSL",
     r'\b(?:aditya\s*birla|absl)\s*(?:sun\s*life\s*)?(?:flexi|frontline|pure\s*value|elss|multi[\s-]*cap|large[\s-]*cap|mid[\s-]*cap|small[\s-]*cap)\b'),
    ("Aditya Birla Sun Life Gold / Silver", "gold_silver", "ABSL",
     r'\b(?:aditya\s*birla|absl)\s*(?:sun\s*life\s*)?(?:gold|silver)\b'),
    ("Aditya Birla Sun Life Liquid / Arbitrage / Debt", "debt_hybrid", "ABSL",
     r'\b(?:aditya\s*birla|absl)\s*(?:sun\s*life\s*)?(?:liquid|arbitrage|corporate|short|savings|money\s*manager|balanced)\b'),
    ("PGIM India Midcap / Flexi", "mid_cap", "PGIM",
     r'\bpgim\s*(?:india\s*)?(?:mid[\s-]*cap|flexi[\s-]*cap|small[\s-]*cap)\b'),
    ("PGIM India Global Equity", "global", "PGIM", r'\bpgim\s*(?:india\s*)?global\b'),
    ("Helios Flexi Cap", "flexi_multi", "Helios",
     r'\bhelios\s*(?:flexi[\s-]*cap|large\s*(?:&|and)\s*mid|balanced)\b'),
    ("360 ONE Focused / Flexi", "flexi_multi", "360 ONE", r'\b360\s*one\s*(?:focused|flexi|quant|elss)\b'),
    ("Mahindra Manulife Mid / Multi / Small Cap", "flexi_multi", "Mahindra Manulife",
     r'\bmahindra\s*(?:manulife\s*)?(?:mid[\s-]*cap|small[\s-]*cap|multi[\s-]*cap|flexi[\s-]*cap)\b'),
    ("Groww Nifty / Total Market / Thematic", "large_index", "Groww MF",
     r'\bgroww\s*(?:nifty\s*(?:total|50|smallcap|non[\s-]*cyclical|ev|defen[cs]e)|gold|silver|value)\b'),
]

GENERIC_LINE_PATTERNS = [
    ("Generic Nifty 50 Index Fund", "large_index", "Unspecified AMC",
     r'(?:\bnifty\s*50\s*(?:index\s*)?(?:fund|etf)\b|\|\s*nifty\s*50\s*\|)'),
    ("Generic Nifty Next 50 Index Fund", "large_index", "Unspecified AMC",
     r'(?:\bnifty\s*next\s*50\s*(?:index\s*)?(?:fund|etf)\b|\|\s*nifty\s*next\s*50\s*\|)'),
    ("Generic Nifty Midcap 150 Index Fund", "mid_cap", "Unspecified AMC",
     r'\bnifty\s*mid[\s-]*cap\s*150\s*(?:index\s*)?(?:fund|etf)\b'),
    ("Generic Nifty LargeMidcap 250 Index", "large_index", "Unspecified AMC",
     r'\bnifty\s*large[\s-]*mid[\s-]*cap\s*250\b'),
    ("Generic Gold ETF / Fund", "gold_silver", "Unspecified AMC",
     r'\b(?:gold\s*(?:etf|fof|fund|mutual\s*fund)|sgb|sovereign\s*gold)\b'),
    ("Generic Silver ETF / Fund", "gold_silver", "Unspecified AMC",
     r'\bsilver\s*(?:etf|fof|fund|mutual\s*fund)\b'),
    ("Generic Nasdaq 100 / S&P 500 / Global Fund", "global", "Unspecified AMC",
     r'\b(?:nasdaq\s*100|s\s*&\s*p\s*500|us\s*(?:equity|tech)\s*(?:fund|etf|fof)|international\s*(?:equity\s*)?(?:fund|fof)|global\s*(?:equity\s*)?(?:fund|fof))\b'),
    ("Generic Arbitrage / Liquid / Debt Fund", "debt_hybrid", "Unspecified AMC",
     r'\b(?:arbitrage\s*fund|liquid\s*fund|debt\s*fund|gilt\s*fund|short[\s-]*duration\s*fund|corporate\s*bond\s*fund|money\s*market\s*fund|balanced\s*advantage\s*fund|multi[\s-]*asset\s*(?:allocation\s*)?fund)\b'),
]

COMPILED_SPECIFIC = [(name, cat, amc, re.compile(pat, re.I)) for name, cat, amc, pat in SPECIFIC_FUNDS]
COMPILED_GENERIC = [(name, cat, amc, re.compile(pat, re.I)) for name, cat, amc, pat in GENERIC_LINE_PATTERNS]


def extract_funds(text: str):
    found = {}
    for name, cat, amc, rx in COMPILED_SPECIFIC:
        if rx.search(text):
            found[name] = {"name": name, "category": cat, "amc": amc}

    if re.search(
        r'\bppfc\b|\bppfcf\b|\b(?:parag\s*parik[hk]?|ppfas)\s*flexi|\b(?:parag\s*parik[hk]?|ppfas)(?!\s*(?:elss|tax|conservative|dynamic|daaf|chf|arbitrage|liquid|large))',
        text, re.I
    ):
        found["Parag Parikh Flexi Cap"] = {"name": "Parag Parikh Flexi Cap", "category": "flexi_multi", "amc": "PPFAS"}

    existing_cats = {v["category"] for v in found.values()}
    existing_names_lower = " ".join(found.keys()).lower()
    for name, cat, amc, rx in COMPILED_GENERIC:
        if rx.search(text):
            if name == "Generic Nifty 50 Index Fund" and ("nifty 50" in existing_names_lower or "sensex" in existing_names_lower):
                continue
            if name == "Generic Nifty Next 50 Index Fund" and "next 50" in existing_names_lower:
                continue
            if name == "Generic Nifty Midcap 150 Index Fund" and "midcap 150" in existing_names_lower:
                continue
            if name == "Generic Nifty LargeMidcap 250 Index" and "250" in existing_names_lower:
                continue
            if name == "Generic Gold ETF / Fund" and "gold" in existing_names_lower:
                continue
            if name == "Generic Silver ETF / Fund" and "silver" in existing_names_lower:
                continue
            if name == "Generic Nasdaq 100 / S&P 500 / Global Fund" and cat in existing_cats:
                continue
            if name == "Generic Arbitrage / Liquid / Debt Fund" and cat in existing_cats:
                continue
            found[name] = {"name": name, "category": cat, "amc": amc}

    return list(found.values())


# ---------------------------------------------------------------------------
# 3. Audit-Grade Verbatim INR Extraction (Zero Goal/Salary/Inflation Confusion)
# ---------------------------------------------------------------------------
def parse_inr_token(num_str: str, unit_str: str):
    num_str = num_str.replace(",", "").strip()
    try:
        val = float(num_str)
    except ValueError:
        return None
    u = (unit_str or "").lower().strip()
    if u in ("k", "thousand"):
        val *= 1_000
    elif u in ("l", "lac", "lacs", "lakh", "lakhs"):
        val *= 100_000
    elif u in ("cr", "crore", "crores"):
        val *= 10_000_000
    return int(round(val))


SIP_LINE_EXCL_RE = re.compile(
    r'\b(post[\s-]*retirement|retirement\s*need|retire\s*(?:at|with)|inflation|today\'?s\s*(?:money|value)|'
    r'swp|monthly\s*expense|living\s*expense|household\s*expense|salary|ctc|in[\s-]*hand|take[\s-]*home|'
    r'earn(?:ing)?\s*(?:₹|rs)?|emi|rent|mortgage|home\s*loan|insurance|aum|fund\s*size|target\s*corpus)\b',
    re.I,
)

CORPUS_LINE_EXCL_RE = re.compile(
    r'\b(target|goal|retire(?:ment)?\s*corpus|aim(?:ing)?|dream|need\s+after|by\s+(?:age\s*)?\d{2}|'
    r'aum|fund\s*size|expense|emergency\s*fund|salary|ctc|income|in[\s-]*hand|package|loan|emi|insurance|term\s*plan|'
    r'post[\s-]*retirement|inflation|taken\s+an\s+example|for\s+example|hypothetical)\b',
    re.I,
)

SIP_PATTERNS = [
    re.compile(r'(?:monthly\s+sip|total\s+(?:monthly\s+)?sip|planned\s+sip|current\s+(?:monthly\s+)?sip|scaling\s+up\s+to|sip\s*(?:amount|budget|is|of|:|-|–))\s*(?:is|of|around|approx\.?|\\?~|\*\*)?\s*(?:₹|rs\.?|inr)?\s*(\d+(?:,\d+)*(?:\.\d+)?)\s*(k|l|lac|lacs|lakh|lakhs)?\b', re.I),
    re.compile(r'(?:₹|rs\.?|inr)\s*(\d+(?:,\d+)*(?:\.\d+)?)\s*(k|l|lac|lacs|lakh|lakhs)?\s*(?:/|\s*per\s*|\s*a\s*)(?:mo|month|mth)\s*(?:sip)?\b', re.I),
    re.compile(r'\b(\d+(?:,\d+)*(?:\.\d+)?)\s*(k|l|lac|lacs|lakh|lakhs)\s*(?:/|\s*per\s*|\s*a\s*)?(?:mo|month|mth)?\s*sip\b', re.I),
    re.compile(r'\b(\d+(?:,\d+)*(?:\.\d+)?)\s*(k|l|lac|lacs|lakh|lakhs)\s*(?:/|\s*per\s*|\s*a\s*)(?:mo|month|mth)\b', re.I),
    re.compile(r'\binvest(?:ing)?\s*(?:around|approx\.?|\\?~)?\s*(?:₹|rs\.?|inr)?\s*(\d+(?:,\d+)*(?:\.\d+)?)\s*(k|l|lac|lacs|lakh|lakhs)\s*(?:every\s*month|monthly|per\s*month|a\s*month|/m|/month)\b', re.I),
]

CORPUS_PATTERNS = [
    re.compile(r'(?:lump[\s-]*sum|stp|mutual\s*fund(?:s)?\s*(?:corpus)?|current\s*(?:value|investment|portfolio(?:\s*value)?|corpus)|existing\s*(?:investment|portfolio|corpus)|portfolio\s*(?:value|size|worth|of)?|invested(?:\s*so\s*far)?)\s*(?:is|of|:|-|–|around|approx\.?|\*\*|\\?~|\s){0,12}(?:₹|rs\.?|inr)?\s*(\d+(?:,\d+)*(?:\.\d+)?)\s*(l|lac|lacs|lakh|lakhs|cr|crore|crores)\b', re.I),
    re.compile(r'(?:\\?~)?(?:₹|rs\.?|inr)?\s*(\d+(?:,\d+)*(?:\.\d+)?)\s*(l|lac|lacs|lakh|lakhs|cr|crore|crores)\s*(?:lump[\s-]*sum|stp|portfolio|corpus|invested|to\s*invest|at\s*age)\b', re.I),
    re.compile(r'(?:portfolio\s*review\s*[:|-]\s*)(?:\\?~)?(?:₹|rs\.?|inr)?\s*(\d+(?:,\d+)*(?:\.\d+)?)\s*(l|lac|lacs|lakh|lakhs|cr|crore|crores)\b', re.I),
    re.compile(r'\binvest(?:ing)?\s*(?:\\?~)?(?:₹|rs\.?|inr)\s*(\d+(?:,\d+)*(?:\.\d+)?)\s*(l|lac|lacs|lakh|lakhs|cr|crore|crores)\b(?!\s*(?:/|\s*per\s*|\s*a\s*)?(?:mo|month|sip))', re.I),
]


def extract_money(title: str, body: str):
    full_lines = [title] + (body or "").splitlines()
    explicit_total_sips = []
    other_sips = []
    corpuses = []

    for idx, ln in enumerate(full_lines):
        s = ln.strip()
        if not s:
            continue

        # SIP extraction
        if not SIP_LINE_EXCL_RE.search(s):
            for p_idx, rx in enumerate(SIP_PATTERNS):
                for m in rx.finditer(s):
                    ctx = s[max(0, m.start() - 35): min(len(s), m.end() + 25)]
                    if re.search(r'\b(salary|ctc|income|in[\s-]*hand|earn|emi|rent|expense|loan|aum|step[\s-]*up|retire|inflation|swp|today|after\s*\d+|target|goal)\b', ctx, re.I):
                        continue
                    val = parse_inr_token(m.group(1), m.group(2))
                    if val and 500 <= val <= 1_000_000:
                        if re.search(r'(total|monthly\s+sip|planned|current\s+monthly|investing\s+\d|up\s+my\s+sips\s+to)', s, re.I) or idx == 0:
                            explicit_total_sips.append(val)
                        else:
                            other_sips.append(val)

        # Corpus / Lumpsum extraction
        if not CORPUS_LINE_EXCL_RE.search(s):
            for rx in CORPUS_PATTERNS:
                for m in rx.finditer(s):
                    ctx = s[max(0, m.start() - 30): min(len(s), m.end() + 25)]
                    if re.search(r'\b(sip|per\s*month|/mo|/month|monthly|aum|fund\s*size|target|goal|after\s*\d+\s*year|in\s*\d+\s*year|net\s*worth|fd|epf|ppf)\b', ctx, re.I):
                        continue
                    val = parse_inr_token(m.group(1), m.group(2))
                    if val and 50_000 <= val <= 250_000_000:
                        corpuses.append(val)

    sip_val = max(explicit_total_sips) if explicit_total_sips else (max(other_sips) if other_sips else None)
    corpus_val = max(corpuses) if corpuses else None
    return sip_val, corpus_val


# ---------------------------------------------------------------------------
# 4. Investor Intent / Trigger Classification & Platform Mentions
# ---------------------------------------------------------------------------
TRIGGERS = [
    ("overlap_clutter", "Overlap & Fund-Count Clutter",
     "Asking whether they hold too many funds, have stock overlap, or which schemes to cut/consolidate.",
     re.compile(r'\b(overlap|overlapping|over[\s-]*diversif|too\s*many\s*funds|consolidat|trim|prun|cut\s*(?:down|some)|redundant|clean\s*up|simplif|declutter)\b', re.I)),
    ("allocation_risk", "Mid/Small-Cap Risk, Global & Gold Gaps",
     "Unsure about equity mix, mid/small-cap drawdown risk, adding international/Nasdaq, or hedging with gold/silver.",
     re.compile(r'\b(asset\s*allocation|rebalanc|mid[\s-]*cap.*small[\s-]*cap|small[\s-]*cap.*heavy|drawdown|downside|global|international|nasdaq|s&p\s*500|gold|silver|debt\s*allocation|arbitrage|hedge)\b', re.I)),
    ("lumpsum_stp", "Lump-Sum / STP Deployment Paralysis",
     "Holding ₹5L–₹50L+ cash, bonus, or inheritance and unsure whether to deploy via lump sum, STP, or phased SIP.",
     re.compile(r'\b(lump[\s-]*sum|lumpsum|\bstp\b|park(?:ing)?\s*(?:money|cash|funds)|idle\s*cash|windfall|bonus|inheritance|deploy(?:ing)?\s*(?:cash|capital|money)|one[\s-]*time)\b', re.I)),
    ("life_goals_tax", "Life Goals, Family & Tax Trade-offs",
     "Balancing SIPs against retirement, home loans, children's education, ageing parents, or LTCG/STCG tax harvesting.",
     re.compile(r'\b(retirement|retire|fire\b|child|children|kid|education|marriage|wedding|home\s*loan|house|parents|family|tax\s*harvest|ltcg|stcg|exit\s*load|capital\s*gains?)\b', re.I)),
    ("agent_regular_advisor", "Regular-Plan / Agent Friction & Seeking Advisors",
     "Reviewing agent/bank-RM Regular plans, switching Regular → Direct, or actively looking for a trustworthy advisor.",
     re.compile(r'\b(regular\s+plan|regular\s+fund|regular\s+mf|distributor|\bmfd\b|\bagent\b|bank\s*rm|relationship\s*manager|nj\s*wealth|fee[\s-]*only|wealth\s*(?:manager|advisor)|financial\s*advis[eo]r|sebi\s*ria)\b', re.I)),
    ("behavioral_volatility", "Underperformance Anxiety & Stopping/Switching SIPs",
     "Worried about red/negative returns, lagging funds, or whether to pause, redeem, or switch mid-journey.",
     re.compile(r'\b(underperform|negative\s*return|in\s*(?:the\s*)?red|losing\s*money|stop\s*(?:my\s*)?sip|pause\s*(?:my\s*)?sip|should\s*i\s*(?:exit|redeem|sell|switch|stop)|market\s*(?:crash|correction|fall|volatile|volatility)|panic)\b', re.I)),
]

# Brand mention dictionary. Group = how the brand competes for Zomint's customer.
# Regexes are deliberately strict (e.g. "Wealthy" only as the app/domain, not the adjective;
# Zerodha only by name, never the bare word "coin", which also matches crypto talk).
PLATFORMS = [
    ("Groww", "DIY platform", re.compile(r'\bgroww\b', re.I)),
    ("Zerodha / Coin", "DIY platform", re.compile(r'\bzerodha\b', re.I)),
    ("INDmoney", "DIY platform", re.compile(r'\bind\s?money\b', re.I)),
    ("MF Central", "DIY platform", re.compile(r'\bmf\s*central\b|\bmfcentral\b', re.I)),
    ("Kuvera", "DIY platform", re.compile(r'\bkuvera\b', re.I)),
    ("ET Money", "DIY platform", re.compile(r'\bet\s*money\b', re.I)),
    ("Paytm Money", "DIY platform", re.compile(r'\bpaytm\s*money\b', re.I)),
    ("Dezerv", "Advisory / wealth peer", re.compile(r'\bdezerv\b', re.I)),
    ("Scripbox", "Advisory / wealth peer", re.compile(r'\bscripbox\b', re.I)),
    ("PowerUp Money", "Advisory / wealth peer", re.compile(r'\bpower\s?up\s*money\b|\bpowerup\b', re.I)),
    ("Fisdom", "Advisory / wealth peer", re.compile(r'\bfisdom\b', re.I)),
    ("1 Finance", "Advisory / wealth peer", re.compile(r'\b1\s?finance\b|\bone\s?finance\b', re.I)),
    ("Wealthy (app)", "Advisory / wealth peer", re.compile(r'\bwealthy\.in\b|\bwealthy\s+(?:app|partner|platform)\b', re.I)),
    ("NJ Wealth", "Traditional distributor", re.compile(r'\bnj\s*wealth\b|\bnj\s*india\b', re.I)),
    ("Bekifaayati", "Zomint founder's content brand", re.compile(r'be[\s.-]*kifa?a?yati|kifa?a?yat', re.I)),
    ("Zomint", "Zomint", re.compile(r'zo[\s.-]*mint(?:\.(?:com|in))?', re.I)),
]

COMMENTS_PATH = os.path.join(BASE_DIR, "data", "raw_reddit_comments.json")


def wilson_ci(k, n, z=1.96):
    """95% Wilson score interval for a proportion, returned in percentage points."""
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (round(max(0.0, centre - half) * 100, 1), round(min(1.0, centre + half) * 100, 1))


def two_prop_test(k1, n1, k2, n2):
    """Two-sided pooled two-proportion z-test. Returns (diff_pp, z, p)."""
    if n1 == 0 or n2 == 0:
        return (0.0, 0.0, 1.0)
    p1, p2 = k1 / n1, k2 / n2
    pp = (k1 + k2) / (n1 + n2)
    se = math.sqrt(pp * (1 - pp) * (1 / n1 + 1 / n2))
    if se == 0:
        return (round((p1 - p2) * 100, 1), 0.0, 1.0)
    z = (p1 - p2) / se
    p = math.erfc(abs(z) / math.sqrt(2))
    return (round((p1 - p2) * 100, 1), round(z, 2), round(p, 3))


def clean_excerpt(text: str, max_len: int = 340) -> str:
    # Strip markdown image URLs, zero-width spaces, excess whitespace
    t = re.sub(r'https?://\S+', '', text or '')
    t = t.replace("&#x200B;", " ").replace("\\*", "*").replace("\\-", "-")
    t = re.sub(r'\s+', ' ', t).strip()
    if len(t) > max_len:
        t = t[:max_len].rsplit(" ", 1)[0] + "…"
    return t


def median_val(vals):
    if not vals:
        return None
    s = sorted(vals)
    n = len(s)
    return s[n // 2] if n % 2 == 1 else round((s[n // 2 - 1] + s[n // 2]) / 2, 1)


def pct(num, den):
    return round((num / den) * 100, 1) if den else 0.0


def build_cohort_stats(arr):
    n = len(arr)
    if n == 0:
        return {}
    fcs = [x["fund_count"] for x in arr]
    sips = [x["sip"] for x in arr if x["sip"]]
    corps = [x["corpus"] for x in arr if x["corpus"]]

    # Fund count distribution buckets
    fc_buckets = {
        "2-3 funds": sum(2 <= x["fund_count"] <= 3 for x in arr),
        "4-5 funds": sum(4 <= x["fund_count"] <= 5 for x in arr),
        "6-7 funds": sum(6 <= x["fund_count"] <= 7 for x in arr),
        "8+ funds": sum(x["fund_count"] >= 8 for x in arr),
    }

    flags = {
        "ge_5_funds": sum(x["fund_count"] >= 5 for x in arr),
        "ge_6_funds": sum(x["fund_count"] >= 6 for x in arr),
        "same_bucket_overlap": sum(x["has_same_bucket_overlap"] for x in arr),
        "large_plus_flexi": sum(x["has_large_flexi_combo"] for x in arr),
        "any_structural_overlap": sum(x["has_same_bucket_overlap"] or x["has_large_flexi_combo"] for x in arr),
        "mid_small_heavy": sum(x["mid_small_heavy"] for x in arr),
        "no_global": sum(x["no_global"] for x in arr),
        "no_gold_silver": sum(x["no_gold_silver"] for x in arr),
        "no_debt_hybrid": sum(x["no_debt_hybrid"] for x in arr),
        "pure_equity": sum(x["pure_equity"] for x in arr),
        "holds_ppfas": sum(any(f["name"] == "Parag Parikh Flexi Cap" for f in x["funds"]) for x in arr),
        "no_global_even_excl_ppfas": sum(x["no_global"] and not any(f["name"] == "Parag Parikh Flexi Cap" for f in x["funds"]) for x in arr),
        "mentions_agent_or_regular": sum(x["mentions_agent_regular"] for x in arr),
    }

    # Redundant bucket breakdown (which equity bucket has 2+ funds)
    rb_counts = Counter()
    for x in arr:
        for b in x["redundant_buckets"]:
            rb_counts[b] += 1

    return {
        "n": n,
        "avg_funds": round(sum(fcs) / n, 2),
        "median_funds": median_val(fcs),
        "max_funds": max(fcs),
        "fund_count_buckets": [
            {"label": k, "count": v, "pct": pct(v, n)} for k, v in fc_buckets.items()
        ],
        "flags": {
            k: {"count": v, "n": n, "pct": pct(v, n), "ci95": wilson_ci(v, n)}
            for k, v in flags.items()
        },
        "redundant_buckets": [
            {"bucket": k, "label": CATEGORY_META[k]["label"], "count": v, "pct": pct(v, n)}
            for k, v in rb_counts.most_common()
        ],
        "sip_stats": {
            "count": len(sips),
            "min": min(sips) if sips else None,
            "median": median_val(sips),
            "max": max(sips) if sips else None,
        },
        "corpus_stats": {
            "count": len(corps),
            "min": min(corps) if corps else None,
            "median": median_val(corps),
            "max": max(corps) if corps else None,
        },
    }


def main():
    raw = json.load(open(RAW_PATH, encoding="utf-8"))
    mfapi = json.load(open(MFAPI_PATH, encoding="utf-8"))
    mf_by_canon = mfapi.get("funds", {})

    raw_posts = raw["posts"]
    non_removed = [
        p for p in raw_posts
        if (p.get("selftext") or "").strip() not in ("", "[removed]", "[deleted]")
    ]

    raw_indian_posts = []
    for p in non_removed:
        txt = (p.get("title") or "") + "\n" + (p.get("selftext") or "")
        if US_ONLY_RE.search(txt) and not INDIA_STRONG_RE.search(txt):
            continue
        raw_indian_posts.append(p)

    # Deduplicate double-posted threads (same title+opening body, OR identical body >=100 chars)
    indian_posts = []
    seen_tb_keys = set()
    seen_body_keys = set()
    duplicates_removed = 0
    for p in raw_indian_posts:
        t_norm = re.sub(r'\s+', ' ', (p.get("title") or "").strip().lower())
        b_full = re.sub(r'\s+', ' ', (p.get("selftext") or "").strip().lower())
        tb_key = (t_norm, b_full[:80])
        b_key = b_full[:200] if len(b_full) >= 100 else None
        if tb_key in seen_tb_keys or (b_key and b_key in seen_body_keys):
            duplicates_removed += 1
            continue
        seen_tb_keys.add(tb_key)
        if b_key:
            seen_body_keys.add(b_key)
        indian_posts.append(p)

    # Window exact dates from retrieved Indian corpus
    ts_list = [p["created_utc"] for p in indian_posts]
    win_start = datetime.datetime.fromtimestamp(min(ts_list), datetime.timezone.utc).strftime("%Y-%m-%d")
    win_end = datetime.datetime.fromtimestamp(max(ts_list), datetime.timezone.utc).strftime("%Y-%m-%d")

    # 1. Full Indian corpus metrics: Triggers, Platforms, Regular/Advisor ledger
    trigger_counts_all = Counter()
    platform_counts = Counter()
    advisor_ledger = []
    seen_advisor_titles = set()

    for p in indian_posts:
        title = p.get("title") or ""
        body = p.get("selftext") or ""
        txt = title + "\n" + body
        dt = datetime.datetime.fromtimestamp(p["created_utc"], datetime.timezone.utc).strftime("%Y-%m-%d")

        matched_triggers = []
        for tid, _, _, rx in TRIGGERS:
            if rx.search(txt):
                trigger_counts_all[tid] += 1
                matched_triggers.append(tid)

        for pname, _grp, prx in PLATFORMS:
            if prx.search(txt):
                platform_counts[pname] += 1

        if "agent_regular_advisor" in matched_triggers:
            # Deduplicate identical double-posts by same title
            norm_t = title.strip().lower()
            if norm_t in seen_advisor_titles:
                continue
            seen_advisor_titles.add(norm_t)

            # Classify stance transparently
            if re.search(r'(looking\s+for\s+a\s+financial\s+advisor|recommend.*advisor|vouch.*advisor|need.*advisor|wealth\s+advisor\s+has\s+recommended)', txt, re.I):
                stance = "Seeking / Using Advisor"
            elif re.search(r'(switch(?:ing)?\s+to\s+direct|stop\s+regular|discontinue\s+agent|regret|fee\s*drag|50\s+mutual\s+funds|17\s+existing|don\'?t\s+really\s+trust\s+agents|nj\s*wealth)', txt, re.I):
                stance = "Leaving / Questioning Traditional MFD"
            else:
                stance = "Regular vs. Direct / Advisor Discussion"

            sip_v, corp_v = extract_money(title, body)
            advisor_ledger.append({
                "id": p["id"],
                "date": dt,
                "title": title,
                "stance": stance,
                "sip": sip_v,
                "corpus": corp_v,
                "excerpt": clean_excerpt(body, 360),
                "url": f"https://www.reddit.com{p.get('permalink') or '/r/mutualfunds/comments/' + p['id'] + '/'}",
            })

    # 2. Structured Portfolios (>=2 named funds)
    portfolios = []
    fund_counter_all = Counter()
    fund_counter_icp = Counter()
    pair_counter = Counter()
    same_cat_pair_counter = Counter()
    cat_presence_all = Counter()
    cat_presence_icp = Counter()
    trigger_counts_port = Counter()
    trigger_counts_icp = Counter()

    PERSONAL_PORTFOLIO_RE = re.compile(
        r'\b(my\s+(?:portfolio|sip|sips|mf|mutual\s*funds?|current|existing|allocation|investments?|holdings?|funds?)|'
        r'review\s+my|currently\s+investing|planning\s+to\s+(?:invest|start)|want\s+to\s+(?:invest|start)|'
        r'investing\s+(?:₹|rs|inr|\d)|monthly\s+sip|total\s+sip|lump[\s-]*sum|my\s+age|i\s+am\s+\d{2}|i\'m\s+\d{2}|'
        r'risk\s+appetite|investment\s+horizon|time\s+horizon)\b',
        re.I,
    )
    NON_PORTFOLIO_TITLE_RE = re.compile(
        r'(performance\s+tables|if\s+you\s+started\s+investing|review\s+the\s+reviews|instant\s+redemption|'
        r'nism\s+series|top\s+\d+\s+funds\s+in|best\s+mutual\s+funds\s+for\s+202)',
        re.I,
    )

    for p in indian_posts:
        title = p.get("title") or ""
        body = p.get("selftext") or ""
        txt = title + "\n" + body
        flair = (p.get("link_flair_text") or "").lower() or "general"
        if NON_PORTFOLIO_TITLE_RE.search(title):
            continue
        funds = extract_funds(txt)
        if len(funds) < 2:
            continue
        if flair not in ("portfolio review", "feedback") and not PERSONAL_PORTFOLIO_RE.search(txt):
            continue

        dt = datetime.datetime.fromtimestamp(p["created_utc"], datetime.timezone.utc).strftime("%Y-%m-%d")
        sip, corpus = extract_money(title, body)
        is_icp = bool((sip and sip >= 25_000) or (corpus and corpus >= 500_000))

        cats = Counter(f["category"] for f in funds)
        eq_buckets = ["large_index", "flexi_multi", "mid_cap", "small_cap", "sectoral_thematic"]
        redundant_buckets = [b for b in eq_buckets if cats[b] >= 2]
        has_same_bucket_overlap = len(redundant_buckets) > 0
        has_large_flexi_combo = cats["large_index"] >= 1 and cats["flexi_multi"] >= 1
        high_risk_count = cats["mid_cap"] + cats["small_cap"] + cats["sectoral_thematic"]
        mid_small_heavy = (high_risk_count / len(funds)) >= 0.50
        no_global = cats["global"] == 0
        no_gold_silver = cats["gold_silver"] == 0
        no_debt_hybrid = cats["debt_hybrid"] == 0
        pure_equity = no_debt_hybrid and no_gold_silver

        p_triggers = [tid for tid, _, _, rx in TRIGGERS if rx.search(txt)]
        for tid in p_triggers:
            trigger_counts_port[tid] += 1
            if is_icp:
                trigger_counts_icp[tid] += 1

        rec = {
            "id": p["id"],
            "date": dt,
            "title": title,
            "flair": (p.get("link_flair_text") or "").lower() or "general",
            "score": int(p.get("score") or 0),
            "num_comments": int(p.get("num_comments") or 0),
            "sip": sip,
            "corpus": corpus,
            "is_icp": is_icp,
            "funds": funds,
            "fund_count": len(funds),
            "cats": dict(cats),
            "redundant_buckets": redundant_buckets,
            "has_same_bucket_overlap": has_same_bucket_overlap,
            "has_large_flexi_combo": has_large_flexi_combo,
            "mid_small_heavy": mid_small_heavy,
            "no_global": no_global,
            "no_gold_silver": no_gold_silver,
            "no_debt_hybrid": no_debt_hybrid,
            "pure_equity": pure_equity,
            "triggers": p_triggers,
            "mentions_agent_regular": "agent_regular_advisor" in p_triggers,
            "excerpt": clean_excerpt(body, 320),
            "url": f"https://www.reddit.com{p.get('permalink') or '/r/mutualfunds/comments/' + p['id'] + '/'}",
        }
        portfolios.append(rec)

        for cat_key in cats:
            cat_presence_all[cat_key] += 1
            if is_icp:
                cat_presence_icp[cat_key] += 1

        for f in funds:
            fund_counter_all[f["name"]] += 1
            if is_icp:
                fund_counter_icp[f["name"]] += 1

        # Pairs (excluding generic fallback labels for named pairs table)
        named_funds = sorted(
            [f for f in funds if not f["name"].startswith("Generic ")],
            key=lambda x: x["name"],
        )
        for i in range(len(named_funds)):
            for j in range(i + 1, len(named_funds)):
                a, b = named_funds[i], named_funds[j]
                pair_counter[(a["name"], b["name"], a["category"], b["category"])] += 1
                if a["category"] == b["category"] and a["category"] in eq_buckets:
                    same_cat_pair_counter[(a["name"], b["name"], a["category"])] += 1

    icp_portfolios = [x for x in portfolios if x["is_icp"]]
    n_all = len(portfolios)
    n_icp = len(icp_portfolios)

    # Enrich Top 22 named funds with live AMFI/MFAPI data
    top_funds = []
    # Map canonical -> category
    canon_cat_map = {}
    for x in portfolios:
        for f in x["funds"]:
            canon_cat_map[f["name"]] = (f["category"], f["amc"])

    for fname, cnt in fund_counter_all.most_common(35):
        if fname.startswith("Generic "):
            continue
        if len(top_funds) >= 20:
            break
        cat, amc = canon_cat_map[fname]
        icp_cnt = fund_counter_icp[fname]
        bm = mf_by_canon.get(fname)
        d_m = bm["direct"] if bm else None
        r_m = bm["regular"] if bm else None
        top_funds.append({
            "name": fname,
            "amc": amc,
            "category": cat,
            "category_label": CATEGORY_META[cat]["short"],
            "count_all": cnt,
            "pct_all": pct(cnt, n_all),
            "count_icp": icp_cnt,
            "pct_icp": pct(icp_cnt, n_icp),
            "mfapi": {
                "direct_code": d_m["scheme_code"],
                "regular_code": r_m["scheme_code"],
                "latest_date": d_m["latest_date"],
                "ret_1y_direct": d_m["ret_1y"],
                "cagr_3y_direct": d_m["cagr_3y"],
                "cagr_3y_regular": r_m["cagr_3y"],
                "max_dd_3y": d_m["max_dd_3y"],
                "spread_pct": bm["direct_vs_regular_spread_pct"],
            } if (d_m and r_m) else None,
        })

    # Top co-held pairs & top same-bucket redundant pairs
    top_pairs = [
        {
            "fund_a": a,
            "fund_b": b,
            "cat_a": ca,
            "cat_b": cb,
            "same_bucket": (ca == cb),
            "large_flexi_overlap": ({ca, cb} == {"large_index", "flexi_multi"}),
            "count": c,
            "pct_all": pct(c, n_all),
        }
        for (a, b, ca, cb), c in pair_counter.most_common(12)
    ]

    redundant_pairs = [
        {
            "fund_a": a,
            "fund_b": b,
            "category": cat,
            "category_label": CATEGORY_META[cat]["short"],
            "count": c,
            "pct_all": pct(c, n_all),
        }
        for (a, b, cat), c in same_cat_pair_counter.most_common(10)
    ]

    # Category penetration (All vs ICP)
    category_penetration = []
    for cat_key, meta in CATEGORY_META.items():
        category_penetration.append({
            "key": cat_key,
            "label": meta["label"],
            "short": meta["short"],
            "color": meta["color"],
            "count_all": cat_presence_all[cat_key],
            "pct_all": pct(cat_presence_all[cat_key], n_all),
            "count_icp": cat_presence_icp[cat_key],
            "pct_icp": pct(cat_presence_icp[cat_key], n_icp),
        })

    # Trigger themes table
    trigger_summary = []
    for tid, label, desc, _ in TRIGGERS:
        trigger_summary.append({
            "id": tid,
            "label": label,
            "description": desc,
            "all_posts_count": trigger_counts_all[tid],
            "all_posts_pct": pct(trigger_counts_all[tid], len(indian_posts)),
            "portfolios_count": trigger_counts_port[tid],
            "portfolios_pct": pct(trigger_counts_port[tid], n_all),
            "icp_count": trigger_counts_icp[tid],
            "icp_pct": pct(trigger_counts_icp[tid], n_icp),
        })
    trigger_summary.sort(key=lambda x: x["portfolios_count"], reverse=True)

    # Brand mentions: post bodies (913 Indian threads) AND all comments in the same window
    comments_raw = json.load(open(COMMENTS_PATH, encoding="utf-8"))["comments"]
    comments = [
        c for c in comments_raw
        if (c.get("author") or "") not in ("AutoModerator", "[deleted]")
        and (c.get("body") or "").strip() not in ("", "[removed]", "[deleted]")
    ]
    comment_threads = {c["link_id"] for c in comments if c.get("link_id")}
    post_text_by_id = {p["id"]: (p.get("title") or "") + "\n" + (p.get("selftext") or "") for p in indian_posts}

    platform_mentions = []
    for pname, group, prx in PLATFORMS:
        post_hits = [pid for pid, t in post_text_by_id.items() if prx.search(t)]
        com_hits = [c for c in comments if prx.search(c["body"])]
        threads = set(post_hits) | {c["link_id"].replace("t3_", "") for c in com_hits if c.get("link_id")}
        examples = []
        for c in com_hits[:3]:
            m = prx.search(c["body"])
            s = max(0, m.start() - 90)
            examples.append({
                "date": datetime.datetime.fromtimestamp(c["created_utc"], datetime.timezone.utc).strftime("%Y-%m-%d"),
                "snippet": clean_excerpt(c["body"][s:s + 260], 240),
                "url": f"https://www.reddit.com/r/mutualfunds/comments/{(c.get('link_id') or '').replace('t3_', '')}/_/{c['id']}/",
            })
        platform_mentions.append({
            "name": pname,
            "group": group,
            "posts": len(post_hits),
            "comments": len(com_hits),
            "total": len(post_hits) + len(com_hits),
            "threads": len(threads),
            "examples": examples,
        })
    platform_mentions.sort(key=lambda x: x["total"], reverse=True)

    # ICP vs rest-of-sample significance for every structural flag
    rest_portfolios = [x for x in portfolios if not x["is_icp"]]

    # Full mfapi catalog for the interactive Compare & Sensitivity widget
    widget_funds = []
    for canon, bm in mf_by_canon.items():
        d_m, r_m = bm.get("direct"), bm.get("regular")
        if not (d_m and r_m):
            continue
        widget_funds.append({
            "name": canon,
            "category": bm["category"],
            "category_label": CATEGORY_META[bm["category"]]["short"],
            "held_count": fund_counter_all.get(canon, 0),
            "held_pct": pct(fund_counter_all.get(canon, 0), n_all),
            "direct_code": d_m["scheme_code"],
            "regular_code": r_m["scheme_code"],
            "ret_1y": d_m["ret_1y"],
            "cagr_3y_direct": d_m["cagr_3y"],
            "cagr_3y_regular": r_m["cagr_3y"],
            "max_dd_3y": d_m["max_dd_3y"],
            "spread_pct": bm["direct_vs_regular_spread_pct"],
        })
    widget_funds.sort(key=lambda x: (-x["held_count"], x["name"]))

    all_stats = build_cohort_stats(portfolios)
    icp_stats = build_cohort_stats(icp_portfolios)
    rest_stats = build_cohort_stats(rest_portfolios)
    for k, v in icp_stats["flags"].items():
        r = rest_stats["flags"][k]
        diff, z, p = two_prop_test(v["count"], v["n"], r["count"], r["n"])
        v["vs_rest"] = {
            "rest_count": r["count"], "rest_n": r["n"], "rest_pct": r["pct"],
            "diff_pp": diff, "z": z, "p": p, "significant": p < 0.05,
        }

    output = {
        "meta": {
            "generated_at_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "subreddit": "r/mutualfunds",
            "window_start": win_start,
            "window_end": win_end,
            "window_days": (datetime.date.fromisoformat(win_end) - datetime.date.fromisoformat(win_start)).days + 1,
            "raw_posts_pulled": len(raw_posts),
            "removed_or_empty_excluded": len(raw_posts) - len(non_removed),
            "non_indian_excluded": len(non_removed) - len(raw_indian_posts),
            "duplicates_removed": duplicates_removed,
            "indian_corpus_posts": len(indian_posts),
            "structured_portfolios": n_all,
            "icp_portfolios": n_icp,
            "icp_share_pct": pct(n_icp, n_all),
            "icp_definition": "Explicit Monthly SIP ≥ ₹25,000 OR Explicit Current Corpus / Lump Sum ≥ ₹5,00,000 (matching Zomint's published threshold)",
            "mfapi_latest_date": mf_by_canon["Bandhan Small Cap"]["direct"]["latest_date"],
            "mfapi_fund_count": len(widget_funds),
            "raw_comments_pulled": len(comments_raw),
            "comments_analyzed": len(comments),
            "comment_threads": len(comment_threads),
            "rest_portfolios": len(rest_portfolios),
        },
        "cohorts": {
            "all": all_stats,
            "icp": icp_stats,
            "rest": rest_stats,
        },
        "category_penetration": category_penetration,
        "top_funds": top_funds,
        "top_pairs": top_pairs,
        "redundant_pairs": redundant_pairs,
        "triggers": trigger_summary,
        "platforms": platform_mentions,
        "advisor_ledger": advisor_ledger,
        "widget_funds": widget_funds,
        "portfolios": portfolios,
    }

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    # Print full verification summary
    print("=== AUDIT DATA BUILT SUCCESSFULLY ===")
    print(f"Window: {win_start} to {win_end} ({output['meta']['window_days']} days)")
    print(f"Raw: {len(raw_posts)} -> Non-removed: {len(non_removed)} -> Indian corpus: {len(indian_posts)}")
    print(f"Structured portfolios: {n_all} | Zomint ICP: {n_icp} ({pct(n_icp, n_all)}%)")
    print(f"All stats: median_funds={all_stats['median_funds']}, avg={all_stats['avg_funds']}, >=6={all_stats['flags']['ge_6_funds']}, same_bucket={all_stats['flags']['same_bucket_overlap']}, large+flexi={all_stats['flags']['large_plus_flexi']}, mid_small={all_stats['flags']['mid_small_heavy']}, no_global={all_stats['flags']['no_global']}, no_gold={all_stats['flags']['no_gold_silver']}, pure_eq={all_stats['flags']['pure_equity']}")
    print(f"ICP stats: median_funds={icp_stats['median_funds']}, avg={icp_stats['avg_funds']}, >=6={icp_stats['flags']['ge_6_funds']}, same_bucket={icp_stats['flags']['same_bucket_overlap']}, large+flexi={icp_stats['flags']['large_plus_flexi']}, mid_small={icp_stats['flags']['mid_small_heavy']}, no_global={icp_stats['flags']['no_global']}, no_gold={icp_stats['flags']['no_gold_silver']}, pure_eq={icp_stats['flags']['pure_equity']}")
    print(f"ICP SIP median: {icp_stats['sip_stats']} | ICP Corpus median: {icp_stats['corpus_stats']}")
    print(f"Advisor/Regular ledger count: {len(advisor_ledger)}")
    print(f"\nComments: raw {len(comments_raw)} -> analyzed {len(comments)} across {len(comment_threads)} threads")
    print("--- BRAND MENTIONS (posts | comments | total | distinct threads) ---")
    for b in platform_mentions:
        print(f"  {b['name']:16s} [{b['group']:30s}] {b['posts']:4d} | {b['comments']:5d} | {b['total']:5d} | {b['threads']:4d}")
    print("--- ICP vs REST (two-proportion z-test) ---")
    for k, v in icp_stats["flags"].items():
        vr = v["vs_rest"]
        print(f"  {k:28s} ICP {v['pct']:5.1f}% [{v['ci95'][0]}-{v['ci95'][1]}] n={v['n']} | rest {vr['rest_pct']:5.1f}% n={vr['rest_n']} | diff {vr['diff_pp']:+5.1f}pp p={vr['p']} {'SIG' if vr['significant'] else ''}")
    print("\n--- TOP 10 SAME-BUCKET REDUNDANT PAIRS ---")
    for r in redundant_pairs[:10]:
        print(f"  {r['count']:3d} ({r['pct_all']:4.1f}%) [{r['category_label']}] {r['fund_a']} + {r['fund_b']}")
    print("\n--- VERIFY ALL ICP EXTRACTED AMOUNTS (first 25) ---")
    for x in icp_portfolios[:25]:
        print(f"  [{x['id']}] {x['date']} | SIP={x['sip']} | Corpus={x['corpus']} | Funds={x['fund_count']} | {x['title'][:65]}")


if __name__ == "__main__":
    main()
