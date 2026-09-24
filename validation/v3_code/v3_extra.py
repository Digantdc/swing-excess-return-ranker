#!/usr/bin/env python3
"""Lane V3 — supplementary US checks:
  (a) variance decomposition of the selection score log(ra) = log(pred) - log(ATR) for a raw-scale
      and a rank-scale configuration, plus the dispersion of ATR itself (tests the report's "~10x" claim);
  (b) S3h robustness: hedged-minus-SPY excluding 2020 and excluding the truncated 2016;
  (c) F6: rank correlation between pooled IC and production-rule excess across configurations;
  (d) an economically meaningful re-expression test that is NOT pre-registered and is labelled post-hoc:
      ens_5 rank score mapped back onto the incumbent's score distribution before dividing by ATR.
Output: validation/v3_extra.json
"""
import json, os, sys, time
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v3_us import (load_eval, read_pred, derive, per_date_ic, month_block_boot, rule_block,
                   LN1E7, ACCEPT, PROD, log)

from pathlib import Path; ROOT = str(Path(__file__).resolve().parents[2])
OUT = os.path.join(ROOT, "validation", "v3_extra.json")


def floored_pooled(preds, ev, emax):
    p = ev.merge(preds, on=["fdate", "symbol"], how="inner")
    p = p[(p.fdate <= emax) & (p.fdate < ACCEPT) & (p.daily == 0)]
    f = p[p.y.notna() & (p.log_dv20 >= LN1E7)].copy()
    f["ra"] = f.pred / f.atr_pct14.clip(lower=0.01)
    return f


