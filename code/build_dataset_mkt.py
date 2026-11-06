#!/usr/bin/env python3
"""M-022 v2 — per-market block-A(global) dataset builder (SPEC §4.2).   MARKET="Japan" python3 code/build_dataset_mkt.py
Source: sp500-dashboard/data/ohlcv.parquet = split-adjusted LOCAL-CURRENCY daily bars seeded over the anonymous TradingView websocket
(never-Yahoo compliant; survivor-only: today's listings, no delistings — disclosed in the meta). Computes the A_g features (the v1 block A
minus the EDGAR/insider and SPY/VIX families, plus idx_r_5d/idx_r_21d from the market's headline index when data/mkt/indices.parquet has it),
samples formation dates every STEP-th session from FIRST_FDATE (every session from DAILY_FROM), applies USD-converted eligibility
(fx_series.parquet ccy-per-USD, point-in-time from 2020-02-25, first observation carried back — floors only, never features/labels),
attaches the v1 labels (next-open entry, 10/21/42 sessions, close-entry variants, MFE/MAE 21, market EW and index returns) and writes
data/mkt/dataset_<market>.parquet + results/mkt/dataset_<market>_meta.json. All features use bars <= formation date."""
import json, os, sys, time
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); TV = os.path.dirname(ROOT); DASH = os.path.join(os.environ.get("COCKPIT_DIR", os.path.join(TV, "sp500-dashboard")), "data")
MARKET = os.environ.get("MARKET", "Singapore"); STEP = int(os.environ.get("STEP", 5))
FIRST_FDATE = "2016-07-01"; DAILY_FROM = "2025-09-01"; HORIZONS = (10, 21, 42); HMAX = 42
# TAIL=n (daily runs): build only the last n sessions, from the last n+LOOKBACK bars, into data/mkt/tail/ (China: ~1 GB instead of ~13 GB).
# The longest window is 504 bars (sessions since the 52-week high, capped at 252, on a 252-bar high). px_ath, hist_days and the grid's
# thin-date filter look back to the panel start, so they come from one narrow full-history read of closes. Unset = full build (weekly refit).
TAIL = int(os.environ.get("TAIL", 0)); LOOKBACK = 600
t0 = time.time()
def log(m): print(f"[{time.time()-t0:7.1f}s] {MARKET}: {m}", flush=True)
# listing currency per region (the dashboard's markets.py table); UK quotes in PENCE (÷100 -> GBP)
CCY = {"US": "USD", "China": "CNY", "Japan": "JPY", "India": "INR", "Hong Kong": "HKD", "Taiwan": "TWD", "Korea": "KRW", "Canada": "CAD", "Australia": "AUD", "UK": "GBP", "Singapore": "SGD",
       "Germany": "EUR", "France": "EUR", "Switzerland": "CHF", "Netherlands": "EUR", "Italy": "EUR", "Spain": "EUR", "Sweden": "SEK", "Denmark": "DKK", "Norway": "NOK", "Poland": "PLN", "Finland": "EUR"}
MINOR_UNIT = {"UK": 100.0}
assert MARKET in CCY, f"unknown market {MARKET}"
ccy = CCY[MARKET]; unit = MINOR_UNIT.get(MARKET, 1.0)
LABEL = "US_dash" if MARKET == "US" else MARKET   # the survivor-only US view (V-S1a) never masquerades as the deep-panel US rows
SLUG = LABEL.lower().replace(" ", "_"); OUT = os.path.join(ROOT, "data", "mkt", f"dataset_{SLUG}.parquet")
if TAIL: os.makedirs(os.path.join(ROOT, "data", "mkt", "tail"), exist_ok=True); OUT = os.path.join(ROOT, "data", "mkt", "tail", f"dataset_{SLUG}.parquet")

