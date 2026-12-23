#!/usr/bin/env python3
"""M-022 production scorer. Fits the champion (results/champion.json) on every matured weekly row (daily era thinned to every
5th session), scores the last formation date, applies the PRE-REGISTERED production selection (top-10 by score/ATR14, one per
sector, floored >= $10M/day, close >= $5) and writes results/scores_today.csv (+ scores_meta.json, models/final_m022.joblib).
The list is for entry at the NEXT session (close preferred; if at the open, veto gaps >= 1xATR), hold 21 sessions, disaster stop
at close < entry - 3xATR. Env QUICK=1 for a pipeline test."""
import json, os, sys, time
import numpy as np, pandas as pd, joblib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import wf_m022 as W
ROOT = W.ROOT; TV = os.path.dirname(ROOT); t0 = time.time(); log = lambda m: print(f"[{time.time()-t0:5.0f}s] {m}", flush=True)
ch = json.load(open(os.path.join(ROOT, "results", "champion.json")))
d = W.load(); C = W.configs(d); cfg = C[ch["config"]]; feats = cfg["feats"]; lab = cfg.get("label", "y21"); kind = cfg["kind"]
last = d.fdate.max(); dd = np.sort(d.loc[d.daily == 1, "fdate"].unique()); keep_daily = set(dd[::5])
tr = (d.matured_21 == 1) & d[lab].notna() & (d.fdate >= pd.Timestamp(cfg.get("train_from", "1900-01-01"))) & ((d.daily == 0) | d.fdate.isin(keep_daily))
X = W.rank_transform(d, feats, by=("fdate", "sector") if cfg.get("sector_neutral") else ("fdate",))
itr = np.where(tr)[0]; isc = np.where(d.fdate == last)[0]
from coverage_guard import thin_last_date                               # 2026-12-23: never publish a partial session
if not os.environ.get("ALLOW_THIN") and (msg := thin_last_date(d.fdate)): log(msg); sys.exit(3)
log(f"champion {ch['config']} ({kind}, {len(feats)} feats) train {len(itr):,} rows through {d.fdate.iloc[itr].max().date()}; scoring {len(isc)} names at {last.date()}")
if os.environ.get("QUICK"): cfg = dict(cfg, n_estimators=50)
from scipy.stats import spearmanr
preds = []
for sd in ([7] if os.environ.get("QUICK") else [7, 11, 23]):          # C7: 3-seed ensemble; the seed spread is reported
    preds.append(W.fit_predict(kind, X.iloc[itr], np.clip(d[lab].values[itr], -0.5, 0.5), d.fdate.values[itr], X.iloc[isc], dict(cfg, seed=sd)))
