#!/usr/bin/env python3
"""M-022 dataset builder (block A + labels + X). Derived from the M-021 builder (point-in-time; wide-matrix style, as in M-001 v4).

Reads the repaired US deep panel (split-adjusted OHLCV, incl. recovered delistings), computes ~75
price/volume/regime/event features on the full daily grid, samples formation dates (every 4th trading day
1998-01 -> 2025-08, EVERY trading day from 2025-09-01), applies eligibility, and attaches triple-barrier
labels for the owner's trade plan (entry next open O1; take-profit +T; stop -1.5*ATR14%; time exit H).
Outputs data/dataset_swing.parquet (+ results/dataset_meta.json, results/feature_dictionary.json) and
touches state/DATASET_DONE. Env: SMOKE=1 builds a small slice for a smoke test.
All features use bars <= formation date; events use EDGAR acceptance date <= formation date."""
import json, os, sys, time
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TV = os.path.dirname(ROOT)
GM = os.path.join(os.environ.get("GROWTH_MODEL_DIR", os.path.join(TV, "growth-model")), "data")
DASH = os.path.join(os.environ.get("COCKPIT_DIR", os.path.join(TV, "sp500-dashboard")), "data")
SMOKE = bool(os.environ.get("SMOKE"))
OUT = os.path.join(ROOT, "data", "dataset_a_smoke.parquet" if SMOKE else "dataset_a.parquet")
t0 = time.time()
def log(m): print(f"[{time.time()-t0:7.1f}s] {m}", flush=True)

COST = 0.0025            # round-trip: 10bp slippage each way + IBKR commission
STOP_MULT = 1.5          # stop = 1.5 x ATR14% below the entry
TARGETS = (0.03, 0.05, 0.10)
HORIZONS = (10, 21, 42)
HMAX = max(HORIZONS)
FIRST_FDATE = "2003-01-02"
LAST_SAMPLED = "2025-08-31"      # every 4th trading day up to here ...
DAILY_FROM = "2025-09-01"        # ... then every trading day (acceptance window + live)
STEP = int(os.environ.get("STEP", 5))            # weekly cohorts (weekday rotates)

# ---------------------------------------------------------------- universe
uni = pd.read_csv(os.path.join(DASH, "universe.csv"))
us = uni[uni.region == "US"]
etf = set(us[us.sector.isin(["ETF"]) | us.lists.fillna("").str.contains("ETF", case=False)].symbol)
sector_map = dict(zip(us.symbol, us.sector))
PANEL = os.path.join(ROOT, "data", "panel.parquet")
px = pd.read_parquet(PANEL if os.path.exists(PANEL) else os.path.join(GM, "ohlcv_repaired.parquet"))
px = px[~px.symbol.isin(etf) & ~px.symbol.str.startswith("^")]
if SMOKE:
    keep = sorted(px.symbol.unique())[::12]
    px = px[px.symbol.isin(keep) & (px.date >= "2012-01-01")]
px = px.drop_duplicates(["symbol", "date"], keep="last").sort_values(["symbol", "date"])
log(f"panel rows {len(px):,} syms {px.symbol.nunique()} {px.date.min().date()}..{px.date.max().date()}")

def wide(col): return px.pivot(index="date", columns="symbol", values=col).astype("float32")
C = wide("close"); O = wide("open"); H = wide("high"); L = wide("low"); V = wide("volume")
for M in (C, O, H, L): M[M <= 0] = np.nan          # a zero/negative price is a bad bar, never an entry
del px
# trading-date grid: drop stray dates where far fewer names than usual have bars
cnt = C.notna().sum(axis=1)
med = cnt.rolling(21, center=True, min_periods=5).median()
keep = cnt >= 0.5 * med
C, O, H, L, V = C[keep], O[keep], H[keep], L[keep], V[keep]
idx = C.index; syms = C.columns
log(f"grid {len(idx)} dates x {len(syms)} syms")
# symbol first/last bar
last_bar = C.apply(lambda s: s.last_valid_index())