# ---------------------------------------------------------------- universe + panel
uni = pd.read_csv(os.path.join(DASH, "universe.csv")); u = uni[uni.region == MARKET]
u = u[~(u.sector.isin(["ETF"]) | u.lists.fillna("").str.contains("ETF", case=False))]
syms_all = sorted(u.symbol.unique()); sector_map = dict(zip(u.symbol, u.sector))
PANEL = os.path.join(DASH, "ohlcv.parquet")
if TAIL:
    cf = pd.read_parquet(PANEL, columns=["symbol", "date", "close", "volume"], filters=[("symbol", "in", syms_all)]).drop_duplicates(["symbol", "date"], keep="last")
    CF = cf.pivot(index="date", columns="symbol", values="close").astype("float32"); VF = cf.pivot(index="date", columns="symbol", values="volume").astype("float32"); del cf; CF[CF <= 0] = np.nan
    cntf = CF.notna().sum(axis=1); KEEP = cntf >= 0.5 * cntf.rolling(21, center=True, min_periods=5).median(); CF = CF[KEEP]; VF = VF[KEEP]
    # running totals from the panel start (the EW index and OBV are float32 cumulative series, so they must start where the full build starts)
    RF = CF.pct_change(fill_method=None); EWR_F = RF.clip(-0.5, 0.5).mean(axis=1); EWR_F[RF.notna().sum(axis=1) < 30] = np.nan; EWI_F = (1 + EWR_F.fillna(0)).cumprod()
    OBV_F = (np.sign(RF.fillna(0)) * VF.fillna(0)).cumsum(); del RF, VF
    px = pd.read_parquet(PANEL, filters=[("symbol", "in", syms_all), ("date", ">=", CF.index[max(0, len(CF) - TAIL - LOOKBACK)])])
else: px = pd.read_parquet(PANEL, filters=[("symbol", "in", syms_all)])
px = px.drop_duplicates(["symbol", "date"], keep="last").sort_values(["symbol", "date"])
log(f"universe {len(syms_all)} names; panel rows {len(px):,} syms {px.symbol.nunique()} {px.date.min().date()}..{px.date.max().date()}")
def wide(col): return px.pivot(index="date", columns="symbol", values=col).astype("float32")
C = wide("close"); O = wide("open"); H = wide("high"); L = wide("low"); V = wide("volume")
for M in (C, O, H, L): M[M <= 0] = np.nan
del px
cnt = C.notna().sum(axis=1); med = cnt.rolling(21, center=True, min_periods=5).median(); keep = cnt >= 0.5 * med
if TAIL: keep = KEEP.reindex(C.index).fillna(False).astype(bool)          # the full-history filter, not one recomputed on the cut window
C, O, H, L, V = C[keep], O[keep], H[keep], L[keep], V[keep]
idx = C.index; syms = C.columns
log(f"grid {len(idx)} dates x {len(syms)} syms")
# FX (ccy per USD) on the grid: point-in-time from 2020-02-25, first observation carried back
fx = pd.read_parquet(os.path.join(DASH, "fx_series.parquet")); fx = fx[fx.symbol == ccy].set_index("date").value.sort_index()
if ccy == "USD" and fx.empty: fx = pd.Series(1.0, index=pd.DatetimeIndex(["2020-02-25"]))
FX = fx.reindex(idx.union(fx.index)).ffill().bfill().reindex(idx).astype("float32")          # ccy per USD
if FX.isna().all(): raise SystemExit(f"no FX for {ccy}")
USD = 1.0 / (FX * unit)                                                                       # local price -> USD multiplier
log(f"fx {ccy}: {float(FX.iloc[-1]):.4f} per USD (pit from {fx.index.min().date()}); minor unit {unit}")
# market index (optional)
IDX = None
ip = os.path.join(ROOT, "data", "mkt", "indices.parquet")
if os.path.exists(ip):
    ix = pd.read_parquet(ip); ix = ix[ix.market == MARKET]
    if len(ix): IDX = ix.set_index("date").close.sort_index().reindex(idx).astype("float32"); log(f"index {ix.symbol.iloc[0]} {int(IDX.notna().sum())} bars")

# ---------------------------------------------------------------- formation dates
pos = np.arange(len(idx)); d0 = idx.searchsorted(pd.Timestamp(FIRST_FDATE)); d2 = idx.searchsorted(pd.Timestamp(DAILY_FROM))
fpos = np.concatenate([pos[d0:d2:STEP], pos[d2:]]); fdates = idx[fpos]
if TAIL:
    fdates = idx[-TAIL:]
    assert fdates[0] >= pd.Timestamp(DAILY_FROM), "TAIL reaches back before the daily era (every session is a formation date only from DAILY_FROM)"
