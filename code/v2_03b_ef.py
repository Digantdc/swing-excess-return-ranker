#!/usr/bin/env python3
"""LANE V2 / Lane 2b — hand-recompute one E feature (EAR, after-open rule) and one F feature (SUE by filing date)."""
import json, os
import numpy as np, pandas as pd
from pathlib import Path; ROOT = str(Path(__file__).resolve().parents[1]); GM = os.path.join(os.environ.get("GROWTH_MODEL_DIR", os.path.join(os.path.dirname(ROOT), "growth-model")), "data")
out = {}
d = pd.read_parquet(os.path.join(ROOT,"data","dataset_m022.parquet"),
                    columns=["fdate","symbol","daily","ear","ear5","abn_vol_ear","days_since_ear","sue","ni_sue","matured_21"])
px = pd.read_parquet(os.path.join(ROOT,"data","panel.parquet")).drop_duplicates(["symbol","date"],keep="last").sort_values(["symbol","date"])
C = px.pivot(index="date",columns="symbol",values="close").astype("float32"); V = px.pivot(index="date",columns="symbol",values="volume").astype("float32")
C[C<=0]=np.nan
cnt=C.notna().sum(axis=1); med=cnt.rolling(21,center=True,min_periods=5).median(); keep=cnt>=0.5*med
C=C[keep]; V=V[keep]; idx=C.index
R = C.pct_change(fill_method=None); EWR = R.clip(-0.5,0.5).mean(axis=1); EWR[R.notna().sum(axis=1)<50]=np.nan
EWI = (1+EWR.fillna(0)).cumprod()
ev = pd.read_parquet(os.path.join(GM,"edgar_8k_events.parquet"))
ev = ev[ev.form.astype(str).str.startswith("8-K")].copy()
acc = pd.to_datetime(ev.accepted, utc=True).dt.tz_convert("America/New_York")
ev["day"]=acc.dt.normalize().dt.tz_localize(None); ev["hhmm"]=acc.dt.hour*60+acc.dt.minute; ev["after_open"]=ev.hhmm>=9*60+30
ev["items"]=ev["items"].astype(str)
earn = ev[ev["items"].str.contains("2.02")]
print("8-K acceptance-time distribution (all 8-K):")
b = pd.cut(ev.hhmm, [0,9*60+30,16*60,24*60], labels=["pre-open <09:30","intraday 09:30-16:00","after close >16:00"])
print(b.value_counts(normalize=True).round(3).to_dict())
be = pd.cut(earn.hhmm, [0,9*60+30,16*60,24*60], labels=["pre-open","intraday","after close"])
print("earnings 8-K (item 2.02):", be.value_counts(normalize=True).round(3).to_dict())
out["accept_time_mix_all8k"] = {str(k): round(float(v),4) for k,v in b.value_counts(normalize=True).items()}
out["accept_time_mix_earn8k"] = {str(k): round(float(v),4) for k,v in be.value_counts(normalize=True).items()}
# --- pick 3 (fdate,symbol) rows with a finite ear and recompute
rng = np.random.RandomState(11)
cand = d[(d.ear.notna()) & (d.daily==0) & (d.days_since_ear<=20)]
picks = cand.iloc[rng.choice(len(cand),3,replace=False)]
recs=[]
for _,r in picks.iterrows():
    s=r.symbol
    e = earn[(earn.symbol==s) & (earn.day <= r.fdate)].sort_values("day")
    if e.empty: continue
    last = e.iloc[-1]
    i = idx.searchsorted(last.day)
    ri = i+1 if (last.after_open and i<len(idx) and idx[i]==last.day) else i
    if not (1 <= ri < len(idx)-1): continue
    j = C.columns.get_loc(s)
    ear_hand = (C[s].iloc[ri+1]/C[s].iloc[ri-1]-1) - (EWI.iloc[ri+1]/EWI.iloc[ri-1]-1)
    avol_hand = V[s].iloc[ri]/np.nanmean(V[s].iloc[max(0,i-60):i].values) if True else np.nan
    avol_hand2 = V[s].iloc[ri]/np.nanmean(V[s].iloc[max(0,ri-60):ri].values)
    avail = idx[min(ri+1,len(idx)-1)]
    recs.append({"symbol":s,"fdate":str(r.fdate.date()),"event_day":str(last.day.date()),
                 "accepted":str(last.accepted),"after_open":bool(last.after_open),
                 "reaction_day":str(idx[ri].date()),"avail_day":str(avail.date()),
                 "avail_le_fdate": bool(avail <= r.fdate),
                 "stored_ear":float(r.ear),"hand_ear":float(ear_hand),"abs_diff":float(abs(ear_hand-r.ear)),
                 "stored_abn_vol":float(r.abn_vol_ear) if pd.notna(r.abn_vol_ear) else None,
                 "hand_abn_vol_window_from_i":float(avol_hand),"hand_abn_vol_window_from_ri":float(avol_hand2),
                 "stored_days_since_ear":float(r.days_since_ear)})
