#!/usr/bin/env python3
"""LANE F2 stage 3: results/feature_audit_m022.json -> results/FEATURE_AUDIT_M022.md."""
import json, os, math
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = json.load(open(os.path.join(ROOT, "results", "feature_audit_m022.json")))
MD = os.path.join(ROOT, "results", "FEATURE_AUDIT_M022.md")
O = []
w = O.append
def f4(v):
    return "n/a" if v is None or (isinstance(v, float) and math.isnan(v)) else f"{v:+.4f}"
def f2(v):
    return "n/a" if v is None or (isinstance(v, float) and math.isnan(v)) else f"{v:+.2f}"
def tbl(hdr, rows):
    w("| " + " | ".join(hdr) + " |")
    w("|" + "|".join(["---"] * len(hdr)) + "|")
    for r in rows:
        w("| " + " | ".join(str(x) for x in r) + " |")
    w("")

uni = J.get("univariate", [])
U = {r["feature"]: r for r in uni}
rec = J.get("recommendation", {})
A = set(J.get("recommendation", {}).get("core_by_block", {}).get("A", []))

w(f"# M-022 · Lane F2 — feature audit")
w("")
w(f"Dataset `{J['dataset']}` · **{J['rows']:,} rows** (matured_21==1, daily==0, {J['span'][0]} → {J['span'][1]}, "
  f"{J['n_dates']} weekly cohorts) · **{J['n_features']} features** ({J['n_A']} block A / {J['n_EF']} block EF). "
  f"Liquidity floor `log_dv20 ≥ ln(1e7)` keeps **{J['floored_row_share']*100:.1f}%** of rows; every headline number below "
  "is the *floored* one, with the pooled (unfloored) IC shown beside it. Target `y21` = 21-session return from the next "
  "open, within-date demeaned. Daily cohorts (2025-09 →) are held out for acceptance and are **not** used anywhere here.")
w("")
w("Method: per-date Spearman IC (each feature scored against the y-ranking of the names it actually covers, so a "
  "40%-covered feature is not penalised for its gaps); mean over dates; 95% CI from a **month-block bootstrap, 300 draws** "
  "(calendar months resampled with replacement, which respects the 21-session overlap of adjacent weekly cohorts); "
  "ICIR = mean/sd across dates; t = ICIR·√(dates).")
w("")

# ---------- date-level note
dl = J.get("date_level_features", {})
if dl:
    w(f"> **{len(dl['features'])} features are date-level** (constant within a cohort): "
      f"`{'`, `'.join(dl['features'])}`. A within-date Spearman IC is undefined for them by construction — they are "
      "regime/conditioning inputs that a tree uses in interactions, never rankers. They are excluded from every IC "
      "table below and only the named ones enter the core set.")
    w("")

# ---------- 1 univariate
w("## 1. Univariate IC")
w("")
rank = [r for r in uni if r["ic"] == r["ic"]]
w(f"### 1.1 Top 30 by |IC| vs y21 (floored)")
w("")
tbl(["#", "feature", "blk", "IC", "95% CI", "ICIR", "t", "yrs>0", "IC pooled", "IC y10", "IC y42", "horizon", "cov-note"],
    [[i + 1, f"`{r['feature']}`", r["block"], f4(r["ic"]), f"[{f4(r['ci_lo'])}, {f4(r['ci_hi'])}]",
      f"{r['icir']:+.2f}", f"{r['t']:+.1f}", r["yrs_pos"], f4(r["ic_pooled"]), f4(r["ic_y10"]), f4(r["ic_y42"]),
      r.get("horizon_profile", "-"), ("⚑ sign" if r["sign_conflict"] else "")]
     for i, r in enumerate(rank[:30])])
w("*Sign convention: IC is of the raw feature, so a negative IC on a reversal or size feature is the expected "
  "direction. `yrs>0` counts calendar years whose mean IC was **positive**, so for a negative-IC feature the "
  "consistent reading is a low count (e.g. `share_chg_yoy` at 4/17 was negative in 13 of 17 years). The denominator "
  "is the number of years the feature actually existed — 21 for block A, 16-17 for the XBRL block, which only "
  "reaches usable coverage from 2010.*")
w("")
sc = J.get("sign_conflicts", [])
w(f"### 1.2 Sign disagreements with the feature dictionary ({len(sc)})")
w("")
if sc:
    tbl(["feature", "dictionary expects", "measured IC", "t", "reading"],
        [[f"`{f}`", U[f]["expected_sign"], f4(U[f]["ic"]), f"{U[f]['t']:+.1f}",
          U[f]["definition"][:70]] for f in sc])