log(f"formation dates {len(fdates)} ({fdates[0].date()}..{fdates[-1].date()}); daily from {DAILY_FROM}")
S = {}; DICT = {}
def samp(name, M, definition, sign, lag="0 (bar close)"):
    S[name] = M.reindex(fdates).astype("float32"); DICT[name] = {"definition": definition, "expected_sign": sign, "availability_lag": lag}

# ---------------------------------------------------------------- base series (identical to v1 block A)
R = C.pct_change(fill_method=None); LR = np.log(C).diff(); DV = C * V; prevC = C.shift(1)
TR = np.maximum(H - L, np.maximum((H - prevC).abs(), (L - prevC).abs())); ATR14 = TR.ewm(alpha=1/14, adjust=False, min_periods=10).mean(); ATRP = ATR14 / C
def roll_ret(n): return C / C.shift(n) - 1
for n, nm in [(1, "r_1d"), (2, "r_2d"), (5, "r_5d"), (10, "r_10d"), (21, "r_21d"), (63, "r_63d"), (126, "r_126d"), (252, "r_252d")]:
    samp(nm, roll_ret(n), f"close/close[-{n}] - 1", "?")
samp("r_12_1", C.shift(21) / C.shift(252) - 1, "12-month return excluding the last month", "+")
SMA20, SMA50, SMA200 = C.rolling(20, min_periods=15).mean(), C.rolling(50, min_periods=40).mean(), C.rolling(200, min_periods=150).mean()
samp("px_sma20", C / SMA20 - 1, "close vs 20-day SMA", "?"); samp("px_sma50", C / SMA50 - 1, "close vs 50-day SMA", "+"); samp("px_sma200", C / SMA200 - 1, "close vs 200-day SMA", "+")
samp("sma50_slope", SMA50 / SMA50.shift(10) - 1, "10-day slope of SMA50", "+"); samp("sma200_slope", SMA200 / SMA200.shift(21) - 1, "21-day slope of SMA200", "+")
H52 = H.rolling(252, min_periods=126).max(); L52 = L.rolling(252, min_periods=126).min()
samp("px_52wh", C / H52 - 1, "close vs 52-week high", "?"); samp("px_52wl", C / L52 - 1, "close vs 52-week low", "?"); samp("rng52w_pos", (C - L52) / (H52 - L52), "position inside the 52-week range", "?")
samp("px_ath", C / (CF.cummax().reindex(index=idx, columns=syms) if TAIL else C.cummax()) - 1, "close vs all-time high within the panel (10y panel: 'ATH' = panel high)", "?")
samp("px_20dh", C / H.rolling(20, min_periods=15).max() - 1, "close vs 20-day high", "?")
def days_since(flag, n=252):
    cntv = np.zeros(flag.shape[1], dtype="float32"); vals = flag.values; res = np.empty(vals.shape, dtype="float32")
    for i in range(vals.shape[0]): cntv = np.where(vals[i], 0, cntv + 1); res[i] = cntv
    return pd.DataFrame(res, index=flag.index, columns=flag.columns).clip(upper=n)
