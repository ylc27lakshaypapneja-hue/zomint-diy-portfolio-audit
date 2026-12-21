/* 242 Self-Reported Indian DIY Portfolios — Client Renderer for Zomint Audit */

const state = {
  data: null,
  cohort: "icp", // Default to Zomint ICP (n=55) with 1-click toggle to All (242)
  fundSort: "count_all",
  advisorStance: "all",
  evFilters: {
    query: "",
    cohort: "all",
    flag: "all",
    trigger: "all",
    fund: "all",
  },
  evLimit: 30,
  widget: {
    sip: 50000,
    years: 10,
    mistake: "drag_15",
    selected: new Set(),
  },
  charts: {
    gaps: null,
    platforms: null,
  },
};

const WIDGET_PRESETS = {
  cluttered_icp: {
    sip: 50000,
    funds: [
      "Parag Parikh Flexi Cap",
      "HDFC Flexi Cap",
      "UTI Nifty 50 Index",
      "Bandhan Small Cap",
      "Nippon India Small Cap",
      "Motilal Oswal Midcap",
    ],
  },
  smallcap_chaser: {
    sip: 100000,
    funds: [
      "Bandhan Small Cap",
      "Invesco India Smallcap",
      "Invesco India Midcap",
      "Motilal Oswal Midcap",
      "Quant Small Cap",
    ],
  },
  family_six: {
    sip: 45000,
    funds: [
      "Parag Parikh Flexi Cap",
      "UTI Nifty 50 Index",
      "HDFC Mid-Cap Opportunities",
      "Nippon India Small Cap",
      "ICICI Prudential Bluechip / Large Cap",
      "SBI Contra Fund",
    ],
  },
  balanced_zomint: {
    sip: 50000,
    funds: [
      "Parag Parikh Flexi Cap",
      "HDFC Mid-Cap Opportunities",
      "Motilal Oswal Nasdaq 100",
      "SBI Gold Fund / ETF",
      "ICICI Prudential Multi-Asset",
    ],
  },
};

const CAT_LABELS = {
  large_index: "Large / Index",
  flexi_multi: "Flexi / Multi",
  mid_cap: "Mid Cap",
  small_cap: "Small Cap",
  sectoral_thematic: "Thematic",
  global: "Global",
  gold_silver: "Gold / Silver",
  debt_hybrid: "Debt / Hybrid",
};

function esc(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function fmtNum(n) {
  return Number(n || 0).toLocaleString("en-IN");
}

function fmtINRCompact(n) {
  if (n == null) return "—";
  const v = Number(n);
  if (v >= 10000000) return `₹${(v / 10000000).toFixed(2)} Cr`;
  if (v >= 100000) return `₹${(v / 100000).toFixed(v % 100000 === 0 ? 0 : 1)}L`;
  if (v >= 1000) return `₹${(v / 1000).toFixed(v % 1000 === 0 ? 0 : 1)}K`;
  return `₹${fmtNum(v)}`;
}

function fmtDate(iso) {
  if (!iso) return "—";
  const [y, m, d] = iso.split("-");
  const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  return `${months[Number(m) - 1] || m} ${Number(d)}, ${y}`;
}

function showToast(msg) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.classList.remove("hidden");
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => el.classList.add("hidden"), 2600);
}

/* =========================================================================
   HEADER & FUNNEL STRIP
   ========================================================================= */
function renderHeader(data) {
  const m = data.meta;
  const all = data.cohorts.all;
  const icp = data.cohorts.icp;

  document.getElementById("window-dates").textContent =
    `${fmtDate(m.window_start)} – ${fmtDate(m.window_end)}`;
  document.getElementById("window-summary").textContent =
    `${fmtNum(m.indian_corpus_posts)} posts + ${fmtNum(m.comments_analyzed)} comments · ${fmtNum(m.structured_portfolios)} self-reported portfolios`;
  document.getElementById("window-mfapi").textContent =
    `${m.mfapi_fund_count} AMFI Direct/Reg pairs · NAVs to ${fmtDate(m.mfapi_latest_date)}`;
  document.getElementById("nav-evidence-count").textContent = fmtNum(m.structured_portfolios);

  const strip = document.getElementById("sample-strip");
  strip.innerHTML = `
    <div class="sample-card">
      <div class="sample-card-head">
        <span class="sample-title">1. Full r/mutualfunds Corpus</span>
        <span class="sample-badge">${m.window_days} days</span>
      </div>
      <div class="sample-big">${fmtNum(m.indian_corpus_posts)} posts + ${fmtNum(m.comments_analyzed)} comments</div>
      <div class="sample-desc">
        From <code>${fmtNum(m.raw_posts_pulled)}</code> raw posts &amp; <code>${fmtNum(m.raw_comments_pulled)}</code> raw comments via Arctic Shift (excluded <code>${fmtNum(m.removed_or_empty_excluded)}</code> removed/empty posts, <code>${m.non_indian_excluded}</code> US-only, <code>${m.duplicates_removed}</code> double-posts, plus AutoModerator/deleted comments).
      </div>
    </div>
    <div class="sample-card card-port">
      <div class="sample-card-head">
        <span class="sample-title">2. Self-Reported DIY Portfolios</span>
        <span class="sample-badge">26.5% of 913 posts</span>
      </div>
      <div class="sample-big">${fmtNum(m.structured_portfolios)} of ${fmtNum(m.indian_corpus_posts)} posts</div>
      <div class="sample-desc">
        Only 26.5% of Indian posts listed ≥ 2 named funds (the other 73.5% are questions/discussions). Median <strong>4</strong> funds in both cohorts (mean <strong>${all.avg_funds}</strong>). Median stated SIP: <strong>${fmtINRCompact(all.sip_stats.median)}/mo</strong> (n=${all.sip_stats.count}).
      </div>
    </div>
    <div class="sample-card card-icp">
      <div class="sample-card-head">
        <span class="sample-title">3. Zomint Threshold Cohort</span>
        <span class="sample-badge">n = ${m.icp_portfolios} (${m.icp_share_pct}%)</span>
      </div>
      <div class="sample-big">${fmtNum(m.icp_portfolios)} vs. ${fmtNum(m.rest_portfolios)} below</div>
      <div class="sample-desc">
        Stated <code>SIP ≥ ₹25K/mo</code> (n=${icp.sip_stats.count}, median <strong>${fmtINRCompact(icp.sip_stats.median)}/mo</strong>) or <code>Corpus ≥ ₹5L</code> (n=${icp.corpus_stats.count}, median <strong>${fmtINRCompact(icp.corpus_stats.median)}</strong>). Small base: ~±13 pp 95% error bar.
      </div>
    </div>
  `;
}

/* =========================================================================
   SECTION 1: ZOMINT 3-PILLAR GAPS
   ========================================================================= */
function fmtCI(flag) {
  return flag?.ci95 ? `95% CI: ${flag.ci95[0]}–${flag.ci95[1]}%` : "";
}

function sigBadge(icpFlag) {
  const vr = icpFlag?.vs_rest;
  if (!vr) return "";
  const sign = vr.diff_pp >= 0 ? "+" : "";
  if (vr.significant) {
    return `<span class="kpi-delta">★ ${sign}${vr.diff_pp} pp vs. rest (p=${vr.p})</span>`;
  }
  return `<span class="kpi-delta delta-neutral">${sign}${vr.diff_pp} pp vs. rest (n.s., p=${vr.p})</span>`;
}

