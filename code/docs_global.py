#!/usr/bin/env python3
"""Render the global-coverage report from results/walkforward_global.json (+ champion.json, per-market meta) -> results/global/GLOBAL_REPORT.md.
env WF_IN to point at another results file (e.g. the smoke)."""
import json, os, glob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); WF = os.environ.get("WF_IN", os.path.join(ROOT, "results", "walkforward_global.json")); OUT = os.environ.get("DOC_OUT", os.path.join(ROOT, "results", "global", "GLOBAL_REPORT.md"))
wf = json.load(open(WF)); ch = json.load(open(os.path.join(ROOT, "results", "global", "champion.json"))) if os.path.exists(os.path.join(ROOT, "results", "global", "champion.json")) else {"champion": None, "per_market_override": {}, "status": {}}
metas = {json.load(open(f))["market"]: json.load(open(f)) for f in glob.glob(os.path.join(ROOT, "results", "mkt", "dataset_*_meta.json"))}
gm = json.load(open(os.path.join(ROOT, "results", "global", "dataset_global_meta.json")))
def f(x, n=4, pct=False):
    if x is None: return "n/a"
    return f"{x*1:+.{n}f}" if not pct else f"{x:+.{n}f}%"
def ci(c, n=4, pct=False): return "n/a" if not c or c[0] is None else (f"[{c[0]:+.{n}f}, {c[1]:+.{n}f}]" + ("%" if pct else ""))
L = [f"# M-022 v2 — global coverage report ({'SMOKE' if any(v.get('quick') for v in wf.values()) else 'full walk-forward'})", "", f"Source `{os.path.relpath(WF, ROOT)}`; dataset `data/dataset_global.parquet` built {gm['built']} ({gm['rows']:,} rows, {len(gm['markets'])} markets, {gm['n_features']} features pre-ranked within (market, date)). Protocol SPEC §4.2: expanding annual refits, OOS 2019–2025 (cutoff 1 Jan − 90 days), acceptance 2025-09→ fitted through 2025-06; floors USD 5M/day and USD 1 (US $10M/$5); production selection = top-10 by score/ATR14, one per sector, per market; month-block bootstrap CIs.", "",
     "**Survivorship.** Every non-US universe is today's listing (TradingView dashboard panel, no delistings) — an upward bias on absolute returns and on any 'avoid distress' signal; the claims below are about *relative* ranking quality only, and V-S1 (SPEC §4.2) quantifies the inflation on the US rows.", "", "## 1. Data per market", "", "| market | rows | names | names/date ≥ USD 5M (median / last) | first cohort | index | ccy |", "|---|---|---|---|---|---|---|"]
for mk in sorted(metas): m = metas[mk]; L.append(f"| {mk} | {m['rows']:,} | {m['symbols']} | {m['eligible_names_per_date_usd5m']['median']:.0f} / {m['eligible_names_per_date_usd5m']['last']} | {m['first_fdate']} | {m['index'] or '—'} | {m['ccy']} |")
L += ["", "## 2. Configurations — pooled non-US rank IC (mean of per-(market, date) ICs)", "", "| config | kind | train markets | non-US IC | 95% CI | US IC | non-US lists mean excess/entry |", "|---|---|---|---|---|---|---|"]
for n, r in wf.items():
    p = r["pooled"]["pooled"]; c = r["config"]; L.append(f"| {n} | {c.get('kind')} | {', '.join(c['train_markets']) if c.get('train_markets') else 'all'}{' · hl ' + str(c['half_life']) + 'y' if c.get('half_life') else ''} | {f(p.get('ic_mean_nonus'))} | {ci(p.get('ic_ci_nonus'))} | {f(p.get('ic_by_market', {}).get('US'))} | {f(p.get('lists_excess_nonus_mean_pct'), 2, True)} |")