def main():
    ev = load_eval()
    inc = read_pred("xgb_A")
    emax = inc.fdate.max()
    out = {"meta": {"ts": time.strftime("%Y-%m-%d %H:%M")}}

    f = floored_pooled(inc, ev, emax)
    atr = f.atr_pct14.clip(lower=0.01)
    g = f.groupby("fdate")
    out["atr_dispersion"] = {
        "p99_over_p50_median": float((g.atr_pct14.quantile(0.99) / g.atr_pct14.quantile(0.50)).median()),
        "p99_over_p01_median": float((g.atr_pct14.quantile(0.99) / g.atr_pct14.quantile(0.01)).median()),
        "p95_over_p05_median": float((g.atr_pct14.quantile(0.95) / g.atr_pct14.quantile(0.05)).median()),
        "sd_log_atr_within_date_median": float(f.assign(la=np.log(atr)).groupby("fdate").la.std().median()),
    }

    # variance decomposition of log(ra) on the POSITIVE-score subset (where the top-10 lives)
    dec = {}
    for name, p in (("xgb_A", inc), ("ens_5", derive("ens_5", ev))):
        ff = floored_pooled(p, ev, emax)
        pos = ff[ff.pred > 0].copy()
        pos["lp"] = np.log(pos.pred)
        pos["la"] = np.log(pos.atr_pct14.clip(lower=0.01))
        sub = pos.groupby("fdate").agg(sd_lp=("lp", "std"), sd_la=("la", "std"))
        cv = pos.groupby("fdate")[["lp", "la"]].corr().unstack().iloc[:, 1]
        dec[name] = {"share_pred_positive": float((ff.pred > 0).mean()),
                     "median_sd_log_pred": float(sub.sd_lp.median()),
                     "median_sd_log_atr": float(sub.sd_la.median()),
                     "ratio_sd_logpred_over_sd_logatr": float((sub.sd_lp / sub.sd_la).median()),
                     "median_corr_logpred_logatr": float(cv.median())}
        log(f"{name}: sd log pred {dec[name]['median_sd_log_pred']:.3f} vs sd log ATR {dec[name]['median_sd_log_atr']:.3f}")
        del ff, pos
    out["log_ra_decomposition"] = dec

    # --- S3h robustness
    m, pdm, hx, _ = rule_block(f, PROD)
    hx = hx.dropna()
    yr = hx.index.year
    out["S3h_robustness"] = {
        "all": {"mean_pct": float(hx.mean() * 100), "ci_pct": [x * 100 for x in month_block_boot(hx)],
                "dates": int(len(hx))},
        "ex2020": {"mean_pct": float(hx[yr != 2020].mean() * 100),
                   "ci_pct": [x * 100 for x in month_block_boot(hx[yr != 2020])],
                   "dates": int((yr != 2020).sum())},
        "ex2016_ex2020": {"mean_pct": float(hx[(yr != 2020) & (yr != 2016)].mean() * 100),
                          "ci_pct": [x * 100 for x in month_block_boot(hx[(yr != 2020) & (yr != 2016)])],
                          "dates": int(((yr != 2020) & (yr != 2016)).sum())},
        "last5y_2021_2025": {"mean_pct": float(hx[yr >= 2021].mean() * 100),
                             "ci_pct": [x * 100 for x in month_block_boot(hx[yr >= 2021])],
                             "dates": int((yr >= 2021).sum())},
        "dates_per_year": {str(k): int(v) for k, v in pd.Series(yr).value_counts().sort_index().items()},
    }

    # --- F6 rank correlation IC vs production excess, my own numbers
    v3 = json.load(open(os.path.join(ROOT, "validation", "v3_us_raw.json")))
    eight = ["xgb_A", "xgb_A_hl4", "xgb_AEF_hl4", "xgb_A_hl8", "xgb_A_3seed", "ens_A_AEF", "ens_5", "xgb_A_mom"]
    ten = eight + ["xgb_A_seed11", "xgb_A_seed23"]
    def rk(names):
        ic = pd.Series({c: v3["configs"][c]["pooled"]["ic_mean"] for c in names})
        ex = pd.Series({c: v3["configs"][c]["pooled"]["rules"][PROD]["excess_mean_pct"] for c in names})
        return float(ic.rank().corr(ex.rank()))
    out["F6_rank_corr_ic_vs_excess"] = {"eight_configs": rk(eight), "ten_with_seed_components": rk(ten),
                                        "note": "8 points; reported as an observation, not a statistic"}

    # --- (d) POST-HOC (labelled): put the ensemble back on a return scale before dividing by ATR
    e5 = derive("ens_5", ev)
    f5 = floored_pooled(e5, ev, emax)
    # map each date's ensemble percentile onto that date's incumbent prediction distribution
    inc_f = floored_pooled(inc, ev, emax)[["fdate", "symbol", "pred"]].rename(columns={"pred": "inc"})
    j = f5.merge(inc_f, on=["fdate", "symbol"], how="inner")
    j["q"] = j.groupby("fdate").pred.rank(pct=True)
    def remap(gr):
        vals = np.sort(gr["inc"].values)
        idx = np.clip((gr["q"].values * len(vals)).astype(int) - 1, 0, len(vals) - 1)
        return pd.Series(vals[idx], index=gr.index)
    j["pred"] = j.groupby("fdate", group_keys=False).apply(remap)
    j["ra"] = j.pred / j.atr_pct14.clip(lower=0.01)
    mm, _, _, _ = rule_block(j, PROD)
    out["posthoc_ens5_return_scale"] = {
        "label": "POST-HOC — not in SPEC §4.1; reported as an exploration, never as a decision input",
        "excess_mean_pct": mm["excess_mean_pct"], "ci_pct": mm["excess_ci_pct"],
        "median_atr_pct": mm["median_atr_pct"], "vs_spy_pct": mm["vs_spy_pct"],
        "incumbent_excess_pct": m["excess_mean_pct"],
    }
    log(f"post-hoc ens_5 on return scale: {mm['excess_mean_pct']:+.2f}% (incumbent {m['excess_mean_pct']:+.2f}%)")

    json.dump(out, open(OUT, "w"), indent=1, default=str)
    log(f"wrote {OUT}")


if __name__ == "__main__":
    main()
