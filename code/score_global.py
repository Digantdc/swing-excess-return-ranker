#!/usr/bin/env python3
"""M-022 v2 — production scorer for the non-US blocs (SPEC §4.2/§4.3).   python3 code/score_global.py [--refit] [--quick]
Reads results/global/champion.json (champion config, per-market overrides, per-market status). Boosters are refit weekly (--refit, or when
missing) on every matured weekly row allowed by the config's training filter (3 seeds, saved as models/global_<cfg>_s<seed>.ubj); daily runs
load them and score each market's LAST COMPLETE session (a session counts as complete once the market's local clock is 30 min past its close).
Lists per bloc: each covered market = top-10 by score/ATR14, one per sector, production floor USD 5M/day and close >= USD 1 (US is scored by
score_m022.py, not here); the 11 continental-European markets form ONE "Europe" list (<= 3 per country). SIGNAL-ONLY / NOT FIT markets are
scored and published with their status but produce no picks. Outputs results/global/scores_latest.csv, picks_latest.json, scores_meta.json,
and appends picks_log.jsonl. Every row carries the SHADOW prefix until the validation lane clears the bloc."""
import json, os, sys, time, datetime as dt
from zoneinfo import ZoneInfo
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import wf_global as G
ROOT = G.ROOT; TV = os.path.dirname(ROOT); OUTD = os.path.join(ROOT, "results", "global"); MOD = os.path.join(ROOT, "models"); os.makedirs(MOD, exist_ok=True)
REFIT = "--refit" in sys.argv; QUICK = "--quick" in sys.argv; SEEDS = [7] if QUICK else [7, 11, 23]; t0 = time.time()
def log(m): print(f"[{time.time()-t0:5.0f}s] {m}", flush=True)
CLOSE = {"China": ("Asia/Shanghai", 15, 0), "Japan": ("Asia/Tokyo", 15, 30), "India": ("Asia/Kolkata", 15, 30), "Hong Kong": ("Asia/Hong_Kong", 16, 0), "Taiwan": ("Asia/Taipei", 13, 30), "Korea": ("Asia/Seoul", 15, 30), "Canada": ("America/Toronto", 16, 0),
         "Australia": ("Australia/Sydney", 16, 0), "UK": ("Europe/London", 16, 30), "Singapore": ("Asia/Singapore", 17, 0), "Germany": ("Europe/Berlin", 17, 30), "France": ("Europe/Paris", 17, 30), "Switzerland": ("Europe/Zurich", 17, 30), "Netherlands": ("Europe/Amsterdam", 17, 30),
         "Italy": ("Europe/Rome", 17, 30), "Spain": ("Europe/Madrid", 17, 30), "Sweden": ("Europe/Stockholm", 17, 30), "Denmark": ("Europe/Copenhagen", 17, 0), "Norway": ("Europe/Oslo", 16, 20), "Poland": ("Europe/Warsaw", 17, 0), "Finland": ("Europe/Helsinki", 18, 30), "US": ("America/New_York", 16, 0)}
EUROPE = ["Germany", "France", "Switzerland", "Netherlands", "Italy", "Spain", "Sweden", "Denmark", "Norway", "Poland", "Finland"]
def last_complete(market, dates):
    tz, hh, mm = CLOSE[market]; now = dt.datetime.now(ZoneInfo(tz)); today = pd.Timestamp(now.date()); ok = dates[dates < today]
    if (dates == today).any() and (now.hour * 60 + now.minute) >= hh * 60 + mm + 30: ok = dates[dates <= today]
    return ok.max() if len(ok) else None
ch = json.load(open(os.path.join(OUTD, "champion.json"))); champ = ch["champion"]; override = ch.get("per_market_override", {}); status = ch.get("status", {})
if not champ: raise SystemExit("no global champion — nothing to score")
d = G.load(); C = G.configs(); needed = sorted(set([champ] + list(override.values())))
def fit_or_load(cfg_name):
    cfg = C[cfg_name]; feats = cfg.get("feats", G.FEATS); trm = cfg.get("train_markets"); boosters = []; meta_p = os.path.join(MOD, f"global_{cfg_name}_meta.json")
    from xgboost import XGBRegressor
    if not REFIT and all(os.path.exists(os.path.join(MOD, f"global_{cfg_name}_s{s}.ubj")) for s in SEEDS):
        for s in SEEDS: m = XGBRegressor(); m.load_model(os.path.join(MOD, f"global_{cfg_name}_s{s}.ubj")); boosters.append(m)
        return boosters, feats, json.load(open(meta_p))
    dd = np.sort(d.loc[d.daily == 1, "fdate"].unique()); keep_daily = set(dd[::5])        # daily era thinned to every 5th session (as the US scorer does)
    tr = (d.matured_21 == 1) & d.y21.notna() & ((d.daily == 0) | d.fdate.isin(keep_daily)) & (d.market.isin(trm) if trm else True); itr = np.where(tr)[0]; cutoff = d.fdate.iloc[itr].max()
    w = np.power(0.5, ((cutoff - d.fdate.iloc[itr]).dt.days.values / 365.25) / cfg["half_life"]).astype("float32") if cfg.get("half_life") else None
    log(f"refit {cfg_name}: {len(itr):,} rows through {cutoff.date()} (markets {'all' if not trm else trm})")
    for s in SEEDS:
        m = XGBRegressor(n_estimators=30 if QUICK else 500, max_depth=4, learning_rate=0.03, subsample=0.8, colsample_bytree=0.6, min_child_weight=200, reg_lambda=5.0, tree_method="hist", n_jobs=6, random_state=s, objective="reg:pseudohubererror")
        m.fit(d[feats].iloc[itr], np.clip(d.y21.values[itr], -0.5, 0.5), sample_weight=w); m.save_model(os.path.join(MOD, f"global_{cfg_name}_s{s}.ubj")); boosters.append(m)
    meta = {"config": cfg_name, "train_through": str(cutoff.date()), "n_train": int(len(itr)), "seeds": SEEDS, "fitted": time.strftime("%Y-%m-%d %H:%M"), "quick": QUICK}; json.dump(meta, open(meta_p, "w"), indent=1); return boosters, feats, meta
