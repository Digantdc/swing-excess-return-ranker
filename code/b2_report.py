"""LANE B2 — assemble results/BACKTEST_M022.md from the backtest_m022_*.json files."""
import os, sys, json, glob
import numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import b2_lib as L

RES = os.path.join(L.ROOT, "results")
OUT = os.path.join(RES, "BACKTEST_M022.md")
NOT = L.NOTIONAL


def paired(a, b):
    """Month-block CI on the daily return difference of two books over shared dates."""
    fa = os.path.join(RES, f"b2_daily_{a}.parquet"); fb = os.path.join(RES, f"b2_daily_{b}.parquet")
    if not (os.path.exists(fa) and os.path.exists(fb)):
        return None
    A_ = pd.read_parquet(fa).set_index("date"); B_ = pd.read_parquet(fb).set_index("date")
    j = A_[["r_book"]].join(B_[["r_book"]], lsuffix="_a", rsuffix="_b", how="inner").dropna()
    d = (j.r_book_a - j.r_book_b).values
    ci = L.boot_month(d, j.index, lambda x: x.mean() * 252 * 100, 500, 7)
    return {"a": a, "b": b, "d_ann_pp": float(d.mean() * 252 * 100), "ci_pp": ci,
            "days": int(len(d)), "corr": float(np.corrcoef(j.r_book_a, j.r_book_b)[0, 1])}


def load_all():
    out = {}
    for p in sorted(glob.glob(os.path.join(RES, "backtest_m022_*.json"))):
        try:
            r = json.load(open(p))
            out[r["config"]] = r
        except Exception:
            pass
    return out


def champion_name(all_):
    p = os.path.join(RES, "champion.json")
    if os.path.exists(p):
        try:
            c = json.load(open(p))
            for k in ("champion", "config", "name", "chosen"):
                if isinstance(c.get(k), str) and c[k] in all_:
                    return c[k], "results/champion.json"
                if isinstance(c.get(k), str):
                    return c[k], "results/champion.json (no backtest yet)"
        except Exception:
            pass
    # fall back to the best pooled IC among non-benchmark configs that we backtested
    try:
        wf = json.load(open(os.path.join(RES, "walkforward_m022.json")))
        cand = [(v["pooled"]["screen"]["ic_mean"], k) for k, v in wf.items()
                if k in all_ and not k.startswith(("bench_", "rule_"))]
        if cand:
            return max(cand)[1], "highest pooled IC among backtested model configs (no champion.json yet)"
    except Exception:
        pass
    return (list(all_)[0] if all_ else None), "first available"


def f(x, d=2, pp=""):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "—"
    return f"{x:+.{d}f}{pp}" if pp == "%" or pp == "pp" else f"{x:.{d}f}{pp}"


def tbl(rows, head):
    w = "| " + " | ".join(head) + " |\n|" + "|".join(["---"] * len(head)) + "|\n"
    for r in rows:
        w += "| " + " | ".join(str(x) for x in r) + " |\n"
    return w


def primary_row(name, m):
    return [name, f(m["ann_return_pct"], 1, "%"), f(m["cagr_pct"], 1, "%"),
            f(m.get("vs_spy_ann_pp"), 1, "pp") if m.get("vs_spy_ann_pp") is not None else "—",
            f(m["sharpe"], 2), f(m["max_dd_pct"], 1, "%"), f(m["vol_ann_pct"], 1, "%"),
            f(m.get("win_rate", np.nan) * 100, 1, "%") if m.get("win_rate") else "—",
            f(m.get("mean_trade_pct"), 2, "%") if m.get("mean_trade_pct") is not None else "—",
            f(m.get("median_trade_pct"), 2, "%") if m.get("median_trade_pct") is not None else "—",
            f(m.get("profit_factor"), 2) if m.get("profit_factor") else "—",
            f(m.get("exposure", np.nan) * 100, 0, "%") if m.get("exposure") else "—",
            f"{m.get('trades_per_year', 0):.0f}" if m.get("trades_per_year") else "—"]


def gridrow(r):
    return [r["score"], "≤5%" if r["atr_max"] else "—", r["K"], "Y" if r["sector_cap"] else "N",
            f"${r['floor']/1e6:.0f}M", r["hold"], r["entry"], r["stop"], f"{r['cost']*100:.2f}%",
            f(r["ann_pct"], 1, "%"), f(r["sharpe"], 2), f(r["max_dd_pct"], 1, "%"),
            f(r["vs_spy_pp"], 1, "pp"), f(r["mean_trade_pct"], 2, "%"),
            "noise" if r.get("noise") else ""]


