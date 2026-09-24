#!/usr/bin/env python3
"""Lane V3 — V3-6 part 2: why V-S1(b) cannot measure survivorship inflation, and what can be
said instead.

(1) A PROPER survivor-only emulation: drop names that leave the panel, then RE-DEMEAN the label
    within date (a survivor-only panel computes its cross-sectional mean over survivors only —
    the pre-registered (b) variant keeps the full-pond demeaning, so it is mis-specified).
(2) Power of the test: how much of the pond can it actually move.
(3) The delisting cohort the panel does contain: what "about to disappear" rows do, and how often
    the production rule picks them — the only directly measured input to any haircut.

Output: validation/v3_surv2.json
"""
import json, os, sys, time
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v3_us import (load_eval, read_pred, per_date_ic, month_block_boot, rule_block,
                   paired_boot, LN1E7, ACCEPT, PROD, log)

from pathlib import Path; ROOT = str(Path(__file__).resolve().parents[2])
OUT = os.path.join(ROOT, "validation", "v3_surv2.json")


def main():
    ev = load_eval()
    inc = read_pred("xgb_A")
    emax = inc.fdate.max()
    panel_end = ev.fdate.max()

    last_seen = ev.groupby("symbol").fdate.max()

    p = ev.merge(inc, on=["fdate", "symbol"], how="inner")
    p = p[(p.fdate <= emax) & (p.fdate < ACCEPT) & (p.daily == 0)]
    f = p[p.y.notna() & (p.log_dv20 >= LN1E7)].copy()
    f["ra"] = f.pred / f.atr_pct14.clip(lower=0.01)
    f["last_seen"] = f.symbol.map(last_seen)
    f["gone_by_end"] = f.last_seen < (panel_end - pd.Timedelta(days=95))
    f["dies_12m"] = (f.last_seen - f.fdate).dt.days <= 365
    f["dies_6m"] = (f.last_seen - f.fdate).dt.days <= 182

    out = {"meta": {"ts": time.strftime("%Y-%m-%d %H:%M"), "panel_end": str(panel_end.date()),
                    "config": "xgb_A", "pond": "pooled OOS 2016-2025, floored $10M/day"}}

    # --- (2) power
    out["power"] = {
        "pond_rows": int(len(f)), "pond_names": int(f.symbol.nunique()),
        "rows_from_names_gone_by_panel_end": int(f.gone_by_end.sum()),
        "share_rows_gone": round(float(f.gone_by_end.mean()), 5),
        "names_gone": int(f.loc[f.gone_by_end, "symbol"].nunique()),
        "share_names_gone": round(float(f.loc[f.gone_by_end, "symbol"].nunique() / f.symbol.nunique()), 4),
        "distinct_names_in_full_panel_2016plus": int(ev[ev.fdate >= "2016-01-01"].symbol.nunique()),
        "of_which_gone_by_panel_end": int((last_seen[ev[ev.fdate >= "2016-01-01"].symbol.unique()]
                                           < (panel_end - pd.Timedelta(days=95))).sum()),
    }

    # --- (1) proper survivor-only emulation with re-demeaned labels
    res = {}
    series = {}
    surv = f[~f.gone_by_end].copy()
    surv["y"] = surv.y - surv.groupby("fdate").y.transform("mean")   # re-demean within date
    for tag, sub in (("all", f), ("survivors_prereg", f[~f.gone_by_end]), ("survivors_redemeaned", surv)):
        ics = per_date_ic(sub)
        m, pdm, _, _ = rule_block(sub, PROD)
        res[tag] = {"rows": int(len(sub)), "dates": int(len(ics)),
                    "ic_mean": float(ics.mean()), "ic_ci": month_block_boot(ics),
                    "prod_excess_pct": m["excess_mean_pct"], "prod_excess_ci_pct": m["excess_ci_pct"],
                    "prod_raw_mean_pct": float(pdm.raw.mean() * 100),
                    "prod_median_atr_pct": m["median_atr_pct"]}
        series[tag] = {"ic": ics, "ex": pdm.ex}
        log(f"{tag}: IC {ics.mean():+.5f} excess {m['excess_mean_pct']:+.3f}%")
    out["views"] = res
    out["inflation"] = {}
    for tag in ("survivors_prereg", "survivors_redemeaned"):
        dic = paired_boot(series[tag]["ic"], series["all"]["ic"])
        dex = paired_boot(series[tag]["ex"], series["all"]["ex"])
        out["inflation"][tag] = {
            "d_ic": dic["mean"], "d_ic_ci": dic["ci"],
            "d_excess_pp": dex["mean"] * 100, "d_excess_ci_pp": [x * 100 for x in dex["ci"]],
        }

    # --- (3) the delisting cohort the panel does contain
    coh = {}
    for tag, mask in (("dies_within_12m", f.dies_12m), ("dies_within_6m", f.dies_6m)):
        sub = f[mask]
        coh[tag] = {"rows": int(len(sub)), "share_of_pond": round(float(mask.mean()), 5),
                    "mean_y21_pct": float(sub.y.mean() * 100) if len(sub) else None,
                    "mean_raw_pct": float(sub.raw.mean() * 100) if len(sub) else None,
                    "median_y21_pct": float(sub.y.median() * 100) if len(sub) else None,
                    "p05_y21_pct": float(sub.y.quantile(0.05) * 100) if len(sub) else None}
    top = rule_block(f, PROD)[3]
    top = top.assign(last_seen=top.symbol.map(last_seen))
    top["dies_12m"] = (top.last_seen - top.fdate).dt.days <= 365
    coh["production_top10_picks"] = {
        "picks": int(len(top)),
        "picks_from_names_dying_within_12m": int(top.dies_12m.sum()),
        "share": round(float(top.dies_12m.mean()), 5),
        "mean_y21_of_those_picks_pct": float(top.loc[top.dies_12m, "y"].mean() * 100) if top.dies_12m.any() else None,
        "mean_y21_of_other_picks_pct": float(top.loc[~top.dies_12m, "y"].mean() * 100),
    }
    out["delisting_cohort"] = coh

    # --- sensitivity: what a realistic missing-delisting share would do to a top-10 excess
    d12 = f[f.dies_12m]
    gap = float((d12.y.mean() - f.y.mean()) * 100) if len(d12) else None
    pick_rate = coh["production_top10_picks"]["share"]
    out["haircut_sensitivity"] = {
        "measured_gap_pp_dying_vs_pond": gap,
        "measured_pick_rate_of_dying_names": pick_rate,
        "note": "if a survivor-only panel omits a dying cohort of share s that the rule would have "
                "picked at the measured rate, the mechanical inflation of the top-10 excess is "
                "approximately (pick-rate share of the list) x (gap). Rows below scale the panel's "
                "OWN measured pick rate to larger assumed delisting shares.",
        "scenarios": {f"true_dying_share_{int(s*100)}pct":
                      None if gap is None else round(pick_rate * (s / max(f.dies_12m.mean(), 1e-9)) * gap, 3)
                      for s in (0.02, 0.05, 0.10)},
        "panel_measured_dying_share": round(float(f.dies_12m.mean()), 5),
    }

    json.dump(out, open(OUT, "w"), indent=1, default=str)
    log(f"wrote {OUT}")


if __name__ == "__main__":
    main()