function renderPillars(data) {
  const all = data.cohorts.all;
  const icp = data.cohorts.icp;
  const rest = data.cohorts.rest;
  const active = state.cohort === "icp" ? icp : all;
  const activeLabel = state.cohort === "icp" ? `Zomint threshold (n=${icp.n})` : `All self-reported (n=${all.n})`;

  const f5 = active.flags.ge_5_funds;
  const fLF = active.flags.large_plus_flexi;
  const fGlob = active.flags.no_global;
  const fGold = active.flags.no_gold_silver;

  document.getElementById("pillar-kpis").innerHTML = `
    <article class="kpi-card kpi-alert">
      <div class="kpi-top">
        <span class="kpi-label">5+ Fund Clutter</span>
        ${sigBadge(icp.flags.ge_5_funds)}
      </div>
      <div class="kpi-value">${f5.pct}%</div>
      <div class="kpi-sub"><strong>${f5.count}/${f5.n}</strong> in ${activeLabel} (${fmtCI(f5)}). At 6+ funds: ${active.flags.ge_6_funds.pct}% (${active.flags.ge_6_funds.count}/${active.n}; ICP vs. rest n.s., p=${icp.flags.ge_6_funds.vs_rest.p}).</div>
      <div class="kpi-pillar-tag">→ Zomint Vertical #1: Portfolio Review</div>
    </article>

    <article class="kpi-card kpi-amber">
      <div class="kpi-top">
        <span class="kpi-label">Large/Index + Flexi Stack</span>
        ${sigBadge(icp.flags.large_plus_flexi)}
      </div>
      <div class="kpi-value">${fLF.pct}%</div>
      <div class="kpi-sub"><strong>${fLF.count}/${fLF.n}</strong> (${fmtCI(fLF)}). Same-bucket redundancy: ${active.flags.same_bucket_overlap.pct}% (${active.flags.same_bucket_overlap.count}/${active.n}, n.s. vs. rest).</div>
      <div class="kpi-pillar-tag">→ Zomint Vertical #1: Portfolio Review</div>
    </article>

    <article class="kpi-card kpi-emerald">
      <div class="kpi-top">
        <span class="kpi-label">0% Dedicated Global</span>
        ${sigBadge(icp.flags.no_global)}
      </div>
      <div class="kpi-value">${fGlob.pct}%</div>
      <div class="kpi-sub"><strong>${fGlob.count}/${fGlob.n}</strong> (${fmtCI(fGlob)}). Equally absent above &amp; below threshold. (${active.flags.holds_ppfas.pct}% hold PPFAS, which embeds ~11–13% foreign equity.)</div>
      <div class="kpi-pillar-tag">→ Zomint Vertical #2: Global Investing</div>
    </article>

    <article class="kpi-card kpi-alert">
      <div class="kpi-top">
        <span class="kpi-label">0% Gold / Silver</span>
        ${sigBadge(icp.flags.no_gold_silver)}
      </div>
      <div class="kpi-value">${fGold.pct}%</div>
      <div class="kpi-sub"><strong>${fGold.count}/${fGold.n}</strong> (${fmtCI(fGold)}). 100% pure equity: ${active.flags.pure_equity.pct}% (${active.flags.pure_equity.count}/${active.n}; ICP vs. rest n.s., p=${icp.flags.pure_equity.vs_rest.p}).</div>
      <div class="kpi-pillar-tag">→ Zomint Vertical #3: Gold &amp; Silver</div>
    </article>
  `;

  // Category penetration table
  document.getElementById("cat-penetration-tbody").innerHTML = data.category_penetration
    .map(
      (c) => `
      <tr>
        <td><span class="cat-badge cat-${esc(c.key)}">${esc(c.short)}</span> <span style="color:var(--text-muted);font-size:12px;">${esc(c.label)}</span></td>
        <td class="num">${c.pct_all.toFixed(1)}% <span style="color:var(--text-soft)">(${c.count_all}/242)</span></td>
        <td class="num col-icp">${c.pct_icp.toFixed(1)}% <span style="opacity:.75">(${c.count_icp}/55)</span></td>
      </tr>
    `
    )
    .join("");

  // Fund count distribution bars for active cohort
  document.getElementById("fc-bars").innerHTML = active.fund_count_buckets
    .map((b) => {
      const cls = b.label.startsWith("8") ? "fc-danger" : b.label.startsWith("6") ? "fc-warn" : "";
      return `
        <div class="fc-row">
          <strong>${esc(b.label)}</strong>
          <div class="fc-track"><div class="fc-fill ${cls}" style="width:${Math.min(100, b.pct)}%"></div></div>
          <span class="fc-val">${b.pct.toFixed(1)}% (${b.count}/${active.n})</span>
        </div>
      `;
    })
    .join("");

  // Quick evidence filter chips
  const quickGaps = [
    { key: "ge_6_funds", label: `6+ Funds (${all.flags.ge_6_funds.count}/242)` },
    { key: "same_bucket_overlap", label: `Same-Bucket Overlap (${all.flags.same_bucket_overlap.count}/242)` },
    { key: "large_plus_flexi", label: `Large + Flexi Stack (${all.flags.large_plus_flexi.count}/242)` },
    { key: "pure_equity", label: `100% Pure Equity (${all.flags.pure_equity.count}/242)` },
    { key: "mid_small_heavy", label: `Mid/Small ≥ 50% (${all.flags.mid_small_heavy.count}/242)` },
  ];
  document.getElementById("gap-quick-filters").innerHTML = quickGaps
    .map(
      (g) => `<button type="button" class="quick-chip" data-gap="${esc(g.key)}">${esc(g.label)} →</button>`
    )
    .join("");

  document.querySelectorAll("#gap-quick-filters .quick-chip").forEach((btn) => {
    btn.addEventListener("click", () => {
      jumpToEvidence({ flag: btn.dataset.gap, cohort: state.cohort });
    });
  });

  // Render Grouped Bar Chart: Zomint Threshold (n=55) vs. Below Threshold (n=187)
  const ctx = document.getElementById("chart-gaps");
  if (state.charts.gaps) state.charts.gaps.destroy();
  const isNarrow = window.innerWidth < 540;
  const gapKeys = [
    "no_global",
    "any_structural_overlap",
    "no_gold_silver",
    "large_plus_flexi",
    "pure_equity",
    "ge_5_funds",
    "same_bucket_overlap",
    "mid_small_heavy",
    "ge_6_funds",
  ];
  const gapLabels = isNarrow
    ? [
        "0% Global Fund",
        "★ Any Overlap",
        "0% Gold / Silver",
        "★ Large + Flexi",
        "100% Pure Equity",
        "★ 5+ Funds",
        "Same-Bucket Dup",
        "Mid/Small ≥ 50%",
        "6+ Funds",
      ]
    : [
        "0% Dedicated Global Fund",
        "★ Any Structural Overlap",
        "0% Gold / Silver Hedge",
        "★ Large/Index + Flexi Stack",
        "100% Pure Equity (No Buffer)",
        "★ 5+ Funds Held",
        "Same-Bucket Redundancy",
        "Mid/Small/Thematic ≥ 50%",
        "6+ Funds Held",
      ];

  state.charts.gaps = new Chart(ctx, {
    type: "bar",
    data: {
      labels: gapLabels,
      datasets: [
        {
          label: `Zomint Threshold (n=${icp.n})`,
          data: gapKeys.map((k) => icp.flags[k].pct),
          backgroundColor: "#064e3b",
          borderRadius: 4,
        },
        {
          label: `Below Threshold (n=${rest.n})`,
          data: gapKeys.map((k) => rest.flags[k].pct),
          backgroundColor: "#94a3b8",
          borderRadius: 4,
        },
      ],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: "top", labels: { font: { family: "Inter", size: 12, weight: "600" } } },
        tooltip: {
          callbacks: {
            label: (c) => {
              const k = gapKeys[c.dataIndex];
              const fl = c.datasetIndex === 0 ? icp.flags[k] : rest.flags[k];
              return `${c.dataset.label}: ${fl.pct}% (${fl.count}/${fl.n}, 95% CI ${fl.ci95[0]}–${fl.ci95[1]}%)`;
            },
          },
        },
      },
      scales: {
        x: {
          max: 100,
          ticks: { callback: (v) => v + "%", font: { family: "JetBrains Mono", size: 11 } },
          grid: { color: "#eef2ef" },
        },
        y: {
          ticks: { font: { family: "Inter", size: isNarrow ? 10.5 : 11.5, weight: "600" }, color: "#0f172a" },
          grid: { display: false },
        },
      },
    },
  });
}

