#!/usr/bin/env python3
"""Lane V3b — V3-9 (bloc composition) + V3-10 (gate logic vs SPEC wording), with independent code.

(1) Re-derives S1g / S2g / S5g / status per market from Lane V3b's OWN replication numbers under
    (a) the logic in code/wf_global.py:gates() and (b) the literal SPEC §4.2 wording, and lists the
    markets that receive no status at all.
(2) Reconstructs the Europe-bloc publication rule in code/score_global.py (11 continental markets,
    one per sector, <= 3 per country, published when >= 60 eligible names AND the S1g markets hold a
    majority of them) and back-tests the bloc list it would have published, 2019-01 -> 2025-08.

Output: validation/v3b_gates_bloc.json
"""
import json, os, sys, time, warnings
warnings.filterwarnings("ignore", category=FutureWarning)
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v3_global_part2 import load_eval, month_block_boot, grouped_ic, ACCEPT, ROOT

OUT = os.path.join(ROOT, "validation", "v3b_gates_bloc.json")
EUROPE = ["Germany", "France", "Switzerland", "Netherlands", "Italy", "Spain", "Sweden",
          "Denmark", "Norway", "Poland", "Finland"]


def log(m):
    print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)


def europe_picks(day):
    """Exactly the rule in code/score_global.py: sort by score_ra desc, keep one name per SECTOR
    (drop_duplicates BEFORE the country cap), then walk the list with a cap of 3 per country, stop at 10."""
    ele = day.sort_values("ra", ascending=False, kind="stable")
    cand = ele.drop_duplicates("sector")
    picks, per_c = [], {}
    for _, r in cand.iterrows():
        if per_c.get(r.market, 0) >= 3:
            continue
        picks.append(r.name)
        per_c[r.market] = per_c.get(r.market, 0) + 1
        if len(picks) == 10:
            break
    return picks