else:
    w("None at |t| ≥ 2.")
    w("")
w("### 1.3 Horizon profile (10 / 21 / 42 sessions, floored)")
w("")
prof = {}
for r in rank:
    prof.setdefault(r.get("horizon_profile", "n/a"), []).append(r["feature"])
tbl(["profile", "n", "features (top by |IC|)"],
    [[k, len(v), ", ".join(f"`{x}`" for x in v[:12]) + (" …" if len(v) > 12 else "")]
     for k, v in sorted(prof.items(), key=lambda kv: -len(kv[1]))])

# ---------- 2 coverage
w("## 2. EF coverage and missingness")
w("")
cov = J.get("ef_coverage_by_year", {})
yrs = ["2005", "2010", "2013", "2016", "2019", "2022", "2025"]
tbl(["EF feature"] + yrs + ["low?"],
    [[f"`{f}`"] + [f"{cov[f].get(y, float('nan')):.2f}" if y in cov[f] else "-" for y in yrs]
     + ["**<30%**" if f in J.get("ef_low_coverage", []) else ""]
     for f in sorted(cov)])
w(f"**Coverage < 30% overall ({len(J.get('ef_low_coverage', []))}):** "
  + (", ".join(f"`{f}`" for f in J.get("ef_low_coverage", [])) or "none") + ".")
w("")
fm = J.get("ef_flag_mean_by_year", {})
if fm:
    w("### 2.0 Binary EF flags — mean by year (these are never *missing*; what ramps is their incidence)")
    w("")
    tbl(["flag"] + yrs, [[f"`{f}`"] + [f"{fm[f].get(y, float('nan')):.3f}" if y in fm[f] else "-" for y in yrs]
                         for f in sorted(fm)])
fy = J.get("ef_first_year_cov10", {})
if fy:
    w("**First year each EF feature clears 10% coverage** (the availability ramp): "
      + ", ".join(f"`{f}` {y}" for f, y in sorted(fy.items(), key=lambda kv: (kv[1] or "9999")) if y) + ".")
    w("")
im = J.get("ef_informative_missingness", {})
bad = sorted([(abs(d["t"]), f) for f, d in im.items() if abs(d["t"]) >= 3], reverse=True)
w("### 2.1 Informative missingness")
w("")
w("Per date, the mean within-date percentile rank of `y21` for the names **missing** the feature minus the names "
  "**covered** by it. A gap far from zero means the gap itself carries return information, so a plain median-fill "
  "would leak that information into the imputed value.")
w("")
tbl(["feature", "coverage", "rank gap (missing − covered)", "t", "reading"],
    [[f"`{f}`", f"{im[f]['cover_all']:.2f}", f4(im[f]["mean_rank_gap_missing_minus_covered"]), f"{im[f]['t']:+.1f}",
      ("uncovered names outperform" if im[f]["mean_rank_gap_missing_minus_covered"] > 0 else "uncovered names underperform")]
     for _, f in bad[:20]])

# ---------- 3 clusters
cl = J.get("clusters", {})
w("## 3. Correlation clusters, representatives and VIF")
w("")
w(f"Spearman on within-date percentile ranks, pairwise-complete, **{cl.get('sample_rows', 0):,}-row** sample; "
  f"single-link clusters at |ρ| ≥ {cl.get('threshold')}. {cl.get('n_clusters_multi')} multi-member clusters; "
  f"**{cl.get('n_representatives')} representatives** kept, {len(cl.get('dropped_features', []))} dropped. "
  "The representative is chosen on economic grounds first (canonical, lowest lag, most interpretable) with |IC| as the "
  "tie-break — not on IC alone, which would pick the in-sample winner of a near-identical pair.")
w("")
for c in sorted(cl.get("clusters", []), key=lambda c: -len(c["members"])):
    w(f"**`{c['representative']}`** (IC {f4(c['rep_ic'])}) ← " +
      ", ".join(f"`{d['feature']}` ρ{d['rho']:+.2f}" for d in c["dropped"]))
w("")
vif = cl.get("vif", {})
hi = sorted(((v, k) for k, v in vif.items() if v == v), reverse=True)[:15]
w("### 3.1 VIF on the representative set (highest 15)")
w("")
tbl(["feature", "VIF"], [[f"`{k}`", f"{v:.2f}"] for v, k in hi])
w(f"VIF > 5: {', '.join('`'+f+'`' for f in cl.get('vif_gt_5', [])) or 'none'}. "
  "Trees are indifferent to collinearity; this matters only for the ridge challenger, where the flagged pairs should be "
  "orthogonalised or one side dropped.")
w("")