/* =========================================================================
   SECTION 2: TOP FUNDS & REDUNDANT PAIRS
   ========================================================================= */
function renderTopFunds(data) {
  const arr = [...data.top_funds];
  if (state.fundSort === "count_icp") {
    arr.sort((a, b) => b.count_icp - a.count_icp || b.count_all - a.count_all);
  } else if (state.fundSort === "drawdown") {
    arr.sort((a, b) => (a.mfapi?.max_dd_3y ?? 0) - (b.mfapi?.max_dd_3y ?? 0));
  } else if (state.fundSort === "spread") {
    arr.sort((a, b) => (b.mfapi?.spread_pct ?? -1) - (a.mfapi?.spread_pct ?? -1));
  } else {
    arr.sort((a, b) => b.count_all - a.count_all);
  }

  const tbody = document.getElementById("top-funds-tbody");
  tbody.innerHTML = arr
    .map((f) => {
      const m = f.mfapi;
      const r1 = m?.ret_1y_direct;
      const c3 = m?.cagr_3y_direct;
      const dd = m?.max_dd_3y;
      const sp = m?.spread_pct;
      return `
        <tr data-fund="${esc(f.name)}" title="Click to inspect portfolios holding ${esc(f.name)}">
          <td><strong>${esc(f.name)}</strong></td>
          <td><span class="cat-badge cat-${esc(f.category)}">${esc(f.category_label)}</span></td>
          <td class="num"><strong>${f.pct_all.toFixed(1)}%</strong> (${f.count_all})</td>
          <td class="num col-icp">${f.pct_icp.toFixed(1)}% (${f.count_icp})</td>
          <td class="num ${r1 != null ? (r1 >= 0 ? "val-pos" : "val-neg") : ""}">${r1 != null ? (r1 >= 0 ? "+" : "") + r1.toFixed(1) + "%" : "—"}</td>
          <td class="num ${c3 != null ? "val-pos" : ""}">${c3 != null ? "+" + c3.toFixed(1) + "%" : "—"}</td>
          <td class="num ${dd != null && dd <= -20 ? "val-neg" : "val-warn"}">${dd != null ? dd.toFixed(1) + "%" : "—"}</td>
          <td class="num ${sp != null && sp >= 1.1 ? "val-neg" : sp != null && sp <= 0.45 ? "val-pos" : ""}">${sp != null ? sp.toFixed(2) + "%/yr" : "—"}</td>
        </tr>
      `;
    })
    .join("");

  tbody.querySelectorAll("tr").forEach((tr) => {
    tr.addEventListener("click", () => {
      jumpToEvidence({ fund: tr.dataset.fund, cohort: "all", flag: "all", trigger: "all" });
    });
  });

  // Same-bucket redundant pairs table
  const ptbody = document.getElementById("redundant-pairs-tbody");
  ptbody.innerHTML = data.redundant_pairs
    .slice(0, 8)
    .map(
      (p) => `
      <tr data-funda="${esc(p.fund_a)}" data-fundb="${esc(p.fund_b)}" title="Click to search portfolios holding these funds">
        <td><strong>${esc(p.fund_a)}</strong> <span style="color:var(--text-soft)">+</span> <strong>${esc(p.fund_b)}</strong></td>
        <td><span class="cat-badge cat-${esc(p.category)}">${esc(p.category_label)}</span></td>
        <td class="num"><strong>${p.count}</strong> (${p.pct_all.toFixed(1)}%)</td>
      </tr>
    `
    )
    .join("");

  ptbody.querySelectorAll("tr").forEach((tr) => {
    tr.addEventListener("click", () => {
      jumpToEvidence({ fund: tr.dataset.funda, flag: "same_bucket_overlap", cohort: "all" });
    });
  });
}

/* =========================================================================
   SECTION 3: TRIGGERS, PLATFORMS & ADVISOR LEDGER
   ========================================================================= */
function renderTriggersAndLedger(data) {
  const tbody = document.getElementById("triggers-tbody");
  tbody.innerHTML = data.triggers
    .map(
      (t) => `
      <tr data-trigger="${esc(t.id)}" title="Click to filter portfolios by this trigger">
        <td>
          <strong>${esc(t.label)}</strong>
          <div style="font-size:12px;color:var(--text-soft);margin-top:2px;">${esc(t.description)}</div>
        </td>
        <td class="num">${t.all_posts_pct.toFixed(1)}% (${t.all_posts_count})</td>
        <td class="num">${t.portfolios_pct.toFixed(1)}% (${t.portfolios_count})</td>
        <td class="num col-icp">${t.icp_pct.toFixed(1)}% (${t.icp_count})</td>
      </tr>
    `
    )
    .join("");

  tbody.querySelectorAll("tr").forEach((tr) => {
    tr.addEventListener("click", () => {
      jumpToEvidence({ trigger: tr.dataset.trigger, cohort: "all", flag: "all", fund: "all" });
    });
  });

  // Brand mentions stacked chart: Posts (913) + Comments (7,834)
  const ctx = document.getElementById("chart-platforms");
  if (state.charts.platforms) state.charts.platforms.destroy();
  const plats = data.platforms;
  const diyTotal = plats.filter((p) => p.group === "DIY platform").reduce((s, p) => s + p.total, 0);
  const nonDiyTotal = plats.filter((p) => p.group !== "DIY platform").reduce((s, p) => s + p.total, 0);
  const allTotal = plats.reduce((s, p) => s + p.total, 0);

  state.charts.platforms = new Chart(ctx, {
    type: "bar",
    data: {
      labels: plats.map((p) => (p.total === 0 ? `${p.name} (0)` : p.name)),
      datasets: [
        {
          label: `Post bodies (${data.meta.indian_corpus_posts})`,
          data: plats.map((p) => p.posts),
          backgroundColor: "#064e3b",
          borderRadius: 3,
        },
        {
          label: `Comments (${fmtNum(data.meta.comments_analyzed)})`,
          data: plats.map((p) => p.comments),
          backgroundColor: "#34d399",
          borderRadius: 3,
        },
      ],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: "top", labels: { font: { family: "Inter", size: 11.5, weight: "600" } } },
        tooltip: {
          callbacks: {
            afterBody: (items) => {
              const p = plats[items[0].dataIndex];
              return `Total: ${p.total} (${p.posts} posts, ${p.comments} comments) · ${p.threads} distinct threads · ${p.group}`;
            },
          },
        },
      },
      scales: {
        x: { stacked: true, grid: { color: "#eef2ef" }, ticks: { font: { family: "JetBrains Mono", size: 11 } } },
        y: { stacked: true, grid: { display: false }, ticks: { autoSkip: false, font: { family: "Inter", size: 11, weight: "600" } } },
      },
    },
  });

  const takeawayEl = document.getElementById("brand-takeaway");
  if (takeawayEl) {
    takeawayEl.innerHTML = `
      <strong>The category conversation is happening without you (0 mentions of Zomint or Bekifaayati):</strong> Across <code>913</code> post bodies and <code>${fmtNum(data.meta.comments_analyzed)}</code> comments, DIY platforms account for <strong>${diyTotal} of ${allTotal}</strong> brand mentions (<code>Groww: 176</code>, <code>Zerodha/Coin: 92</code>, <code>INDmoney: 87</code>). All non-DIY advisory and distributor brands combined total just <strong>${nonDiyTotal} of ${allTotal} (~${((nonDiyTotal / allTotal) * 100).toFixed(1)}%)</strong> — <code>PowerUp Money: 10</code> (9 in comments), <code>NJ Wealth: 3</code>, <code>Dezerv: 1</code> (0 in comments), <code>Scripbox: 1</code> (1 in comments), and <code>0</code> each for <code>Zomint</code>, <code>Bekifaayati</code>, <code>Fisdom</code>, <code>1 Finance</code> and <code>Wealthy</code>.
    `;
  }

  renderAdvisorLedger(data);
}

