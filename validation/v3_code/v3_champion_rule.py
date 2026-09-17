#!/usr/bin/env python3
"""Lane V3b — independent re-derivation of the SPEC §4.2 global champion rule and of the per-market
override test, from results/walkforward_global.json + validation/global_preds/*.parquet.

Rule as written in SPEC §4.2:
  candidates {G_ridge_pooled, G_transfer_US, G_pooled, G_pooled_exUS, G_pooled_hl4, G_pooled_mkcat};
  champion = highest pooled non-US IC with CI > 0; ties within 0.005 resolved in that (parsimony) order.
  A per-market fit G_pm_<m> replaces the champion for market m only if its IC beats the champion's by
  >= 0.01 with a paired month-block CI > 0.
Output: validation/v3_champion_rule.json
"""
import json, os, sys, time, warnings
warnings.filterwarnings("ignore", category=FutureWarning)
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v3_global_part2 import load_eval, grouped_ic, month_block_boot, ACCEPT, ROOT, PRED, SEEDS

ORDER = ["G_ridge_pooled", "G_transfer_US", "G_pooled", "G_pooled_exUS", "G_pooled_hl4", "G_pooled_mkcat"]
OUT = os.path.join(ROOT, "validation", "v3_champion_rule.json")


def log(m):
    print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)


def main():
    wf = json.load(open(os.path.join(ROOT, "results", "walkforward_global.json")))
    out = {"meta": {"ts": time.strftime("%Y-%m-%d %H:%M"),
                    "rule": "SPEC §4.2 champion rule, re-applied by Lane V3b from the saved walk-forward JSON "
                            "and the saved prediction files; code/pick_champion_global.py read, not imported"},
           "ladder": [], "champion": None, "ties": [], "override_test": {}}

    for n in ORDER:
        if n not in wf:
            out["ladder"].append({"config": n, "status": "absent from walkforward_global.json"})
            continue
        p = wf[n]["pooled"]["pooled"]
        out["ladder"].append({"config": n, "ic_nonus": p["ic_mean_nonus"], "ci": p["ic_ci_nonus"],
                              "ci_above_zero": bool(p["ic_ci_nonus"][0] > 0),
                              "lists_excess_nonus_mean_pct": p.get("lists_excess_nonus_mean_pct")})
    elig = [r for r in out["ladder"] if r.get("ci_above_zero")]
    best = max(elig, key=lambda r: r["ic_nonus"])
    ties = [r["config"] for r in elig if best["ic_nonus"] - r["ic_nonus"] < 0.005]
    ties.sort(key=ORDER.index)
    out["champion"] = ties[0]
    out["ties"] = ties
    out["eligible"] = [r["config"] for r in elig]
    log(f"eligible {out['eligible']}; best {best['config']} {best['ic_nonus']:+.4f}; "
        f"ties within 0.005 {ties} -> champion {out['champion']}")

    # ---- per-market override test on the saved predictions, paired on identical (market, date) cells
    champ = out["champion"]
    d = load_eval(champ)
    base = d[d.pred.notna() & (d.fdate < ACCEPT) & (d.daily == 0)][
        ["market", "fdate", "symbol", "y", "pred", "atr_pct14", "sector", "raw", "idx", "mae"]].copy()
    icb = grouped_ic(base, "pred")
    del d

    for n in sorted(k for k in wf if k.startswith("G_pm_")):
        mk = wf[n]["config"]["train_markets"][0]
        c = pd.read_parquet(os.path.join(PRED, f"{n}.parquet"))
        b = base[base.market == mk].copy()
        b["symbol"] = b.symbol.astype(str)
        cc = c[["fdate", "symbol", "pred"]].rename(columns={"pred": "pc"}).copy()
        cc["symbol"] = cc.symbol.astype(str)
        sub = b.merge(cc, on=["fdate", "symbol"], how="inner")
        icc = grouped_ic(sub.drop(columns=["pred"]).rename(columns={"pc": "pred"}), "pred")
        j = icb[icb.market == mk].merge(icc, on=["market", "fdate"], suffixes=("_b", "_c"))
        diff = (j.ic_c - j.ic_b)
        diff.index = pd.DatetimeIndex(j.fdate)
        ci = month_block_boot(diff)
        seeds = {str(s): month_block_boot(diff, seed=s) for s in SEEDS}
        win_mag = bool(diff.mean() >= 0.01)
        win_ci = bool(ci[0] > 0)
        out["override_test"][mk] = {
            "challenger": n, "cells_paired": int(len(j)),
            "ic_champion": float(j.ic_b.mean()), "ic_challenger": float(j.ic_c.mean()),
            "ic_diff_mean": float(diff.mean()), "ic_diff_ci": ci, "ic_diff_ci_seeds": seeds,
            "share_dates_challenger_better": float((diff > 0).mean()),
            "test_magnitude_ge_0.01": win_mag, "test_ci_above_zero": win_ci,
            "replaces_champion": bool(win_mag and win_ci),
            "rows_merged": int(len(sub))}
        log(f"  {n:16s} {mk:11s} paired cells {len(j):5d} | champ {j.ic_b.mean():+.4f} vs pm {j.ic_c.mean():+.4f} "
            f"| diff {diff.mean():+.4f} CI [{ci[0]:+.4f},{ci[1]:+.4f}] -> "
            f"{'REPLACES' if (win_mag and win_ci) else ('mag ok, CI fails' if win_mag else 'no')}")

    out["per_market_override"] = {k: v["challenger"] for k, v in out["override_test"].items()
                                  if v["replaces_champion"]}
    dev = json.load(open(os.path.join(ROOT, "results", "global", "champion.json")))
    out["agrees_with_developer"] = {
        "champion": bool(dev["champion"] == out["champion"]),
        "overrides": bool((dev.get("per_market_override") or {}) == out["per_market_override"]),
        "developer_champion": dev["champion"],
        "developer_overrides": dev.get("per_market_override")}
    json.dump(out, open(OUT, "w"), indent=1, default=str)
    log(f"wrote {OUT}: champion {out['champion']}, overrides {out['per_market_override']}, "
        f"agrees {out['agrees_with_developer']}")


if __name__ == "__main__":
    main()