def main():
    me = json.load(open(os.path.join(ROOT, "validation", "v3_global_part2.json")))
    dev = json.load(open(os.path.join(ROOT, "results", "global", "champion.json")))
    out = {"meta": {"ts": time.strftime("%Y-%m-%d %H:%M"),
                    "source": "gates re-derived from validation/v3_global_part2.json (Lane V3b's own numbers); "
                              "code/wf_global.py and code/score_global.py read, never imported"},
           "gates": {}, "gate_logic_deviations": [], "no_status": [], "europe_bloc": {}}

    for mk, v in me["per_market"].items():
        if "screen" not in v:
            out["no_status"].append({"market": mk, "reason": v["reason"],
                                     "names_per_date_median": v["names_per_date_median"],
                                     "in_developer_champion_json": mk in dev["status"],
                                     "in_developer_report_section3": False,
                                     "still_feeds_the_Europe_bloc": mk in EUROPE})
            continue
        s, ra = v["screen"], v["top10_ra_sector"]
        acc = me["acceptance"].get(mk, {})
        accex = acc.get("excess_mean_pct")
        # (a) as coded in wf_global.gates()
        S1_code = bool(s["ic_mean"] >= 0.02 and s["ic_ci"][0] > 0 and s["ic_years_pos"] >= min(5, s["n_years"]))
        S2_code = bool(ra["excess_mean_pct"] >= 0.8 and ra["excess_ci_pct"][0] > 0)
        S5_code = bool((accex if accex is not None else -1) > 0)
        st_code = "COVERED" if (S1_code and S2_code and v["names_per_date_median"] >= 60) else (
            "SIGNAL-ONLY" if S1_code else "NOT FIT")
        # (b) literal SPEC §4.2: "IC > 0 in >= 5/7 years"; "S5g: acceptance same sign"
        S1_spec = bool(s["ic_mean"] >= 0.02 and s["ic_ci"][0] > 0 and s["ic_years_pos"] >= 5)
        S5_spec = bool(accex is not None and np.sign(accex) == np.sign(ra["excess_mean_pct"]) and accex != 0)
        st_spec = "COVERED" if (S1_spec and S2_code and v["names_per_date_median"] >= 60) else (
            "SIGNAL-ONLY" if S1_spec else "NOT FIT")
        g = {"ic_mean": s["ic_mean"], "ic_ci": s["ic_ci"], "ic_years_pos": s["ic_years_pos"],
             "n_years": s["n_years"], "excess_pct": ra["excess_mean_pct"], "excess_ci_pct": ra["excess_ci_pct"],
             "accept_excess_pct": accex, "names_per_date_median": v["names_per_date_median"],
             "S1g_code": S1_code, "S2g_code": S2_code, "S5g_code": S5_code, "status_code": st_code,
             "S1g_spec": S1_spec, "S5g_spec": S5_spec, "status_spec": st_spec,
             "developer_status": dev["status"].get(mk, {}).get("status"),
             "matches_developer": bool(dev["status"].get(mk, {}).get("status") == st_code and
                                       dev["status"].get(mk, {}).get("S1g") == S1_code and
                                       dev["status"].get(mk, {}).get("S2g") == S2_code and
                                       dev["status"].get(mk, {}).get("S5g") == S5_code)}
        out["gates"][mk] = g
        if S1_code != S1_spec or S5_code != S5_spec or st_code != st_spec:
            out["gate_logic_deviations"].append(
                {"market": mk, "S1g_code": S1_code, "S1g_spec": S1_spec, "S5g_code": S5_code,
                 "S5g_spec": S5_spec, "status_code": st_code, "status_spec": st_spec,
                 "why": ("S1g: wf_global uses ic_years_pos >= min(5, n_years) — for a market with fewer than 7 OOS "
                         f"years ({s['n_years']}) that is weaker than the SPEC's '>= 5/7'. " if S1_code != S1_spec else "") +
                        ("S5g: wf_global tests acceptance excess > 0; SPEC §4.2 says 'acceptance same sign' as the "
                         "OOS estimate. " if S5_code != S5_spec else "")})

    out["gates_match_developer"] = all(g["matches_developer"] for g in out["gates"].values())
    log(f"gates re-derived for {len(out['gates'])} markets; match developer = {out['gates_match_developer']}; "
        f"no-status markets {[x['market'] for x in out['no_status']]}; "
        f"logic deviations {[x['market'] for x in out['gate_logic_deviations']]}")

    # ---------------- Europe bloc
    d = load_eval(dev["champion"])
    eu = d[d.market.isin(EUROPE) & d.pred.notna() & (d.fdate < ACCEPT) & (d.daily == 0)].copy()
    eu["ra"] = eu.pred / eu.atr_pct14.clip(lower=0.01)
    eu["market"] = eu.market.astype(str)
    eu["sector"] = eu.sector.astype(str)
    s1_markets = sorted(m for m in EUROPE if out["gates"].get(m, {}).get("S1g_code"))
    measured = sorted(m for m in EUROPE if m in out["gates"])
    log(f"Europe rows {len(eu):,}; S1g markets {s1_markets}; measured {measured}")

    cnt = eu.groupby(["fdate", "market"], observed=True).size().unstack(fill_value=0)
    tot = cnt.sum(axis=1)
    s1n = cnt[[m for m in s1_markets if m in cnt.columns]].sum(axis=1)
    unmeasured = [m for m in EUROPE if m not in out["gates"]]
    unn = cnt[[m for m in unmeasured if m in cnt.columns]].sum(axis=1)
    covered = (tot >= 60) & (s1n > tot / 2)
    out["europe_bloc"] = {
        "markets": EUROPE, "S1g_markets": s1_markets,
        "markets_with_no_measured_IC": unmeasured,
        "dates": int(len(tot)),
        "median_eligible_names": float(tot.median()),
        "median_share_from_S1g_markets": float((s1n / tot).median()),
        "median_share_from_unmeasured_markets": float((unn / tot).median()),
        "share_of_dates_publishing_a_list": float(covered.mean()),
        "publish_rule_source": "code/score_global.py (>= 60 eligible AND S1g markets hold > half the eligible "
                               "names) — NOT the SPEC §4.2 per-market rule S1g AND S2g AND >= 60 names",
        "n_markets_in_bloc_passing_S2g": int(sum(1 for m in EUROPE if out["gates"].get(m, {}).get("S2g_code"))),
    }

    rows = []
    for fd, day in eu.groupby("fdate", observed=True):
        if not covered.loc[fd]:
            continue
        idx = europe_picks(day)
        t = day.loc[idx]
        rows.append({"fdate": fd, "n": len(t), "ex": t.y.mean(), "raw": t.raw.mean(),
                     "atr": t.atr_pct14.median(),
                     "n_countries": t.market.nunique(),
                     "n_unmeasured": int(t.market.isin(unmeasured).sum()),
                     "n_notfit": int(t.market.isin([m for m in EUROPE
                                                    if out["gates"].get(m, {}).get("status_code") == "NOT FIT"]).sum()),
                     "countries": ",".join(sorted(t.market.unique()))})
    P = pd.DataFrame(rows).set_index("fdate").sort_index()
    yrs = P.groupby(P.index.year).ex.mean()
    ci = month_block_boot(P.ex)
    out["europe_bloc"]["backtest"] = {
        "dates": int(len(P)), "mean_names_in_list": float(P.n.mean()),
        "share_dates_fewer_than_10_names": float((P.n < 10).mean()),
        "excess_mean_pct": float(P.ex.mean() * 100), "excess_ci_pct": [x * 100 for x in ci],
        "excess_median_pct": float(P.ex.median() * 100),
        "S2g_on_the_bloc_list": bool(P.ex.mean() * 100 >= 0.8 and ci[0] * 100 > 0),
        "excess_by_year_pct": {str(k): round(float(v) * 100, 3) for k, v in yrs.items()},
        "years_positive": int((yrs > 0).sum()), "n_years": int(len(yrs)),
        "mean_names_from_unmeasured_markets": float(P.n_unmeasured.mean()),
        "share_of_list_from_unmeasured_markets": float(P.n_unmeasured.sum() / P.n.sum()),
        "mean_names_from_NOT_FIT_markets": float(P.n_notfit.mean()),
        "share_of_list_from_NOT_FIT_markets": float(P.n_notfit.sum() / P.n.sum()),
        "mean_countries_per_list": float(P.n_countries.mean()),
        "country_frequency": {k: int(v) for k, v in
                              pd.Series(",".join(P.countries).split(",")).value_counts().items()},
        "median_list_atr_pct": float(P.atr.median() * 100)}
    b = out["europe_bloc"]["backtest"]
    log(f"Europe bloc: publishes on {out['europe_bloc']['share_of_dates_publishing_a_list']*100:.0f}% of dates; "
        f"list excess {b['excess_mean_pct']:+.2f}% CI [{b['excess_ci_pct'][0]:+.2f},{b['excess_ci_pct'][1]:+.2f}] "
        f"| {b['mean_names_in_list']:.1f} names, {b['share_of_list_from_unmeasured_markets']*100:.0f}% from markets "
        f"with no measured IC, {b['share_of_list_from_NOT_FIT_markets']*100:.0f}% from NOT FIT markets")

    # a cleaner counterfactual: the same bloc rule restricted to the S1g markets
    eu2 = eu[eu.market.isin(s1_markets)]
    rows = []
    for fd, day in eu2.groupby("fdate", observed=True):
        if len(day) < 60:
            continue
        t = day.loc[europe_picks(day)]
        rows.append({"fdate": fd, "n": len(t), "ex": t.y.mean()})
    P2 = pd.DataFrame(rows).set_index("fdate").sort_index()
    ci2 = month_block_boot(P2.ex)
    out["europe_bloc"]["backtest_S1g_markets_only"] = {
        "dates": int(len(P2)), "mean_names_in_list": float(P2.n.mean()),
        "excess_mean_pct": float(P2.ex.mean() * 100), "excess_ci_pct": [x * 100 for x in ci2],
        "S2g_on_the_bloc_list": bool(P2.ex.mean() * 100 >= 0.8 and ci2[0] * 100 > 0)}
    log(f"Europe bloc, S1g markets only: {P2.ex.mean()*100:+.2f}% CI "
        f"[{ci2[0]*100:+.2f},{ci2[1]*100:+.2f}] on {len(P2)} dates")

    json.dump(out, open(OUT, "w"), indent=1, default=str)
    log(f"wrote {OUT}")


if __name__ == "__main__":
    main()