# ---------------------------------------------------------------- formation dates
pos = np.arange(len(idx))
d0 = idx.searchsorted(pd.Timestamp(FIRST_FDATE)); d1 = idx.searchsorted(pd.Timestamp(LAST_SAMPLED), side="right")
d2 = idx.searchsorted(pd.Timestamp(DAILY_FROM))
fpos = np.concatenate([pos[d0:d1:STEP], pos[d2:]])
fdates = idx[fpos]
log(f"formation dates {len(fdates)} ({fdates[0].date()}..{fdates[-1].date()}); daily from {DAILY_FROM}")

S = {}                                   # sampled feature matrices (fdates x syms)
DICT = {}                                # feature dictionary
def samp(name, M, definition, sign, lag="0 (bar close)"):
    S[name] = M.reindex(fdates).astype("float32"); DICT[name] = {"definition": definition, "expected_sign": sign, "availability_lag": lag}

# ---------------------------------------------------------------- base series
R = C.pct_change(fill_method=None)
LR = np.log(C).diff()
DV = (C * V)                               # dollar volume
prevC = C.shift(1)
TR = np.maximum(H - L, np.maximum((H - prevC).abs(), (L - prevC).abs()))
ATR14 = TR.ewm(alpha=1/14, adjust=False, min_periods=10).mean()
ATRP = (ATR14 / C)
def roll_ret(n): return C / C.shift(n) - 1

# returns
for n, nm in [(1, "r_1d"), (2, "r_2d"), (5, "r_5d"), (10, "r_10d"), (21, "r_21d"), (63, "r_63d"), (126, "r_126d"), (252, "r_252d")]:
    samp(nm, roll_ret(n), f"close/close[-{n}] - 1", "? (short-term: reversal; 3-12m: momentum)")
samp("r_12_1", C.shift(21) / C.shift(252) - 1, "12-month return excluding the last month", "+")
log("returns done")
# trend / position
SMA20, SMA50, SMA200 = C.rolling(20, min_periods=15).mean(), C.rolling(50, min_periods=40).mean(), C.rolling(200, min_periods=150).mean()
samp("px_sma20", C / SMA20 - 1, "close vs 20-day SMA", "?")
samp("px_sma50", C / SMA50 - 1, "close vs 50-day SMA", "+")
samp("px_sma200", C / SMA200 - 1, "close vs 200-day SMA", "+")
samp("sma50_slope", SMA50 / SMA50.shift(10) - 1, "10-day slope of SMA50", "+")
samp("sma200_slope", SMA200 / SMA200.shift(21) - 1, "21-day slope of SMA200", "+")
H52 = H.rolling(252, min_periods=126).max(); L52 = L.rolling(252, min_periods=126).min()
samp("px_52wh", C / H52 - 1, "close vs 52-week high (<=0)", "? (near high = momentum; deep = turnaround)")
samp("px_52wl", C / L52 - 1, "close vs 52-week low (>=0)", "?")
samp("rng52w_pos", (C - L52) / (H52 - L52), "position inside the 52-week range 0..1", "?")
ATH = C.cummax()
samp("px_ath", C / ATH - 1, "close vs all-time high within the panel", "?")
H20 = H.rolling(20, min_periods=15).max()
samp("px_20dh", C / H20 - 1, "close vs 20-day high", "?")
# days since 52w high: count of sessions since the rolling max was set
is_high = (H >= H52 - 1e-9)
def days_since(flag, n=252):
    out = pd.DataFrame(np.nan, index=flag.index, columns=flag.columns, dtype="float32")
    cnt = np.zeros(flag.shape[1], dtype="float32"); vals = flag.values
    res = np.empty(vals.shape, dtype="float32")
    for i in range(vals.shape[0]):
        cnt = np.where(vals[i], 0, cnt + 1); res[i] = cnt
    out[:] = res; return out.clip(upper=n)