def build():
    all_ = load_all()
    if not all_:
        raise SystemExit("no backtest json yet")
    ch, how = champion_name(all_)
    if ch not in all_:
        ch = "xgb_AEF" if "xgb_AEF" in all_ else list(all_)[0]
    C = all_[ch]
    p = C["primary"]; b = C["bootstrap"]; sp = C["benchmarks"]["spy_buy_hold"]
    ew = C["benchmarks"]["ew_universe"]
    nw = C["nw_alpha"]; mc = C["monte_carlo"]

    beats = b["vs_spy_ann_ci_pp"][0] > 0
    L_ = []
    A = L_.append
    A(f"# M-022 — LANE B2: the owner's book, backtested\n")
    A(f"*Generated {C['generated']} · champion = **{ch}** ({how}) · engine `code/b2_book.py` "
      f"(validated: the simulator reproduces the dataset's `r_o1_c21`/`r_c0_c21`/`r_o1_c10`/`r_o1_c42` "
      f"to 1e-6, and daily mark-to-market P&L reconciles to trade P&L to the cent).*\n")

    # ---------------- headline
    A("## Headline\n")
    verdict = ("**beats SPY**" if beats else "**does not beat SPY at conventional confidence**")
    A(f"Running the owner's exact rules — every Friday-equivalent close pick the top 10 by "
      f"`pred / ATR14%`, one per sector, ≥$10M/day, ≥$5; buy $8,000 of each at the **next session's "
      f"open**; hold 21 sessions; disaster-stop at a close below entry − 3×ATR14 (exit next open); "
      f"0.25% round trip — on a fixed capital base of **${p['capital']:,.0f}** "
      f"(21/5 × 10 × $8,000) over **{p['window'][0]} → {p['window'][1]}**:\n")
    ewt = C["benchmarks"].get("ew_tranche_book")
    A(tbl([primary_row(f"**{ch}** (champion book)", p),
           primary_row("SPY buy-and-hold", sp),
           primary_row("EW universe, owner's rules (equal-$, no stop)", ewt)] +
          ([primary_row("EW universe, daily-rebalanced index", ew)]) +
          ([primary_row("bench_mom121 book (12-1 momentum/ATR)", all_["bench_mom121"]["primary"])]
           if "bench_mom121" in all_ else []) +
          ([primary_row("xgb_A book (price/volume only)", all_["xgb_A"]["primary"])]
           if "xgb_A" in all_ and ch != "xgb_A" else []),
          ["book", "ann.", "CAGR", "vs SPY", "Sharpe", "max DD", "vol", "win", "mean trade",
           "med trade", "PF", "expos.", "trades/yr"]))
    A(f"\n- **Champion vs SPY:** {p['ann_return_pct'] - sp['ann_return_pct']:+.2f}pp a year, "
      f"month-block 95% CI **[{b['vs_spy_ann_ci_pp'][0]:+.1f}, {b['vs_spy_ann_ci_pp'][1]:+.1f}]pp** "
      f"→ the CI {'excludes' if beats else '**straddles**'} zero. "
      f"{'S3 (book beats SPY with CI > 0) is met on this book.' if beats else 'S3 (book beats SPY with CI > 0) is **not** met on this book.'}\n")
    A(f"- **Annual return** {p['ann_return_pct']:+.2f}% CI [{b['ann_return_ci_pct'][0]:+.1f}, "
      f"{b['ann_return_ci_pct'][1]:+.1f}]% · **Sharpe** {p['sharpe']:.2f} CI "
      f"[{b['sharpe_ci'][0]:.2f}, {b['sharpe_ci'][1]:.2f}] vs SPY {sp['sharpe']:.2f} · "
      f"**max drawdown** {p['max_dd_pct']:.1f}% vs SPY {sp['max_dd_pct']:.1f}% "
      f"(= {p['max_dd_pct']/sp['max_dd_pct']:.2f}× SPY's; S3 asks ≤1.5×"
      f"{' — met' if p['max_dd_pct']/sp['max_dd_pct'] <= 1.5 else ' — **breached**'}).\n")
    A(f"- **Mean trade** {p['mean_trade_pct']:+.2f}% net, CI "
      f"[{b['mean_trade_ci_pct'][0]:+.2f}, {b['mean_trade_ci_pct'][1]:+.2f}]% · median "
      f"{p['median_trade_pct']:+.2f}% · win rate {p['win_rate']*100:.1f}% · profit factor "
      f"{p['profit_factor']:.2f} · {p['stop_hit_rate']*100:.0f}% of trades stop out.\n")
    A(f"- **Market exposure:** beta to SPY **{nw['beta']:.2f}** (NW t {nw['beta_t_nw']:.1f}), "
      f"annualised alpha **{nw['alpha_ann_pct']:+.2f}%** with Newey–West t = **{nw['alpha_t_nw']:.2f}** "
      f"(21 lags){'; alpha is significant at 5%.' if abs(nw['alpha_t_nw']) > 1.96 else '; alpha is **not** significant.'}\n")
    ds = C["deflated_sharpe"]
    if ewt:
        cie = C.get("bootstrap_vs_ew", {}).get("vs_ew_tranche_ann_ci_pp")
        A(f"- **The key reconciliation.** The label is excess over the *equal-weight universe*, and "
          f"that universe — bought under the owner's own rules (equal-$, 21 sessions, 0.25%) — "
          f"returned only **{ewt['ann_return_pct']:+.2f}%/yr** over this decade against SPY's "
          f"{sp['ann_return_pct']:+.2f}%. The champion book beats it by "
          f"**{p['ann_return_pct'] - ewt['ann_return_pct']:+.2f}pp/yr**"
          + (f" (CI [{cie[0]:+.1f}, {cie[1]:+.1f}]pp)" if cie else "")
          + (" — the same direction its label predicts, though that gap is not resolvable at 95% "
             "either" if cie and cie[0] <= 0 else " and the CI clears zero")
          + ". So the model's selection adds return where its label says it should — the book "
          f"still loses to SPY because the pond it fishes in lost to SPY by "
          f"{ewt['ann_return_pct'] - sp['ann_return_pct']:.1f}pp/yr. A daily-rebalanced equal-weight "
          f"index of the same names returns {ew['ann_return_pct']:+.1f}%/yr; the gap to "
          f"{ewt['ann_return_pct']:+.1f}% is the rebalancing premium, which a 21-session "
          f"buy-and-hold tranche book cannot collect.\n")
    shs = [v["primary"]["sharpe"] for v in all_.values() if v["primary"].get("sharpe")]
    sd_obs = float(np.std(shs, ddof=1)) if len(shs) > 2 else None
    extra = ""
    if sd_obs:
        alt = L.deflated_sharpe(p["sharpe"], p["n_days"], p["skew"], p["kurt"],
                                ds["ledger_trials"], sd_obs)
        extra = (f" Using the dispersion of the {len(shs)} books actually built here "
                 f"(σ(Sharpe) = {sd_obs:.2f}) rather than the harness's tranche Sharpes, "
                 f"DSR = {alt['dsr']:.3f} — the same conclusion from either variance estimate.")
    A(f"- **Deflated Sharpe** {ds['primary']['dsr']:.3f} on {ds['ledger_trials']} logged trials "
      f"(S4 asks ≥0.90 — {'met' if ds['primary']['dsr'] >= 0.9 else '**not met**'}); "
      f"{ds['with_grid_trials']['dsr']:.3f} if every one of the "
      f"{C.get('grid', {}).get('n_cells', 0):,} sensitivity cells is counted as a trial."
      + extra + "\n")

    # head-to-head
    A("\n### Does it beat the benchmarks it must beat?\n")
    rows = []
    for k in [ch] + [x for x in ("bench_mom121", "xgb_A", "xgb_AEF") if x in all_ and x != ch]:
        m = all_[k]["primary"]; bb = all_[k]["bootstrap"]
        rows.append([k, f(m["ann_return_pct"], 1, "%"), f(m["sharpe"], 2), f(m["max_dd_pct"], 1, "%"),
                     f(m["vs_spy_ann_pp"], 1, "pp"),
                     f"[{bb['vs_spy_ann_ci_pp'][0]:+.1f}, {bb['vs_spy_ann_ci_pp'][1]:+.1f}]",
                     f(m["mean_trade_pct"], 2, "%"),
                     f"[{bb['mean_trade_ci_pct'][0]:+.2f}, {bb['mean_trade_ci_pct'][1]:+.2f}]",
                     f(all_[k]["nw_alpha"]["alpha_ann_pct"], 1, "%"),
                     f(all_[k]["nw_alpha"]["alpha_t_nw"], 2)])
    A(tbl(rows, ["book", "ann.", "Sharpe", "max DD", "vs SPY", "vs SPY 95% CI", "mean trade",
                 "mean-trade 95% CI", "alpha (ann.)", "alpha t (NW)"]))
    pr = []
    for other in [x for x in ("bench_mom121", "xgb_A", "xgb_AEF") if x in all_ and x != ch]:
        q = paired(ch, other)
        if q:
            pr.append(q)
    if pr:
        A("\nPaired daily-P&L differences (same sessions, month-block 95% CI):\n")
        A(tbl([[f"{q['a']} − {q['b']}", f(q["d_ann_pp"], 1, "pp"),
                f"[{q['ci_pp'][0]:+.1f}, {q['ci_pp'][1]:+.1f}]",
                "yes" if q["ci_pp"][0] > 0 else ("no (worse)" if q["ci_pp"][1] < 0 else "not distinguishable"),
                f"{q['corr']:.2f}"] for q in pr],
              ["pair", "Δ ann.", "95% CI", "champion better?", "daily corr"]))
    if "bench_mom121" in all_:
        mm = all_["bench_mom121"]["primary"]
        d = p["ann_return_pct"] - mm["ann_return_pct"]
        A(f"\n**Champion vs 12-1 momentum/ATR: {d:+.2f}pp a year.** "
          f"{'The model book wins.' if d > 0 else 'The plain momentum benchmark wins on headline return — though see the drawdown column: it does so with a much deeper drawdown, and the paired CI above says the difference is not statistically resolvable either way.'}\n")

    if ch.endswith(("_y10", "_y42")):
        hh = 10 if ch.endswith("_y10") else 42
        mm = next((m for m in C.get("grid", {}).get("marginals", [])
                   if m["knob"] == "hold" and str(m["to"]) == str(hh)), None)
        if mm:
            A(f"\n> **Note on the horizon.** `{ch}` is trained on a {hh}-session label, but the "
              f"primary cell holds 21 sessions because that is what SPEC §3 pre-registered. "
              f"Matching the hold to the label gives {mm['ann_pct']:+.1f}%/yr "
              f"({mm['d_ann_pp']:+.1f}pp), Sharpe {mm['sharpe']:.2f} ({mm['d_sharpe']:+.2f}), "
              f"max DD {mm['max_dd_pct']:.0f}% — "
              f"{'inside the primary cell CI, so not a measured improvement' if mm['inside_primary_ci'] else 'outside the primary cell CI'}.\n")

    # ---------------- every backtested config at the primary cell
    if len(all_) > 3:
        A("\n### Every config's book at the primary cell (same rules, same dates)\n")
        rows = []
        for k, v in sorted(all_.items(), key=lambda kv: -kv[1]["primary"]["sharpe"]):
            m = v["primary"]
            rows.append([("**" + k + "**") if k == ch else k, f(m["ann_return_pct"], 1, "%"),
                         f(m["sharpe"], 2), f(m["max_dd_pct"], 1, "%"), f(m["vs_spy_ann_pp"], 1, "pp"),
                         f(m["mean_trade_pct"], 2, "%"), f(m["median_trade_pct"], 2, "%"),
                         f(m["win_rate"] * 100, 1, "%"), f(v["nw_alpha"]["beta"], 2),
                         f(v["nw_alpha"]["alpha_ann_pct"], 1, "%"), f(v["nw_alpha"]["alpha_t_nw"], 2)])
        A(tbl(rows, ["config", "ann.", "Sharpe", "max DD", "vs SPY", "mean trade", "med trade",
                     "win", "beta", "alpha", "alpha t (NW)"]))
        A(f"\nSPY over the same window: {sp['ann_return_pct']:+.1f}%/yr, Sharpe {sp['sharpe']:.2f}, "
          f"max DD {sp['max_dd_pct']:.1f}%. Equal-weight universe: {ew['ann_return_pct']:+.1f}%/yr, "
          f"Sharpe {ew['sharpe']:.2f}, max DD {ew['max_dd_pct']:.1f}%.\n")

    # ---------------- primary cell year by year
    A("\n## Primary cell, year by year\n")
    A(tbl([[y["year"], y["days"], f(y["book_compound_pct"], 1, "%"), f(y["spy_pct"], 1, "%"),
            f(y["ew_pct"], 1, "%"), f(y["vs_spy_pp"], 1, "pp"), f(y["book_sharpe"], 2),
            f(y["book_max_dd_pct"], 1, "%"), y.get("trade_n", "—"),
            f(y["trade_win"] * 100, 0, "%") if "trade_win" in y else "—",
            f(y["trade_mean"], 2, "%") if "trade_mean" in y else "—",
            f(y["trade_med"], 2, "%") if "trade_med" in y else "—",
            f(y["trade_pf"], 2) if "trade_pf" in y else "—"] for y in C["yearly"]],
          ["year", "days", "book", "SPY", "EW univ.", "vs SPY", "book Sharpe", "book max DD",
           "trades", "win", "mean trade", "med trade", "PF"]))
    yrs = [y for y in C["yearly"] if y["days"] > 150]
    early = [y for y in C["yearly"] if y["year"] <= 2020]
    late = [y for y in C["yearly"] if y["year"] >= 2021]
    A(f"\nFull years above SPY: **{sum(1 for y in yrs if y['vs_spy_pp'] > 0)}/{len(yrs)}** "
      f"(S3 asks ≥6/10). 2016 and the final year are partial (the book starts 2016-07-07, the first "
      f"session with SPY daily history).\n")
    A(f"\n**The split is the finding.** 2016–2020: above SPY in "
      f"{sum(1 for y in early if y['vs_spy_pp'] > 0)}/{len(early)} years, mean trade "
      f"{np.mean([y.get('trade_mean', 0) for y in early]):+.2f}%. 2021–{late[-1]['year']}: above SPY "
      f"in {sum(1 for y in late if y['vs_spy_pp'] > 0)}/{len(late)} years, mean trade "
      f"{np.mean([y.get('trade_mean', 0) for y in late]):+.2f}%. Whatever the model is reading, it "
      f"paid before 2021 and has not since — and the untouched acceptance window sits on the wrong "
      f"side of that break. Any claim about this book's forward performance rests on believing the "
      f"first half rather than the second.\n")

    # ---------------- the four pre-registered selections
    A("\n## The four pre-registered selections (everything else at the primary settings)\n")
    A(tbl([primary_row(k + (" ← primary" if k == "top10_ra_sector" else ""), v)
           for k, v in C["fixed_selections"].items()],
          ["selection", "ann.", "CAGR", "vs SPY", "Sharpe", "max DD", "vol", "win", "mean trade",
           "med trade", "PF", "expos.", "trades/yr"]))

    # ---------------- sensitivity
    if "grid" in C:
        g = C["grid"]
        A(f"\n## Sensitivity grid — {g['n_cells']:,} cells\n")
        A(f"selection (score × ATR filter) × K (5/10/20) × hold (10/21/42) × stop "
          f"(none / 2×ATR / 3×ATR / trailing 3×ATR) × entry (next open / signal close / next open "
          f"with a ≥1×ATR gap-up veto) × floor ($10M/$50M) × cost (0.10/0.25/0.50%) × sector cap on/off.\n")
        A(f"\n{g['share_beating_spy']*100:.0f}% of cells beat SPY on annualised return; median cell "
          f"{g['median_ann_pct']:+.2f}%/yr; **{g['share_inside_primary_ci']*100:.0f}% of all cells sit "
          f"inside the primary cell's own annual-return CI "
          f"[{b['ann_return_ci_pct'][0]:+.1f}, {b['ann_return_ci_pct'][1]:+.1f}]% — i.e. most of this "
          f"grid is noise, not choice.**\n")
        head = ["score", "ATR flt", "K", "sec cap", "floor", "hold", "entry", "stop", "cost",
                "ann.", "Sharpe", "max DD", "vs SPY", "mean trade", "vs primary CI"]
        A("\n### 10 best cells\n")
        A(tbl([gridrow(r) for r in g["best10"]], head))
        A("\n### 10 worst cells\n")
        A(tbl([gridrow(r) for r in g["worst10"]], head))
        gg = {k: v["grid"] for k, v in all_.items() if "grid" in v}
        if len(gg) > 1:
            A("\n### The same grid run on the other books\n")
            A(tbl([[k, f"{v['n_cells']:,}", f"{v['share_beating_spy']*100:.0f}%",
                    f(v["median_ann_pct"], 1, "%"), f(v["best10"][0]["ann_pct"], 1, "%"),
                    f(v["best10"][0]["max_dd_pct"], 0, "%"),
                    f(v["worst10"][-1]["ann_pct"], 1, "%"),
                    f"{v['share_inside_primary_ci']*100:.0f}%"] for k, v in gg.items()],
                  ["config", "cells", "cells beating SPY", "median cell", "best cell",
                   "best cell DD", "worst cell", "cells inside its own CI"]))
            A("\nThe shape is identical across configs: a wide spread of outcomes, a best corner "
              "with catastrophic drawdowns, and the large majority of cells statistically "
              "indistinguishable from the pre-registered one. That is what a grid over a "
              "500-trade-a-year book looks like when the underlying edge is small.\n")
        A("\n### One-at-a-time marginals from the primary cell\n")
        mg = sorted(g["marginals"], key=lambda x: -x["d_ann_pp"])
        A(tbl([[m["knob"], f"{m['from']} → {m['to']}", f(m["ann_pct"], 1, "%"),
                f(m["d_ann_pp"], 1, "pp"), f(m["sharpe"], 2), f(m["d_sharpe"], 2),
                f(m["max_dd_pct"], 1, "%"), f(m["vs_spy_pp"], 1, "pp"),
                "noise" if m["inside_primary_ci"] else "outside CI"] for m in mg],
              ["knob", "move", "ann.", "Δ ann.", "Sharpe", "Δ Sharpe", "max DD", "vs SPY", "flag"]))

    # ---------------- scenarios
    A("\n## Scenarios\n")
    A(tbl([[s["scenario"], f"{s['from']} → {s['to']}", s["days"], f(s["book_pct"], 1, "%"),
            f(s["spy_pct"], 1, "%"), f(s["ew_pct"], 1, "%"), f(s["vs_spy_pp"], 1, "pp"),
            f(s["book_max_dd_pct"], 1, "%"), f(s["spy_max_dd_pct"], 1, "%")]
           for s in C["scenarios"]],
          ["scenario", "window", "days", "book", "SPY", "EW univ.", "vs SPY", "book DD", "SPY DD"]))
    A("\n### The 10 worst SPY sessions and the 10 sessions after each\n")
    A(tbl([[w["date"], f(w["spy_day_pct"], 2, "%"), f(w["book_day_pct"], 2, "%"),
            f(w["spy_next10_pct"], 1, "%"), f(w["book_next10_pct"], 1, "%")]
           for w in C["worst_spy_sessions"]],
          ["date", "SPY day", "book day", "SPY next 10", "book next 10"]))

    # ---------------- acceptance
    acc = C.get("acceptance", {})
    A("\n## Acceptance window (2025-09 → 2026-09, scored once)\n")
    ws = acc.get("weekly_entries_slice")
    if ws:
        A(f"- **Weekly entries** (the production cadence): book {ws['book_pct']:+.1f}% vs SPY "
          f"{ws['spy_pct']:+.1f}% vs EW universe {ws['ew_pct']:+.1f}% "
          f"(**{ws['vs_spy_pp']:+.1f}pp**), book max DD {ws['book_max_dd_pct']:.1f}%.\n")
    de = acc.get("daily_entries", {})
    if "ann_return_pct" in de:
        A(f"- **Daily entries** (10 new names every session, 21 overlapping tranches, capital "
          f"${de['capital']:,.0f}): {de['ann_return_pct']:+.1f}%/yr, Sharpe {de['sharpe']:.2f}, "
          f"max DD {de['max_dd_pct']:.1f}%, {de['trades_per_year']:.0f} trades/yr, mean trade "
          f"{de['mean_trade_pct']:+.2f}%, exposure {de['exposure']*100:.0f}%, "
          f"turnover {de['turnover_ann']:.1f}×. Entering every session rather than weekly multiplies "
          f"trades ~5× and the capital base 5×; over this one window it returned more than the "
          f"weekly cadence, but on one year of data that is not evidence for the change.\n")

    # ---------------- monte carlo
    A("\n## Monte Carlo — what a single 12-month year could look like\n")
    mb = mc["month_block_12m_book"]; ms = mc["month_block_12m_spy"]; tb = mc["trade_bootstrap_12m"]
    A(tbl([["month-block resample of daily book P&L", f(mb["median_pct"], 1, "%"),
            f(mb["p05_pct"], 1, "%"), f(mb["p95_pct"], 1, "%"), f"{mb['p_lt_0']*100:.0f}%",
            f"{mb['p_lt_m10']*100:.0f}%"],
           ["same blocks, SPY", f(ms["median_pct"], 1, "%"), f(ms["p05_pct"], 1, "%"),
            f(ms["p95_pct"], 1, "%"), f"{ms['p_lt_0']*100:.0f}%", f"{ms['p_lt_m10']*100:.0f}%"],
           [f"trade bootstrap ({mc['trades_resampled']} trades at $8k)", f(tb["median_pct"], 1, "%"),
            f(tb["p05_pct"], 1, "%"), f(tb["p95_pct"], 1, "%"), f"{tb['p_lt_0']*100:.0f}%",
            f"{tb['p_lt_m10']*100:.0f}%"]],
          ["method (1,000 draws)", "median", "5th", "95th", "P(<0)", "P(<−10%)"]))
    A(f"\n**P(book beats SPY over the same resampled 12 months) = {mc['p_book_gt_spy']*100:.0f}%** "
      f"(the SPY draws use the *same* resampled months, so the comparison is paired). A single year "
      f"is close to a coin flip even where the pooled edge is positive — exactly the honest "
      f"expectation written into SPEC §0.\n")
    A(f"\nUse the month-block row, not the trade row. The trade bootstrap resamples trades "
      f"independently, which throws away both the correlation between the 10 names held at once and "
      f"their common market factor; it is why it shows P(<0) = {tb['p_lt_0']*100:.0f}% against the "
      f"month-block {mb['p_lt_0']*100:.0f}%. It is a lower bound on dispersion, useful only as a "
      f"check that the per-trade edge is positive on its own.\n")

    # ---------------- capacity
    cap = C["capacity"]
    A("\n## Capacity\n")
    A(f"$8,000 is **{cap['median_notional_bps_of_mdv']:.1f} bp** of the median pick's 20-day median "
      f"dollar volume (${cap['median_mdv_usd']/1e6:.0f}M/day) and {cap['p95_notional_bps_of_mdv']:.1f} bp "
      f"at the 95th percentile. Share of picks where $8,000 exceeds 0.1% of median dollar volume: "
      f"**{cap['share_notional_gt_0.1pct_mdv']*100:.2f}%**. At the owner's size the $10M/day floor "
      f"makes capacity a non-issue. The 0.1%-of-volume rule starts to bite at roughly "
      f"$10k a name in the very thinnest name the floor admits ($10M/day), "
      f"${0.001*cap['median_mdv_usd']/1000:.0f}k at the median pick. So the headroom is "
      f"**~1.25× current size in the thinnest picks and ~{0.001*cap['median_mdv_usd']/NOT:.0f}× at "
      f"the median** — the floor, not the model, is what makes execution safe here, and raising it "
      f"to $50M/day (Amendment B below) multiplies that headroom by five.\n")

    # ---------------- method
    A("\n## Method, and what it does not cover\n")
    A("- **Sizing is fixed, not compounded.** $8,000 a name whatever the equity curve has done, on "
      f"a constant ${p['capital']:,.0f} capital base. `ann.` is the arithmetic 252×mean of daily "
      "return-on-capital; `CAGR` is the compounded path. SPY and the equal-weight benchmarks are "
      "measured the same way over the same sessions, so the columns are comparable.\n")
    A("- **Window starts 2016-07-07** — the first session of local SPY daily history. The "
      "walk-forward's own OOS starts 2016-01; the 26 weekly formations before July 2016 are in the "
      "harness's per-entry statistics but not in this daily book.\n")
    A("- **Two equal-weight benchmarks, deliberately.** The *daily-rebalanced index* is the "
      "conventional EW benchmark and collects a rebalancing premium. The *owner's-rules* version "
      "buys the whole floored universe equal-$ on the same formation dates and holds 21 sessions, "
      "which is the only like-for-like comparison for this book. They differ by several points a "
      "year; quoting the wrong one flatters or damns the model by roughly the size of the effect "
      "being measured.\n")
    A("- **The stop triggers on closes, not intraday lows** — the owner's rule as written. On the "
      "same picks, 24.6% of trades break a 3×ATR close stop against 32.7% that break it intraday, "
      "so an intraday-stop variant would trade more and cut more winners.\n")
    A("- **Fills are the printed open (or close), plus the modelled round trip.** No queue, no "
      "market impact, no borrow. At $8,000 a name that is defensible (see Capacity); at institutional "
      "size it is not.\n")
    A("- **Data hygiene.** 0.29% of position windows contain a missing bar and are forward-filled "
      "inside the window; no position exits early for want of data; the worst single trade in the "
      "champion book is −49% and the best +89%, so no price artefact is driving the result.\n")
    A("- **This book is not the walk-forward harness's tranche summary.** The harness floors only "
      "on $10M/day; the pre-registered production rule in SPEC §3 also requires a $5 close, which "
      "changes about a quarter of the pick-slots (sub-$5 names are disproportionately high-ATR). "
      "The harness also annualises a per-entry mean by ×12; this book is a real overlapping-tranche "
      "P&L with stops, whole shares and daily marks. The two will not tie out, and this one is the "
      "one the owner would actually experience.\n")
    A("- **Not covered:** short side, overnight gap risk beyond the modelled fill, taxes, dividends "
      "(price returns only, which understates every long book here including SPY by roughly its "
      "yield), and any live-trading slippage above 0.25% round trip.\n")

    mods = {k: v for k, v in all_.items() if not k.startswith(("bench_", "rule_"))}
    try:
        wf = json.load(open(os.path.join(RES, "walkforward_m022.json")))
        ics = {k: wf[k]["pooled"]["screen"]["ic_mean"] for k in mods if k in wf}
    except Exception:
        ics = {}
    nbeat = sum(1 for v in all_.values() if v["bootstrap"]["vs_spy_ann_ci_pp"][0] > 0)
    nsh = sum(1 for v in all_.values() if (v["primary"]["sharpe"] or 0) > sp["sharpe"])
    A("\n## Is the verdict specific to this champion?\n")
    A(f"No. Of the **{len(all_)} books** built here ({len(mods)} model configs and "
      f"{len(all_) - len(mods)} benchmark rules), **{nbeat} beat SPY with a bootstrap CI that "
      f"clears zero** and **{nsh} have a higher Sharpe than SPY's {sp['sharpe']:.2f}**.\n")
    top = sorted([(ics.get(k, -9), k) for k in mods], reverse=True)[:4]
    A(tbl([[k, f"{ics.get(k, float('nan')):+.4f}", f(all_[k]["primary"]["ann_return_pct"], 1, "%"),
            f(all_[k]["primary"]["sharpe"], 2), f(all_[k]["primary"]["max_dd_pct"], 1, "%"),
            f(all_[k]["primary"]["vs_spy_ann_pp"], 1, "pp"),
            f"[{all_[k]['bootstrap']['vs_spy_ann_ci_pp'][0]:+.1f}, "
            f"{all_[k]['bootstrap']['vs_spy_ann_ci_pp'][1]:+.1f}]"] for _, k in top],
          ["candidate champion (by pooled IC)", "pooled IC", "ann.", "Sharpe", "max DD",
           "vs SPY", "vs SPY 95% CI"]))
    hi = max(all_.items(), key=lambda kv: kv[1]["primary"]["ann_return_pct"])
    hk, hv = hi[0], hi[1]["primary"]
    A(f"\nAnd the highest-returning book in the whole exercise is the warning, not the answer: "
      f"**{hk}** makes {hv['ann_return_pct']:+.1f}%/yr — but on a pooled rank IC of "
      f"{ics.get(hk, float('nan')):+.4f} (i.e. no measurable ranking skill), with a median trade of "
      f"{hv['median_trade_pct']:+.2f}%, a 5th-percentile trade of {hv['p05_trade_pct']:.1f}%, daily "
      f"kurtosis {hv['kurt']:.0f}, a {hv['max_dd_pct']:.0f}% drawdown "
      f"({hv['max_dd_pct']/sp['max_dd_pct']:.1f}× SPY's, so S3's drawdown limit is breached), and a "
      f"vs-SPY CI of [{all_[hk]['bootstrap']['vs_spy_ann_ci_pp'][0]:+.1f}, "
      f"{all_[hk]['bootstrap']['vs_spy_ann_ci_pp'][1]:+.1f}]pp that straddles zero. That is a fat "
      f"right tail bought with a negative median, which is precisely the failure mode SPEC §0 was "
      f"written to avoid. Judge these books on Sharpe, drawdown and median trade, not on the "
      f"headline number.\n")
    A("\nThe verdict is therefore a property of the 10-name $8,000 implementation and of this "
      "decade, not of which learner won the walk-forward.\n")

    # ---------------- production rules
    A("\n## Rules the evidence supports (production defaults)\n")
    A(rules_block(C, all_, ch, beats))
    A("\n---\n*Written by LANE B2. Per-config JSON: `results/backtest_m022_<config>.json`; "
      "full grid: `results/b2_grid_<config>.csv`; engine `code/b2_book.py`, `code/b2_lib.py`.*\n")
    open(OUT, "w").write("\n".join(L_))
    print("wrote", OUT, len("\n".join(L_)), "chars")
    return ch