samp("days_since_52wh", days_since(H >= H52 - 1e-9), "sessions since the 52-week high (capped 252)", "?")
log("trend done")
samp("atr_pct14", ATRP, "ATR(14, Wilder) / close", "-")
for n in (10, 21, 63, 252): samp(f"rvol_{n}", LR.rolling(n, min_periods=int(n*0.7)).std() * np.sqrt(252), f"annualised realised vol, {n} sessions", "+/-")
samp("vol_ratio_10_63", S["rvol_10"] / S["rvol_63"], "short/medium vol ratio", "?"); samp("vol_ratio_21_252", S["rvol_21"] / S["rvol_252"], "medium/long vol ratio", "?")
BBW = (C.rolling(20, min_periods=15).std() * 4) / SMA20; samp("bbw_pct", BBW.rolling(252, min_periods=126).rank(pct=True), "Bollinger width percentile over 252 sessions", "?")
samp("park_vol_21", np.sqrt((np.log(H / L) ** 2).rolling(21, min_periods=15).mean() / (4 * np.log(2))) * np.sqrt(252), "Parkinson vol, 21 sessions", "+/-")
GAP = O / prevC - 1; samp("gap_vol_21", GAP.rolling(21, min_periods=15).std(), "std of overnight gaps, 21 sessions", "?")
samp("max_ret_21", R.rolling(21, min_periods=15).max(), "max daily return in 21 sessions", "-"); samp("min_ret_21", R.rolling(21, min_periods=15).min(), "min daily return in 21 sessions", "?")
samp("skew_63", R.rolling(63, min_periods=40).skew(), "skew of daily returns, 63 sessions", "-"); samp("kurt_63", R.rolling(63, min_periods=40).kurt(), "kurtosis, 63 sessions", "?")
RV21 = LR.rolling(21, min_periods=15).std(); samp("volvol_63", RV21.rolling(63, min_periods=40).std() / RV21.rolling(63, min_periods=40).mean(), "vol of vol", "?")
log("vol done")
EWR = R.clip(-0.5, 0.5).mean(axis=1); EWR[R.notna().sum(axis=1) < 30] = np.nan; EWI = (1 + EWR.fillna(0)).cumprod()
if TAIL: EWR = EWR_F.reindex(idx); EWI = EWI_F.reindex(idx)
ewr_w = pd.DataFrame(np.repeat(EWR.values[:, None], len(syms), axis=1), index=idx, columns=syms, dtype="float32")
cov = (R * ewr_w).rolling(63, min_periods=40).mean() - R.rolling(63, min_periods=40).mean() * ewr_w.rolling(63, min_periods=40).mean(); var = ewr_w.rolling(63, min_periods=40).var(); BETA = cov / var
samp("beta_63", BETA, "beta vs the market's equal-weight index, 63 sessions", "?")
resid = R - BETA * ewr_w; samp("idio_vol_63", resid.rolling(63, min_periods=40).std() * np.sqrt(252), "idiosyncratic vol vs the EW index", "+/-"); del cov, var, resid
samp("clv_1d", ((C - L) - (H - C)) / (H - L).replace(0, np.nan), "close location value", "+"); samp("gap_1d", GAP, "overnight gap on the formation bar", "-"); samp("range_pct_1d", (H - L) / C, "formation-bar range / close", "?")
UP = (R > 0).astype("float32").where(R.notna()); samp("up_share_10", UP.rolling(10, min_periods=8).mean(), "share of up days, 10", "?"); samp("up_share_21", UP.rolling(21, min_periods=15).mean(), "share of up days, 21", "?")
def streak(R):
    vals = R.values; res = np.empty(vals.shape, dtype="float32"); cur = np.zeros(vals.shape[1], dtype="float32")
    for i in range(vals.shape[0]):
        up = vals[i] > 0; dn = vals[i] < 0; cur = np.where(up, np.where(cur > 0, cur + 1, 1), np.where(dn, np.where(cur < 0, cur - 1, -1), cur)); res[i] = cur
    return pd.DataFrame(res, index=R.index, columns=R.columns)