samp("days_since_52wh", days_since(is_high), "sessions since the 52-week high was set (capped 252)", "?")
log("trend done")
# volatility block
samp("atr_pct14", ATRP, "ATR(14, Wilder) / close", "+ for hit rate, - for plan return (lottery asymmetry)")
for n in (10, 21, 63, 252):
    samp(f"rvol_{n}", LR.rolling(n, min_periods=int(n*0.7)).std() * np.sqrt(252), f"annualised realised vol of log returns, {n} sessions", "+/-")
samp("vol_ratio_10_63", S["rvol_10"] / S["rvol_63"], "short/medium vol ratio (expansion >1)", "?")
samp("vol_ratio_21_252", S["rvol_21"] / S["rvol_252"], "medium/long vol ratio", "?")
BBW = (C.rolling(20, min_periods=15).std() * 4) / SMA20
samp("bbw_pct", BBW.rolling(252, min_periods=126).rank(pct=True), "Bollinger width percentile over 252 sessions", "?")
PARK = np.sqrt((np.log(H / L) ** 2).rolling(21, min_periods=15).mean() / (4 * np.log(2))) * np.sqrt(252)
samp("park_vol_21", PARK, "Parkinson (high-low) vol, 21 sessions, annualised", "+/-")
GAP = O / prevC - 1
samp("gap_vol_21", GAP.rolling(21, min_periods=15).std(), "std of overnight gaps, 21 sessions", "?")
samp("max_ret_21", R.rolling(21, min_periods=15).max(), "max daily return in 21 sessions (MAX lottery feature)", "-")
samp("min_ret_21", R.rolling(21, min_periods=15).min(), "min daily return in 21 sessions", "?")
samp("skew_63", R.rolling(63, min_periods=40).skew(), "skew of daily returns, 63 sessions", "-")
samp("kurt_63", R.rolling(63, min_periods=40).kurt(), "kurtosis of daily returns, 63 sessions", "?")
RV21 = LR.rolling(21, min_periods=15).std()
samp("volvol_63", RV21.rolling(63, min_periods=40).std() / RV21.rolling(63, min_periods=40).mean(), "vol of vol (cv of 21d vol over 63d)", "?")
log("vol done")
# equal-weight universe index (regime proxy for all years)
EWR = R.clip(-0.5, 0.5).mean(axis=1)      # daily equal-weight return (winsorised: one bad bar must not move the index)
EWR[R.notna().sum(axis=1) < 50] = np.nan
EWI = (1 + EWR.fillna(0)).cumprod()
ewr_w = pd.DataFrame(np.repeat(EWR.values[:, None], len(syms), axis=1), index=idx, columns=syms, dtype="float32")
# beta / idio vol vs the EW index (63 sessions)
cov = (R * ewr_w).rolling(63, min_periods=40).mean() - R.rolling(63, min_periods=40).mean() * ewr_w.rolling(63, min_periods=40).mean()
var = ewr_w.rolling(63, min_periods=40).var()
BETA = cov / var
samp("beta_63", BETA, "beta vs the equal-weight universe index, 63 sessions", "?")
resid = R - BETA * ewr_w
samp("idio_vol_63", resid.rolling(63, min_periods=40).std() * np.sqrt(252), "idiosyncratic vol (residual to EW index), annualised", "+/-")
del cov, var, resid
log("beta done")
# candle / day structure
samp("clv_1d", ((C - L) - (H - C)) / (H - L).replace(0, np.nan), "close location value on the formation bar (-1..1)", "+")
samp("gap_1d", GAP, "overnight gap on the formation bar", "- (gap-ups fade)")
samp("range_pct_1d", (H - L) / C, "formation-bar range / close", "?")
UP = (R > 0).astype("float32").where(R.notna())
samp("up_share_10", UP.rolling(10, min_periods=8).mean(), "share of up days, 10 sessions", "?")
samp("up_share_21", UP.rolling(21, min_periods=15).mean(), "share of up days, 21 sessions (information discreteness)", "?")
def streak(R):
    vals = R.values; res = np.empty(vals.shape, dtype="float32"); cur = np.zeros(vals.shape[1], dtype="float32")
    for i in range(vals.shape[0]):
        up = vals[i] > 0; dn = vals[i] < 0
        cur = np.where(up, np.where(cur > 0, cur + 1, 1), np.where(dn, np.where(cur < 0, cur - 1, -1), cur)); res[i] = cur
    return pd.DataFrame(res, index=R.index, columns=R.columns)