# ---------- 4 controls
ct = J.get("controls", {})
w("## 4. The ATR control and the size control")
w("")
w(f"IC of the top-20 features inside within-date terciles of `atr_pct14` and of `{ct.get('size_column')}` "
  "(floored rows). *Survives* = same sign in all three terciles and |t| ≥ 2 in at least two — i.e. the feature is not "
  "a repackaged volatility or size bet.")
w("")
det = ct.get("detail", {})
tbl(["feature", "IC all", "ATR low", "ATR mid", "ATR high", "size small", "size mid", "size large", "ATR ✓", "size ✓"],
    [[f"`{f}`", f4(det[f]["ic_all"])] + [f4(det[f][f"atr_t{t+1}"]) for t in range(3)]
     + [f4(det[f][f"size_t{t+1}"]) for t in range(3)]
     + ["yes" if det[f]["survives_atr"] else "—", "yes" if det[f]["survives_size"] else "—"]
     for f in ct.get("top20", []) if f in det])
w(f"**Survive both ({len(ct.get('survive_both', []))}/20):** "
  + (", ".join(f"`{f}`" for f in ct.get("survive_both", [])) or "none") + ".")
w("")
ec = J.get("ef_controls", {})
if ec:
    w("### 4.1 The same controls on the strongest EF features")
    w("")
    d2 = ec["detail"]
    tbl(["EF feature", "IC all", "ATR low", "ATR mid", "ATR high", "size small", "size mid", "size large", "ATR ✓", "size ✓"],
        [[f"`{f}`", f4(d2[f]["ic_all"])] + [f4(d2[f][f"atr_t{t+1}"]) for t in range(3)]
         + [f4(d2[f][f"size_t{t+1}"]) for t in range(3)]
         + ["yes" if d2[f]["survives_atr"] else "—", "yes" if d2[f]["survives_size"] else "—"]
         for f in ec["features"] if f in d2])
    w(f"**EF surviving both:** " + (", ".join(f"`{f}`" for f in ec.get("survive_both", [])) or "none") + ".")
    w("")
inc = J.get("ef_incremental", {})
if inc:
    w("### 4.2 Does EF add information *beyond* A?")
    w("")
    w("Each EF feature scored against the **within-date residual of the y21 rank after an A-only pooled linear score** "
      f"(built from `{'`, `'.join(inc['a_score_features'])}`, fit 2005–2015 and applied throughout, floored rows). "
      "`retained` = residual IC ÷ raw IC: 1.0 means the A block knew nothing about it, 0 means A already had it.")
    w("")
    di = inc["detail"]
    order = sorted(di, key=lambda f: -abs(di[f]["ic_resid_of_A"] or 0))
    tbl(["EF feature", "raw IC", "IC vs residual-of-A", "t", "95% CI", "retained", "cov"],
        [[f"`{f}`", f4(di[f]["ic_raw"]), f4(di[f]["ic_resid_of_A"]), f2(di[f]["t_resid"]),
          f"[{f4(di[f]['ci'][0])}, {f4(di[f]['ci'][1])}]" if di[f]["ci"] else "n/a",
          "n/a" if di[f]["retained_share"] is None else f"{di[f]['retained_share']:.2f}", f"{di[f]['coverage']:.2f}"]
         for f in order[:20]])
    w(f"**Survivors (|t| ≥ 2 and CI excluding 0): {len(inc['survivors_t2_ci_excl_0'])}** — "
      + (", ".join(f"`{f}`" for f in inc["survivors_t2_ci_excl_0"]) or "none") + ".")
    w("")