pred = np.mean(preds, axis=0); seed_rho = float(np.mean([spearmanr(preds[i], preds[j]).correlation for i in range(len(preds)) for j in range(i + 1, len(preds))])) if len(preds) > 1 else None
out = d.iloc[isc][["symbol", "sector", "atr_pct14", "log_dv20", "log_price", "rs_1m", "rs_3m", "px_52wh", "px_sma200", "beta_63", "exp_days_to_earn", "earn_covered", "ear_recent", "sue", "share_chg_yoy", "buyback_ttm", "sbc_mcap", "abn_vol_ear", "log_mcap_pit", "ew_r_63d", "breadth_200", "vix"]].copy()
out["score"] = pred.astype("float32"); out["close"] = np.exp(out.log_price); out["dvol_m"] = np.exp(out.log_dv20) / 1e6; out["mcap_b"] = np.exp(out.log_mcap_pit) / 1e9
out["floored"] = out.log_dv20 >= W.FLOOR; out["eligible"] = out.floored & (out.close >= 5)
out["score_ra"] = out.score / out.atr_pct14.clip(lower=0.01)
out["rank_raw"] = out.score.rank(ascending=False, method="first").astype(int); out["rank_pct"] = out.rank_raw / len(out)
el = out[out.eligible].sort_values("score_ra", ascending=False); el["rank_ra"] = np.arange(1, len(el) + 1)
sel = el.drop_duplicates("sector").head(10).symbol.tolist(); out["rank_ra"] = out.symbol.map(dict(zip(el.symbol, el.rank_ra)))
out["pick"] = out.symbol.isin(sel); out["screen"] = out.pick
mom = d.iloc[isc][["symbol", "sector", "r_12_1", "atr_pct14", "log_dv20", "log_price"]].copy(); mom = mom[(mom.log_dv20 >= W.FLOOR) & (np.exp(mom.log_price) >= 5)]
mom["ra"] = mom.r_12_1 / mom.atr_pct14.clip(lower=0.01); bench_sel = mom.sort_values("ra", ascending=False).drop_duplicates("sector").head(10).symbol.tolist()
out["stop_pct"] = 3 * out.atr_pct14 * 100; out["gap_veto_pct"] = out.atr_pct14 * 100
uni = pd.read_csv(os.path.join(os.environ.get("COCKPIT_DIR", os.path.join(TV, "sp500-dashboard")), "data", "universe.csv")); out["name"] = out.symbol.map(dict(zip(uni.symbol, uni.name))).fillna(out.symbol)
def thesis(r):
    s = f"Expected 21-session excess rank {r.rank_pct*100:.1f}th pct (risk-adjusted #{int(r.rank_ra) if pd.notna(r.rank_ra) else '-'}); ATR {r.atr_pct14*100:.1f}%/day → disaster stop {r.stop_pct:.0f}% below entry, gap veto ≥{r.gap_veto_pct:.1f}%; ${r.dvol_m:.0f}M/day, mcap ${r.mcap_b:.1f}B; {abs(r.px_52wh)*100:.0f}% off the 52w high, {'above' if r.px_sma200 > 0 else 'below'} the 200-DMA"
    bits = []
    if pd.notna(r.sue) and abs(r.sue) >= 1: bits.append(f"earnings surprise {r.sue:+.1f}σ")
    if pd.notna(r.share_chg_yoy): bits.append("buying back shares" if r.share_chg_yoy < -0.01 else ("diluting" if r.share_chg_yoy > 0.03 else None))
    if pd.notna(r.abn_vol_ear) and r.abn_vol_ear > 2: bits.append(f"earnings-day volume {r.abn_vol_ear:.1f}× normal")
    if r.ear_recent == 1: bits.append("earnings within 10 days")
    if pd.notna(r.exp_days_to_earn) and r.exp_days_to_earn <= 21: bits.append(f"next earnings expected in ~{int(r.exp_days_to_earn)}d")
    bits = [b for b in bits if b]
    return "RESEARCH — do not trade alone (D-024): no proven gain over the plain 12-1 momentum list shown beside it (validation: FIT WITH CONDITIONS as one input, NOT FIT as a book). " + s + ("; " + ", ".join(bits) if bits else "") + ". Scored as an entry near the next close, held 21 sessions."
out["thesis"] = out.apply(thesis, axis=1)
cols = ["symbol", "name", "sector", "pick", "rank_ra", "rank_raw", "rank_pct", "score", "score_ra", "screen", "eligible", "close", "stop_pct", "gap_veto_pct", "atr_pct14", "dvol_m", "mcap_b", "rs_1m", "rs_3m", "px_52wh", "px_sma200", "beta_63", "sue", "share_chg_yoy", "buyback_ttm", "abn_vol_ear", "exp_days_to_earn", "thesis"]
out = out.sort_values(["pick", "rank_ra"], ascending=[False, True]); out[cols].to_csv(os.path.join(ROOT, "results", "scores_today.csv"), index=False)
joblib.dump({"champion": ch, "feats": feats, "kind": kind, "train_through": str(d.fdate.iloc[itr].max().date()), "n_train": int(len(itr)), "fitted": time.strftime("%Y-%m-%d %H:%M")}, os.path.join(ROOT, "models", "final_m022_meta.joblib"))
meta = {"as_of": str(last.date()), "scored": int(len(out)), "eligible": int(out.eligible.sum()), "picks": sel, "bench_mom121_picks": bench_sel, "champion": ch["config"], "kind": kind, "n_feats": len(feats), "train_rows": int(len(itr)), "train_through": str(d.fdate.iloc[itr].max().date()),
        "seed_ensemble": [7, 11, 23] if not os.environ.get("QUICK") else [7], "seed_rank_rho": seed_rho, "regime": {"ew_r_63d": float(out.ew_r_63d.iloc[0]), "breadth_200": float(out.breadth_200.iloc[0]), "vix": float(out.vix.iloc[0]) if pd.notna(out.vix.iloc[0]) else None}, "ts": time.strftime("%Y-%m-%d %H:%M"), "quick": bool(os.environ.get("QUICK"))}
json.dump(meta, open(os.path.join(ROOT, "results", "scores_meta.json"), "w"), indent=1); log(f"picks: {sel}")
