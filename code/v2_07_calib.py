#!/usr/bin/env python3
"""LANE V2 / Lane 5 — decile calibration by year, monotonicity, lift bands, acceptance window; plus reverse stress."""
import json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v2_lib import *
out={}
d = load_eval(); p = load_pred("xgb_A"); m = d.merge(p, on=["fdate","symbol"], how="inner")
m["y"]=m.y21; m["raw"]=m.r_o1_c21; m["spy"]=m.spy_ret_21
f = m[(m.log_dv20>=FLOOR)&m.y.notna()]
oos = f[(f.fdate<ACCEPT_FROM)&(f.daily==0)].copy(); acc = f[f.fdate>=ACCEPT_FROM].copy()
for df in (oos,acc):
    df["dec"] = df.groupby("fdate").pred.transform(lambda s: pd.qcut(s.rank(method="first"),10,labels=False))
dec_pool = oos.groupby("dec").y.mean()*100
out["deciles_pooled_pct"] = [round(float(x),3) for x in dec_pool]
out["d10_minus_d1_pooled_pct"] = round(float(dec_pool.iloc[-1]-dec_pool.iloc[0]),3)
print("pooled deciles (%):", out["deciles_pooled_pct"])
rows=[]
for y,g in oos.groupby(oos.fdate.dt.year):
    dm = g.groupby("dec").y.mean()*100
    inc = int((np.diff(dm.values)>0).sum())
    rows.append({"year":int(y),"d1":round(float(dm.iloc[0]),2),"d5":round(float(dm.iloc[4]),2),"d10":round(float(dm.iloc[-1]),2),
                 "d10_d1":round(float(dm.iloc[-1]-dm.iloc[0]),2),"monotone_steps_up":inc,"spearman_dec_vs_y":round(float(pd.Series(dm.values).corr(pd.Series(range(10)),method="spearman")),3)})
dm = acc.groupby("dec").y.mean()*100
rows.append({"year":"accept","d1":round(float(dm.iloc[0]),2),"d5":round(float(dm.iloc[4]),2),"d10":round(float(dm.iloc[-1]),2),
             "d10_d1":round(float(dm.iloc[-1]-dm.iloc[0]),2),"monotone_steps_up":int((np.diff(dm.values)>0).sum()),
             "spearman_dec_vs_y":round(float(pd.Series(dm.values).corr(pd.Series(range(10)),method="spearman")),3)})
out["deciles_by_year"]=rows; print("\nDECILES BY YEAR"); print(pd.DataFrame(rows).to_string(index=False))
out["years_fully_monotone"] = int(sum(r["monotone_steps_up"]==9 for r in rows if r["year"]!="accept"))
out["years_d10_gt_d1"] = int(sum(r["d10_d1"]>0 for r in rows if r["year"]!="accept"))
out["mean_rank_corr_decile_vs_outcome"] = round(float(np.mean([r["spearman_dec_vs_y"] for r in rows if r["year"]!="accept"])),3)
print("years fully monotone:", out["years_fully_monotone"], "| years d10>d1:", out["years_d10_gt_d1"],
      "| mean decile rank-corr:", out["mean_rank_corr_decile_vs_outcome"])
# --- lift bands as on the card, recomputed
bands=[("top0.5%",0.005),("top1%",0.01),("top2%",0.02),("top5%",0.05),("top10%",0.1),("top20%",0.2),("rest",1.0)]
oos["pctile"]=oos.groupby("fdate").pred.rank(pct=True, ascending=False)
acc["pctile"]=acc.groupby("fdate").pred.rank(pct=True, ascending=False)
lb=[]; prev=0
for lab,up in bands:
    g = oos[(oos.pctile>prev)&(oos.pctile<=up)]; ga = acc[(acc.pctile>prev)&(acc.pctile<=up)]
    per = g.groupby("fdate").y.mean(); yr = per.groupby(per.index.year).mean()
    lb.append({"band":lab,"oos_excess_median_pct":round(float(per.groupby(per.index.year).median().median()*100),3),
               "oos_excess_mean_pct":round(float(per.mean()*100),3),"years_pos":int((yr>0).sum()),
               "accept_excess_pct":round(float(ga.groupby("fdate").y.mean().mean()*100),3),
               "share_pos":round(float((g.y>0).mean()),4)})
    prev=up
out["lift_bands_recomputed"]=lb; print("\nLIFT BANDS"); print(pd.DataFrame(lb).to_string(index=False))
card_lb = {b["label"]: b for b in json.load(open(os.path.join(ROOT,"results","champion.json")))["lift_bands"]}
out["card_vs_mine"] = [{"band":b["band"],"mine_mean_pct":b["oos_excess_mean_pct"],"card_median_pct":round(card_lb[b["band"]]["excess_median_pct"],3),
                        "mine_years_pos":b["years_pos"],"card_years_pos":card_lb[b["band"]]["years_pos"],
                        "mine_accept_pct":b["accept_excess_pct"],"card_accept_pct":round(card_lb[b["band"]]["accept_excess_pct"],3)} for b in lb]
print("\nCARD vs MINE"); print(pd.DataFrame(out["card_vs_mine"]).to_string(index=False))
# --- reverse stress: when does the production list hurt most?
t = select(oos,rule="ra_sector",k=10)
pdm = t.groupby("fdate").agg(ex=("y","mean"), raw=("raw","mean"), spy=("spy","first"), atr=("atr_pct14","median"))
pdm["vs"]=pdm.raw-pdm.spy
dl = oos.groupby("fdate").agg(ew=("ew_r_63d","first"), vixp=("vix_pct_252","first"))
pdm = pdm.join(dl)
worst = pdm.sort_values("vs").head(12)[["vs","raw","spy","ew","vixp","atr"]]
out["worst_entries"] = [{"fdate":str(i.date()),"vs_spy_pct":round(float(r.vs*100),2),"raw_pct":round(float(r.raw*100),2),
                         "spy_pct":round(float(r.spy*100),2),"ew_r_63d":round(float(r.ew),4) if pd.notna(r.ew) else None,
                         "vix_pct":round(float(r.vixp),3) if pd.notna(r.vixp) else None} for i,r in worst.iterrows()]
print("\nWORST 12 ENTRIES vs SPY"); print(pd.DataFrame(out["worst_entries"]).to_string(index=False))
# conditional loss: sharp-rebound regime (ew_r_63d very negative and falling VIX)
reb = pdm[(pdm.ew < -0.05)]
out["reverse_stress"] = {"entries_after_63d_drawdown_gt5pct":int(len(reb)),"mean_vs_spy_pct":round(float(reb.vs.mean()*100),3),
                         "share_below_spy":round(float((reb.vs<0).mean()),3),
                         "worst_quartile_vix_high": round(float(pdm[pdm.vixp>0.8].vs.mean()*100),3),
                         "n_vix_high":int((pdm.vixp>0.8).sum())}
print("reverse stress:", out["reverse_stress"])
json.dump(out, open(os.path.join(ROOT,"validation","v2_calibration.json"),"w"), indent=1, default=str)
print("wrote validation/v2_calibration.json")