# ---------- 5 segmentation
ls = J.get("linear_score", {})
if ls:
    w("## 5. Segmentation of a pooled linear score")
    w("")
    w(f"Top-8 representatives by |IC| with ≥ 50% coverage — `{'`, `'.join(ls['features'])}` — as within-date "
      f"percentile ranks, OLS on the within-date y21 rank, **fit {ls['fit_window']}**, **measured {ls['eval_window']}**. "
      "This is a deliberately weak stand-in for the eventual model; the point is where its IC lives, not its level.")
    w("")
    tbl(["feature", "β"], [[f"`{k}`", f"{v:+.4f}"] for k, v in ls["beta"].items()])
    seg = ls["segments"]
    base = seg.get("all_2016_2025", {}).get("ic")
    def segrows(keys, lbl):
        return [[lbl(k), f4(seg[k]["ic"]), f2(seg[k]["icir"]), f2(seg[k]["t"]), seg[k]["n_dates"],
                 int(seg[k]["rows_per_date"])] for k in keys if k in seg]
    w(f"**Whole out-of-sample window 2016–2025: IC {f4(base)}** "
      f"(ICIR {f2(seg['all_2016_2025']['icir'])}, t {f2(seg['all_2016_2025']['t'])}).")
    w("")
    hdr = ["segment", "IC", "ICIR", "t", "dates", "rows/date"]
    w("**By ATR tercile / size tercile**"); w("")
    tbl(hdr, segrows([f"atr_t{i}" for i in (1, 2, 3)] + [f"size_t{i}" for i in (1, 2, 3)],
                     lambda k: {"atr_t1": "ATR low", "atr_t2": "ATR mid", "atr_t3": "ATR high",
                                "size_t1": "size small", "size_t2": "size mid", "size_t3": "size large"}[k]))
    w("**By regime, event state and fundamental coverage**"); w("")
    tbl(hdr, segrows(["regime_ew63_up", "regime_ew63_down", "ear_recent_1", "ear_recent_0",
                      "fund_covered_1", "fund_covered_0"],
                     lambda k: {"regime_ew63_up": "universe 63d up", "regime_ew63_down": "universe 63d down",
                                "ear_recent_1": "earnings reaction < 10d", "ear_recent_0": "no recent reaction",
                                "fund_covered_1": "XBRL covered", "fund_covered_0": "no XBRL"}[k]))
    secs = sorted([k for k in seg if k.startswith("sector::")], key=lambda k: -seg[k]["ic"])
    w("**By sector**"); w("")
    tbl(hdr, segrows(secs, lambda k: k.split("::", 1)[1]))

# ---------- 6 drift
dr = J.get("drift", {})
if dr:
    d = dr["detail"]
    w("## 6. Drift (PSI)")
    w("")
    w("PSI of each feature's distribution in the later period against the earlier one, on **levels** and on "
      "**within-date percentile ranks**, over two window pairs. PSI > 0.25 is the usual 'the population has moved' "
      "threshold; > 0.10 is worth watching.")
    w("")
    if "coverage_note" in dr:
        w("> **Read the two PSI columns together.** " + dr["coverage_note"] + " Almost every EF feature fails the "
          "headline test purely because XBRL and 8-K coverage grew from near zero before 2009 to 20–70% after 2016 — "
          "that is a known, one-directional data-availability ramp, not a regime change in the feature itself. What "
          "would actually break a model is the *covered-only* PSI.")
        w("")
    tdr = dr.get("true_drift_covered_psi_gt_0.25", [])
    cdo = dr.get("coverage_driven_only", [])
    w(f"### 6.1 True distribution drift — covered-rows-only rank PSI > 0.25 ({len(tdr)})")
    w("")
    if tdr:
        tbl(["feature", "rank PSI (raw)", "rank PSI (covered)", "cov 05-15", "cov 16-25", "IC", "verdict"],
            [[f"`{f}`", d[f].get("psi_rank_max_raw"), d[f].get("psi_rank_max_covered"),
              d[f].get("coverage_p1_0515"), d[f].get("coverage_p2_1625"), f4(U.get(f, {}).get("ic")),
              d[f].get("drift_verdict")] for f in tdr[:25]])
    else:
        w("None — no feature's covered-value distribution moved past the threshold.")
        w("")
    w("Read that list carefully: `fund_covered`, `earn_covered`, `ins_net_90`, `ins_nbuy_90` and the four `*_8k_90` "
      "counters are **flags and counts that are never missing**, so the covered-only test cannot separate a data ramp "
      "from a real shift for them — and for all of them the shift *is* the ramp (`fund_covered` mean 0.00 in 2005 → "
      "0.78 in 2025; Form 4 features are empty before 2015; the 8-K item counters grow with EDGAR's tagging). "
      "The reason this is survivable rather than fatal is the model's frame: a feature that is **constant within a "
      "date contributes nothing to a within-date ranking**, which is why `fund_covered` has no IC at all before 2009 "
      "and only becomes a ranker once part of the universe is covered and part is not. A pooled learner on *levels* "
      "would happily use these as a date proxy; a within-date rank model cannot. Keep the within-date framing, and "
      "start any EF-using fit no earlier than **2011** so the flags mean 'this company does not file' rather than "
      "'EDGAR had not started tagging'.")
    w("")
    w(f"### 6.2 Coverage-driven only ({len(cdo)}) — headline PSI > 0.25 but covered-only PSI ≤ 0.10")
    w("")
    w(", ".join(f"`{f}`" for f in cdo) or "none")
    w("")
    w("These are safe to use provided the model sees the coverage flag (`fund_covered`, `earn_covered`) so it can "
      "tell 'no filing' from 'a filing that says zero' — a plain median-fill would blend the two.")
    w("")
    w("### 6.3 Largest coverage shifts, 2005–2015 → 2016–2025")
    w("")
    cs = dr.get("coverage_shift", {})
    tbl(["feature", "cov 05-15", "cov 16-25", "Δ"],
        [[f"`{f}`", v["p1_2005_2015"], v["p2_2016_2025"], f"{v['delta']:+.3f}"]
         for f, v in sorted(cs.items(), key=lambda kv: -abs(kv[1]["delta"]))[:22]])
    w(f"**Level-unstable (headline PSI > 0.25): {len(dr.get('unstable_level_psi_gt_0.25', []))}** — "
      + (", ".join(f"`{f}`" for f in dr.get("unstable_level_psi_gt_0.25", [])) or "none") +
      ". A level shift with a stable *rank* is harmless for a rank model — which is what this model is; the reverse "
      "would not be.")
    w("")