samp("streak", streak(R), "consecutive up/down sessions", "-")
log("candle done")
DV20 = DV.rolling(20, min_periods=15).median()
samp("log_dv20", np.log(DV20.clip(lower=1)), "log 20-day median LOCAL-currency volume value (size/liquidity proxy; ranked within market)", "?")
samp("rvol5", V.rolling(5, min_periods=4).mean() / V.rolling(60, min_periods=40).mean(), "5/60-day volume ratio", "+"); samp("dv_ratio_5_60", DV.rolling(5, min_periods=4).mean() / DV.rolling(60, min_periods=40).mean(), "5/60-day value ratio", "?")
upv = V.where(R > 0, 0.0); dnv = V.where(R < 0, 0.0); samp("updown_vol_20", upv.rolling(20, min_periods=15).sum() / dnv.rolling(20, min_periods=15).sum().replace(0, np.nan), "up/down volume, 20", "+")
OBV = OBV_F.reindex(index=idx, columns=syms) if TAIL else (np.sign(R.fillna(0)) * V.fillna(0)).cumsum(); samp("obv_slope_20", (OBV - OBV.shift(20)) / V.rolling(20, min_periods=15).sum().replace(0, np.nan), "OBV slope 20", "+")
samp("amihud_21", (R.abs() / DV.replace(0, np.nan)).rolling(21, min_periods=15).mean() * 1e6, "Amihud illiquidity (local ccy; ranked within market)", "?")
vz = (V - V.rolling(63, min_periods=40).mean()) / V.rolling(63, min_periods=40).std(); samp("n_3sig_vol_21", (vz > 3).astype("float32").rolling(21, min_periods=15).sum(), "3-sigma volume days in 21", "?"); samp("vol_z_1d", vz, "volume z-score", "?")
samp("days_since_maxvol_63", days_since(V >= V.rolling(63, min_periods=40).max() - 1e-6, 63), "sessions since the 63-day volume max", "?")
log("volume done")
ON = np.log(O / prevC); ID = np.log(C / O)
samp("overnight_21", ON.rolling(21, min_periods=15).sum(), "overnight log returns, 21", "+"); samp("intraday_21", ID.rolling(21, min_periods=15).sum(), "intraday log returns, 21", "-"); samp("overnight_63", ON.rolling(63, min_periods=40).sum(), "overnight log returns, 63", "+")
samp("resid_mom_6_1", (C.shift(21) / C.shift(126) - 1) - BETA * pd.DataFrame(np.repeat((EWI.shift(21) / EWI.shift(126) - 1).values[:, None], len(syms), axis=1), index=idx, columns=syms), "residual 6-1 momentum vs EW index", "+")
samp("max_dd_63", C / C.rolling(63, min_periods=40).max() - 1, "drawdown from the 63-day high", "?")
samp("log_price", np.log(C), "log close (local currency; ranked within market)", "?"); samp("hist_days", (CF.notna().astype("float32").cumsum().reindex(index=idx, columns=syms) if TAIL else C.notna().astype("float32").cumsum()),"sessions of history", "?")
samp("dv20_med", DV20, "20-day median local value traded (eligibility)", "n/a")
def xrank(M): return M.rank(axis=1, pct=True).astype("float32")
S["rs_1w"] = xrank(S["r_5d"]); S["rs_1m"] = xrank(S["r_21d"]); S["rs_3m"] = xrank(S["r_63d"]); S["rs_6m"] = xrank(S["r_126d"]); S["accel"] = (S["rs_1m"] - S["rs_6m"]) * 100
S["mom_score"] = xrank(0.3 * S["r_21d"] + 0.4 * S["r_63d"] + 0.3 * S["r_126d"]); S["cs_atr_rank"] = xrank(S["atr_pct14"]); S["cs_dv_rank"] = xrank(S["log_dv20"])
for k in ("rs_1w", "rs_1m", "rs_3m", "rs_6m", "accel", "mom_score", "cs_atr_rank", "cs_dv_rank"): DICT[k] = {"definition": f"within-(market,date) rank feature {k} as in v1", "expected_sign": "?", "availability_lag": "0"}
sec = pd.Series([sector_map.get(s, "Unknown") for s in syms], index=syms)
def sector_median(name): return S[name].T.groupby(sec).transform("median").T.astype("float32")
sm21 = sector_median("r_21d"); S["sec_r_5d"] = sector_median("r_5d"); S["sec_r_21d"] = sm21; S["sec_rs_21d"] = S["r_21d"] - sm21
above50 = (S["px_sma50"] > 0).astype("float32").where(S["px_sma50"].notna()); S["sec_breadth_50"] = above50.T.groupby(sec).transform("mean").T.astype("float32")
for k in ("sec_r_5d", "sec_r_21d", "sec_rs_21d", "sec_breadth_50"): DICT[k] = {"definition": f"sector feature {k} (GICS-11, current sector map) as in v1", "expected_sign": "?", "availability_lag": "0"}
log("ranks/sector done")
reg = pd.DataFrame(index=idx)
reg["ew_r_5d"] = EWI / EWI.shift(5) - 1; reg["ew_r_21d"] = EWI / EWI.shift(21) - 1; reg["ew_r_63d"] = EWI / EWI.shift(63) - 1
reg["ew_vol_21"] = EWR.rolling(21, min_periods=15).std() * np.sqrt(252); reg["ew_dd_252"] = EWI / EWI.rolling(252, min_periods=126).max() - 1
reg["breadth_50"] = (C > SMA50).sum(axis=1) / SMA50.notna().sum(axis=1).replace(0, np.nan); reg["breadth_200"] = (C > SMA200).sum(axis=1) / SMA200.notna().sum(axis=1).replace(0, np.nan)
reg["disp_21"] = roll_ret(21).std(axis=1); reg["share_up_1d"] = (R > 0).sum(axis=1) / R.notna().sum(axis=1).replace(0, np.nan)
reg["newhigh_share"] = (C >= H52 * 0.99).sum(axis=1) / H52.notna().sum(axis=1).replace(0, np.nan); reg["n_names"] = C.notna().sum(axis=1)
reg["idx_r_5d"] = (IDX / IDX.shift(5) - 1) if IDX is not None else np.nan; reg["idx_r_21d"] = (IDX / IDX.shift(21) - 1) if IDX is not None else np.nan
reg["dow"] = idx.dayofweek; reg["month"] = idx.month
regf = reg.reindex(fdates).astype("float32")
for c in regf.columns: DICT[c] = {"definition": f"date-level regime feature {c} for {MARKET} (EW index / breadth / headline index)", "expected_sign": "?", "availability_lag": "0"}
log("regime done")
# ---------------------------------------------------------------- labels (v1 definitions; market EW and index instead of SPY)
O1 = O.shift(-1).reindex(fdates).astype("float32"); C0 = C.reindex(fdates).astype("float32"); E = O1.values; LB = {}
for n in HORIZONS:
    Cn = C.shift(-n).reindex(fdates).astype("float32").values
    LB[f"r_o1_c{n}"] = (Cn / E - 1).astype("float32"); LB[f"r_c0_c{n}"] = (Cn / C0.values - 1).astype("float32")
    LB[f"ew_ret_{n}"] = np.repeat((EWI.shift(-n) / EWI.shift(-1) - 1).reindex(fdates).values[:, None], len(syms), axis=1).astype("float32")
    if IDX is not None: LB[f"idx_ret_{n}"] = np.repeat((IDX.shift(-n) / IDX.shift(-1) - 1).reindex(fdates).values[:, None], len(syms), axis=1).astype("float32")
    LB[f"r_o1_o{n}"] = (O.shift(-n - 1).reindex(fdates).astype("float32").values / E - 1).astype("float32")
