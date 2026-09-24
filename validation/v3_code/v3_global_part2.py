#!/usr/bin/env python3
"""Lane V3b — V3-5 replication + the S2g decomposition, with independent code.

Definitions re-implemented from SPEC §4.2 and READ (never imported) from code/wf_global.py:
  floored        US: dv20_usd >= 1e7 & close_usd >= 5;  else dv20_usd >= 5e6 & close_usd >= 1
  pooled OOS     pred present, fdate < 2025-09-01, daily == 0, y21 not null, floored
  acceptance     pred present, fdate >= 2025-09-01, y21 not null, floored (daily rows INCLUDED — wf_global
                 folds the acceptance window without the daily==0 filter)
  per-market IC  Spearman(pred, y21) within (market, fdate) on cells with n > 30 eligible names
  production     ra = pred / max(atr_pct14, 0.01), sort desc, one name per sector, top 10
  CI             month-block bootstrap of the mean, 400 draws, seed 7 (+ 4 extra seeds)

S2g decomposition (2x2 on the selection rule) + the mechanism diagnostics:
  A top10 by ra,   one/sector  (= the production rule, what S2g scores)
  B top10 by pred, one/sector  (sector constraint only)
  C top10 by ra,   no sector   (ATR division only)
  D top10 by pred, no sector   (raw score, unconstrained)
  E top10 by rank(pred)/ATR, one/sector (rank-scale compression, the Lane V3 US mechanism)
  + per-date decile means of y by pred decile; IC of ra and of -ATR; corr(ra, pred) and corr(ra, -ATR);
    median ATR of each list vs the market; share of the list in the market's lowest-ATR sector tercile.

Usage: python3 validation/v3_code/v3_global_part2.py [config]      Output: validation/v3_global_part2.json
"""
import json, os, sys, time, warnings
warnings.filterwarnings("ignore", category=FutureWarning)
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pyarrow.compute as pc

from pathlib import Path; ROOT = str(Path(__file__).resolve().parents[2])
DS = os.path.join(ROOT, "data", "dataset_global.parquet")
PRED = os.path.join(ROOT, "validation", "global_preds")
OUT = os.path.join(ROOT, "validation", "v3_global_part2.json")
ACCEPT = pd.Timestamp("2025-09-01")
COST = 0.0025
H = 21
NB = 400
SEEDS = (7, 101, 202, 303, 404)


def log(m):
    print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)


# ---------------------------------------------------------------- primitives
def month_block_boot(series, nb=NB, seed=7):
    s = series.dropna()
    if len(s) < 10:
        return [float("nan"), float("nan")]
    per = pd.DatetimeIndex(s.index).to_period("M")
    blocks = [s.values[per == m] for m in per.unique()]
    rng = np.random.RandomState(seed)
    n = len(blocks)
    draws = np.empty(nb)
    for i in range(nb):
        pick = rng.randint(0, n, n)
        draws[i] = np.concatenate([blocks[j] for j in pick]).mean()
    return [float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))]


def boot_seeds(series):
    return {str(s): month_block_boot(series, seed=s) for s in SEEDS}


def grouped_ic(df, xcol, gk=("market", "fdate"), ycol="y", min_n=31):
    """Spearman IC of xcol vs ycol within each group, groups with >= min_n rows. Own implementation:
    Pearson correlation of the within-group ranks, computed with group sums."""
    g = df.groupby(list(gk), sort=False, observed=True)
    rx = g[xcol].rank()
    ry = g[ycol].rank()
    n = g[xcol].transform("size")
    t = pd.DataFrame({gk[0]: df[gk[0]].values, gk[1]: df[gk[1]].values,
                      "rx": rx.values, "ry": ry.values, "n": n.values})
    t = t[t.n >= min_n]
    if not len(t):
        return pd.DataFrame(columns=[gk[0], gk[1], "ic"])
    g2 = t.groupby(list(gk), sort=False, observed=True)
    mx, my = g2.rx.transform("mean"), g2.ry.transform("mean")
    t["cov"] = (t.rx - mx) * (t.ry - my)
    t["vx"] = (t.rx - mx) ** 2
    t["vy"] = (t.ry - my) ** 2
    a = t.groupby(list(gk), observed=True)[["cov", "vx", "vy"]].sum()
    ic = a["cov"] / np.sqrt(a.vx * a.vy)
    return ic.rename("ic").reset_index()


def pick_top(df, col, k, one_per_sector):
    """df MUST already be sorted by (market, fdate, symbol) so ties break exactly as wf_global does."""
    d = df.sort_values(["market", "fdate", col], ascending=[True, True, False], kind="stable")
    if one_per_sector:
        d = d.drop_duplicates(["market", "fdate", "sector"])
    return d[d.groupby(["market", "fdate"], observed=True).cumcount() < k]