function renderAdvisorLedger(data) {
  const rows = data.advisor_ledger.filter(
    (r) => state.advisorStance === "all" || r.stance === state.advisorStance
  );
  const el = document.getElementById("advisor-ledger-list");
  if (!rows.length) {
    el.innerHTML = `<p style="color:var(--text-soft);font-size:13px;">No threads match this filter.</p>`;
    return;
  }
  el.innerHTML = rows
    .map((r) => {
      const sCls = r.stance.startsWith("Leaving")
        ? "stance-leave"
        : r.stance.startsWith("Seeking")
        ? "stance-seek"
        : "stance-debate";
      const moneyBits = [];
      if (r.sip) moneyBits.push(`SIP ${fmtINRCompact(r.sip)}/mo`);
      if (r.corpus) moneyBits.push(`Corpus ${fmtINRCompact(r.corpus)}`);
      return `
        <article class="ledger-card">
          <div class="ledger-top">
            <span class="stance-badge ${sCls}">${esc(r.stance)}</span>
            <span class="ledger-meta">${esc(fmtDate(r.date))}${moneyBits.length ? " · " + esc(moneyBits.join(" · ")) : ""}</span>
          </div>
          <a class="ledger-title" href="${esc(r.url)}" target="_blank" rel="noopener">${esc(r.title)} ↗</a>
          <p class="ledger-quote">“${esc(r.excerpt)}”</p>
        </article>
      `;
    })
    .join("");
}

/* =========================================================================
   SECTION 4: READY-TO-USE SHAVIR / BEKIFAAYATI PLAYBOOK
   ========================================================================= */
function renderPlaybook(data) {
  const all = data.cohorts.all;
  const icp = data.cohorts.icp;
  const rest = data.cohorts.rest;

  const hooks = [
    {
      format: "Bekifaayati YouTube Video (10–12 min)",
      title: `We Audited 242 Self-Reported Indian Portfolios: Median Is 4 Funds — So Why Do ₹25K+ SIP Investors Drift Into the Cluttered Tail?`,
      stat: `Verified (242 of 913 posts): Median is 4 in both cohorts, but lean 2–3 fund portfolios drop 42.2% (n=187) → 25.5% (n=55), 5+ funds rise 33.2% → 49.1% (p=0.031), and Large+Flexi stacking rises 35.8% → 56.4% (p=0.006).`,
      why: `Generic "Top 5 Funds" videos attract college students. Auditing self-reported ₹25K–₹5L/mo portfolios makes Zomint’s exact working-family ICP pause and check their own Groww/Coin app.`,
      cta: `CTA: "Drop your funds into our 30-sec X-Ray or book a free Zomint Portfolio Review — clean up overlap before adding fund #6."`,
    },
    {
      format: "Instagram Reel / LinkedIn Carousel",
      title: `~89% of Audited DIY Portfolios Skipped Dedicated Global Funds — The One Sleeve Up +24% (1Y) and +29% (3Y)`,
      stat: `Verified: ${all.flags.no_global.pct}% (216/242; ICP 48/55 = ${icp.flags.no_global.pct}%) have 0% dedicated Global & ${all.flags.no_gold_silver.pct}% (169/242) have 0% Gold/Silver — while Nasdaq 100 FoF did +24.2% 1Y / +28.8% 3Y and SBI Gold did +25.3% 3Y (−6.2% 1Y pullback) vs. Nifty 50 +0.2% 1Y / +7.2% 3Y.`,
      why: `Directly backs Zomint’s Global Investing and Gold & Silver verticals using full 1Y + 3Y Dec 2026 AMFI NAVs — honest about gold's 1Y dip while showing 3Y resilience.`,
      cta: `CTA: "See how Zomint builds India + Global + Gold portfolios without you tracking 10 schemes."`,
    },
    {
      format: "YouTube Short / Contrarian LinkedIn Post",
      title: `Why Everyone on Groww Suddenly Owns Bandhan Small Cap + Invesco Smallcap (And the −19% to −31% Drawdown Reality)`,
      stat: `Verified: Bandhan Small Cap is #2 most-held (64/242 = 26.4%), Invesco Smallcap +29.3% 1Y (41/242 = 16.9%), 12 portfolios hold BOTH together — with active small-cap 3Y drawdowns ranging −19.4% (Axis) to −30.9% (Tata) & 48.3% (117/242) 100% pure equity.`,
      why: `Calls out live late-2026 recency bias by exact fund name — building instant Bekifaayati credibility with informed DIYers who didn’t notice they were herding.`,
      cta: `CTA: "Don’t wait for a −25% small-cap correction to test your asset mix — get a quarterly-monitored Zomint plan."`,
    },
    {
      format: "High-Trust Trust-Builder Video / Thread",
      title: `Direct vs. Regular Plans: When Paying a 0.65% Trail Actually Makes Sense — And When It Doesn’t`,
      stat: `Verified: Live AMFI Regular–Direct spreads range from 0.12% (UTI Nifty 50) & 0.23% (SBI Gold) to 1.50%–1.61% (active Small Caps); 25 public threads show investors leave 17–50 fund agents, not fair advice.`,
      why: `Addresses Zomint’s #1 elephant in the room head-on. Admitting when DIY Direct wins (disciplined index investors) makes Zomint’s pitch far more credible to families who actually need hand-holding.`,
      cta: `CTA: "We show you every bps of commission upfront — and never dump 17 funds or push NFOs."`,
    },
    {
      format: "Targeted Ad / Lead-Magnet Hook (High-Ticket)",
      title: `Got a ₹10L–₹50L Bonus, Job Switch, or Bloated 11-Fund Portfolio? Stop Asking Strangers on Reddit.`,
      stat: `Verified: 16.5% (40/242) cite Lump-Sum/STP paralysis; 25.5% of ICP (14/55) cite Retirement / Home-Loan / Tax trade-offs (self-reported examples up to ₹77L corpus & ₹5L/mo SIP).`,
      why: `Targets the exact high-intent inflection moments (job switch, windfall, home loan vs. SIP) when a DIYer realizes crowdsourced replies can’t solve their family’s tax + goal math.`,
      cta: `CTA: "Book a 1-on-1 Zomint Wealth Planning Session built around your exact loans, goals, and existing CAS."`,
    },
    {
      format: "0-to-1 Organic Distribution Wedge",
      title: `The Category Conversation Is Happening Without You: 25 Advisor Threads, 55 ICP Portfolios, 0 Mentions of Zomint or Bekifaayati`,
      stat: `Verified (913 posts + 7,834 comments): Groww (176), Zerodha/Coin (92), INDmoney (87) own ~97% of platform chatter. All non-DIY advisory & distributor brands total just 15 of 476 mentions (~3.2%: PowerUp 10, NJ Wealth 3, Dezerv 1, Scripbox 1; Zomint & Bekifaayati = 0).`,
      why: `No advisory brand owns organic word-of-mouth here yet. Publishing a clean quarterly "DIY Portfolio Benchmark" + interactive X-Ray gives Bekifaayati and Redditors a concrete tool to cite.`,
      cta: `CTA: Ship the interactive "Compare Your Portfolio" lead magnet right on zomint.com/audit.`,
    },
  ];

  document.getElementById("hooks-grid").innerHTML = hooks
    .map(
      (h) => `
      <article class="hook-card">
        <span class="hook-format">${esc(h.format)}</span>
        <h4 class="hook-title">${esc(h.title)}</h4>
        <div class="hook-stat">${esc(h.stat)}</div>
        <p class="hook-why">${esc(h.why)}</p>
        <div class="hook-cta">${esc(h.cta)}</div>
      </article>
    `
    )
    .join("");

  const proofs = [
    {
      tag: "Landing Page Proof · Portfolio Review",
      title: "Stop Collecting Overlapping Funds",
      body: `Across 242 self-reported Indian DIY portfolios, <strong>${all.flags.same_bucket_overlap.pct}%</strong> (106/242) held duplicate funds in the same equity bucket — and among the 55 at Zomint’s ₹25K+ SIP / ₹5L+ threshold, <strong>${icp.flags.large_plus_flexi.pct}%</strong> (31/55) stacked Large/Index + Flexi-Cap and <strong>${icp.flags.ge_5_funds.pct}%</strong> (27/55) held 5+ schemes.`,
    },
    {
      tag: "Landing Page Proof · Global + Gold",
      title: "Your Portfolio Isn’t Diversified If It’s 100% Indian Equity",
      body: `<strong>${all.flags.no_global.pct}%</strong> (216/242; ICP 48/55) of self-reported DIY portfolios held zero dedicated Global funds and <strong>${all.flags.pure_equity.pct}%</strong> (117/242; ICP 31/55) held zero Gold, Silver, or Debt buffer — even as Nasdaq 100 FoF led on both horizons (<code>+24.2% 1Y / +28.8% 3Y</code>) and SBI Gold compounded at <code>+25.3% 3Y</code> (despite a <code>−6.2% 1Y</code> pullback) while Nifty 50 sat flat at <code>+0.2% 1Y</code>.`,
    },
    {
      tag: "Sales-Call Objection Handler · Regular vs. Direct",
      title: "The Anti-Agent MFD Standard",
      body: `Redditors leaving traditional MFDs cite <strong>17–50 dumped funds</strong> and zero ongoing review — not transparent fees. Lead every Zomint call with the client’s exact blended AMFI spread (typically <code>0.55–0.75%</code> across core + global + gold) vs. the rupee cost of overlap, tax drag, and −24% small-cap panic exits.`,
    },
  ];

  document.getElementById("proof-grid").innerHTML = proofs
    .map(
      (p) => `
      <article class="proof-card">
        <span class="section-tag">${esc(p.tag)}</span>
        <h4>${esc(p.title)}</h4>
        <p>${p.body}</p>
      </article>
    `
    )
    .join("");
}