samp("streak", streak(R), "consecutive up (+) / down (-) sessions", "- (reversal)")
log("candle done")
# volume block
DV20 = DV.rolling(20, min_periods=15).median()
samp("log_dv20", np.log(DV20.clip(lower=1)), "log 20-day median dollar volume (size/liquidity proxy)", "?")
samp("rvol5", V.rolling(5, min_periods=4).mean() / V.rolling(60, min_periods=40).mean(), "5-day / 60-day volume ratio", "+ (attention)")
samp("dv_ratio_5_60", DV.rolling(5, min_periods=4).mean() / DV.rolling(60, min_periods=40).mean(), "5/60-day dollar-volume ratio", "?")
upv = V.where(R > 0, 0.0); dnv = V.where(R < 0, 0.0)
samp("updown_vol_20", upv.rolling(20, min_periods=15).sum() / dnv.rolling(20, min_periods=15).sum().replace(0, np.nan), "up-day volume / down-day volume, 20 sessions", "+")
OBV = (np.sign(R.fillna(0)) * V.fillna(0)).cumsum()
samp("obv_slope_20", (OBV - OBV.shift(20)) / V.rolling(20, min_periods=15).sum().replace(0, np.nan), "OBV change over 20 sessions / 20-day volume", "+")
samp("amihud_21", (R.abs() / DV.replace(0, np.nan)).rolling(21, min_periods=15).mean() * 1e6, "Amihud illiquidity (|r|/$vol), 21 sessions x1e6", "?")
vz = (V - V.rolling(63, min_periods=40).mean()) / V.rolling(63, min_periods=40).std()
samp("n_3sig_vol_21", (vz > 3).astype("float32").rolling(21, min_periods=15).sum(), "count of 3-sigma volume days in 21 sessions", "?")
samp("vol_z_1d", vz, "volume z-score of the formation bar vs 63 sessions", "?")
is_maxvol = V >= V.rolling(63, min_periods=40).max() - 1e-6
samp("days_since_maxvol_63", days_since(is_maxvol, 63), "sessions since the 63-day volume maximum", "?")
log("volume done")
# X block — cross-sectional structure
ON = np.log(O / prevC); ID = np.log(C / O)
samp("overnight_21", ON.rolling(21, min_periods=15).sum(), "sum of overnight log returns, 21 sessions", "+ (overnight anomaly)")
samp("intraday_21", ID.rolling(21, min_periods=15).sum(), "sum of intraday log returns, 21 sessions", "- ")
samp("overnight_63", ON.rolling(63, min_periods=40).sum(), "sum of overnight log returns, 63 sessions", "+")
samp("resid_mom_6_1", (C.shift(21) / C.shift(126) - 1) - BETA * (pd.DataFrame(np.repeat((EWI.shift(21) / EWI.shift(126) - 1).values[:, None], len(syms), axis=1), index=idx, columns=syms)), "residual 6-1 momentum (beta-adjusted vs EW index)", "+")
samp("max_dd_63", C / C.rolling(63, min_periods=40).max() - 1, "drawdown from the 63-day high", "?")
# fundamentals-free size proxy + price
samp("log_price", np.log(C), "log close (price level)", "?")
samp("hist_days", C.notna().astype("float32").cumsum(), "sessions of history available", "?")
samp("dv20_med", DV20, "20-day median dollar volume (eligibility/floor)", "n/a")

