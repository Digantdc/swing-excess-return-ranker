#!/usr/bin/env python3
"""M-022 blocks E (events) and F (point-in-time fundamentals) joined onto data/dataset_a.parquet -> data/dataset_m022.parquet.
Every value is known at the formation date: EDGAR acceptance timestamps for 8-K events, XBRL `filed` dates for fundamentals
(quarterly flows = 80-100 day durations; annual flows = 350-380 days; instants by period end, available at `filed`).
Env: SMOKE=1 uses dataset_a_smoke.parquet."""
import json, os, time
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); TV = os.path.dirname(ROOT); GM = os.path.join(os.environ.get("GROWTH_MODEL_DIR", os.path.join(TV, "growth-model")), "data")
SMOKE = bool(os.environ.get("SMOKE")); t0 = time.time(); log = lambda m: print(f"[{time.time()-t0:6.0f}s] {m}", flush=True)
ds = pd.read_parquet(os.path.join(ROOT, "data", "dataset_a_smoke.parquet" if SMOKE else "dataset_a.parquet")).sort_values(["fdate", "symbol"]).reset_index(drop=True)
syms = set(ds.symbol.unique()); fdv = ds.fdate.values.astype("datetime64[ns]"); symv = ds.symbol.values
sym_idx = {s: np.where(symv == s)[0] for s in syms}
DICT = {}
def pit_join(series_by_symbol, name, definition, sign, max_age_days=None):
    """series_by_symbol: {symbol: (avail_dates sorted np.datetime64[ns], values)} -> column aligned to ds rows (last value available <= fdate)."""
    out = np.full(len(ds), np.nan, "float32")
    for s, (av, vals) in series_by_symbol.items():
        m = sym_idx.get(s)
        if m is None or len(av) == 0: continue
        k = np.searchsorted(av, fdv[m], side="right") - 1; ok = k >= 0
        if max_age_days is not None:
            age = (fdv[m[ok]] - av[k[ok]]).astype("timedelta64[D]").astype(float); ok2 = age <= max_age_days
            mm = m[ok][ok2]; kk = k[ok][ok2]
        else: mm = m[ok]; kk = k[ok]
        out[mm] = vals[kk]
    ds[name] = out; DICT[name] = {"definition": definition, "expected_sign": sign, "availability_lag": "filing/acceptance date"}
    log(f"  {name}: coverage {np.isfinite(out).mean():.2f}")
# ---------------------------------------------------------------- E: 8-K events
ev = pd.read_parquet(os.path.join(GM, "edgar_8k_events.parquet")); ev = ev[ev.form.str.startswith("8-K") & ev.symbol.isin(syms)].copy()
acc = pd.to_datetime(ev.accepted, utc=True).dt.tz_convert("America/New_York"); ev["day"] = acc.dt.normalize().dt.tz_localize(None); ev["after_open"] = (acc.dt.hour * 60 + acc.dt.minute) >= 9 * 60 + 30
ev["items"] = ev["items"].astype(str)
px = pd.read_parquet(os.path.join(ROOT, "data", "panel.parquet"), columns=["symbol", "date", "close", "volume"]); px = px[px.symbol.isin(syms)]
C = px.pivot(index="date", columns="symbol", values="close").astype("float32"); V = px.pivot(index="date", columns="symbol", values="volume").astype("float32"); del px
idx = C.index; R = C.pct_change(fill_method=None); EWR = R.clip(-0.5, 0.5).mean(axis=1); EWR[R.notna().sum(axis=1) < 50] = np.nan; EWI = (1 + EWR.fillna(0)).cumprod()
Cv = C.values; Vv = V.values; EWIv = EWI.values; colpos = {s: j for j, s in enumerate(C.columns)}
earn = ev[ev["items"].str.contains("2.02")].copy()
def react(d, after):
    i = idx.searchsorted(d); return i + 1 if (after and i < len(idx) and idx[i] == d) else i
earn["ri"] = [react(d, a) for d, a in zip(earn.day, earn.after_open)]; earn = earn[(earn.ri >= 1) & (earn.ri < len(idx) - 1) & earn.symbol.isin(colpos)]
ri = earn.ri.values; j = earn.symbol.map(colpos).values
with np.errstate(all="ignore"):
    earn["ear"] = (Cv[ri + 1, j] / Cv[ri - 1, j] - 1) - (EWIv[ri + 1] / EWIv[ri - 1] - 1)
    earn["ear5"] = (Cv[np.minimum(ri + 4, len(idx) - 1), j] / Cv[ri - 1, j] - 1) - (EWIv[np.minimum(ri + 4, len(idx) - 1)] / EWIv[ri - 1] - 1)
    earn["abn_vol"] = Vv[ri, j] / np.array([np.nanmean(Vv[max(0, i - 60):i, jj]) for i, jj in zip(ri, j)])