function copyExecutiveBrief() {
  const d = state.data;
  if (!d) return;
  const all = d.cohorts.all;
  const icp = d.cohorts.icp;
  const rest = d.cohorts.rest;
  const text = [
    `ZOMINT DIY PORTFOLIO AUDIT — 91-DAY PUBLIC BENCHMARK (Sep 18 – Dec 17, 2026)`,
    `Sample: ${d.meta.indian_corpus_posts} Indian r/mutualfunds posts + ${fmtNum(d.meta.comments_analyzed)} comments -> ${all.n} of ${d.meta.indian_corpus_posts} posts (26.5%) carried a self-reported portfolio -> ${icp.n} at Zomint threshold (SIP >= ₹25K/mo or Corpus >= ₹5L; ~±13 pp 95% error bar) vs. ${rest.n} below.`,
    ``,
    `MEDIAN & TAIL DIVERGENCE (ICP n=55 vs. Below Threshold n=187):`,
    `- Median fund count is 4 in BOTH cohorts (mean 4.76 vs. 4.16). Difference is in the tails:`,
    `- Lean 2-3 funds: 25.5% (14/55) in ICP vs. 42.2% (79/187) below threshold`,
    `- 5+ Funds Held (p < 0.05): ${rest.flags.ge_5_funds.pct}% -> ${icp.flags.ge_5_funds.pct}% (95% CI ${icp.flags.ge_5_funds.ci95[0]}-${icp.flags.ge_5_funds.ci95[1]}%, p=${icp.flags.ge_5_funds.vs_rest.p})`,
    `- 6+ Funds Held (n.s.): ${rest.flags.ge_6_funds.pct}% -> ${icp.flags.ge_6_funds.pct}% (p=${icp.flags.ge_6_funds.vs_rest.p})`,
    `- Large/Index + Flexi-Cap Stack (p < 0.05): ${rest.flags.large_plus_flexi.pct}% -> ${icp.flags.large_plus_flexi.pct}% (95% CI ${icp.flags.large_plus_flexi.ci95[0]}-${icp.flags.large_plus_flexi.ci95[1]}%, p=${icp.flags.large_plus_flexi.vs_rest.p})`,
    `- Any Structural Overlap (p < 0.05): ${rest.flags.any_structural_overlap.pct}% -> ${icp.flags.any_structural_overlap.pct}% (p=${icp.flags.any_structural_overlap.vs_rest.p})`,
    ``,
    `WIDESPREAD GAPS ACROSS BOTH GROUPS (ICP vs. rest not significantly different):`,
    `- 0% Dedicated Global Fund: ${all.flags.no_global.pct}% (216/242) | ICP ${icp.flags.no_global.pct}% (48/55)`,
    `- 0% Gold / Silver Hedge: ${all.flags.no_gold_silver.pct}% (169/242) | ICP ${icp.flags.no_gold_silver.pct}% (36/55)`,
    `- 100% Pure Equity: ${all.flags.pure_equity.pct}% (117/242) | ICP ${icp.flags.pure_equity.pct}% (31/55)`,
    `- Same-Bucket Equity Redundancy: ${all.flags.same_bucket_overlap.pct}% (106/242) | ICP ${icp.flags.same_bucket_overlap.pct}% (25/55)`,
    ``,
    `BRAND MENTIONS (913 POSTS + ${fmtNum(d.meta.comments_analyzed)} COMMENTS):`,
    `- The category conversation is happening without Zomint or Bekifaayati: 25 advisor threads, 55 ICP portfolios, 0 mentions of either brand.`,
    `- DIY platforms dominate: 461 of 476 mentions — Groww (176), Zerodha/Coin (92), INDmoney (87), MF Central (52).`,
    `- All non-DIY advisory & distributor brands combined: just 15 of 476 (~3.2%) — PowerUp Money (10), NJ Wealth (3), Dezerv (1), Scripbox (1); Zomint, Bekifaayati, Fisdom, 1 Finance, Wealthy = 0.`,
  ].join("\n");

  navigator.clipboard.writeText(text).then(
    () => showToast("Executive brief copied — ready to share with Shavir!"),
    () => showToast("Copy failed — select text manually.")
  );
}

/* =========================================================================
   SECTION 5: LIVE COMPARE & SENSITIVITY WIDGET
   ========================================================================= */
function sipFutureValue(monthlySip, annualRatePct, years, pausedMonths = 0) {
  const r = annualRatePct / 100 / 12;
  const totalMonths = years * 12;
  let corpus = 0;
  // Assume pause happens during a drawdown around year 3 (months 25..25+pausedMonths)
  const pauseStart = 24;
  const pauseEnd = 24 + pausedMonths;
  for (let m = 0; m < totalMonths; m++) {
    const contrib = m >= pauseStart && m < pauseEnd ? 0 : monthlySip;
    corpus = (corpus + contrib) * (1 + r);
  }
  return corpus;
}