# ---------------------------------------------------------------- cross-sectional ranks at formation dates
def xrank(M): return M.rank(axis=1, pct=True).astype("float32")
S["rs_1w"] = xrank(S["r_5d"]); DICT["rs_1w"] = {"definition": "within-date percentile of r_5d", "expected_sign": "?", "availability_lag": "0"}
S["rs_1m"] = xrank(S["r_21d"]); DICT["rs_1m"] = {"definition": "within-date percentile of r_21d (dashboard RS 1m)", "expected_sign": "?", "availability_lag": "0"}
S["rs_3m"] = xrank(S["r_63d"]); DICT["rs_3m"] = {"definition": "within-date percentile of r_63d", "expected_sign": "+", "availability_lag": "0"}
S["rs_6m"] = xrank(S["r_126d"]); DICT["rs_6m"] = {"definition": "within-date percentile of r_126d", "expected_sign": "+", "availability_lag": "0"}
S["accel"] = (S["rs_1m"] - S["rs_6m"]) * 100; DICT["accel"] = {"definition": "dashboard Accel = RS 1m - RS 6m (percentile points)", "expected_sign": "? (owner's question)", "availability_lag": "0"}
S["mom_score"] = xrank(0.3 * S["r_21d"] + 0.4 * S["r_63d"] + 0.3 * S["r_126d"]); DICT["mom_score"] = {"definition": "dashboard Mom Score: within-date percentile of 0.3 r1m + 0.4 r3m + 0.3 r6m", "expected_sign": "?", "availability_lag": "0"}
S["cs_atr_rank"] = xrank(S["atr_pct14"]); DICT["cs_atr_rank"] = {"definition": "within-date percentile of ATR%", "expected_sign": "+ hit / - return", "availability_lag": "0"}
S["cs_dv_rank"] = xrank(S["log_dv20"]); DICT["cs_dv_rank"] = {"definition": "within-date percentile of dollar volume", "expected_sign": "?", "availability_lag": "0"}
log("ranks done")

# ---------------------------------------------------------------- sector features
sec = pd.Series([sector_map.get(s, "Unknown") for s in syms], index=syms)
def sector_median(name):
    M = S[name]; med = M.T.groupby(sec).transform("median").T
    return med.astype("float32")
sm5 = sector_median("r_5d"); sm21 = sector_median("r_21d")
S["sec_r_5d"] = sm5; DICT["sec_r_5d"] = {"definition": "sector median r_5d (GICS-11, current sector map)", "expected_sign": "?", "availability_lag": "0"}
S["sec_r_21d"] = sm21; DICT["sec_r_21d"] = {"definition": "sector median r_21d", "expected_sign": "+", "availability_lag": "0"}
S["sec_rs_21d"] = S["r_21d"] - sm21; DICT["sec_rs_21d"] = {"definition": "name minus sector median r_21d (dashboard RS Sec)", "expected_sign": "?", "availability_lag": "0"}
above50 = (S["px_sma50"] > 0).astype("float32").where(S["px_sma50"].notna())
S["sec_breadth_50"] = above50.T.groupby(sec).transform("mean").T.astype("float32"); DICT["sec_breadth_50"] = {"definition": "share of the sector above its 50-day SMA", "expected_sign": "?", "availability_lag": "0"}
log("sector done")

# ---------------------------------------------------------------- regime (date-level) features
reg = pd.DataFrame(index=idx)
reg["ew_r_5d"] = EWI / EWI.shift(5) - 1; reg["ew_r_21d"] = EWI / EWI.shift(21) - 1; reg["ew_r_63d"] = EWI / EWI.shift(63) - 1
reg["ew_vol_21"] = EWR.rolling(21, min_periods=15).std() * np.sqrt(252)
reg["ew_dd_252"] = EWI / EWI.rolling(252, min_periods=126).max() - 1
reg["breadth_50"] = (C > SMA50).sum(axis=1) / SMA50.notna().sum(axis=1).replace(0, np.nan)
reg["breadth_200"] = (C > SMA200).sum(axis=1) / SMA200.notna().sum(axis=1).replace(0, np.nan)
reg["disp_21"] = roll_ret(21).std(axis=1)
reg["share_up_1d"] = (R > 0).sum(axis=1) / R.notna().sum(axis=1).replace(0, np.nan)
reg["newhigh_share"] = (C >= H52 * 0.99).sum(axis=1) / H52.notna().sum(axis=1).replace(0, np.nan)
reg["n_names"] = C.notna().sum(axis=1)
try:
    bm = pd.read_parquet(os.path.join(DASH, "benchmarks.parquet"))
    spy = bm[bm.symbol == "SPY"].set_index("date").close.reindex(idx); vix = bm[bm.symbol == "^VIX"].set_index("date").close.reindex(idx)
    reg["spy_r_5d"] = spy / spy.shift(5) - 1; reg["spy_r_21d"] = spy / spy.shift(21) - 1; reg["vix"] = vix
    reg["vix_pct_252"] = vix.rolling(252, min_periods=126).rank(pct=True)
