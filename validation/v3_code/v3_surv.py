#!/usr/bin/env python3
"""Lane V3 — V3-6 / V-S1(b): survivorship inflation on the US champion's own predictions.

SPEC §4.3: "restrict the deep-panel US test rows to the names in today's dashboard universe
(= survivors as of 2026-09-17) and recompute the pooled IC and the production-rule excess;
(survivors - all) is the inflation estimate."

Also measures whether the dashboard universe is a pure survivorship filter or additionally a
curation filter (which would make the estimate a mixture), by checking how many deep-panel names
that are still trading today are absent from it.

Output: validation/v3_surv.json
"""
import json, os, sys, time
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v3_us import (load_eval, read_pred, per_date_ic, month_block_boot, rule_block,
                   paired_boot, LN1E7, ACCEPT, PROD, log)

from pathlib import Path; ROOT = str(Path(__file__).resolve().parents[2])
TV = os.path.dirname(ROOT)
OUT = os.path.join(ROOT, "validation", "v3_surv.json")


def main():
    ev = load_eval()
    inc = read_pred("xgb_A")
    emax = inc.fdate.max()

    uni = pd.read_csv(os.path.join(os.environ.get("COCKPIT_DIR", os.path.join(TV, "sp500-dashboard")), "data", "universe.csv"))
    us = set(uni.loc[uni.region == "US", "symbol"].astype(str))
    log(f"dashboard US universe: {len(us)} symbols")

    p = ev.merge(inc, on=["fdate", "symbol"], how="inner")
    p = p[(p.fdate <= emax) & (p.fdate < ACCEPT) & (p.daily == 0)]
    f = p[p.y.notna() & (p.log_dv20 >= LN1E7)].copy()
    f["ra"] = f.pred / f.atr_pct14.clip(lower=0.01)
    f["surv"] = f.symbol.isin(us)

    out = {"meta": {"ts": time.strftime("%Y-%m-%d %H:%M"), "config": "xgb_A (US champion, unchanged by v2)",
                    "universe_file": "sp500-dashboard/data/universe.csv", "universe_us_names": len(us)}}

    # --- coverage diagnostics: survivorship vs curation
    all_syms = set(f.symbol.unique())
    # "still trading today" proxy: the symbol has a formation row in the last 3 months of the panel
    recent = set(ev.loc[ev.fdate >= (ev.fdate.max() - pd.Timedelta(days=95)), "symbol"].unique())
    live = all_syms & recent
    out["coverage"] = {
        "distinct_symbols_in_floored_oos_pond": len(all_syms),
        "of_which_in_dashboard_universe": len(all_syms & us),
        "share_in_universe": round(len(all_syms & us) / len(all_syms), 4),
        "still_trading_proxy_last95d": len(live),
        "still_trading_and_in_universe": len(live & us),
        "share_of_live_names_kept": round(len(live & us) / max(len(live), 1), 4),
        "note": "a pure survivorship filter would keep ~all still-trading names; a lower share means the "
                "dashboard universe is also a curation (index-membership / coverage) filter, so the "
                "estimate below is survivorship PLUS curation, not survivorship alone",
    }

    res = {}
    series = {}
    for tag, sub in (("all", f), ("survivors", f[f.surv])):
        ics = per_date_ic(sub)
        m, pdm, hx, top = rule_block(sub, PROD)
        yic = ics.groupby(ics.index.year).mean()
        res[tag] = {
            "rows": int(len(sub)), "dates": int(len(ics)),
            "names_per_date_median": float(sub.groupby("fdate").size().median()),
            "ic_mean": float(ics.mean()), "ic_ci": month_block_boot(ics),
            "ic_years_pos": int((yic > 0).sum()), "ic_by_year": {str(k): round(float(v), 4) for k, v in yic.items()},
            "prod_excess_pct": m["excess_mean_pct"], "prod_excess_ci_pct": m["excess_ci_pct"],
            "prod_median_pct": m["excess_median_pct"], "prod_share_neg": m["share_neg"],
            "prod_vs_spy_pct": m["vs_spy_pct"], "prod_median_atr_pct": m["median_atr_pct"],
            "prod_raw_mean_pct": float(pdm.raw.mean() * 100),
        }
        series[tag] = {"ic": ics, "ex": pdm.ex, "raw": pdm.raw}
        log(f"{tag}: rows {len(sub):,} IC {ics.mean():+.5f} excess {m['excess_mean_pct']:+.3f}% raw {pdm.raw.mean()*100:+.3f}%")

    out["views"] = res
    out["inflation_estimate"] = {
        "definition": "survivors minus all, on identical formation dates (paired)",
        "d_ic": {"point": res["survivors"]["ic_mean"] - res["all"]["ic_mean"],
                 **(paired_boot(series["survivors"]["ic"], series["all"]["ic"]) or {})},
        "d_prod_excess_pp": {"point": res["survivors"]["prod_excess_pct"] - res["all"]["prod_excess_pct"],
                             **{k: (v if k != "mean" and k != "ci" else
                                    ([x * 100 for x in v] if k == "ci" else v * 100))
                                for k, v in (paired_boot(series["survivors"]["ex"], series["all"]["ex"]) or {}).items()}},
        "d_prod_raw_pp": {"point": res["survivors"]["prod_raw_mean_pct"] - res["all"]["prod_raw_mean_pct"],
                          **{k: (v if k != "mean" and k != "ci" else
                                 ([x * 100 for x in v] if k == "ci" else v * 100))
                             for k, v in (paired_boot(series["survivors"]["raw"], series["all"]["raw"]) or {}).items()}},
    }
    json.dump(out, open(OUT, "w"), indent=1, default=str)
    log(f"wrote {OUT}")


if __name__ == "__main__":
    main()
