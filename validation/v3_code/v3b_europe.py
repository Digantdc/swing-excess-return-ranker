#!/usr/bin/env python3
"""Lane V3b — Europe-bloc back-test under PRODUCTION as-of semantics.

code/score_global.py scores each market on ITS OWN last complete session and then pools the eleven
continental-European markets into one cross-section. The 11 markets do not share a session grid, so
pooling on an exact common fdate (the naive simulation) understates the pool. Here each reference
date takes, for every market, that market's latest formation date within the preceding 7 days —
which is what the production scorer does — and then applies the published rule verbatim:
    sort by score/ATR desc -> drop_duplicates(sector) -> walk with a cap of 3 per country -> stop at 10
Published only when >= 60 eligible names AND the S1g markets hold more than half of them.

Output: validation/v3b_europe.json
"""
import json, os, sys, time, warnings
warnings.filterwarnings("ignore", category=FutureWarning)
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v3_global_part2 import load_eval, month_block_boot, ACCEPT, ROOT

OUT = os.path.join(ROOT, "validation", "v3b_europe.json")
EUROPE = ["Germany", "France", "Switzerland", "Netherlands", "Italy", "Spain", "Sweden",
          "Denmark", "Norway", "Poland", "Finland"]
WINDOW = pd.Timedelta(days=7)


def log(m):
    print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)


def picks_of(day, cap=3, k=10):
    ele = day.sort_values("ra", ascending=False, kind="stable")
    out, per_c = [], {}
    for idx, r in ele.drop_duplicates("sector").iterrows():
        if per_c.get(r.market, 0) >= cap:
            continue
        out.append(idx)
        per_c[r.market] = per_c.get(r.market, 0) + 1
        if len(out) == k:
            break
    return out


def run(eu, s1, unmeasured, notfit, tag, cap=3, k=10, require_s1_majority=True, sector_backfill=False):
    rows = []
    for ref, day in eu.groupby("ref", observed=True):
        tot = len(day)
        s1n = int(day.market.isin(s1).sum())
        if tot < 60 or (require_s1_majority and not (s1n > tot / 2)):
            continue
        if sector_backfill:  # the rule as WRITTEN in SPEC: one per sector but keep filling to k
            ele = day.sort_values("ra", ascending=False, kind="stable")
            idx, used_s, per_c = [], set(), {}
            for i, r in ele.iterrows():
                if r.sector in used_s or per_c.get(r.market, 0) >= cap:
                    continue
                idx.append(i); used_s.add(r.sector); per_c[r.market] = per_c.get(r.market, 0) + 1
                if len(idx) == k:
                    break
        else:
            idx = picks_of(day, cap, k)
        t = day.loc[idx]
        rows.append({"ref": ref, "pool": tot, "n": len(t), "ex": t.y.mean(),
                     "n_mkts_present": day.market.nunique(), "n_sectors_present": day.sector.nunique(),
                     "n_unmeasured": int(t.market.isin(unmeasured).sum()),
                     "n_notfit": int(t.market.isin(notfit).sum()),
                     "countries": ",".join(sorted(t.market.unique()))})
    P = pd.DataFrame(rows).set_index("ref").sort_index()
    ci = month_block_boot(P.ex)
    yrs = P.groupby(P.index.year).ex.mean()
    return {
        "tag": tag, "dates": int(len(P)), "median_pool": float(P.pool.median()),
        "mean_markets_present": float(P.n_mkts_present.mean()),
        "mean_sectors_present": float(P.n_sectors_present.mean()),
        "mean_names_in_list": float(P.n.mean()),
        "share_dates_short_of_10": float((P.n < k).mean()),
        "list_length_counts": {str(int(a)): int(b) for a, b in P.n.value_counts().sort_index().items()},
        "excess_mean_pct": float(P.ex.mean() * 100), "excess_ci_pct": [x * 100 for x in ci],
        "excess_median_pct": float(P.ex.median() * 100),
        "S2g_on_the_bloc_list": bool(P.ex.mean() * 100 >= 0.8 and ci[0] * 100 > 0),
        "excess_by_year_pct": {str(a): round(float(b) * 100, 3) for a, b in yrs.items()},
        "years_positive": int((yrs > 0).sum()), "n_years": int(len(yrs)),
        "share_of_list_from_markets_with_no_measured_IC": float(P.n_unmeasured.sum() / P.n.sum()),
        "share_of_list_from_NOT_FIT_markets": float(P.n_notfit.sum() / P.n.sum()),
        "country_frequency": {a: int(b) for a, b in
                              pd.Series(",".join(P.countries).split(",")).value_counts().items()}}