except Exception as e:
    log(f"benchmarks unavailable: {e}")
reg["vix_missing"] = reg["vix"].isna().astype("float32") if "vix" in reg else 1.0
reg["dow"] = idx.dayofweek; reg["month"] = idx.month
regf = reg.reindex(fdates).astype("float32")
for c in regf.columns:
    DICT[c] = {"definition": f"date-level regime feature {c} (EW index / breadth / SPY / VIX; VIX & SPY 2016->, else NaN + vix_missing)", "expected_sign": "?", "availability_lag": "0"}
log("regime done")

# ---------------------------------------------------------------- events (EDGAR, point-in-time by acceptance date)
ev = pd.read_parquet(os.path.join(GM, "edgar_8k_events.parquet"))
ev = ev[ev.form.str.startswith("8-K") & ev["items"].astype(str).str.contains("2.02") & ev.symbol.isin(syms)]
ev["acc"] = pd.to_datetime(ev.accepted, utc=True).dt.tz_convert("America/New_York").dt.normalize().dt.tz_localize(None)
earn_dates = {s: np.sort(g.acc.unique()) for s, g in ev.groupby("symbol")}
cik_sym = ev.drop_duplicates("cik").set_index("cik").symbol.to_dict()
n_f = len(fdates); fd_np = fdates.values.astype("datetime64[ns]")
dse = np.full((n_f, len(syms)), np.nan, dtype="float32")
for j, s in enumerate(syms):
    ed = earn_dates.get(s)
    if ed is None or len(ed) == 0: continue
    k = np.searchsorted(ed, fd_np, side="right") - 1
    ok = k >= 0
    d = np.full(n_f, np.nan, dtype="float32")
    d[ok] = (fd_np[ok] - ed[k[ok]]).astype("timedelta64[D]").astype("float32")
    d[d > 400] = np.nan; dse[:, j] = d