earn["avail"] = idx[np.minimum(ri + 1, len(idx) - 1)].values
earn = earn.sort_values(["symbol", "avail"]).dropna(subset=["ear"])
g = {s: (x.avail.values.astype("datetime64[ns]"), x.ear.values) for s, x in earn.groupby("symbol")}
pit_join(g, "ear", "3-day abnormal return around the last earnings 8-K (item 2.02), vs the EW index", "+ (PEAD)", 120)
pit_join({s: (x.avail.values.astype("datetime64[ns]"), x.ear5.values) for s, x in earn.groupby("symbol")}, "ear5", "5-day abnormal return after the last earnings 8-K", "+", 120)
pit_join({s: (x.avail.values.astype("datetime64[ns]"), x.abn_vol.values) for s, x in earn.groupby("symbol")}, "abn_vol_ear", "volume on the earnings reaction day / 60-day average", "+", 120)
pit_join({s: (x.avail.values.astype("datetime64[ns]"), x.avail.values.astype("datetime64[ns]").astype("int64") / 86400e9) for s, x in earn.groupby("symbol")}, "_ear_day", "", "", 120)
ds["days_since_ear"] = (fdv.astype("int64") / 86400e9 - ds["_ear_day"]).astype("float32"); ds.drop(columns="_ear_day", inplace=True); DICT["days_since_ear"] = {"definition": "days since the last earnings reaction day (<=120)", "expected_sign": "?", "availability_lag": "same day"}
ds["ear_recent"] = ((ds.days_since_ear <= 10) & ds.days_since_ear.notna()).astype("float32"); DICT["ear_recent"] = {"definition": "1 if earnings reacted within the last 10 days", "expected_sign": "?", "availability_lag": "same day"}
# 8-K flags over 90 days: financing (2.03 / 3.02), officer changes (5.02), material agreements (1.01), count
ev = ev.sort_values(["symbol", "day"])
for name, pat, defn, sign in [("fin_8k_90", "2.03|3.02", "count of financing 8-Ks (2.03 debt / 3.02 unregistered equity) in 90 days", "-"), ("officer_8k_90", "5.02", "count of officer/director change 8-Ks in 90 days", "-"),
                              ("agreement_8k_90", "1.01", "count of material-agreement 8-Ks in 90 days", "+"), ("n_8k_90", ".", "count of all 8-Ks in 90 days", "?")]:
    sub = ev[ev["items"].str.contains(pat)] if pat != "." else ev
    ser = {}
    for s, x in sub.groupby("symbol"):
        d = x.day.values.astype("datetime64[ns]"); cnt = np.arange(1, len(d) + 1, dtype=float); ser[s] = (d, cnt)
    # count in window = cum(<= fdate) - cum(< fdate-90)
    out = np.full(len(ds), 0.0, "float32")
    for s, (d, cnt) in ser.items():
        m = sym_idx.get(s)
        if m is None: continue
        hi = np.searchsorted(d, fdv[m], side="right"); lo = np.searchsorted(d, fdv[m] - np.timedelta64(90, "D"), side="right"); out[m] = hi - lo
    ds[name] = out; DICT[name] = {"definition": defn, "expected_sign": sign, "availability_lag": "acceptance date"}
log("E block done")
# ---------------------------------------------------------------- F: XBRL point-in-time fundamentals
TAGS = ["NetIncomeLoss", "NetCashProvidedByUsedInOperatingActivities", "Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "GrossProfit", "OperatingIncomeLoss", "EarningsPerShareDiluted",
        "Assets", "CashAndCashEquivalentsAtCarryingValue", "StockholdersEquity", "WeightedAverageNumberOfDilutedSharesOutstanding", "PaymentsForRepurchaseOfCommonStock", "ProceedsFromIssuanceOfCommonStock",
        "ShareBasedCompensation", "ResearchAndDevelopmentExpense", "LongTermDebt", "IncreaseDecreaseInInventories", "IncreaseDecreaseInAccountsReceivable"]
w = pd.read_parquet(os.path.join(GM, "sec_facts_wide.parquet"), columns=["symbol", "tag", "start", "end", "val", "filed"]); w = w[w.symbol.isin(syms) & w.tag.isin(TAGS)].copy()
w["start"] = pd.to_datetime(w.start); w["end"] = pd.to_datetime(w.end); w["filed"] = pd.to_datetime(w.filed); w["dur"] = (w.end - w.start).dt.days
w["filed"] = pd.to_datetime(np.busday_offset(w["filed"].values.astype("datetime64[D]"), 1, roll="backward"))      # C6/V-13 (2026-12-16): a fact filed on day t is used from the next session (filed carries no time of day)
w = w.sort_values("filed").drop_duplicates(["symbol", "tag", "start", "end"], keep="first")      # first filing of each fact = point in time
Q = w[(w.dur >= 80) & (w.dur <= 100)]; A = w[(w.dur >= 350) & (w.dur <= 380)]; I = w[w.start.isna()]
def series(df, tag, fn=None, by_end=True):
    """{symbol: (avail sorted, values)} from a per-symbol time series ordered by period end; fn maps the value array -> feature array."""
    out = {}
    for s, x in df[df.tag == tag].groupby("symbol"):
        x = x.sort_values("end"); v = x.val.values.astype(float); f = fn(v) if fn else v
        order = np.argsort(x.filed.values); out[s] = (x.filed.values.astype("datetime64[ns]")[order], f[order])
    return out