out["ear_recompute"]=recs
for x in recs: print("EAR", x["symbol"], x["fdate"], "acc", x["accepted"], "after_open", x["after_open"],
                     "react", x["reaction_day"], "avail", x["avail_day"], "<=fdate", x["avail_le_fdate"],
                     "| stored", round(x["stored_ear"],6), "hand", round(x["hand_ear"],6), "diff", round(x["abs_diff"],8))
# --- F: SUE by filing date
w = pd.read_parquet(os.path.join(GM,"sec_facts_wide.parquet"), columns=["symbol","tag","start","end","val","filed"])
w = w[w.tag=="EarningsPerShareDiluted"].copy()
for c in ("start","end","filed"): w[c]=pd.to_datetime(w[c])
w["dur"]=(w.end-w.start).dt.days; Q = w[(w.dur>=80)&(w.dur<=100)].sort_values("filed").drop_duplicates(["symbol","tag","start","end"],keep="first")
rng2=np.random.RandomState(23); cand2 = d[(d.sue.notna())&(d.daily==0)]
p2 = cand2.iloc[rng2.choice(len(cand2),3,replace=False)]
def sue_series(x):
    x = x.sort_values("end"); v = x.val.values.astype(float)
    p = np.roll(v,4); p[:4]=np.nan; dv = v-p
    sd = pd.Series(dv).rolling(8,min_periods=4).std().shift(1).values
    f = dv/np.where(sd>1e-9, sd, np.nan)
    order = np.argsort(x.filed.values)
    return x.filed.values[order], f[order], x.end.values[order]
recs2=[]
for _,r in p2.iterrows():
    g = Q[Q.symbol==r.symbol]
    if len(g)<6: continue
    av, f, en = sue_series(g)
    k = np.searchsorted(av, np.datetime64(r.fdate), side="right")-1
    if k<0: continue
    age = (r.fdate - pd.Timestamp(av[k])).days
    recs2.append({"symbol":r.symbol,"fdate":str(r.fdate.date()),"stored_sue":float(r.sue),
                  "hand_sue":float(f[k]) if np.isfinite(f[k]) else None,
                  "abs_diff":float(abs(f[k]-r.sue)) if np.isfinite(f[k]) else None,
                  "filed":str(pd.Timestamp(av[k]).date()),"period_end":str(pd.Timestamp(en[k]).date()),
                  "age_days":int(age),"filed_le_fdate":bool(pd.Timestamp(av[k])<=r.fdate),
                  "filed_equals_fdate":bool(pd.Timestamp(av[k])==r.fdate)})
out["sue_recompute"]=recs2
for x in recs2: print("SUE", x["symbol"], x["fdate"], "filed", x["filed"], "age", x["age_days"], "stored", round(x["stored_sue"],6),
                      "hand", round(x["hand_sue"],6) if x["hand_sue"] is not None else None, "diff", x["abs_diff"])
# --- how often is a fundamental fact filed ON the formation date (same-day, no time-of-day guard)?
allq = Q[["symbol","filed"]].dropna()
fd = pd.Index(sorted(d.fdate.unique()))
same_day = allq.merge(pd.DataFrame({"filed":fd}), on="filed", how="inner")
out["xbrl_facts_filed_on_a_formation_date"] = int(len(same_day))
out["xbrl_facts_total"] = int(len(allq))
out["xbrl_same_day_share"] = round(len(same_day)/max(len(allq),1),4)
print("XBRL EPS facts filed exactly on a formation date:", len(same_day), "of", len(allq), f"({len(same_day)/len(allq):.2%})")
json.dump(out, open(os.path.join(ROOT,"validation","v2_data_ef.json"),"w"), indent=1, default=str)
print("written")