function initWidget(data) {
  const groups = {};
  for (const f of data.widget_funds) {
    if (!groups[f.category]) groups[f.category] = [];
    groups[f.category].push(f);
  }
  const catOrder = [
    "flexi_multi",
    "large_index",
    "mid_cap",
    "small_cap",
    "global",
    "gold_silver",
    "debt_hybrid",
  ];
  const container = document.getElementById("w-fund-chips");
  container.innerHTML = catOrder
    .filter((c) => groups[c]?.length)
    .map(
      (c) => `
      <div>
        <div class="chip-group-title">${esc(CAT_LABELS[c])}</div>
        <div class="chip-wrap">
          ${groups[c]
            .map(
              (f) => `
            <button type="button" class="fund-chip" data-wfund="${esc(f.name)}">
              ${esc(f.name)}
            </button>
          `
            )
            .join("")}
        </div>
      </div>
    `
    )
    .join("");

  container.querySelectorAll(".fund-chip").forEach((btn) => {
    btn.addEventListener("click", () => {
      const name = btn.dataset.wfund;
      if (state.widget.selected.has(name)) state.widget.selected.delete(name);
      else state.widget.selected.add(name);
      document.querySelectorAll(".preset-btn").forEach((b) => b.classList.remove("active"));
      renderWidgetOutput(data);
    });
  });

  document.querySelectorAll(".preset-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".preset-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      applyPreset(btn.dataset.preset, data);
    });
  });

  const range = document.getElementById("w-sip-range");
  range.addEventListener("input", () => {
    state.widget.sip = Number(range.value);
    document.getElementById("w-sip-display").textContent = `${fmtINRCompact(state.widget.sip)}/mo`;
    renderWidgetOutput(data);
  });

  document.getElementById("w-horizon-select").addEventListener("change", (e) => {
    state.widget.years = Number(e.target.value);
    renderWidgetOutput(data);
  });

  document.getElementById("w-mistake-select").addEventListener("change", (e) => {
    state.widget.mistake = e.target.value;
    renderWidgetOutput(data);
  });

  document.getElementById("w-clear-btn").addEventListener("click", () => {
    state.widget.selected.clear();
    document.querySelectorAll(".preset-btn").forEach((b) => b.classList.remove("active"));
    renderWidgetOutput(data);
  });

  applyPreset("cluttered_icp", data);
}

function applyPreset(key, data) {
  const p = WIDGET_PRESETS[key];
  if (!p) return;
  state.widget.sip = p.sip;
  state.widget.selected = new Set(p.funds);
  document.getElementById("w-sip-range").value = String(p.sip);
  document.getElementById("w-sip-display").textContent = `${fmtINRCompact(p.sip)}/mo`;
  renderWidgetOutput(data);
}