def yoy(v): p = np.roll(v, 4); p[:4] = np.nan; return (v - p) / np.abs(np.where(p != 0, p, np.nan))
def lag4(v): p = np.roll(v, 4); p[:4] = np.nan; return p
def sue(v):
    d = v - lag4(v); sd = pd.Series(d).rolling(8, min_periods=4).std().shift(1).values; return d / np.where(sd > 1e-9, sd, np.nan)
def ttm(v): return pd.Series(v).rolling(4, min_periods=4).sum().values
pit_join(series(Q, "EarningsPerShareDiluted", sue), "sue", "standardised unexpected EPS (seasonal random walk, 8-quarter std), by filing date", "+", 400)
pit_join(series(Q, "NetIncomeLoss", sue), "ni_sue", "standardised unexpected quarterly net income", "+", 400)
rev = series(Q, "Revenues", yoy); rev2 = series(Q, "RevenueFromContractWithCustomerExcludingAssessedTax", yoy)
for s, v in rev2.items(): rev.setdefault(s, v)
pit_join(rev, "rev_yoy_q", "quarterly revenue growth yoy (latest filed quarter)", "+", 400)
# quarterly ratios needing two tags: align by (symbol, end)
def ratio_q(num, den, name, fn=None):
    a = Q[Q.tag == num][["symbol", "end", "filed", "val"]].rename(columns={"val": "n"})
    dens = [den, "RevenueFromContractWithCustomerExcludingAssessedTax"] if den == "Revenues" else [den]
    b = Q[Q.tag.isin(dens)][["symbol", "end", "val"]].rename(columns={"val": "d"}).drop_duplicates(["symbol", "end"])
    m = a.merge(b, on=["symbol", "end"]); m = m[m.d.abs() > 0]; m["r"] = m.n / m.d
    return {s: (x.sort_values("filed").filed.values.astype("datetime64[ns]"), (fn(x.sort_values("end").r.values) if fn else x.sort_values("end").r.values)[np.argsort(x.sort_values("end").filed.values)]) for s, x in m.groupby("symbol")}
