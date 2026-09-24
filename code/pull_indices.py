#!/usr/bin/env python3
"""One-shot: headline index closes per market over the anonymous TradingView websocket (flat, unbilled) -> data/mkt/indices.parquet.
Candidates are tried in order per market; the first that returns >= 1500 bars wins. Missing markets simply get NaN idx features."""
import os, sys, time, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); TV = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(os.environ.get("COCKPIT_DIR", os.path.join(TV, "sp500-dashboard")), "pipeline")); import tv_ws_history as t
CAND = {"China": ["SSE:000001", "SZSE:399001"], "Japan": ["TVC:NI225", "TSE:NI225"], "India": ["NSE:NIFTY", "BSE:SENSEX"], "Hong Kong": ["HSI:HSI", "TVC:HSI"], "Taiwan": ["TWSE:TAIEX", "TVC:TWII"],
        "Korea": ["KRX:KOSPI", "TVC:KOSPI"], "Canada": ["TSX:TSX", "TVC:TSX"], "Australia": ["ASX:XJO", "TVC:AUS200"], "UK": ["FTSE:UKX", "TVC:UKX"], "Singapore": ["TVC:STI", "SGX:STI"],
        "Germany": ["XETR:DAX", "TVC:DAX"], "France": ["EURONEXT:PX1", "TVC:CAC40"], "Switzerland": ["SIX:SMI", "TVC:SMI"], "Netherlands": ["EURONEXT:AEX", "TVC:AEX"], "Italy": ["INDEX:FTSEMIB", "MIL:FTSEMIB", "TVC:FTSEMIB", "INDEX:MIB"],
        "Spain": ["BME:IBC", "TVC:IBEX35"], "Sweden": ["OMXSTO:OMXS30", "TVC:OMXS30"], "Denmark": ["OMXCOP:OMXC25", "TVC:OMXC25"], "Norway": ["OSL:OBX", "OSL:OSEBX"], "Poland": ["GPW:WIG20", "TVC:WIG20"], "Finland": ["OMXHEX:OMXH25", "OMXHEX:OMXHPI"]}
tickers = sorted({s for v in CAND.values() for s in v})
df = t.pull_daily(tickers, n_bars=2800, concurrency=3, timeout=60, retries=1, gap=0.3)
print("pulled", len(df), "rows for", df.symbol.nunique() if len(df) else 0, "symbols")
rows = []
for mkt, cands in CAND.items():
    for s in cands:
        sub = df[df.symbol == s] if len(df) else df
        if len(sub) >= 1500:
            sub = sub[["date", "close"]].copy(); sub["market"] = mkt; sub["symbol"] = s; rows.append(sub); print(f"{mkt:12s} <- {s} ({len(sub)} bars, {sub.date.min().date()}..{sub.date.max().date()})"); break
    else: print(f"{mkt:12s} <- NONE of {cands}")
if rows:
    out = pd.concat(rows, ignore_index=True); out["date"] = pd.to_datetime(out.date).dt.normalize(); out.to_parquet(os.path.join(ROOT, "data", "mkt", "indices.parquet"), index=False); print("wrote", len(out))