L += ["", f"**Champion by the pre-registered rule (SPEC §4.2):** `{ch.get('champion')}`; per-market overrides: {ch.get('per_market_override') or 'none'}.", ""]
champ = ch.get("champion") or max(wf, key=lambda n: (wf[n]['pooled']['pooled'].get('ic_mean_nonus') or -1))
L += [f"## 3. Per-market results — `{champ}` (OOS pooled) and the benchmark ladder", "", "| market | names/date | IC | 95% CI | yrs>0 | top-10 excess/entry | 95% CI | median | vs index | ATR med | 3×ATR-stop | accept IC | accept excess | S1g | S2g | S5g | status |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
pm = wf[champ]["pooled"]["per_market"]; acc = wf[champ]["folds"].get("accept", {}).get("per_market", {}); g = wf[champ]["gates"]
for mk in sorted(pm, key=lambda k: -pm[k]["names_per_date_median"]):
    s = pm[mk]["screen"]; ra = pm[mk]["sel"]["top10_ra_sector"]; a = acc.get(mk, {}); gg = g.get(mk, {})
    L.append(f"| {mk} | {pm[mk]['names_per_date_median']:.0f} | {f(s['ic_mean'])} | {ci(s['ic_ci'])} | {s['ic_years_pos']}/{s['n_years']} | {f(ra['excess_mean_pct'], 2, True)} | {ci(ra['excess_ci_pct'], 2, True)} | {f(ra['excess_median_pct'], 2, True)} | {f(ra.get('vs_index_pct'), 2, True)} | {ra['median_atr_pct']:.1f}% | {f(ra['stop3atr_mean_pct'], 2, True)} | {f(a.get('screen', {}).get('ic_mean'))} | {f(a.get('sel', {}).get('top10_ra_sector', {}).get('excess_mean_pct'), 2, True)} | {int(gg.get('S1g', 0))} | {int(gg.get('S2g', 0))} | {int(gg.get('S5g', 0))} | {gg.get('status', '')} |")
L += ["", "### Benchmark ladder by market (pooled IC; production-rule excess/entry in brackets)", "", "| market | " + " | ".join(n.replace("G_bench_", "") for n in wf if n.startswith("G_bench_")) + f" | {champ} |", "|---|" + "---|" * (sum(1 for n in wf if n.startswith("G_bench_")) + 1)]
for mk in sorted(pm, key=lambda k: -pm[k]["names_per_date_median"]):
    cells = []
    for n in [n for n in wf if n.startswith("G_bench_")] + [champ]:
        r = wf[n]["pooled"]["per_market"].get(mk); cells.append(f"{f(r['screen']['ic_mean'], 3)} ({f(r['sel']['top10_ra_sector']['excess_mean_pct'], 1, True)})" if r else "—")
    L.append(f"| {mk} | " + " | ".join(cells) + " |")
pms = [n for n in wf if n.startswith("G_pm_")]
if pms:
    L += ["", "### Per-market fits vs the champion (same market, same folds)", "", "| market | per-market IC | CI | champion IC | top-10 excess (pm / champion) |", "|---|---|---|---|---|"]
    for n in pms:
        mk = wf[n]["config"]["train_markets"][0]; r = wf[n]["pooled"]["per_market"].get(mk); c = pm.get(mk)
        if r and c: L.append(f"| {mk} | {f(r['screen']['ic_mean'])} | {ci(r['screen']['ic_ci'])} | {f(c['screen']['ic_mean'])} | {f(r['sel']['top10_ra_sector']['excess_mean_pct'], 2, True)} / {f(c['sel']['top10_ra_sector']['excess_mean_pct'], 2, True)} |")
L += ["", "## 4. IC by year — champion, per market", "", "| market | " + " | ".join(str(y) for y in range(2019, 2026)) + " | accept |", "|---|" + "---|" * 8]
for mk in sorted(pm, key=lambda k: -pm[k]["names_per_date_median"]):
    by = pm[mk]["screen"]["ic_by_year"]; L.append(f"| {mk} | " + " | ".join(f(by.get(str(y)), 3) for y in range(2019, 2026)) + f" | {f(acc.get(mk, {}).get('screen', {}).get('ic_mean'), 3)} |")
st = {}
for mk, v in g.items(): st.setdefault(v["status"], []).append(mk)
VAL = json.load(open(os.path.join(ROOT, "results", "global", "validation_status.json"))) if os.path.exists(os.path.join(ROOT, "results", "global", "validation_status.json")) else None
L += ["", "## 5. Coverage verdict (developer gates) and the independent validation rating", "", f"COVERED (S1g ∧ S2g ∧ ≥ 60 names/date): {', '.join(sorted(st.get('COVERED', []))) or 'none'}", "", f"SIGNAL-ONLY (S1g only): {', '.join(sorted(st.get('SIGNAL-ONLY', []))) or 'none'}", "", f"NOT FIT: {', '.join(sorted(st.get('NOT FIT', []))) or 'none'}", "", f"NOT MEASURABLE (no (market, date) cell with more than 30 floored names — IC undefined): {', '.join(sorted(st.get('NOT MEASURABLE', []))) or 'none'}", ""]
if VAL:
    L += [f"Independent validation ({VAL['source']}) — what each market's scores may be used for:", "", "| market | rating | use |", "|---|---|---|"] + [f"| {m} | {v['rating']} | {v['use']}{' — ' + v['reason'] if v.get('reason') else ''} |" for m, v in VAL["markets"].items()] + [f"| Europe bloc | {VAL['blocs']['Europe']['rating']} | {VAL['blocs']['Europe']['use']} — {VAL['blocs']['Europe']['reason']} |", ""]
L += [
      "Europe bloc: SIGNAL-ONLY — scores only, no picks (F-V3-14 / U2-1); NOT MEASURABLE markets are excluded from its pool.", "", "## 6. Limitations", "", "- Survivor-only non-US panels (no delistings); FX for the USD floors carried back before 2020-02-25; sector map is today's; the first fold trains on ~2 years of non-US history; index benchmarks are price indices (no dividends) while bars are split-adjusted only.", "- Lists are local-currency, single-market cross-sections; nothing here is a global book — cross-market allocation, FX and access (China A-shares need Stock Connect) are outside the model.", ""]
open(OUT, "w").write("\n".join(L)); print("wrote", OUT, len(L), "lines")
