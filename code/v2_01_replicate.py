#!/usr/bin/env python3
"""LANE V2 / Lane 3 — independent replication of the champion's headline numbers from the saved OOS predictions."""
import json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v2_lib import *

CFGS = sys.argv[1:] or ["xgb_A","bench_mom121","xgb_AEF_y10","xgb_AEF_y42","xgbrank_AEF","xgb_AEF"]
LAB = {"xgb_AEF_y10":("y10","r_o1_c10","spy_ret_10",10),"xgb_AEF_y42":("y42","r_o1_c42","spy_ret_42",42)}
d = load_eval()
wf = json.load(open(os.path.join(ROOT,"results","walkforward_m022.json")))
res = {}
for cfg in CFGS:
    lab, raw, spy, H = LAB.get(cfg, ("y21","r_o1_c21","spy_ret_21",21))
    p = load_pred(cfg)
    m = d.merge(p, on=["fdate","symbol"], how="inner")
    m["y"] = m[lab]; m["raw"] = m[raw]; m["spy"] = m[spy]
    f = m[(m.log_dv20>=FLOOR) & m.y.notna()]
    oos = f[(f.fdate < ACCEPT_FROM) & (f.daily==0)]
    acc = f[f.fdate >= ACCEPT_FROM]
    out = {"n_pred_rows": int(len(p)), "n_merged": int(len(m)), "n_oos_floored": int(len(oos)), "n_accept_floored": int(len(acc))}
    ic = per_date_ic(oos.rename(columns={"y":"y"})[["fdate","pred","y"]])
    lo,hi = month_block_boot(ic)
    out["ic_mean"] = float(ic.mean()); out["ic_ci"] = [lo,hi]; out["ic_dates"] = int(len(ic))
    out["ic_by_year"] = {str(y): round(float(v),4) for y,v in ic.groupby(ic.index.year).mean().items()}
    out["ic_years_pos"] = int((ic.groupby(ic.index.year).mean()>0).sum())
    ica = per_date_ic(acc[["fdate","pred","y"]]); out["ic_accept"] = float(ica.mean())
    sels = {"top10": dict(rule="score", k=10), "top10_ra_sector": dict(rule="ra_sector", k=10),
            "top10_atr5": dict(rule="score", k=10, atr_cap=0.05), "top5_ra_sector": dict(rule="ra_sector", k=5)}
    out["sel"] = {}
    for name, kw in sels.items():
        for era, src in (("oos",oos),("accept",acc)):
            top = select(src, **kw)
            pdm = top.groupby("fdate").agg(ex=("y","mean"), raw=("raw","mean"), spy=("spy","first"), n=("y","size"), atr=("atr_pct14","median"))
            pdm["vs"] = pdm.raw - pdm.spy
            lo,hi = month_block_boot(pdm.ex); vlo,vhi = month_block_boot(pdm.vs)
            yrs = pdm.groupby(pdm.index.year).vs.mean()
            out["sel"].setdefault(name,{})[era] = {"dates":int(len(pdm)),"n_per_date":round(float(pdm.n.mean()),2),
                "excess_mean_pct":round(float(pdm.ex.mean()*100),4),"excess_ci_pct":[round(lo*100,4),round(hi*100,4)],
                "vs_spy_pct":round(float(pdm.vs.mean()*100),4),"vs_spy_ci_pct":[round(vlo*100,4),round(vhi*100,4)],
                "years_vs_spy_pos":int((yrs>0).sum()),"n_years":int(len(yrs)),"median_atr_pct":round(float(pdm.atr.median()*100),3)}
    # developer's numbers for the same fields
    w = wf[cfg]["pooled"]; out["dev"] = {"ic_mean": w["screen"]["ic_mean"], "ic_ci": w["screen"]["ic_ci"],
        "sel": {k: {"excess_mean_pct": v["excess_mean_pct"], "excess_ci_pct": v["excess_ci_pct"], "vs_spy_pct": v["vs_spy_pct"],
                    "dates": v["dates"], "n_per_date": v["n_per_date"], "years_vs_spy_pos": v["years_vs_spy_pos"]} for k,v in w["sel"].items()}}
    out["dev_ic_by_year"] = {y: (round(v["screen"]["ic_mean"],4) if v["screen"]["ic_mean"] is not None else None) for y,v in wf[cfg]["folds"].items() if y != "accept"}
    res[cfg] = out
    print(f"== {cfg}: IC mine {out['ic_mean']:+.4f} {np.round(out['ic_ci'],4)} vs dev {w['screen']['ic_mean']:+.4f} {np.round(w['screen']['ic_ci'],4)}")
    for k in sels:
        mi = out["sel"][k]["oos"]; de = out["dev"]["sel"][k]
        print(f"   {k:18s} excess mine {mi['excess_mean_pct']:+.3f}% dev {de['excess_mean_pct']:+.3f}%  (dates {mi['dates']}/{de['dates']}, n/date {mi['n_per_date']}/{de['n_per_date']})  vsSPY {mi['vs_spy_pct']:+.3f}/{de['vs_spy_pct']:+.3f}")
json.dump(res, open(os.path.join(ROOT,"validation","v2_replication.json"),"w"), indent=1)
print("wrote validation/v2_replication.json")
