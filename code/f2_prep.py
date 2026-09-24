#!/usr/bin/env python3
"""LANE F2 stage 1: cache the audit matrix.

Reads data/dataset_m022.parquet (row-group streamed), keeps matured_21==1 & daily==0,
writes a float32 memmap of the feature matrix plus aux arrays to the scratchpad so every
later stage is a cheap mmap open. Nothing here is model fitting.
"""
import json, os, sys, time
import numpy as np, pandas as pd
import pyarrow.parquet as pq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.environ.get("F2_CACHE", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "state", "f2_cache"))
os.makedirs(CACHE, exist_ok=True)
t0 = time.time(); log = lambda m: print(f"[{time.time()-t0:6.0f}s] {m}", flush=True)

DS = os.path.join(ROOT, "data", "dataset_m022.parquet")
META = os.path.join(ROOT, "results", "dataset_meta.json")
if not os.path.exists(DS):
    DS = os.path.join(ROOT, "data", "dataset_a.parquet"); META = os.path.join(ROOT, "results", "dataset_a_meta.json")
    log("WARNING: dataset_m022.parquet missing, falling back to dataset_a.parquet")
meta = json.load(open(META))

pf = pq.ParquetFile(DS)
names = pf.schema_arrow.names
LABELS = set(meta.get("labels", []))
IDCOLS = ["fdate", "symbol", "sector", "dv20_med", "entry_open", "entry_gap", "daily"]
# feature list = meta features (block A) + block EF, or everything that is not a label/id
feats = [c for c in names if c not in LABELS and c not in IDCOLS]
# drop constant / non-informative bookkeeping columns from the audit (kept in aux where useful)
DROP = {"vix_missing", "dow", "month", "n_names"}
feats = [c for c in feats if c not in DROP]
blocks = meta.get("blocks", {})
A = set(blocks.get("A", meta.get("features", [])))
EF = [c for c in feats if c not in A]
log(f"dataset={os.path.basename(DS)} rows={pf.metadata.num_rows:,} feats={len(feats)} (A {len(feats)-len(EF)} / EF {len(EF)})")

AUXNUM = ["y21", "y10", "y42", "y21_c0", "spy_ret_21", "mfe_21", "mae_21", "matured_42", "dv20_med", "daily"]
AUXNUM = [c for c in AUXNUM if c in names]
need = feats + AUXNUM + ["fdate", "symbol", "sector", "matured_21"]
need = [c for c in dict.fromkeys(need) if c in names]

chunks_X, chunks_aux = [], []
kept = 0
for rg in range(pf.metadata.num_row_groups):
    t = pf.read_row_group(rg, columns=need)
    df = t.to_pandas()
    del t
    m = (df["matured_21"].values == 1) & (df["daily"].values == 0)
    df = df.loc[m]
    if not len(df):
        continue
    chunks_X.append(df[feats].to_numpy("float32"))
    chunks_aux.append(df[[c for c in need if c not in feats]].copy())
    kept += len(df)
    log(f"  rg{rg}: kept {len(df):,} (total {kept:,})")
X = np.concatenate(chunks_X, 0); del chunks_X
aux = pd.concat(chunks_aux, ignore_index=True); del chunks_aux

order = np.lexsort((aux["symbol"].values, aux["fdate"].values))
X = X[order]; aux = aux.iloc[order].reset_index(drop=True)

fdate = aux["fdate"].values.astype("datetime64[D]")
uq, starts = np.unique(fdate, return_index=True)
starts = np.append(starts, len(fdate)).astype("int64")
year = aux["fdate"].dt.year.values.astype("int16")
ym = (aux["fdate"].dt.year.values * 12 + aux["fdate"].dt.month.values).astype("int32")
sector = aux["sector"].astype("category")

mm = np.memmap(os.path.join(CACHE, "X.f32"), mode="w+", dtype="float32", shape=X.shape)
mm[:] = X; mm.flush(); del mm
np.savez_compressed(
    os.path.join(CACHE, "aux.npz"),
    starts=starts, dates=uq.astype("datetime64[D]").astype("int32"), year=year, ym=ym,
    sector_codes=sector.cat.codes.values.astype("int16"),
    sector_names=np.array(list(sector.cat.categories), dtype=object),
    **{c: aux[c].to_numpy("float32") for c in AUXNUM if c in aux.columns},
)
json.dump({"shape": list(X.shape), "feats": feats, "A": [f for f in feats if f in A], "EF": EF,
           "n_dates": len(uq), "first": str(uq[0]), "last": str(uq[-1]), "dataset": os.path.basename(DS)},
          open(os.path.join(CACHE, "cache_meta.json"), "w"))
log(f"cached X {X.shape} dates {len(uq)} {uq[0]}..{uq[-1]} -> {CACHE}")