# ---------- 6.4 recency
rc = J.get("recency", {})
if rc:
    w("### 6.4 Is the core set still working? IC by era")
    w("")
    w(rc["note"])
    w("")
    def cell(v):
        return "—" if not v else f"{v['ic']:+.4f} (t {v['t']:+.1f})" if v["t"] is not None else f"{v['ic']:+.4f}"
    co = rc["core"]
    tbl(["feature", "2005-09", "2010-15", "2016-21", "2022-25", "recent−late", "flips?"],
        [[f"`{f}`", cell(co[f].get("early")), cell(co[f].get("mid")), cell(co[f].get("late")),
          cell(co[f].get("recent")), f4(co[f].get("recent_vs_late")), "⚑" if co[f].get("flips_sign") else ""]
         for f in sorted(co, key=lambda f: (0 if co[f].get("flips_sign") else 1, -abs(co[f].get("recent_vs_late") or 0)))])
    ls_ = rc["linear_score"]
    w("**The 8-feature linear score, same eras:** " +
      " · ".join(f"{k} {cell(ls_.get(k))}" for k in ("early", "mid", "late", "recent")) + ".")
    w("")
    w(f"**Core features whose 2022–2025 IC has the opposite sign to their full-sample IC "
      f"({len(rc['sign_flippers_recent'])}):** " + (", ".join(f"`{f}`" for f in rc["sign_flippers_recent"]) or "none") +
      ". These are not grounds for dropping them — a 4-year window is ~200 weekly cohorts and the standard error is "
      "wide — but they are the features to watch first if the walk-forward underperforms in the late folds, and the "
      "reason the model should not be fitted on 2010–2021 alone.")
    w("")

# ---------- 7 recommendation
if rec:
    w("## 7. Recommendation")
    w("")
    w(f"### 7.1 Core set — {rec['n_core']} features "
      f"({len(rec['core_by_block']['A'])} A / {len(rec['core_by_block']['EF'])} EF)")
    w("")
    w("Selection rule (stated before the numbers were read): " + "; ".join(rec["rules"]) + ".")
    w("")
    tbl(["#", "feature", "why"],
        [[i + 1, f"`{f}`", rec["reasons"][f]] for i, f in enumerate(rec["core_set"])])
    w(f"### 7.2 Dropped — {rec['n_drop']} features")
    w("")
    grp = {}
    for d in rec["drop"]:
        k = d["reason"].split(":")[0].split("(")[0].strip()
        grp.setdefault(k, []).append(d)
    for k, v in sorted(grp.items(), key=lambda kv: -len(kv[1])):
        w(f"**{k} ({len(v)})** — " + "; ".join(f"`{x['feature']}` ({x['reason'].split(':',1)[-1].strip()})" for x in v[:40]))
        w("")
    w("### 7.3 Data-criticality order for monitoring")
    w("")
    w("Ranked by how much of the core set a source carries, weighted by the |IC| it contributes and by its coverage "
      "fragility (a thin source that many core features depend on is the top risk). Break the source at the top and "
      "the model stops; break the one at the bottom and it degrades.")
    w("")
    tbl(["#", "source", "core features", "sum abs IC", "worst coverage", "features"],
        [[c["rank"], c["source"], c["n_core_features"], f"{c['sum_abs_ic']:.3f}", f"{c['min_coverage']:.2f}",
          ", ".join(f"`{x}`" for x in c["features"][:10]) + (" …" if len(c["features"]) > 10 else "")]
         for c in rec["data_criticality"]])

open(MD, "w").write("\n".join(O) + "\n")
print(f"wrote {MD} ({os.path.getsize(MD)/1e3:.0f} KB, {len(O)} lines)")