fwd_max = H[::-1].rolling(21, min_periods=1).max()[::-1].shift(-1).reindex(fdates).astype("float32").values; fwd_min = L[::-1].rolling(21, min_periods=1).min()[::-1].shift(-1).reindex(fdates).astype("float32").values
LB["mfe_21"] = (fwd_max / E - 1).astype("float32"); LB["mae_21"] = (fwd_min / E - 1).astype("float32"); LB["r_o1_c1"] = (C.shift(-1).reindex(fdates).astype("float32").values / E - 1).astype("float32")
nbars = np.zeros(E.shape, dtype="int16")
for k in range(1, HMAX + 1): nbars += ~np.isnan(C.shift(-k).reindex(fdates).astype("float32").values)
LB["n_fwd_bars"] = nbars.astype("float32"); LB["matured_21"] = (nbars >= 21).astype("float32"); LB["matured_42"] = (nbars >= 42).astype("float32")
log("labels done")
# ---------------------------------------------------------------- eligibility (USD-converted floors) + stack
usd_f = USD.reindex(fdates).values[:, None]
close_usd = C.reindex(fdates).values * usd_f; dv_usd = S["dv20_med"].values * usd_f
elig = (S["hist_days"].values >= 126) & (close_usd >= 1.0) & (dv_usd >= 2e6) & ~np.isnan(S["atr_pct14"].values)
is_last = np.zeros(E.shape, dtype=bool); is_last[-1, :] = True; elig &= (~np.isnan(E)) | is_last
fi, sj = np.where(elig); log(f"eligible rows {len(fi):,}")
out = {"fdate": fdates.values[fi], "symbol": syms.values[sj], "sector": sec.values[sj]}
for k, M in S.items(): out[k] = M.values[fi, sj]
for c in regf.columns: out[c] = regf[c].values[fi]
for k, A in LB.items(): out[k] = A[fi, sj]
out["entry_open"] = E[fi, sj]; out["entry_gap"] = (E / C.reindex(fdates).values - 1)[fi, sj]; out["close_usd"] = close_usd[fi, sj].astype("float32"); out["dv20_usd"] = dv_usd[fi, sj].astype("float32")
ds = pd.DataFrame(out); ds["fdate"] = pd.to_datetime(ds.fdate); ds["market"] = LABEL; ds["ccy"] = ccy; ds["daily"] = (ds.fdate >= pd.Timestamp(DAILY_FROM)).astype("int8")
for n in HORIZONS:
    ds[f"y{n}"] = (ds[f"r_o1_c{n}"] - ds.groupby("fdate")[f"r_o1_c{n}"].transform("mean")).astype("float32")
    ds[f"y{n}_c0"] = (ds[f"r_c0_c{n}"] - ds.groupby("fdate")[f"r_c0_c{n}"].transform("mean")).astype("float32")