def list_metrics(top, with_ci=True, seeds=False):
    t = top.assign(vs=top.raw - top.idx,
                   st=np.where(top.mae <= -3 * top.atr_pct14, -3 * top.atr_pct14, top.raw))
    p = t.groupby(["market", "fdate"], observed=True).agg(ex=("y", "mean"), med=("y", "median"), raw=("raw", "mean"),
                                           vs=("vs", "mean"), st=("st", "mean"),
                                           atr=("atr_pct14", "median"), n=("y", "size"))
    p = p.reset_index().set_index("fdate")
    yrs = p.groupby(p.index.year).ex.mean()
    net = p.raw - COST
    out = {"dates": int(len(p)), "n_per_date": float(p.n.mean()),
           "excess_mean_pct": float(p.ex.mean() * 100),
           "excess_median_pct": float(p.med.median() * 100),
           "share_neg": float((t.y < 0).mean()),
           "p05_pct": float(t.y.quantile(0.05) * 100),
           "p95_pct": float(t.y.quantile(0.95) * 100),
           "median_atr_pct": float(p.atr.median() * 100),
           "years_excess_pos": int((yrs > 0).sum()), "n_years": int(len(yrs)),
           "excess_by_year_pct": {str(k): round(float(v) * 100, 3) for k, v in yrs.items()},
           "raw_mean_pct": float(p.raw.mean() * 100),
           "stop3atr_mean_pct": float(p.st.mean() * 100),
           "book_ann_net_pct": float(net.mean() * 252 / H * 100),
           "vs_index_pct": float(p.vs.mean() * 100) if p.vs.notna().any() else None}
    if with_ci:
        out["excess_ci_pct"] = [x * 100 for x in month_block_boot(p.ex)]
        out["vs_index_ci_pct"] = [x * 100 for x in month_block_boot(p.vs)] if p.vs.notna().sum() > 10 else None
    if seeds:
        out["excess_ci_seeds_pct"] = {k: [x * 100 for x in v] for k, v in boot_seeds(p.ex).items()}
    return out


# ---------------------------------------------------------------- loading
def load_eval(cfg):
    cols = ["fdate", "market", "symbol", "sector", "y21", "r_o1_c21", "idx_ret_21", "mae_21",
            "atr_pct14", "dv20_usd", "close_usd", "daily"]
    t = pq.read_table(DS, columns=cols)
    us = pc.equal(t.column("market"), "US")
    fl = pc.if_else(us,
                    pc.and_(pc.greater_equal(t.column("dv20_usd"), 1e7), pc.greater_equal(t.column("close_usd"), 5.0)),
                    pc.and_(pc.greater_equal(t.column("dv20_usd"), 5e6), pc.greater_equal(t.column("close_usd"), 1.0)))
    m = pc.and_(pc.fill_null(fl, False), pc.is_valid(t.column("y21")))
    t = t.filter(m).drop(["dv20_usd", "close_usd"])
    for c in ("market", "symbol", "sector"):
        t = t.set_column(t.schema.get_field_index(c), c, pc.dictionary_encode(t.column(c)))
    d = t.to_pandas(self_destruct=True, split_blocks=True)
    del t
    d = d.rename(columns={"y21": "y", "r_o1_c21": "raw", "idx_ret_21": "idx", "mae_21": "mae"})
    d = d.sort_values(["market", "fdate", "symbol"], kind="stable").reset_index(drop=True)
    log(f"floored rows with a label: {len(d):,}; {d.market.nunique()} markets")

    # join predictions on an integer key (symbols are globally unique in this dataset)
    p = pd.read_parquet(os.path.join(PRED, f"{cfg}.parquet"))
    cats = d.symbol.cat.categories
    scode = pd.Index(cats).get_indexer(p.symbol.values)
    dord = (d.fdate.values.astype("datetime64[D]").astype("int64"))
    pord = (p.fdate.values.astype("datetime64[D]").astype("int64"))
    kd = dord * 20000 + d.symbol.cat.codes.values.astype("int64")
    kp = pord * 20000 + scode.astype("int64")
    ok = scode >= 0
    kp, pv = kp[ok], p.pred.values[ok]
    o = np.argsort(kp, kind="stable")
    kp, pv = kp[o], pv[o]
    pos = np.searchsorted(kp, kd)
    pos = np.clip(pos, 0, len(kp) - 1)
    hit = kp[pos] == kd
    d["pred"] = np.where(hit, pv[pos], np.nan).astype("float64")
    log(f"predictions joined onto {int(hit.sum()):,} of {len(d):,} floored rows "
        f"({len(p):,} rows in {cfg}.parquet)")
    del p
    return d