DSE = pd.DataFrame(dse, index=fdates, columns=syms)
S["days_since_earn"] = DSE; DICT["days_since_earn"] = {"definition": "calendar days since the last 8-K item 2.02 (earnings) accepted by EDGAR on/before the formation date; NaN if none in 400d or name not covered", "expected_sign": "?", "availability_lag": "acceptance date (same day)"}
S["exp_days_to_earn"] = (91 - DSE).where(DSE <= 120); DICT["exp_days_to_earn"] = {"definition": "expected days to the next earnings = 91 - days_since (quarterly cadence proxy; the true next date is not point-in-time knowable here)", "expected_sign": "?", "availability_lag": "derived"}
S["earn_window"] = ((DSE >= 77) & (DSE <= 100)).astype("float32").where(DSE.notna()); DICT["earn_window"] = {"definition": "1 if the next earnings is expected inside the 14-session window (days_since 77..100)", "expected_sign": "- (owner avoids earnings)", "availability_lag": "derived"}
S["earn_recent"] = (DSE <= 5).astype("float32").where(DSE.notna()); DICT["earn_recent"] = {"definition": "1 if earnings were announced within the last 5 calendar days (post-earnings regime)", "expected_sign": "?", "availability_lag": "derived"}
S["earn_covered"] = DSE.notna().astype("float32"); DICT["earn_covered"] = {"definition": "1 if an earnings 8-K exists for the name in the last 400 days (coverage indicator)", "expected_sign": "n/a", "availability_lag": "derived"}
# insider net buying (Form 4, by filing date)
try:
    ins = pd.read_parquet(os.path.join(GM, "insider_trans.parquet"))
    ins["symbol"] = ins.issuer_cik.map(cik_sym); ins = ins[ins.symbol.isin(syms) & ins.code.isin(["P", "S"])]
    ins["fdate"] = pd.to_datetime(ins.filing_date); ins["net"] = np.where(ins.code == "P", 1, -1) * ins.value.fillna(0).astype(float)
    ins["nbuy"] = (ins.code == "P").astype(float)
    net90 = np.zeros((n_f, len(syms)), dtype="float32"); nb90 = np.zeros((n_f, len(syms)), dtype="float32")
    for j, s in enumerate(syms):
        g = ins[ins.symbol == s].sort_values("fdate")
        if g.empty: continue
        d = g.fdate.values.astype("datetime64[ns]"); cn = np.cumsum(g.net.values); cb = np.cumsum(g.nbuy.values)
        hi = np.searchsorted(d, fd_np, side="right"); lo = np.searchsorted(d, fd_np - np.timedelta64(90, "D"), side="right")
        cn0 = np.concatenate([[0.0], cn]); cb0 = np.concatenate([[0.0], cb])
        net90[:, j] = cn0[hi] - cn0[lo]; nb90[:, j] = cb0[hi] - cb0[lo]
    S["ins_net_90"] = pd.DataFrame(net90, index=fdates, columns=syms) / S["dv20_med"].replace(0, np.nan); DICT["ins_net_90"] = {"definition": "Form 4 open-market net buy value (P minus S) over 90 days / 20-day median $vol", "expected_sign": "+", "availability_lag": "filing date"}
    S["ins_nbuy_90"] = pd.DataFrame(nb90, index=fdates, columns=syms); DICT["ins_nbuy_90"] = {"definition": "count of Form 4 open-market purchases filed in 90 days", "expected_sign": "+", "availability_lag": "filing date"}
except Exception as e:
    log(f"insider features skipped: {e}")
log("events done")

# ---------------------------------------------------------------- labels: forward returns from the next open (O1) and from the signal close (C0)
O1 = O.shift(-1).reindex(fdates).astype("float32"); C0 = C.reindex(fdates).astype("float32")
E = O1.values; LB = {}
spy = None
try:
    bm = pd.read_parquet(os.path.join(DASH, "benchmarks.parquet")); spy = bm[bm.symbol == "SPY"].set_index("date").close.reindex(idx)
except Exception as e: log(f"SPY unavailable: {e}")
for n in HORIZONS:
    Cn = C.shift(-n).reindex(fdates).astype("float32").values
    LB[f"r_o1_c{n}"] = (Cn / E - 1).astype("float32"); LB[f"r_c0_c{n}"] = (Cn / C0.values - 1).astype("float32")
    ew_n = (EWI.shift(-n) / EWI.shift(-1) - 1).reindex(fdates).values; LB[f"ew_ret_{n}"] = np.repeat(ew_n[:, None], len(syms), axis=1).astype("float32")
    if spy is not None:
        sp_n = (spy.shift(-n) / spy.shift(-1) - 1).reindex(fdates).values; LB[f"spy_ret_{n}"] = np.repeat(sp_n[:, None], len(syms), axis=1).astype("float32")
    On = O.shift(-n - 1).reindex(fdates).astype("float32").values
    LB[f"r_o1_o{n}"] = (On / E - 1).astype("float32")                    # open-to-open (exit at the open after n sessions)
# forward MFE/MAE over 21 sessions from O1 (for the disaster-stop simulation)
fwd_max = H[::-1].rolling(21, min_periods=1).max()[::-1].shift(-1).reindex(fdates).astype("float32").values
fwd_min = L[::-1].rolling(21, min_periods=1).min()[::-1].shift(-1).reindex(fdates).astype("float32").values
LB["mfe_21"] = (fwd_max / E - 1).astype("float32"); LB["mae_21"] = (fwd_min / E - 1).astype("float32")
LB["r_o1_c1"] = (C.shift(-1).reindex(fdates).astype("float32").values / E - 1).astype("float32")
nbars = np.zeros(E.shape, dtype="int16")
for k in range(1, HMAX + 1): nbars += ~np.isnan(C.shift(-k).reindex(fdates).astype("float32").values)
LB["n_fwd_bars"] = nbars.astype("float32"); LB["matured_21"] = (nbars >= 21).astype("float32"); LB["matured_42"] = (nbars >= 42).astype("float32")
log("labels done")