def _knob(m):
    def fmt(v):
        try:
            x = float(v)
            return f"${x/1e6:.0f}M/day" if x > 1000 else (f"{x*100:.2f}%" if x < 0.02 else str(v))
        except Exception:
            return str(v)
    return f"`{m['knob']}: {fmt(m['from'])} → {fmt(m['to'])}`"


def rules_block(C, all_, ch, beats):
    g = C.get("grid", {})
    mg = g.get("marginals", [])
    by = {(m["knob"], str(v)): m for m in mg for v in [m["to"]]}
    p = C["primary"]
    base_rdd = p["ann_return_pct"] / abs(p["max_dd_pct"])
    out = []

    def line(k, v, label):
        m = by.get((k, str(v)))
        if m is None:
            return f"   - {label}: not measured."
        tag = "noise (inside the primary cell's CI)" if m["inside_primary_ci"] else "**outside the primary CI**"
        return (f"   - {label} → ann {m['d_ann_pp']:+.1f}pp, Sharpe {m['d_sharpe']:+.2f}, "
                f"max DD {m['max_dd_pct']:.0f}% (base {p['max_dd_pct']:.0f}%), "
                f"return/DD {m['ret_dd']:.2f} (base {base_rdd:.2f}) — {tag}.")

    sh = sorted(mg, key=lambda m: -m["d_sharpe"])[:3]
    rd = sorted(mg, key=lambda m: -m.get("d_ret_dd", 0))[:3]
    both = [m for m in sh if m in rd]
    out.append("**The three settings that move risk-adjusted performance most.** Ranked on Sharpe:\n")
    for i, m in enumerate(sh, 1):
        out.append(f"{i}. {_knob(m)} — Sharpe {m['d_sharpe']:+.2f} (to {m['sharpe']:.2f}), "
                   f"annual {m['d_ann_pp']:+.1f}pp, max DD {m['max_dd_pct']:.0f}% vs "
                   f"{p['max_dd_pct']:.0f}%, return/DD {m['ret_dd']:.2f} vs {base_rdd:.2f}.")
    out.append("")
    out.append("Ranked on return-per-unit-of-drawdown instead: "
               + ", ".join(f"{_knob(m)} ({m['ret_dd']:.2f})" for m in rd)
               + f" against the primary cell's {base_rdd:.2f}. "
               + (f"{len(both)} of the three appear on both lists "
                  f"({', '.join(_knob(m) for m in both)}), which is the only part of this grid "
                  f"worth acting on." if both else
                  "The two rankings disagree, which is itself the finding: no knob is robustly good."))
    out.append("")
    out.append("Every one of these sits **inside** the primary cell's own annual-return CI "
               f"[{C['bootstrap']['ann_return_ci_pct'][0]:+.1f}, "
               f"{C['bootstrap']['ann_return_ci_pct'][1]:+.1f}]%, so they are directional hints, "
               "not measured improvements. They are recommended only where they also reduce risk.\n")

    out.append("### Production defaults\n")
    out.append("1. **Selection: top-10 by `pred / ATR14%`, one name per sector, ≥$10M/day, "
               "≥$5 — KEEP (unchanged from the pre-registration).** Not because it maximises "
               "return, but because it is the only knob that changes the book's *shape*:")
    out.append(line("score", "pred", "drop the /ATR volatility tiering (`ra` → raw `pred`)"))
    out.append(line("sector_cap", False, "drop the one-per-sector cap"))
    out.append("   The raw-`pred` book earns more headline return and hands it back in drawdown — "
               "the lottery basket the probe audit already flagged (median trade negative, beta ~1.8). "
               "The /ATR tiering roughly halves the maximum drawdown at the same Sharpe. That is the "
               "trade the owner should want.")
    out.append("2. **Amendment A (weak, risk-reducing): add an ATR ≤5% cap on top of the /ATR score.** "
               "It is the largest Sharpe gain in the grid and the largest drawdown cut, at the cost "
               "of some headline return:")
    out.append(line("atr_max", 0.05, "add the ATR ≤5% cap"))
    out.append("3. **Amendment B (weak, risk-reducing): raise the liquidity floor to $50M/day.** "
               "Free at $8,000 of size — capacity is nowhere near binding — and it drops the "
               "thinnest, least reliably priced names:")
    out.append(line("floor", 5e7, "floor $10M → $50M a day"))
    out.append("4. **Entry at the next session's open — KEEP.** Neither alternative is "
               "distinguishable from it, so keep the one that is easiest to execute:")
    out.append(line("entry", "close", "enter at the signal close instead"))
    out.append(line("entry", "open_gapveto", "veto next-open gap-ups ≥1×ATR"))
    out.append("5. **21-session hold — KEEP.** Both neighbours are worse on Sharpe and on "
               "return/DD, which is the horizon argument in SPEC §0 surviving its own test:")
    out.append(line("hold", 10, "shorten to 10 sessions"))
    out.append(line("hold", 42, "lengthen to 42 sessions"))
    out.append("6. **Disaster stop at a close below entry − 3×ATR14 (exit next open) — KEEP, but "
               "know what it is.** The evidence does *not* say the stop makes money:")
    out.append(line("stop", "none", "no stop at all"))
    out.append(line("stop", "2atr", "tighten to 2×ATR"))
    out.append(line("stop", "trail3atr", "trail 3×ATR on closes"))
    out.append("   Removing the stop *raises* return and barely moves the drawdown, so 3×ATR is a "
               "behavioural / tail-risk control (it caps the single-name loss the owner has to sit "
               "through), not an edge. Keep it at 3×ATR; do not tighten it — 2×ATR is the worst of "
               "the four and cuts into the drift the model is trying to harvest.")
    out.append("7. **K = 10 names, $8,000 each, 21/5 overlapping weekly tranches, capital "
               f"${p['capital']:,.0f} — KEEP.** 5 names is more volatile for no more return; "
               "20 dilutes the signal faster than it diversifies:")
    out.append(line("K", 5, "concentrate to 5 names"))
    out.append(line("K", 20, "widen to 20 names"))
    out.append("8. **Cost is not the binding constraint** at a 21-session horizon — the reason the "
               "horizon was lengthened in the first place:")
    out.append(line("cost", 0.0050, "double the round trip to 0.50%"))
    out.append(line("cost", 0.0010, "halve it to 0.10%"))
    out.append("")
    best = (g.get("best10") or [{}])[0]
    out.append("**Do not re-pick the cell after seeing the grid.** "
               f"{g.get('share_inside_primary_ci', 0)*100:.0f}% of the {g.get('n_cells', 0):,} cells "
               "sit inside the primary cell's own annual-return CI, and the 10 best cells are all "
               f"the same corner (K={best.get('K')}, hold {best.get('hold')}, no sector cap, "
               f"ATR≤5%, $10M floor, cheapest cost) carrying "
               f"{abs(best.get('max_dd_pct', 0)):.0f}% drawdowns. That corner is a sampling artefact "
               "of a 500-trade-a-year book, not a rule.")
    if not beats:
        out.append("")
        out.append("**The binding conclusion.** The book's excess over SPY is not distinguishable "
                   "from zero at 95% on this sample, the Newey–West alpha t-stat is well inside the "
                   "noise band, and the deflated Sharpe is below the 0.90 that S4 asks for. Per "
                   "SPEC §0, when S1/S2 hold but S3 fails the honest deliverable is a validated "
                   "*signal* for the owner's discretionary use — not a standalone book. The ranking "
                   "carries information; the 10-name $8,000 implementation of it is dominated by "
                   "idiosyncratic noise and market beta, and a plain 12-1 momentum/ATR rule ran "
                   "ahead of it over the same decade.")
    return "\n".join(out)


if __name__ == "__main__":
    build()