function renderWidgetOutput(data) {
  const byName = Object.fromEntries(data.widget_funds.map((f) => [f.name, f]));
  const chosen = [...state.widget.selected].map((n) => byName[n]).filter(Boolean);

  document.querySelectorAll("#w-fund-chips .fund-chip").forEach((btn) => {
    btn.classList.toggle("selected", state.widget.selected.has(btn.dataset.wfund));
  });
  document.getElementById("w-selected-count").textContent = String(chosen.length);

  const icpBadge = document.getElementById("w-icp-badge");
  if (state.widget.sip >= 25000) {
    icpBadge.textContent = "Zomint ICP Eligible (≥ ₹25K SIP)";
    icpBadge.classList.remove("icp-below");
  } else {
    icpBadge.textContent = "Below ₹25K Zomint SIP Threshold";
    icpBadge.classList.add("icp-below");
  }

  const verdictEl = document.getElementById("w-verdict-title");
  const metricsEl = document.getElementById("w-diag-metrics");
  const flagsEl = document.getElementById("w-diag-flags");
  const sensBarsEl = document.getElementById("w-sens-bars");
  const sensNoteEl = document.getElementById("w-sens-note");

  if (chosen.length < 2) {
    verdictEl.textContent = "Select at least 2 funds to run the portfolio X-Ray";
    metricsEl.innerHTML = "";
    flagsEl.innerHTML = `<div class="diag-flag">Pick funds on the left or click a preset above.</div>`;
    sensBarsEl.innerHTML = "";
    sensNoteEl.textContent = "";
    return;
  }

  // Structural diagnostics (equal-weighted across selected funds)
  const catCounts = {};
  for (const f of chosen) catCounts[f.category] = (catCounts[f.category] || 0) + 1;

  const eqBuckets = ["large_index", "flexi_multi", "mid_cap", "small_cap", "sectoral_thematic"];
  const dupBuckets = eqBuckets.filter((b) => (catCounts[b] || 0) >= 2);
  const hasLargeFlexi = (catCounts.large_index || 0) >= 1 && (catCounts.flexi_multi || 0) >= 1;
  const highRiskShare = ((catCounts.mid_cap || 0) + (catCounts.small_cap || 0)) / chosen.length;
  const noGlobal = !(catCounts.global > 0);
  const noGold = !(catCounts.gold_silver > 0);
  const noDebt = !(catCounts.debt_hybrid > 0);

  const avg3yDirect = chosen.reduce((s, f) => s + f.cagr_3y_direct, 0) / chosen.length;
  const avgDD = chosen.reduce((s, f) => s + f.max_dd_3y, 0) / chosen.length;
  const avgSpread = chosen.reduce((s, f) => s + f.spread_pct, 0) / chosen.length;

  const flags = [];
  if (chosen.length >= 6) {
    flags.push({
      cls: "flag-danger",
      text: `Clutter Alert: ${chosen.length} funds puts you in the top 21.9% (53/242) most-cluttered self-reported portfolios (median: 4 funds).`,
    });
  }
  if (dupBuckets.length) {
    const names = dupBuckets.map((b) => `${CAT_LABELS[b]} (${catCounts[b]}x)`).join(", ");
    flags.push({
      cls: "flag-danger",
      text: `Same-Bucket Redundancy: Multiple active funds inside ${names} — seen in ${data.cohorts.all.flags.same_bucket_overlap.pct}% (106/242) of self-reported portfolios.`,
    });
  }
  if (hasLargeFlexi) {
    flags.push({
      cls: "flag-warn",
      text: `Core Stacking: Large/Index + Flexi-Cap overlap — seen in ${data.cohorts.icp.flags.large_plus_flexi.pct}% (31/55) of portfolios at Zomint's threshold vs. ${data.cohorts.rest.flags.large_plus_flexi.pct}% (67/187) below it.`,
    });
  }
  if (highRiskShare >= 0.5) {
    flags.push({
      cls: "flag-danger",
      text: `Mid/Small-Cap Heavy (${Math.round(highRiskShare * 100)}% of funds): Average 3Y max drawdown of your picks is ${avgDD.toFixed(1)}% — highest behavioral panic zone.`,
    });
  }
  if (noGlobal) {
    flags.push({
      cls: "flag-warn",
      text: `0% Dedicated Global Sleeve: Same gap seen in ${data.cohorts.all.flags.no_global.pct}% (216/242) of self-reported portfolios.`,
    });
  }
  if (noGold && noDebt) {
    flags.push({
      cls: "flag-danger",
      text: `100% Pure Equity (0% Gold/Silver & 0% Debt/Hybrid): Same unprotected structure in ${data.cohorts.all.flags.pure_equity.pct}% (117/242) of self-reported portfolios.`,
    });
  } else if (noGold) {
    flags.push({
      cls: "flag-warn",
      text: `0% Gold / Silver Hedge: Missing in ${data.cohorts.all.flags.no_gold_silver.pct}% (169/242) of self-reported portfolios.`,
    });
  }

  if (flags.length === 0) {
    flags.push({
      cls: "flag-ok",
      text: `Clean Structure: No same-bucket clutter, includes Global + Gold/Hybrid diversification, and sits right inside the 4–5 fund sweet spot.`,
    });
  }

  const issueCount = flags.filter((f) => f.cls !== "flag-ok").length;
  verdictEl.textContent =
    issueCount === 0
      ? "Clean, Diversified Allocation (Zero Structural Gaps Triggered)"
      : `${issueCount} Structural Gap${issueCount > 1 ? "s" : ""} Triggered vs. 242 Self-Reported Portfolios`;

  metricsEl.innerHTML = `
    <div class="diag-metric">
      <div class="diag-m-label">Fund Count</div>
      <div class="diag-m-val">${chosen.length}</div>
      <div class="diag-m-sub">Audited median: 4</div>
    </div>
    <div class="diag-metric">
      <div class="diag-m-label">Eq-Wt 3Y Direct</div>
      <div class="diag-m-val val-pos">+${avg3yDirect.toFixed(1)}%</div>
      <div class="diag-m-sub">Live AMFI NAVs</div>
    </div>
    <div class="diag-metric">
      <div class="diag-m-label">Avg 3Y Max DD</div>
      <div class="diag-m-val ${avgDD <= -20 ? "val-neg" : "val-warn"}">${avgDD.toFixed(1)}%</div>
      <div class="diag-m-sub">Peak-to-trough</div>
    </div>
    <div class="diag-metric">
      <div class="diag-m-label">Exact Reg Spread</div>
      <div class="diag-m-val">${avgSpread.toFixed(2)}%/yr</div>
      <div class="diag-m-sub">Live Direct−Reg</div>
    </div>
  `;

  flagsEl.innerHTML = flags
    .map((f) => `<div class="diag-flag ${f.cls}">${esc(f.text)}</div>`)
    .join("");

  // Illustrative sensitivity calculation (base 12.0% long-run nominal equity/blended reference rate)
  const baseRate = 12.0;
  const sip = state.widget.sip;
  const yrs = state.widget.years;
  const invested = sip * 12 * yrs;

  const fvDirectIdeal = sipFutureValue(sip, baseRate, yrs, 0);
  const fvGuidedRegular = sipFutureValue(sip, baseRate - avgSpread, yrs, 0);

  let fvDiyMistake = fvDirectIdeal;
  let mistakeLabel = "Disciplined DIY Direct (0% drag)";
  let noteText = "";

  if (state.widget.mistake === "drag_15") {
    fvDiyMistake = sipFutureValue(sip, baseRate - 1.5, yrs, 0);
    mistakeLabel = "DIY Direct with 1.5%/yr Overlap / Laggard Drag";
    noteText = `Illustrative ${yrs}Y SIP of ${fmtINRCompact(sip)}/mo (total invested ${fmtINRCompact(invested)}) at 12.0% reference CAGR. Your selected funds’ actual AMFI Regular–Direct spread is ${avgSpread.toFixed(2)}%/yr (costing ${fmtINRCompact(fvDirectIdeal - fvGuidedRegular)}), whereas a 1.5%/yr unmonitored overlap/laggard drag costs ${fmtINRCompact(fvDirectIdeal - fvDiyMistake)}.`;
  } else if (state.widget.mistake === "pause_9m") {
    fvDiyMistake = sipFutureValue(sip, baseRate, yrs, 9);
    mistakeLabel = "DIY Direct — Pausing SIP for 9 Mos During Drawdown";
    noteText = `Illustrative ${yrs}Y SIP of ${fmtINRCompact(sip)}/mo at 12.0% reference CAGR. Stopping SIPs for just 9 months during a −22% drawdown reduces ending wealth by ${fmtINRCompact(fvDirectIdeal - fvDiyMistake)}, compared to ${fmtINRCompact(fvDirectIdeal - fvGuidedRegular)} from your funds’ ${avgSpread.toFixed(2)}%/yr Regular spread.`;
  } else if (state.widget.mistake === "no_global") {
    fvDiyMistake = sipFutureValue(sip, baseRate - 1.2, yrs, 0);
    mistakeLabel = "DIY Direct — 100% Domestic (−1.2%/yr Diversification Drag)";
    noteText = `Illustrative ${yrs}Y SIP showing the opportunity cost of skipping global & gold sleeves (−1.2%/yr portfolio-level drag = ${fmtINRCompact(fvDirectIdeal - fvDiyMistake)}) vs. your selected funds’ actual ${avgSpread.toFixed(2)}%/yr Regular spread (${fmtINRCompact(fvDirectIdeal - fvGuidedRegular)}).`;
  } else {
    fvDiyMistake = fvDirectIdeal;
    mistakeLabel = "Disciplined DIY Direct (Rebalances, Never Panics)";
    noteText = `Honest math: If you already pick clean funds, rebalance quarterly, and never pause during −22% drawdowns, DIY Direct beats Regular by ${fmtINRCompact(fvDirectIdeal - fvGuidedRegular)} over ${yrs} years (exact AMFI spread ${avgSpread.toFixed(2)}%/yr). Zomint’s edge is strictly for families who need behavioral & structural discipline.`;
  }

  const maxV = Math.max(fvDirectIdeal, fvGuidedRegular, fvDiyMistake);
  const rows = [
    { label: "Ideal Disciplined Direct (12.0% ref.)", val: fvDirectIdeal, color: "#0f766e" },
    { label: `Guided Regular (12.0% − ${avgSpread.toFixed(2)}% actual AMFI spread)`, val: fvGuidedRegular, color: "#047857" },
    { label: mistakeLabel, val: fvDiyMistake, color: fvDiyMistake < fvGuidedRegular ? "#b91c1c" : "#1d4ed8" },
  ];

  sensBarsEl.innerHTML = rows
    .map(
      (r) => `
      <div class="sens-bar-row">
        <div class="sens-bar-top">
          <span>${esc(r.label)}</span>
          <strong class="mono">${fmtINRCompact(r.val)}</strong>
        </div>
        <div class="sens-track">
          <div class="sens-fill" style="width:${((r.val / maxV) * 100).toFixed(1)}%;background:${r.color}"></div>
        </div>
      </div>
    `
    )
    .join("");
  sensNoteEl.textContent = noteText;
}

/* =========================================================================
   SECTION 6: VERBATIM EVIDENCE EXPLORER
   ========================================================================= */
function populateEvidenceDropdowns(data) {
  const trigSel = document.getElementById("ev-trigger");
  trigSel.innerHTML =
    `<option value="all">All triggers</option>` +
    data.triggers.map((t) => `<option value="${esc(t.id)}">${esc(t.label)} (${t.portfolios_count})</option>`).join("");

  const fundSel = document.getElementById("ev-fund");
  fundSel.innerHTML =
    `<option value="all">All funds</option>` +
    data.top_funds.map((f) => `<option value="${esc(f.name)}">${esc(f.name)} (${f.count_all})</option>`).join("");
}

