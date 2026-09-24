#!/usr/bin/env python3
"""Lane V3 — global checks that do not need the walk-forward:
  V3-8  FX floor sensitivity: share of non-US rows whose eligibility flips under +-20% shocks to the
        pre-2020 carried-back FX rate.
  V3-9  index-benchmark sanity (price vs total-return indices, history coverage).
  V3-10 per-market sample sufficiency: formation dates x eligible names, IC-usable dates.
Output: validation/v3_global_static.json
"""
import json, os, time
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from pathlib import Path; ROOT = str(Path(__file__).resolve().parents[2])
TV = os.path.dirname(ROOT)
DS = os.path.join(ROOT, "data", "dataset_global.parquet")
OUT = os.path.join(ROOT, "validation", "v3_global_static.json")
FX_PIT_FROM = pd.Timestamp("2020-02-25")
ACCEPT = pd.Timestamp("2025-09-01")


def log(m):
    print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)


def main():
    out = {"meta": {"ts": time.strftime("%Y-%m-%d %H:%M")}}

    cols = ["fdate", "market", "symbol", "sector", "dv20_usd", "close_usd", "daily", "y21",
            "matured_21", "atr_pct14"]
    t = pq.read_table(DS, columns=cols)
    d = t.to_pandas(self_destruct=True, split_blocks=True)
    del t
    log(f"loaded {len(d):,} rows, {d.market.nunique()} markets")

    d["prod_elig"] = np.where(d.market == "US", (d.dv20_usd >= 1e7) & (d.close_usd >= 5),
                              (d.dv20_usd >= 5e6) & (d.close_usd >= 1))
    d["pre_fx"] = d.fdate < FX_PIT_FROM

    # ---------------- V3-8 FX shock
    nonus = d[d.market != "US"]
    pre = nonus[nonus.pre_fx]
    fx = {}
    for shock, lab in ((1.2, "fx_up_20pct"), (0.8, "fx_dn_20pct")):
        # FX is quoted ccy per USD; a shock of k scales the USD value of a local amount by 1/k
        dv = pre.dv20_usd / shock
        cl = pre.close_usd / shock
        elig2 = (dv >= 5e6) & (cl >= 1)
        flip = elig2 != pre.prod_elig
        fx[lab] = {"rows_pre2020": int(len(pre)), "flips": int(flip.sum()),
                   "share_of_pre2020_rows": round(float(flip.mean()), 5),
                   "share_of_all_nonus_rows": round(float(flip.sum() / len(nonus)), 5),
                   "in_to_out": int((pre.prod_elig & ~elig2).sum()),
                   "out_to_in": int((~pre.prod_elig & elig2).sum()),
                   "eligible_before": int(pre.prod_elig.sum()), "eligible_after": int(elig2.sum())}
        # per-market flip share among pre-2020 eligible rows
        fx[lab]["by_market_flip_share_of_eligible"] = {
            mk: round(float(g["flip"].sum() / max(g["prod_elig"].sum(), 1)), 4)
            for mk, g in pre.assign(flip=flip.values).groupby("market")}
    fx["note"] = ("the carried-back rate affects only fdate < 2020-02-25; the OOS window starts 2019, "
                  "so only the 2019 + 2016-2018 training rows can move")
    fx["share_of_nonus_rows_pre_fx_pit"] = round(float(nonus.pre_fx.mean()), 5)
    fx["share_of_nonus_OOS_rows_pre_fx_pit"] = round(
        float(nonus[(nonus.fdate >= "2019-01-01") & (nonus.fdate < ACCEPT)].pre_fx.mean()), 5)
    out["V3_8_fx_sensitivity"] = fx
    log("FX done")

    # ---------------- V3-10 sample sufficiency
    suff = {}
    w = d[(d.daily == 0) & (d.fdate >= "2019-01-01") & (d.fdate < ACCEPT) & d.prod_elig & d.y21.notna()]
    for mk, g in w.groupby("market"):
        per = g.groupby("fdate").size()
        suff[mk] = {"oos_weekly_dates": int(len(per)),
                    "median_eligible_names": float(per.median()),
                    "p10_eligible_names": float(per.quantile(0.1)),
                    "min_eligible_names": int(per.min()),
                    "dates_with_gt30_names": int((per > 30).sum()),
                    "share_dates_ic_usable": round(float((per > 30).mean()), 4),
                    "dates_with_ge60_names": int((per >= 60).sum()),
                    "share_dates_ge60": round(float((per >= 60).mean()), 4),
                    "rows": int(len(g)),
                    "distinct_symbols": int(g.symbol.nunique()),
                    "sectors": int(g.sector.nunique()),
                    "first_fdate": str(g.fdate.min().date()), "last_fdate": str(g.fdate.max().date())}
    out["V3_10_sample_sufficiency"] = dict(sorted(suff.items()))

    a = d[(d.fdate >= ACCEPT) & d.prod_elig & d.y21.notna()]
    out["V3_10_acceptance"] = {mk: {"dates": int(g.fdate.nunique()),
                                    "median_names": float(g.groupby("fdate").size().median())}
                               for mk, g in a.groupby("market")}
    log("sufficiency done")

    # ---------------- V3-9 index sanity
    ix = pd.read_parquet(os.path.join(ROOT, "data", "mkt", "indices.parquet"))
    KNOWN = {  # what the symbol is, from the index provider's own definition
        "XETR:DAX": ("TOTAL RETURN (DAX Performance-Index: dividends reinvested)", "total_return"),
        "TVC:NI225": ("price index", "price"), "FTSE:UKX": ("price index", "price"),
        "NSE:NIFTY": ("price index", "price"), "SSE:000001": ("price index", "price"),
        "EURONEXT:PX1": ("price index", "price"), "EURONEXT:AEX": ("price index", "price"),
        "SIX:SMI": ("price index", "price"), "OMXSTO:OMXS30": ("price index", "price"),
        "HSI:HSI": ("price index", "price"), "TSX:TSX": ("price index", "price"),
        "ASX:XJO": ("price index", "price"), "INDEX:FTSEMIB": ("price index", "price"),
        "BME:IBC": ("price index", "price"), "GPW:WIG20": ("price index", "price"),
        "KRX:KOSPI": ("price index", "price"), "TWSE:TAIEX": ("price index", "price"),
        "TVC:STI": ("price index", "price"), "OMXCOP:OMXC25": ("price index", "price"),
        "OMXHEX:OMXH25": ("price index", "price"),
        "OSL:OBX": ("OBX — check: the OSL OBX feed is commonly the TOTAL RETURN variant", "uncertain"),
    }
    rows = []
    for (mk, sym), g in ix.groupby(["market", "symbol"]):
        g = g.sort_values("date")
        yrs = (g.date.iloc[-1] - g.date.iloc[0]).days / 365.25
        cagr = (g.close.iloc[-1] / g.close.iloc[0]) ** (1 / yrs) - 1 if yrs > 0 else None
        k = KNOWN.get(sym, ("not classified by the validator", "unknown"))
        rows.append({"market": mk, "symbol": sym, "bars": int(len(g)),
                     "first": str(g.date.min().date()), "last": str(g.date.max().date()),
                     "last_close": round(float(g.close.iloc[-1]), 1),
                     "cagr_pct": None if cagr is None else round(cagr * 100, 2),
                     "convention": k[1], "note": k[0],
                     "covers_first_formation_date_2016_07": bool(g.date.min() <= pd.Timestamp("2016-07-01"))})
    out["V3_9_indices"] = {
        "rows": rows,
        "bar_cap_note": "every series except Denmark has exactly 2800 bars — the feed's bar cap, "
                        "not a data-quality signal; it starts all histories around 2015",
        "panel_convention": "sp500-dashboard/data/ohlcv.parquet is SPLIT-adjusted only, so stock returns "
                            "exclude dividends; a PRICE index is therefore like-for-like and a TOTAL-RETURN "
                            "index is not",
        "markets_without_index": sorted(set(d.market.unique()) - set(ix.market.unique())),
    }
    json.dump(out, open(OUT, "w"), indent=1, default=str)
    log(f"wrote {OUT}")


if __name__ == "__main__":
    main()
