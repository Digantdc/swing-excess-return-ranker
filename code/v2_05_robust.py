#!/usr/bin/env python3
"""LANE V2 / Lane 6 — what the production rule is actually sorting on; null selections; sensitivity of the verdict."""
import json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v2_lib import *
out={}
d = load_eval(); p = load_pred("xgb_A"); m = d.merge(p, on=["fdate","symbol"], how="inner")
m["y"]=m.y21; m["raw"]=m.r_o1_c21; m["spy"]=m.spy_ret_21
f = m[(m.log_dv20>=FLOOR)&m.y.notna()]
oos = f[(f.fdate<ACCEPT_FROM)&(f.daily==0)].copy(); acc = f[f.fdate>=ACCEPT_FROM].copy()
oos["ra"]=oos.pred/oos.atr_pct14.clip(lower=0.01); acc["ra"]=acc.pred/acc.atr_pct14.clip(lower=0.01)
# --- 1. what dominates the score/ATR sort?
def rk(s): return s.rank(pct=True)
g = oos.groupby("fdate")
cs = pd.DataFrame({"ra":g.ra.rank(pct=True), "sc":g.pred.rank(pct=True), "iatr":g.atr_pct14.rank(pct=True, ascending=False)})
sp = lambda a,b: float(np.corrcoef(a,b)[0,1])
out["ra_sort_decomposition"] = {"corr_rank(ra, score)": round(sp(cs.ra,cs.sc),4), "corr_rank(ra, 1/ATR)": round(sp(cs.ra,cs.iatr),4),
    "corr_rank(score, 1/ATR)": round(sp(cs.sc,cs.iatr),4),
    "sd_log_score_within_date": round(float(oos.groupby("fdate").pred.std().mean()),6),
    "sd_atr_within_date": round(float(oos.groupby("fdate").atr_pct14.std().mean()),6),
    "median_atr_universe_pct": round(float(oos.atr_pct14.median()*100),3)}
print("score/ATR rank decomposition:", out["ra_sort_decomposition"])
# --- 2. NULL selections under the identical production rule
def eco(top, tag, H=21):
    pdm = top.groupby("fdate").agg(ex=("y","mean"), raw=("raw","mean"), spy=("spy","first"), atr=("atr_pct14","median"), n=("y","size"))
    pdm["vs"]=pdm.raw-pdm.spy; lo,hi=month_block_boot(pdm.ex); vlo,vhi=month_block_boot(pdm.vs)
    yrs=pdm.groupby(pdm.index.year).vs.mean()
    return {"sel":tag,"dates":int(len(pdm)),"excess_pct":round(float(pdm.ex.mean()*100),3),"ci":[round(lo*100,3),round(hi*100,3)],
            "vs_spy_pct":round(float(pdm.vs.mean()*100),3),"vs_ci":[round(vlo*100,3),round(vhi*100,3)],
            "yrs_vs_spy":int((yrs>0).sum()),"med_atr_pct":round(float(pdm.atr.median()*100),3)}
rng=np.random.RandomState(7)
nulls=[]
o=oos.copy()
o["k_const"]=1.0                                   # pure 1/ATR, one per sector
o["k_rand"]=rng.rand(len(o))                       # random score / ATR
o["k_mom"]=o.groupby("fdate").pred.transform(lambda s: s.rank(pct=True))  # identity check
for key,tag in [("k_const","1/ATR only (constant score), one per sector"),("k_rand","random score / ATR, one per sector")]:
    t = o.assign(kk=o[key]/o.atr_pct14.clip(lower=0.01)).sort_values(["fdate","kk"],ascending=[True,False])
    t = t[~t.duplicated(["fdate","sector"])].groupby("fdate",group_keys=False).head(10)
    nulls.append(eco(t,tag))
nulls.append(eco(select(oos,rule="ra_sector",k=10),"CHAMPION score/ATR, one per sector"))
nulls.append(eco(select(oos,rule="score_sector",k=10),"champion score, one per sector (no ATR)"))
nulls.append(eco(select(oos,rule="score",k=10),"champion score, unconstrained top-10"))
# lowest-ATR 10 with no sector cap
t = oos.sort_values(["fdate","atr_pct14"],ascending=[True,True]).groupby("fdate",group_keys=False).head(10); nulls.append(eco(t,"lowest-ATR 10 (no model, no sector cap)"))
# equal-weight floored universe
nulls.append(eco(oos.assign(), "ALL floored names (equal weight universe)"))
out["null_selections"]=nulls; print("\nNULL SELECTIONS (OOS 2016-2025)"); print(pd.DataFrame(nulls).to_string(index=False))
# --- 3. sensitivity of the champion's headline to K / floor / cost / hold / entry / stop / gap veto / sector cap
sens=[]
for K in (5,10,15,20,30):
    sens.append({"knob":f"K={K}", **{k:v for k,v in eco(select(oos,rule="ra_sector",k=K),f"K={K}").items() if k!="sel"}})
