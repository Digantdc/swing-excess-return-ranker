"""LANE B2 — poll for finished walk-forward configs / champion.json and keep the report current.

Full sensitivity grid for the champion, bench_mom121 and xgb_A (per the lane brief);
primary-cell-only for every other config so the comparison table stays complete.
"""
import os, sys, json, time, glob, subprocess

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import b2_lib as L

RES = os.path.join(L.ROOT, "results")
PRED = os.path.join(L.ROOT, "validation", "wf_preds")
GRID_CONFIGS = {"bench_mom121", "xgb_A"}
DEADLINE = float(os.environ.get("B2_DEADLINE_MIN", 165)) * 60


def wf_done_configs():
    try:
        return set(json.load(open(os.path.join(RES, "walkforward_m022.json"))).keys())
    except Exception:
        return set()


def champion():
    p = os.path.join(RES, "champion.json")
    if not os.path.exists(p):
        return None
    try:
        c = json.load(open(p))
        for k in ("champion", "config", "name", "chosen", "champion_config"):
            if isinstance(c.get(k), str):
                return c[k]
    except Exception:
        pass
    return None


def standin():
    """Highest pooled-IC model config that already has a backtest — the report's stand-in champion."""
    try:
        wf = json.load(open(os.path.join(RES, "walkforward_m022.json")))
        c = [(v["pooled"]["screen"]["ic_mean"], k) for k, v in wf.items()
             if not k.startswith(("bench_", "rule_"))
             and os.path.exists(os.path.join(PRED, f"{k}.parquet"))]
        return max(c)[1] if c else None
    except Exception:
        return None


def have(cfg, grid):
    j = os.path.join(RES, f"backtest_m022_{cfg}.json")
    if not os.path.exists(j):
        return False
    if grid:
        try:
            return "grid" in json.load(open(j))
        except Exception:
            return False
    return True


def run(cfg, grid):
    args = ["python3", os.path.join(L.ROOT, "code", "b2_book.py"), cfg]
    if not grid:
        args.append("--quick")
    L.log(f"poll: backtesting {cfg} ({'grid' if grid else 'quick'})")
    subprocess.run(args, cwd=L.ROOT, env={**os.environ, "OMP_NUM_THREADS": "2"})


def report():
    subprocess.run(["python3", os.path.join(L.ROOT, "code", "b2_report.py")], cwd=L.ROOT)


def main():
    t0 = time.time()
    last_ch = None
    while time.time() - t0 < DEADLINE:
        done = wf_done_configs()
        ch = champion()
        grid_set = set(GRID_CONFIGS)
        si = standin()
        if si:
            grid_set.add(si)          # the report's stand-in champion needs its grid too
        if ch:
            grid_set.add(ch)
        changed = False
        for cfg in sorted(done, key=lambda c: (c != ch, c not in GRID_CONFIGS, c)):
            if not os.path.exists(os.path.join(PRED, f"{cfg}.parquet")):
                continue
            grid = cfg in grid_set
            if have(cfg, grid):
                continue
            run(cfg, grid)
            changed = True
        if ch and ch != last_ch:
            L.log(f"poll: champion = {ch}")
            last_ch = ch
            changed = True
        if changed:
            report()
        if os.path.exists(os.path.join(L.ROOT, "state", "WF_DONE")) and \
           os.path.exists(os.path.join(L.ROOT, "state", "WF2_DONE")) and ch and have(ch, True):
            L.log("poll: everything done")
            break
        time.sleep(300)
    report()
    L.log("poll: exit")


if __name__ == "__main__":
    main()