def main():
    g = json.load(open(os.path.join(ROOT, "validation", "v3b_gates_bloc.json")))["gates"]
    champ = json.load(open(os.path.join(ROOT, "results", "global", "champion.json")))["champion"]
    s1 = sorted(m for m in EUROPE if g.get(m, {}).get("S1g_code"))
    unmeasured = [m for m in EUROPE if m not in g]
    notfit = [m for m in EUROPE if g.get(m, {}).get("status_code") == "NOT FIT"]

    d = load_eval(champ)
    eu = d[d.market.isin(EUROPE) & d.pred.notna() & (d.fdate < ACCEPT) & (d.daily == 0)].copy()
    del d
    eu["market"] = eu.market.astype(str)
    eu["sector"] = eu.sector.astype(str)
    eu["ra"] = eu.pred / eu.atr_pct14.clip(lower=0.01)

    # reference grid = the market with the most formation dates (the densest European calendar)
    counts = eu.groupby("market").fdate.nunique()
    ref_mkt = counts.idxmax()
    refs = np.sort(eu.loc[eu.market == ref_mkt, "fdate"].unique())
    log(f"reference grid = {ref_mkt} ({len(refs)} dates); pool markets {sorted(counts.index)}")

    # map each (market, fdate) to the reference date it would be scored against
    md = eu[["market", "fdate"]].drop_duplicates().sort_values("fdate")
    rr = pd.DataFrame({"ref": refs}).sort_values("ref")
    m = pd.merge_asof(md, rr, left_on="fdate", right_on="ref", direction="forward",
                      tolerance=WINDOW)
    m = m.dropna(subset=["ref"])
    # keep only each market's LATEST fdate per reference date
    m = m.sort_values(["market", "ref", "fdate"]).drop_duplicates(["market", "ref"], keep="last")
    eu = eu.merge(m, on=["market", "fdate"], how="inner")
    log(f"as-of pool: {len(eu):,} rows on {eu.ref.nunique()} reference dates")

    out = {"meta": {"ts": time.strftime("%Y-%m-%d %H:%M"), "champion": champ,
                    "reference_grid": str(ref_mkt), "window_days": 7,
                    "note": "each market contributes its latest formation date within 7 days of the "
                            "reference date, mirroring code/score_global.py's per-market as-of scoring"},
           "S1g_markets": s1, "markets_with_no_measured_IC": unmeasured, "NOT_FIT_markets": notfit,
           "variants": {}}

    out["variants"]["as_published"] = run(eu, s1, unmeasured, notfit, "as published (score_global.py)")
    out["variants"]["sector_backfill_fix"] = run(eu, s1, unmeasured, notfit,
                                                 "one per sector but keep filling to 10", sector_backfill=True)
    eu2 = eu[eu.market.isin(s1)]
    out["variants"]["S1g_markets_only"] = run(eu2, s1, unmeasured, notfit,
                                              "bloc restricted to the S1g markets", sector_backfill=True)
    for k, v in out["variants"].items():
        log(f"{k:22s} dates {v['dates']:4d} pool {v['median_pool']:5.0f} names {v['mean_names_in_list']:4.1f} "
            f"| excess {v['excess_mean_pct']:+.2f}% CI [{v['excess_ci_pct'][0]:+.2f},{v['excess_ci_pct'][1]:+.2f}] "
            f"S2g {v['S2g_on_the_bloc_list']} | unmeasured {v['share_of_list_from_markets_with_no_measured_IC']*100:.0f}% "
            f"NOT-FIT {v['share_of_list_from_NOT_FIT_markets']*100:.0f}%")
    json.dump(out, open(OUT, "w"), indent=1, default=str)
    log(f"wrote {OUT}")


if __name__ == "__main__":
    main()