for fl,tag in [(np.log(1e7),"floor $10M"),(np.log(5e7),"floor $50M"),(np.log(1e8),"floor $100M"),(np.log(2e6),"floor $2M")]:
    sub = m[(m.log_dv20>=fl)&m.y.notna()]; sub=sub[(sub.fdate<ACCEPT_FROM)&(sub.daily==0)]
    sens.append({"knob":tag, **{k:v for k,v in eco(select(sub,rule="ra_sector",k=10),tag).items() if k!="sel"}})
for cap in (0.03,0.05,0.08,None):
    sens.append({"knob":f"ATR cap {cap}", **{k:v for k,v in eco(select(oos,rule="ra_sector",k=10,atr_cap=cap),str(cap)).items() if k!="sel"}})
# hold: y10 / y42 outcomes of the SAME 21-session-trained picks
for H,lab,rawc,spyc in [(10,"y10","r_o1_c10","spy_ret_10"),(21,"y21","r_o1_c21","spy_ret_21"),(42,"y42","r_o1_c42","spy_ret_42")]:
    sub = m[(m.log_dv20>=FLOOR)&m[lab].notna()]; sub=sub[(sub.fdate<ACCEPT_FROM)&(sub.daily==0)]
    sub = sub.assign(y=sub[lab], raw=sub[rawc], spy=sub[spyc])
    sens.append({"knob":f"hold {H} sessions", **{k:v for k,v in eco(select(sub,rule="ra_sector",k=10),str(H)).items() if k!="sel"}})
# entry: next open (y21) vs signal close (y21_c0)
sub = m[(m.log_dv20>=FLOOR)&m.y21_c0.notna()]; sub=sub[(sub.fdate<ACCEPT_FROM)&(sub.daily==0)]
sub = sub.assign(y=sub.y21_c0, raw=sub.r_c0_c21, spy=sub.spy_ret_21)
sens.append({"knob":"entry at the signal close (y21_c0)", **{k:v for k,v in eco(select(sub,rule="ra_sector",k=10),"c0").items() if k!="sel"}})
# gap veto at the next open (>= 1 ATR up) and the 3xATR disaster stop
t = select(oos,rule="ra_sector",k=10)
gv = t[~(t.entry_gap >= t.atr_pct14)]
sens.append({"knob":"gap-up veto (>=1xATR at the open)", **{k:v for k,v in eco(gv,"gapveto").items() if k!="sel"}})
ts = t.copy(); ts["raw"] = np.where(ts.mae_21 <= -3*ts.atr_pct14, -3*ts.atr_pct14, ts.raw)
ts["y"] = ts.raw - ts.groupby("fdate").raw.transform("mean")*0   # keep raw-based comparison only
sens.append({"knob":"3xATR disaster stop (raw/vsSPY only)", **{k:v for k,v in eco(ts,"stop").items() if k!="sel"}})
out["sensitivity"]=sens; print("\nSENSITIVITY"); print(pd.DataFrame(sens).to_string(index=False))
# --- 4. cost: per-entry net at several round-trip costs (production selection)
t = select(oos,rule="ra_sector",k=10); pdm=t.groupby("fdate").agg(raw=("raw","mean"), spy=("spy","first"))
out["cost"] = {f"{int(c*1e4)}bp": {"net_vs_spy_pct": round(float((pdm.raw-c-pdm.spy).mean()*100),3),
                                   "net_ann_pct": round(float((pdm.raw-c).mean()*12*100),2)} for c in (0.0,0.0025,0.005,0.01)}
print("\ncost sensitivity:", out["cost"])
# --- 5. multiple testing
wf = json.load(open(os.path.join(ROOT,"results","walkforward_m022.json")))
ex = np.array([r["pooled"]["sel"]["top10_ra_sector"]["excess_mean_pct"] for r in wf.values()])
M_cfg = len(wf); M_all = M_cfg + 5184
t = select(oos,rule="ra_sector",k=10); pdm = t.groupby("fdate").agg(ex=("y","mean"))
se = float(pdm.ex.std()/np.sqrt(len(pdm))*100)
out["multiple_testing"] = {"n_configs":M_cfg,"n_grid_cells":5184,"M_total":M_all,
  "sqrt_2lnM_configs":round(float(np.sqrt(2*np.log(M_cfg))),3),"sqrt_2lnM_total":round(float(np.sqrt(2*np.log(M_all))),3),
  "champion_excess_pct":round(float(pdm.ex.mean()*100),3),"naive_se_pct":round(se,3),
  "naive_t":round(float(pdm.ex.mean()*100/se),2),
  "deflation_threshold_pct_configs":round(float(np.sqrt(2*np.log(M_cfg))*se),3),
  "deflation_threshold_pct_total":round(float(np.sqrt(2*np.log(M_all))*se),3),
  "sd_of_config_excess_pct":round(float(ex.std()),3)}
print("\nmultiple testing:", out["multiple_testing"])
json.dump(out, open(os.path.join(ROOT,"validation","v2_robustness.json"),"w"), indent=1, default=str)
print("wrote validation/v2_robustness.json")