pit_join(ratio_q("GrossProfit", "Revenues", "gm"), "gross_margin_q", "quarterly gross margin", "+", 400)
pit_join(ratio_q("OperatingIncomeLoss", "Revenues", "opm"), "op_margin_q", "quarterly operating margin", "+", 400)
pit_join(ratio_q("GrossProfit", "Revenues", "gm", lambda v: v - lag4(v)), "gm_trend_yoy", "gross margin change vs the same quarter a year earlier", "+", 400)
pit_join(ratio_q("OperatingIncomeLoss", "Revenues", "opm", lambda v: v - lag4(v)), "opm_trend_yoy", "operating margin change yoy", "+", 400)
pit_join(series(I, "Assets", yoy), "asset_growth_yoy", "total assets growth yoy (instant, by filing)", "- (asset growth anomaly)", 400)
pit_join(series(Q, "WeightedAverageNumberOfDilutedSharesOutstanding", yoy), "share_chg_yoy", "diluted share count change yoy (dilution +, buybacks -)", "-", 400)
# accruals = (NI - CFO)/Assets on the latest quarter
ni = Q[Q.tag == "NetIncomeLoss"][["symbol", "end", "filed", "val"]].rename(columns={"val": "ni"}); cfo = Q[Q.tag == "NetCashProvidedByUsedInOperatingActivities"][["symbol", "end", "val"]].rename(columns={"val": "cfo"})
ast = I[I.tag == "Assets"][["symbol", "end", "val"]].rename(columns={"val": "assets"})
acc = ni.merge(cfo, on=["symbol", "end"]).merge(ast, on=["symbol", "end"]); acc = acc[acc.assets > 0]; acc["accr"] = (acc.ni - acc.cfo) / acc.assets
pit_join({s: (x.sort_values("filed").filed.values.astype("datetime64[ns]"), x.sort_values("filed").accr.values) for s, x in acc.groupby("symbol")}, "accruals_q", "(net income - CFO) / assets, latest quarter", "-", 400)
cfo_neg = cfo.merge(I[I.tag == "CashAndCashEquivalentsAtCarryingValue"][["symbol", "end", "val", "filed"]].rename(columns={"val": "cash"}), on=["symbol", "end"])
cfo_neg["runway_q"] = np.where(cfo_neg.cfo < 0, cfo_neg.cash / (-cfo_neg.cfo), 40.0)
pit_join({s: (x.sort_values("filed").filed.values.astype("datetime64[ns]"), x.sort_values("filed").runway_q.values.clip(0, 40)) for s, x in cfo_neg.groupby("symbol")}, "cash_runway_q", "quarters of cash at the current burn (40 = not burning)", "+", 400)
# annual (TTM) flows and PIT market cap
shares = series(Q, "WeightedAverageNumberOfDilutedSharesOutstanding")          # quarterly diluted share count (duration fact)
for s_, v_ in series(A, "WeightedAverageNumberOfDilutedSharesOutstanding").items(): shares.setdefault(s_, v_)   # annual-only filers
pit_join(shares, "_shares", "", "", 400); ds["mcap_pit"] = (ds["_shares"] * np.exp(ds.log_price)).astype("float32"); ds["log_mcap_pit"] = np.log(ds.mcap_pit.clip(lower=1e6)).astype("float32"); ds.drop(columns="_shares", inplace=True)
DICT["log_mcap_pit"] = {"definition": "log market cap = latest filed diluted share count x close (point-in-time)", "expected_sign": "- (size)", "availability_lag": "filing date"}
for tag, name, defn, sign in [("PaymentsForRepurchaseOfCommonStock", "buyback_ttm", "annual buybacks / market cap", "+"), ("ProceedsFromIssuanceOfCommonStock", "issuance_ttm", "annual equity issuance / market cap", "-"),
                              ("NetIncomeLoss", "earn_yield", "annual net income / market cap", "+"), ("Revenues", "sales_yield", "annual revenue / market cap", "+"), ("ShareBasedCompensation", "sbc_mcap", "annual SBC / market cap", "-"),
                              ("ResearchAndDevelopmentExpense", "rd_mcap", "annual R&D / market cap", "+"), ("NetCashProvidedByUsedInOperatingActivities", "cfo_yield", "annual CFO / market cap", "+")]:
    pit_join(series(A, tag), "_" + name, "", "", 500); ds[name] = (ds["_" + name] / ds.mcap_pit).astype("float32"); ds.drop(columns="_" + name, inplace=True); DICT[name] = {"definition": defn, "expected_sign": sign, "availability_lag": "10-K filing date"}
pit_join(series(I, "StockholdersEquity"), "_eq", "", "", 400); ds["bm_pit"] = (ds["_eq"] / ds.mcap_pit).astype("float32"); ds.drop(columns="_eq", inplace=True); DICT["bm_pit"] = {"definition": "book equity / market cap (point-in-time)", "expected_sign": "+", "availability_lag": "filing date"}
pit_join(series(I, "LongTermDebt"), "_ltd", "", "", 400); ds["debt_mcap"] = (ds["_ltd"] / ds.mcap_pit).astype("float32"); ds.drop(columns="_ltd", inplace=True); DICT["debt_mcap"] = {"definition": "long-term debt / market cap", "expected_sign": "?", "availability_lag": "filing date"}
ds["fund_covered"] = ds.sue.notna().astype("float32"); DICT["fund_covered"] = {"definition": "1 if XBRL quarterly EPS history exists", "expected_sign": "n/a", "availability_lag": "derived"}
log("F block done")
out = os.path.join(ROOT, "data", "dataset_m022_smoke.parquet" if SMOKE else "dataset_m022.parquet"); ds.to_parquet(out, index=False)
meta = json.load(open(os.path.join(ROOT, "results", "dataset_a_meta_smoke.json" if SMOKE else "dataset_a_meta.json")))
E_F = list(DICT.keys()); meta["blocks"] = {"A": meta["features"], "EF": E_F}; meta["n_features_total"] = len(meta["features"]) + len(E_F); meta["coverage_EF"] = {k: float(ds[k].notna().mean()) for k in E_F if k in ds}
json.dump(meta, open(os.path.join(ROOT, "results", "dataset_meta_smoke.json" if SMOKE else "dataset_meta.json"), "w"), indent=1, default=str)
d0 = json.load(open(os.path.join(ROOT, "results", "feature_dictionary.json"))); d0.update(DICT); json.dump(d0, open(os.path.join(ROOT, "results", "feature_dictionary.json"), "w"), indent=1)
log(f"wrote {out} {ds.shape}")
if not SMOKE: open(os.path.join(ROOT, "state", "DATASET_DONE"), "w").write(time.strftime("%Y-%m-%d %H:%M"))