# ---------------------------------------------------------------- per market
def market_block(sub, icm, decompose):
    """sub: one market's floored OOS rows with pred/y/raw/idx/atr/mae/sector, sorted."""
    sub = sub.assign(ra=sub.pred / sub.atr_pct14.clip(lower=0.01))
    out = {}
    A = pick_top(sub, "ra", 10, True)
    out["top10_ra_sector"] = list_metrics(A, seeds=True)
    out["top5_ra_sector"] = list_metrics(pick_top(sub, "ra", 5, True))

    s = icm.set_index("fdate").ic.sort_index()
    yic = s.groupby(s.index.year).mean()
    out["screen"] = {"ic_mean": float(s.mean()), "ic_ci": month_block_boot(s),
                     "ic_ci_seeds": boot_seeds(s), "ic_std": float(s.std()),
                     "icir": float(s.mean() / max(s.std(), 1e-9)),
                     "ic_pos_share": float((s > 0).mean()), "dates": int(len(s)),
                     "ic_by_year": {str(k): round(float(v), 4) for k, v in yic.items()},
                     "ic_years_pos": int((yic > 0).sum()), "n_years": int(len(yic))}
    out["names_per_date_median"] = float(sub.groupby("fdate", observed=True).size().median())
    out["rows"] = int(len(sub))

    if not decompose:
        return out

    # ---- 2x2 selection decomposition + rank-scale variant
    sub = sub.assign(prank=sub.groupby(["market", "fdate"], sort=False, observed=True).pred.rank(pct=True))
    sub = sub.assign(rank_ra=sub.prank / sub.atr_pct14.clip(lower=0.01))
    B = pick_top(sub, "pred", 10, True)
    C = pick_top(sub, "ra", 10, False)
    D = pick_top(sub, "pred", 10, False)
    E = pick_top(sub, "rank_ra", 10, True)
    out["B_top10_pred_sector"] = list_metrics(B)
    out["C_top10_ra_nosector"] = list_metrics(C)
    out["D_top10_pred_nosector"] = list_metrics(D)
    out["E_top10_rankra_sector"] = list_metrics(E)
    out["S2g_by_rule"] = {k: bool(out[k]["excess_mean_pct"] >= 0.8 and out[k]["excess_ci_pct"][0] > 0)
                          for k in ("top10_ra_sector", "B_top10_pred_sector", "C_top10_ra_nosector",
                                    "D_top10_pred_nosector", "E_top10_rankra_sector")}

    # ---- top-of-book diagnostics
    A2 = pick_top(sub, "ra", 10, True)
    sub = sub.assign(aratr=sub.groupby(["market", "fdate"], sort=False, observed=True)
                     .atr_pct14.rank(pct=True))
    keyD = set(zip(D.fdate.values, D.symbol.astype(str).values))
    tob = {}
    for tag, T in (("A_ra_sector", A2), ("B_pred_sector", B), ("C_ra_nosector", C), ("D_pred_nosector", D)):
        T2 = T.merge(sub[["fdate", "symbol", "prank", "aratr"]], on=["fdate", "symbol"], how="left",
                     suffixes=("", "_s"))
        pr = T2["prank_s"] if "prank_s" in T2 else T2["prank"]
        ar = T2["aratr_s"] if "aratr_s" in T2 else T2["aratr"]
        ov = np.mean([k in keyD for k in zip(T.fdate.values, T.symbol.astype(str).values)])
        tob[tag] = {"mean_pred_pctile": float(pr.mean()), "median_pred_pctile": float(pr.median()),
                    "mean_atr_pctile": float(ar.mean()),
                    "share_in_top_decile_of_pred": float((pr >= 0.9).mean()),
                    "overlap_with_D_pred_nosector": float(ov)}
    out["top_of_book"] = tob

    # ---- deciles of pred (per date, then pooled), and of ra
    dec = {}
    for col in ("pred", "ra"):
        q = sub.groupby(["market", "fdate"], sort=False, observed=True)[col].transform(
            lambda x: pd.qcut(x.rank(method="first"), 10, labels=False) if len(x) >= 40 else np.nan)
        t = sub.assign(dec=q).dropna(subset=["dec"])
        pooled = t.groupby("dec", observed=True).y.mean() * 100
        per_date = t.groupby(["fdate", "dec"], observed=True).y.mean().unstack()
        dec[col] = {"pooled_mean_pct": {str(int(k)): round(float(v), 4) for k, v in pooled.items()},
                    "d10_minus_d1_pct": float(pooled.iloc[-1] - pooled.iloc[0]) if len(pooled) >= 2 else None,
                    "d10_mean_pct": float(pooled.iloc[-1]) if len(pooled) else None,
                    "d10_ci_pct": ([x * 100 for x in month_block_boot(per_date[per_date.columns[-1]].dropna())]
                                   if per_date.shape[1] else None),
                    "dates_with_deciles": int(per_date.shape[0])}
    out["deciles"] = dec

    # ---- mechanism: what does ra actually rank on?
    mech = {}
    sub = sub.assign(natr=-sub.atr_pct14)
    for col in ("ra", "natr", "rank_ra"):
        ic2 = grouped_ic(sub, col)
        mech[f"ic_{col}"] = float(ic2.ic.mean())
        mech[f"ic_{col}_ci"] = month_block_boot(ic2.set_index("fdate").ic.sort_index())
    for a, b in (("ra", "pred"), ("ra", "natr"), ("rank_ra", "natr")):
        c = grouped_ic(sub.rename(columns={a: "_x", b: "_yy"}).assign(y=lambda x: x._yy), "_x")
        mech[f"corr_{a}_vs_{b}"] = float(c.ic.mean())
    out["mechanism"] = mech

    # ---- ATR / sector composition of the production list
    mkt_atr = float(sub.atr_pct14.median() * 100)
    sec_atr = sub.groupby("sector", observed=True).atr_pct14.median().sort_values()
    nsec = len(sec_atr)
    low = set(sec_atr.index[: max(1, nsec // 3)])
    share_mkt = float(sub.sector.isin(low).mean())
    comp = {"market_median_atr_pct": mkt_atr, "n_sectors": int(nsec),
            "low_atr_sectors": [str(x) for x in sec_atr.index[: max(1, nsec // 3)]],
            "sector_median_atr_pct": {str(k): round(float(v) * 100, 3) for k, v in sec_atr.items()},
            "market_share_in_low_atr_sectors": share_mkt}
    for tag, T in (("A_ra_sector", pick_top(sub, "ra", 10, True)),
                   ("B_pred_sector", pick_top(sub, "pred", 10, True)),
                   ("D_pred_nosector", pick_top(sub, "pred", 10, False))):
        comp[tag] = {"median_atr_pct": float(T.atr_pct14.median() * 100),
                     "atr_vs_market": float(T.atr_pct14.median() / sub.atr_pct14.median()),
                     "share_in_low_atr_sectors": float(T.sector.isin(low).mean()),
                     "lift_vs_market": float(T.sector.isin(low).mean() / share_mkt) if share_mkt > 0 else None,
                     "mean_pred_pctile": float(T.prank.mean()) if "prank" in T.columns else None}
    out["composition"] = comp
    return out


# ---------------------------------------------------------------- main
def main():
    cfg = sys.argv[1] if len(sys.argv) > 1 else None
    ch = json.load(open(os.path.join(ROOT, "results", "global", "champion.json")))
    override = {}
    if cfg is None:
        cfg = ch["champion"]
        override = ch.get("per_market_override", {}) or {}
    FOCUS = ["China", "Japan", "Germany", "UK", "India", "Hong Kong", "Korea"]
    log(f"champion = {cfg}; overrides = {override}; focus = {FOCUS}")

    d = load_eval(cfg)
    out = {"meta": {"ts": time.strftime("%Y-%m-%d %H:%M"), "champion": cfg, "overrides": override,
                    "independent_of": "code/wf_global.py — read for definitions, never imported",
                    "boot": f"month-block, {NB} draws, seeds {list(SEEDS)}",
                    "focus_markets": FOCUS},
           "per_market": {}, "pooled": {}, "placebo": {}, "acceptance": {}}

    f = d[d.pred.notna() & (d.fdate < ACCEPT) & (d.daily == 0)].copy()
    log(f"pooled OOS rows {len(f):,} across {f.market.nunique()} markets")
    ic_all = grouped_ic(f, "pred")
    log(f"IC cells (n > 30) {len(ic_all):,}")

    all_markets = sorted(d.market.cat.categories)
    for mk in all_markets:
        sub = f[f.market == mk]
        icm = ic_all[ic_all.market == mk]
        npd = float(sub.groupby("fdate", observed=True).size().median()) if len(sub) else 0.0
        if len(icm) < 5:
            out["per_market"][mk] = {
                "status_in_replication": "Not measurable",
                "reason": (f"only {len(icm)} (market, date) cells reach the > 30 eligible-name floor that the "
                           f"IC estimator requires; median eligible names/date = {npd:.0f}"),
                "names_per_date_median": npd, "rows": int(len(sub)),
                "dates_total": int(sub.fdate.nunique()) if len(sub) else 0}
            log(f"{mk:12s} NOT MEASURABLE — {len(icm)} usable IC cells, {npd:.0f} names/date")
            continue
        out["per_market"][mk] = market_block(sub, icm, decompose=True)
        m = out["per_market"][mk]
        log(f"{mk:12s} IC {m['screen']['ic_mean']:+.4f} [{m['screen']['ic_ci'][0]:+.4f},{m['screen']['ic_ci'][1]:+.4f}] | "
            f"top10 {m['top10_ra_sector']['excess_mean_pct']:+.2f}% "
            f"[{m['top10_ra_sector']['excess_ci_pct'][0]:+.2f},{m['top10_ra_sector']['excess_ci_pct'][1]:+.2f}] | "
            f"names/date {m['names_per_date_median']:.0f}")

    nonus = ic_all[ic_all.market != "US"].set_index("fdate").ic.sort_index()
    ex = pd.Series({k: v["top10_ra_sector"]["excess_mean_pct"] for k, v in out["per_market"].items()
                    if k != "US" and "top10_ra_sector" in v})
    out["pooled"] = {"ic_mean_nonus": float(nonus.mean()), "ic_ci_nonus": month_block_boot(nonus),
                     "ic_ci_nonus_seeds": boot_seeds(nonus), "n_market_dates_nonus": int(len(nonus)),
                     "ic_mean_all": float(ic_all.ic.mean()),
                     "ic_by_market": {k: round(float(v), 4) for k, v in ic_all.groupby("market", observed=True).ic.mean().items()},
                     "lists_excess_nonus_mean_pct": float(ex.mean())}
    log(f"pooled non-US IC {out['pooled']['ic_mean_nonus']:+.4f} {np.round(out['pooled']['ic_ci_nonus'], 4)} | "
        f"lists mean {out['pooled']['lists_excess_nonus_mean_pct']:+.2f}%")

    # ---- V3-7 placebo: permute the label within (market, fdate)
    rng = np.random.RandomState(4242)
    g = f[["market", "fdate", "pred", "y"]].copy()
    g["y"] = g.groupby(["market", "fdate"], sort=False, observed=True).y.transform(
        lambda s: s.values[rng.permutation(len(s))])
    icp = grouped_ic(g, "pred")
    out["placebo"] = {"description": "labels permuted within (market, fdate); a leakage-free ranking must give IC ~ 0",
                      "ic_mean_all": float(icp.ic.mean()),
                      "ic_ci": month_block_boot(icp.set_index("fdate").ic.sort_index()),
                      "ic_mean_nonus": float(icp[icp.market != "US"].ic.mean()),
                      "cells": int(len(icp)),
                      "ic_by_market": {k: round(float(v), 5) for k, v in icp.groupby("market", observed=True).ic.mean().items()},
                      "real_ic_mean_all": out["pooled"]["ic_mean_all"],
                      "real_ic_mean_nonus": out["pooled"]["ic_mean_nonus"]}
    log(f"placebo IC all {out['placebo']['ic_mean_all']:+.5f} vs real {out['pooled']['ic_mean_all']:+.5f}")
    del g, icp

    # ---- acceptance window (wf_global scores it WITHOUT the daily==0 filter)
    fa = d[d.pred.notna() & (d.fdate >= ACCEPT)].copy()
    ica = grouped_ic(fa, "pred")
    acc = {}
    for mk in sorted(fa.market.cat.categories):
        sub = fa[fa.market == mk]
        icm = ica[ica.market == mk]
        if len(icm) < 5 or not len(sub):
            acc[mk] = {"status": "Not measurable", "ic_cells": int(len(icm))}
            continue
        sub = sub.assign(ra=sub.pred / sub.atr_pct14.clip(lower=0.01))
        t = pick_top(sub, "ra", 10, True)
        p = t.groupby(["market", "fdate"], observed=True).y.mean()
        acc[mk] = {"ic_mean": float(icm.ic.mean()), "ic_cells": int(len(icm)),
                   "dates": int(len(p)), "excess_mean_pct": float(p.mean() * 100),
                   "excess_ci_pct": [x * 100 for x in month_block_boot(
                       p.reset_index().set_index("fdate").y)]}
    out["acceptance"] = acc
    log("acceptance: " + " ".join(f"{k[:4]}:{v.get('excess_mean_pct', float('nan')):+.2f}" for k, v in acc.items()))

    json.dump(out, open(OUT, "w"), indent=1, default=str)
    log(f"wrote {OUT}")


if __name__ == "__main__":
    main()