models = {n: fit_or_load(n) for n in needed}
uni = pd.read_csv(os.path.join(TV, "sp500-dashboard", "data", "universe.csv")); names = dict(zip(uni.symbol, uni.name))
from scipy.stats import spearmanr
rows = []; blocs = {}; asof = {}
for mk in [m for m in d.market.unique() if m != "US"]:
    dm = d[d.market == mk]; f = last_complete(mk, pd.DatetimeIndex(dm.fdate.unique())); src = override.get(mk, champ); boosters, feats, meta = models[src]
    if f is None: continue
    x = dm[dm.fdate == f]; asof[mk] = str(f.date())
    preds = [b.predict(x[feats]) for b in boosters]; pred = np.mean(preds, axis=0); rho = float(np.mean([spearmanr(preds[i], preds[j]).correlation for i in range(len(preds)) for j in range(i + 1, len(preds))])) if len(preds) > 1 else None
    o = x[["symbol", "sector", "market", "fdate", "atr_pct14", "dv20_usd", "close_usd", "beta_63", "r_12_1"]].copy(); o["score"] = pred.astype("float32"); o["score_ra"] = o.score / o.atr_pct14.clip(lower=0.01)
    o["eligible"] = (o.dv20_usd >= 5e6) & (o.close_usd >= 1); o["rank_raw"] = o.score.rank(ascending=False, method="first").astype(int); o["rank_pct"] = o.rank_raw / len(o)
    el = o[o.eligible].sort_values("score_ra", ascending=False); o["rank_ra"] = o.symbol.map(dict(zip(el.symbol, np.arange(1, len(el) + 1)))); o["seed_rho"] = rho; o["source_cfg"] = src
    st = status.get(mk, {}).get("status", "NOT FIT"); o["status"] = st; o["n_eligible"] = int(o.eligible.sum())
    if mk in EUROPE: o["bloc"] = "Europe"
    else:
        o["bloc"] = mk; picks = el.drop_duplicates("sector").head(10).symbol.tolist() if (st == "COVERED" and o.eligible.sum() >= 60) else []
        o["pick"] = o.symbol.isin(picks); blocs[mk] = {"as_of": asof[mk], "status": st if o.eligible.sum() >= 60 else ("SIGNAL-ONLY" if st == "COVERED" else st), "n_eligible": int(o.eligible.sum()), "picks": picks, "source_cfg": src, "seed_rho": rho}
    rows.append(o)
S = pd.concat(rows, ignore_index=True)
eu = S[S.bloc == "Europe"]
if len(eu):
    ele = eu[eu.eligible].sort_values("score_ra", ascending=False); by_names = eu.groupby("market").eligible.sum(); s1 = {m for m in EUROPE if status.get(m, {}).get("S1g")}
    covered = (ele.shape[0] >= 60) and (by_names[[m for m in by_names.index if m in s1]].sum() > by_names.sum() / 2)
    picks = []; per_c = {}
    for _, r in ele.drop_duplicates("sector").iterrows():
        if per_c.get(r.market, 0) >= 3: continue
        picks.append(r.symbol); per_c[r.market] = per_c.get(r.market, 0) + 1
        if len(picks) == 10: break
    if not covered: picks = []
    S.loc[S.bloc == "Europe", "pick"] = S.symbol.isin(picks); blocs["Europe"] = {"as_of": max(asof[m] for m in EUROPE if m in asof), "status": "COVERED" if covered else "SIGNAL-ONLY", "n_eligible": int(ele.shape[0]), "picks": picks, "source_cfg": champ, "markets_S1g": sorted(s1), "per_country": per_c}
S["pick"] = S.pick.fillna(False).astype(bool); S["name"] = S.symbol.map(names).fillna(S.symbol); S["stop_pct"] = 3 * S.atr_pct14 * 100
S["thesis"] = S.apply(lambda r: f"SHADOW — global v2 candidate ({r.status}); predicted 21-session excess rank {r.rank_pct*100:.1f}th pct in {r.market}, risk-adjusted #{int(r.rank_ra) if pd.notna(r.rank_ra) else '-'}; ATR {r.atr_pct14*100:.1f}%/day → stop {r.stop_pct:.0f}%; USD {r.dv20_usd/1e6:.0f}M/day. Hold 21 sessions; enter near the close.", axis=1)
S = S.sort_values(["bloc", "pick", "rank_ra"], ascending=[True, False, True])
S.to_csv(os.path.join(OUTD, "scores_latest.csv"), index=False)
meta = {"champion": champ, "overrides": override, "as_of": asof, "blocs": blocs, "scored": int(len(S)), "models": {n: models[n][2] for n in needed}, "ts": time.strftime("%Y-%m-%d %H:%M"), "quick": QUICK}
json.dump(meta, open(os.path.join(OUTD, "scores_meta.json"), "w"), indent=1); json.dump(blocs, open(os.path.join(OUTD, "picks_latest.json"), "w"), indent=1)
with open(os.path.join(OUTD, "picks_log.jsonl"), "a") as fh: fh.write(json.dumps({"ts": meta["ts"], "blocs": {k: {"as_of": v["as_of"], "status": v["status"], "picks": v["picks"]} for k, v in blocs.items()}}) + "\n")
log("blocs: " + "; ".join(f"{k} {v['status']} {v['as_of']} {v['picks'][:10]}" for k, v in blocs.items()))