function getFilteredPortfolios(data) {
  const f = state.evFilters;
  const q = f.query.trim().toLowerCase();
  return data.portfolios.filter((p) => {
    if (f.cohort === "icp" && !p.is_icp) return false;
    if (f.flag === "ge_6_funds" && p.fund_count < 6) return false;
    if (f.flag === "same_bucket_overlap" && !p.has_same_bucket_overlap) return false;
    if (f.flag === "large_plus_flexi" && !p.has_large_flexi_combo) return false;
    if (f.flag === "mid_small_heavy" && !p.mid_small_heavy) return false;
    if (f.flag === "no_global" && !p.no_global) return false;
    if (f.flag === "no_gold_silver" && !p.no_gold_silver) return false;
    if (f.flag === "pure_equity" && !p.pure_equity) return false;
    if (f.flag === "agent_regular" && !p.mentions_agent_regular) return false;
    if (f.trigger !== "all" && !p.triggers.includes(f.trigger)) return false;
    if (f.fund !== "all" && !p.funds.some((x) => x.name === f.fund)) return false;
    if (q) {
      const hay = `${p.title} ${p.excerpt} ${p.funds.map((x) => x.name).join(" ")}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });
}

function renderEvidence(data) {
  const filtered = getFilteredPortfolios(data);
  const f = state.evFilters;
  const isDefault =
    !f.query && f.cohort === "all" && f.flag === "all" && f.trigger === "all" && f.fund === "all";
  document.getElementById("btn-reset-evidence").classList.toggle("hidden", isDefault);

  const slice = filtered.slice(0, state.evLimit);
  document.getElementById("ev-showing-count").textContent =
    `Showing ${slice.length} of ${filtered.length} matching portfolios (out of ${data.meta.structured_portfolios} audited)`;

  const list = document.getElementById("evidence-list");
  if (!slice.length) {
    list.innerHTML = `<p style="color:var(--text-soft);font-size:13.5px;grid-column:1/-1;">No audited portfolios match these filters.</p>`;
  } else {
    list.innerHTML = slice
      .map((p) => {
        const gaps = [];
        if (p.fund_count >= 6) gaps.push({ cls: "gp-red", t: `${p.fund_count} Funds` });
        if (p.has_same_bucket_overlap) gaps.push({ cls: "gp-red", t: "Same-Bucket Overlap" });
        if (p.has_large_flexi_combo) gaps.push({ cls: "", t: "Large+Flexi Stack" });
        if (p.pure_equity) gaps.push({ cls: "gp-red", t: "100% Pure Equity" });
        if (p.no_global) gaps.push({ cls: "", t: "0% Global" });
        if (p.no_gold_silver) gaps.push({ cls: "", t: "0% Gold/Silver" });
        if (p.mid_small_heavy) gaps.push({ cls: "", t: "Mid/Small ≥50%" });

        return `
          <article class="ev-card ${p.is_icp ? "ev-icp" : ""}">
            <div class="ev-top">
              <div class="ev-meta">
                <span>${esc(fmtDate(p.date))}</span>
                ${p.is_icp ? `<span class="icp-mini">ZOMINT ICP</span>` : ""}
                ${p.sip ? `<span class="money-pill">SIP ${esc(fmtINRCompact(p.sip))}/mo</span>` : ""}
                ${p.corpus ? `<span class="money-pill">Corpus ${esc(fmtINRCompact(p.corpus))}</span>` : ""}
              </div>
              <span class="mono-pill">${p.fund_count} funds</span>
            </div>
            <a class="ev-title" href="${esc(p.url)}" target="_blank" rel="noopener">${esc(p.title)}</a>
            <div class="ev-funds">
              ${p.funds
                .map(
                  (fn) => `<span class="cat-badge cat-${esc(fn.category)}">${esc(fn.name)}</span>`
                )
                .join("")}
            </div>
            <div class="ev-flags">
              ${gaps.map((g) => `<span class="gap-pill ${g.cls}">${esc(g.t)}</span>`).join("")}
            </div>
            <p class="ev-excerpt">${esc(p.excerpt)}</p>
            <a class="ev-link" href="${esc(p.url)}" target="_blank" rel="noopener">Verify original thread on r/mutualfunds ↗</a>
          </article>
        `;
      })
      .join("");
  }

  const moreWrap = document.getElementById("ev-load-more-wrap");
  if (filtered.length > slice.length) {
    moreWrap.classList.remove("hidden");
    document.getElementById("btn-load-more").textContent =
      `Load 30 more (${filtered.length - slice.length} remaining)`;
  } else {
    moreWrap.classList.add("hidden");
  }
}

function jumpToEvidence(overrides) {
  state.evFilters = {
    query: "",
    cohort: "all",
    flag: "all",
    trigger: "all",
    fund: "all",
    ...overrides,
  };
  state.evLimit = 30;
  document.getElementById("ev-search").value = state.evFilters.query;
  document.getElementById("ev-cohort").value = state.evFilters.cohort;
  document.getElementById("ev-flag").value = state.evFilters.flag;
  document.getElementById("ev-trigger").value = state.evFilters.trigger;
  document.getElementById("ev-fund").value = state.evFilters.fund;
  renderEvidence(state.data);
  document.getElementById("evidence").scrollIntoView({ behavior: "smooth" });
}

/* =========================================================================
   EVENT WIRING & BOOTSTRAP
   ========================================================================= */
function wireEvents(data) {
  // Cohort toggle
  document.querySelectorAll("#cohort-toggle .toggle-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#cohort-toggle .toggle-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.cohort = btn.dataset.cohort;
      renderPillars(data);
    });
  });

  // Top funds sort
  document.querySelectorAll("#fund-sort-pills .pill-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#fund-sort-pills .pill-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.fundSort = btn.dataset.sort;
      renderTopFunds(data);
    });
  });

  // Advisor stance filter
  document.querySelectorAll("#advisor-stance-filters .pill-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#advisor-stance-filters .pill-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.advisorStance = btn.dataset.stance;
      renderAdvisorLedger(data);
    });
  });

  // Copy brief
  document.getElementById("btn-copy-brief").addEventListener("click", copyExecutiveBrief);

  // Evidence filters
  document.getElementById("ev-search").addEventListener("input", (e) => {
    state.evFilters.query = e.target.value;
    state.evLimit = 30;
    renderEvidence(data);
  });
  ["ev-cohort", "ev-flag", "ev-trigger", "ev-fund"].forEach((id) => {
    const key = id.replace("ev-", "");
    document.getElementById(id).addEventListener("change", (e) => {
      state.evFilters[key] = e.target.value;
      state.evLimit = 30;
      renderEvidence(data);
    });
  });
  document.getElementById("btn-reset-evidence").addEventListener("click", () => {
    jumpToEvidence({});
  });
  document.getElementById("btn-load-more").addEventListener("click", () => {
    state.evLimit += 30;
    renderEvidence(data);
  });

  // Active nav highlight on scroll
  const sections = ["pillars", "funds", "triggers", "playbook", "widget", "evidence"];
  const navLinks = document.querySelectorAll(".nav-pill");
  window.addEventListener(
    "scroll",
    () => {
      const y = window.scrollY + 120;
      let cur = sections[0];
      for (const id of sections) {
        const el = document.getElementById(id);
        if (el && el.offsetTop <= y) cur = id;
      }
      navLinks.forEach((a) => {
        a.classList.toggle("active", a.getAttribute("href") === `#${cur}`);
      });
    },
    { passive: true }
  );
}

async function init() {
  const loadEl = document.getElementById("loading-banner");
  const errEl = document.getElementById("error-banner");
  try {
    const res = await fetch("./data/audit_data.json");
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    state.data = data;

    renderHeader(data);
    renderPillars(data);
    renderTopFunds(data);
    renderTriggersAndLedger(data);
    renderPlaybook(data);
    initWidget(data);
    populateEvidenceDropdowns(data);
    renderEvidence(data);
    wireEvents(data);

    loadEl.classList.add("hidden");
  } catch (err) {
    loadEl.classList.add("hidden");
    errEl.textContent = `Could not load verified dataset: ${err.message}. Serve via a local HTTP server (e.g., python3 -m http.server).`;
    errEl.classList.remove("hidden");
  }
}

document.addEventListener("DOMContentLoaded", init);