# ---------------------------------------------------------------- eligibility + stack
elig = (S["hist_days"].values >= 126) & (C.reindex(fdates).values >= 2) & (S["dv20_med"].values >= 2e6) & ~np.isnan(S["atr_pct14"].values)
is_last = np.zeros(E.shape, dtype=bool); is_last[-1, :] = True
elig &= (~np.isnan(E)) | is_last
rows = int(elig.sum()); log(f"eligible rows {rows:,}")
fi, sj = np.where(elig)
out = {"fdate": fdates.values[fi], "symbol": syms.values[sj], "sector": sec.values[sj]}
for k, M in S.items(): out[k] = M.values[fi, sj]
for c in regf.columns: out[c] = regf[c].values[fi]
for k, A in LB.items(): out[k] = A[fi, sj]
out["entry_open"] = E[fi, sj]
out["entry_gap"] = (E / C.reindex(fdates).values - 1)[fi, sj]        # diagnostic only (known at the open, not pre-open): the gap-up veto lives in the backtest/overlay, never in the features
ds = pd.DataFrame(out); ds["fdate"] = pd.to_datetime(ds.fdate)
ds["daily"] = (ds.fdate >= pd.Timestamp(DAILY_FROM)).astype("int8")
log(f"stacked {ds.shape}")
# within-date demeaned excess labels (rank-equivalent to any market benchmark)
for n in HORIZONS:
    ds[f"y{n}"] = (ds[f"r_o1_c{n}"] - ds.groupby("fdate")[f"r_o1_c{n}"].transform("mean")).astype("float32")
    ds[f"y{n}_c0"] = (ds[f"r_c0_c{n}"] - ds.groupby("fdate")[f"r_c0_c{n}"].transform("mean")).astype("float32")
ds.to_parquet(OUT, index=False)
# meta
m = ds[ds.matured_21 == 1]
meta = {"built": time.strftime("%Y-%m-%d %H:%M"), "rows": int(len(ds)), "matured21_rows": int(len(m)), "symbols": int(ds.symbol.nunique()), "cohorts": int(ds.fdate.nunique()),
        "first_fdate": str(ds.fdate.min().date()), "last_fdate": str(ds.fdate.max().date()), "features": [k for k in S if k not in ("dv20_med",)] + list(regf.columns), "n_features": len(S) + len(regf.columns) - 1,
        "labels": list(LB.keys()) + [f"y{n}" for n in HORIZONS] + [f"y{n}_c0" for n in HORIZONS], "rows_by_year": ds.groupby(ds.fdate.dt.year).size().to_dict(),
        "r21_mean_by_year": {str(y): float(g.r_o1_c21.mean()) for y, g in m.groupby(m.fdate.dt.year)}, "step_days": STEP, "daily_from": DAILY_FROM, "entry": "next open (O1); close-entry variants r_c0_*",
        "source_panel": os.path.relpath(PANEL, ROOT) if os.path.exists(PANEL) else "growth-model/data/ohlcv_repaired.parquet", "smoke": SMOKE,
        "code_hash": __import__("subprocess").run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip() or "untracked",
        "builder_md5": __import__("hashlib").md5(open(os.path.abspath(__file__), "rb").read()).hexdigest()[:10]}
json.dump(meta, open(os.path.join(ROOT, "results", "dataset_a_meta_smoke.json" if SMOKE else "dataset_a_meta.json"), "w"), indent=1, default=str)
json.dump(DICT, open(os.path.join(ROOT, "results", "feature_dictionary.json"), "w"), indent=1)
if not SMOKE: open(os.path.join(ROOT, "state", "DATASET_A_DONE"), "w").write(time.strftime("%Y-%m-%d %H:%M"))
log("done")