ds.to_parquet(OUT, index=False)
if TAIL: log(f"tail done: {ds.shape} -> {OUT}"); sys.exit(0)          # the meta + feature dictionary describe the full build only
m = ds[ds.matured_21 == 1]; per_date = ds[ds.dv20_usd >= 5e6].groupby("fdate").size()
meta = {"market": LABEL, "ccy": ccy, "minor_unit": unit, "built": time.strftime("%Y-%m-%d %H:%M"), "rows": int(len(ds)), "matured21_rows": int(len(m)), "symbols": int(ds.symbol.nunique()), "cohorts": int(ds.fdate.nunique()),
        "first_fdate": str(ds.fdate.min().date()), "last_fdate": str(ds.fdate.max().date()), "features": [k for k in S if k != "dv20_med"] + list(regf.columns), "n_features": len(S) - 1 + len(regf.columns),
        "labels": list(LB.keys()) + [f"y{n}" for n in HORIZONS] + [f"y{n}_c0" for n in HORIZONS], "rows_by_year": {str(k): int(v) for k, v in ds.groupby(ds.fdate.dt.year).size().items()},
        "eligible_names_per_date_usd5m": {"median": float(per_date.median()) if len(per_date) else 0, "p10": float(per_date.quantile(0.1)) if len(per_date) else 0, "last": int(per_date.iloc[-1]) if len(per_date) else 0},
        "r21_mean_by_year": {str(y): float(g.r_o1_c21.mean()) for y, g in m.groupby(m.fdate.dt.year)}, "index": (ix.symbol.iloc[0] if IDX is not None else None), "step_days": STEP, "daily_from": DAILY_FROM,
        "survivorship": "survivor-only (today's listings; no delistings) — relative-ranking claims only", "source_panel": "sp500-dashboard/data/ohlcv.parquet (TradingView websocket seed, splits-adjusted)", "fx_pit_from": str(fx.index.min().date()),
        "code_hash": __import__("subprocess").run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip() or "untracked", "builder_md5": __import__("hashlib").md5(open(os.path.abspath(__file__), "rb").read()).hexdigest()[:10], "secs": round(time.time() - t0)}
json.dump(meta, open(os.path.join(ROOT, "results", "mkt", f"dataset_{SLUG}_meta.json"), "w"), indent=1, default=str)
if MARKET == "Japan": json.dump(DICT, open(os.path.join(ROOT, "results", "mkt", "feature_dictionary_global.json"), "w"), indent=1)
log(f"done: {ds.shape} -> {OUT}")
