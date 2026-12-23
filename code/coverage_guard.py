#!/usr/bin/env python3
"""Coverage guard for the M-022 US scorer (2026-12-23, UPGRADE-DEC23-B item 4).

score_m022.py scores every name on the dataset's LAST formation date. If that date is partial (a store or panel that
received only some symbols' bars, e.g. a box copy whose ohlcv merge died part-way), the list silently shrinks: a
2,825-name universe was reported at 411, with MU, SNDK, ARM and ORCL missing. The scorer now refuses such a date and
exits non-zero, so run_daily_m022.sh keeps the previous complete scores_today.csv and logs "score FAILED".
ALLOW_THIN=1 overrides (a deliberate universe change). Run this file to self-test."""
import pandas as pd

MIN_SHARE, LOOKBACK, MIN_HISTORY = 0.8, 20, 5


def thin_last_date(fdates):
    """None if the last formation date is complete, else a message. fdates = the dataset's fdate column."""
    cnt = pd.Series(fdates).value_counts().sort_index()
    if len(cnt) <= MIN_HISTORY:
        return None
    last, n = cnt.index[-1], int(cnt.iloc[-1])
    prev = cnt.iloc[-LOOKBACK - 1:-1]
    med = float(prev.median())
    if n >= MIN_SHARE * med:
        return None
    return (f"REFUSED: {n} names at {pd.Timestamp(last).date()} vs a median of {med:.0f} over the previous {len(prev)} "
            f"formation dates (< {MIN_SHARE:.0%}): a partial last session. scores_today.csv is left as it was. "
            f"Fix the panel/store and rerun, or set ALLOW_THIN=1 if the universe changed on purpose.")


if __name__ == "__main__":
    days = pd.bdate_range("2026-11-02", "2026-12-22")
    full = [d for d in days for _ in range(2860)]
    assert thin_last_date(full) is None
    assert thin_last_date(full[:-2860] + [days[-1]] * 2300) is None            # -20 %: still accepted
    msg = thin_last_date(full[:-2860] + [days[-1]] * 411)                       # the reported failure
    assert msg and msg.startswith("REFUSED: 411 names at 2026-12-22"), msg
    assert thin_last_date([days[0]] * 10 + [days[1]] * 1) is None             # too little history to judge
    print("coverage_guard self-test OK ·", msg)
