# VALIDATION REPORT — M-022 Swing Excess-Return Ranker, v2 (SPEC §4)

**Lane V3 · independent validation · 2026-09-17 · validator: Lane V3 agent (did not build the model)**

Part 1 (US, §2) was completed in the Lane V3 session; Part 2 (global, §3.7–§3.10) was completed in the
Lane V3b continuation session after `state/GLOBAL_WF_DONE` landed at 09:13 SGT. Numbers labelled
**[V3b]** were computed by the continuation lane with its own code (`validation/v3_code/v3_global_part2.py`,
`v3_champion_rule.py`, `v3b_gates_bloc.py`, `v3b_europe.py`); the same independence rule applies —
`code/wf_global.py`, `code/pick_champion_global.py` and `code/score_global.py` were read for their
definitions and never imported.

Independence: every number labelled **[V3]** was computed by code written for this lane
(`validation/v3_code/*.py`). That code does **not** import `code/wf_m022.py`, `code/wf_m022_v2.py`,
`code/wf_global.py` or any other developer module — the Spearman IC, the selection rules, the
month-block bootstrap, the tranche/hedge arithmetic and the derived-configuration construction are
all re-implemented from the written definitions in SPEC.md and `results/US_V2_REPORT.md`.
Numbers labelled **[dev]** are quoted from the developer's files, with the file named.
A metric that could not be computed is written **Not measurable** with the reason — never "Pass".

Scope of the ratings: **U1** = the US ranked candidate list; **U2** = the per-bloc SHADOW candidate
lists for the non-US markets.

---

## 0. Headline

| question | verdict |
|---|---|
| Does the developer's US v2 arithmetic replicate? | **Yes — exactly.** All 10 configurations, both metrics, to 6+ decimals; paired CIs, turnover and S3h bit-identical. |
| Do the v2 decisions (no champion swap, no rule swap, S3h FAIL) hold under independent re-computation? | **Yes**, and S3h's failure is *understated*: ex-2020 the hedged overlay is +0.11%, 2021-2025 it is −0.16%. |
| Is Lane U's "rank-scale ÷ ATR degenerates into a low-volatility sort" mechanism real? | **Yes, and it is the whole effect** — a monotone transform of the incumbent's own predictions reproduces it. |
| Does the pre-registered survivorship test (V-S1b) give a usable haircut for the non-US blocs? | **No.** See F-V3-01 (High). The test is structurally underpowered; the haircut is **Not measurable** from it. |
| Is the global dataset point-in-time? | **Yes** on the 42 rows re-derived from the raw panel (V3-7); the within-date label-shuffle placebo returns IC −0.002 on the smoke predictions and is re-run on the champion in §3.7. |
| Do the global gates ask the right question? | **No.** S1g's IC ≥ 0.02 bar is *below* the free 1-month-reversal benchmark in China (+0.082) and below 12-1 momentum in Germany (+0.053), and no gate requires the model to beat a benchmark — see F-V3-12 (High). |
| Does the developer's global arithmetic replicate? | **Yes — exactly.** 18 markets × (IC, CI, top-10 excess, acceptance): max \|ΔIC\| **0.0**, max \|Δexcess\| **0.0pp**, max \|ΔCI bound\| 5.7e−07pp. The champion (`G_pooled`) and the empty override set re-derive from the SPEC rule (§3.7). |
| Why does S2g fail where S1g passes comfortably? | **Two separate causes, and they separate cleanly (§3.8).** In 8 of 18 markets the *production selection rule* is the binding constraint — top-10 by raw score would pass S2g where top-10 by score/ATR one-per-sector fails. In China it is **genuine**: the top decile earns only +0.67% of a +2.93pp decile spread (capture 0.23), so the IC is a short-side/avoidance signal. |
| Is the Europe bloc safe to publish? | **No — F-V3-14 (High), and it has already published once (09:21 today, `picks_latest.json`, 5 of 10 names from NOT FIT or unrated markets).** `score_global.py` grants Europe COVERED under a rule that is not in SPEC §4.2 and that skips S2g entirely. **[V3b]** the list it would have published earns **+0.26%/entry [−0.36, +0.87]** and **43%** of its names come from markets that are NOT FIT (26.5%) or have no measurable IC at all (16.3%). |

---

## 1. As-performed record

| ref | work | inputs | status |
|---|---|---|---|
| V3-1 | Replicate pooled IC + production-rule excess + paired month-block CIs for `xgb_A`, `ens_5`, `xgb_A_hl4`, `xgb_A_3seed` (and the other 6 configurations) with own code | `validation/wf_preds/*.parquet`, `data/dataset_m022.parquet` (12 columns) | DONE |
| V3-2 | Test the rank-scale mechanism claim | same | DONE |
| V3-3 | Recompute S3h and daily-era turnover | same | DONE |
| V3-4 | Governance: were the swap rules applied as written? | SPEC.md, `experiments.log`, git history, file timestamps | DONE |
| V3-6 | V-S1(b) survivorship on the champion's own predictions | `sp500-dashboard/data/universe.csv` | DONE (result: test underpowered) |
| V3-7 | Point-in-time / leakage re-derivation, 42 rows × 7 markets | `sp500-dashboard/data/ohlcv.parquet`, `data/mkt/*.parquet`, `data/dataset_global.parquet` | DONE — placebo completed in V3-7b |
| V3-8 | FX floor sensitivity (±20% on the carried-back rate) | `data/dataset_global.parquet` | DONE |
| V3-9 | Index-benchmark sanity + the Europe-bloc composition rule | `data/mkt/indices.parquet`, `code/score_global.py` | DONE |
| V3-10 | Per-market sample sufficiency and the S1g/S2g gate logic | `data/dataset_global.parquet`, `code/wf_global.py` | DONE |
| V3-A | Independent per-market benchmark ladder (reversal / 12-1 / residual / ATR), IC and production-rule economics | `data/dataset_global.parquet` | DONE (added by this lane; §3.6a) |
| V3-B | Survivor-only universe return vs each market's headline index | `data/dataset_global.parquet` | DONE (added by this lane; §3.6b) |
| V3-5 | Replicate the global champion's per-market IC, CI, production-rule excess and acceptance window for **all 18 measurable markets** (the 7 named in the brief among them), and re-derive the champion + the per-market override test from the SPEC rule | `results/walkforward_global.json`, `results/global/champion.json`, `validation/global_preds/*.parquet`, `data/dataset_global.parquet` (12 columns) | **DONE [V3b]** — exact; §3.7 |
| V3-5b | Decompose the S2g failures: 2×2 over the selection rule (score vs score/ATR × one-per-sector vs unconstrained), pred-decile profile, IC of the composite and of a pure low-volatility sort, ATR and sector composition of each list | same | **DONE [V3b]** — §3.8 |
| V3-7b | Fresh point-in-time re-derivation on 3 non-US markets not covered by the first draw (Korea, Hong Kong, Taiwan), 42 rows, seed 20260918; plus the within-`(market, date)` label-shuffle placebo on the **champion's** predictions | `sp500-dashboard/data/ohlcv.parquet`, `data/mkt/*.parquet` | **DONE [V3b]** — §3.2 |
| V3-9b | Back-test the Europe-bloc publication rule under production as-of semantics | `validation/global_preds/G_pooled.parquet`, `code/score_global.py` (read) | **DONE [V3b]** — §3.9 |
| V3-10b | Re-derive S1g/S2g/S5g and the status ladder from this lane's own numbers, under the code's logic and under the literal SPEC wording | `validation/v3_global_part2.json` | **DONE [V3b]** — §3.10 |

Environment: Python 3.13, pandas 2.2.3, numpy 2.1.3, pyarrow; ≤ 4 threads. Every script loads only
the columns it needs — 12 of the 162 in `dataset_m022.parquet`, 12 of the 118 in
`dataset_global.parquet`, with the three string columns dictionary-encoded on the Arrow side and the
eligibility filter pushed down before conversion, so the whole global replication runs in ~1.4 GB and
80 s. No V3 script was run while the developer's global walk-forward held memory; the Part-2 scripts
ran alongside the production booster refit (`code/score_global.py --refit`, started 09:13) and were
sized to leave it headroom.

**Superseded:** Lane V3's `validation/v3_code/v3_global_repl.py` (written and smoke-tested before the
walk-forward landed) was replaced by `v3_global_part2.py`, which uses the same definitions but adds
the decomposition, the acceptance window and the memory-lean load. Its smoke-run placebo result is
quoted in §3.2 as the earlier evidence.

---

## 2. Part 1 — the US v2 programme (SPEC §4.1)

### 2.1 V3-1 Replication — PASS, exact (tolerance ±0.001 IC / ±0.10pp excess)

Pooled OOS 2016-01 → 2025-08, weekly cohorts, floored pond (`log_dv20 ≥ ln 1e7`), 486 formation dates.
**[V3]** left, **[dev]** (`results/walkforward_m022_v2.json`) right.

| config | IC [V3] | IC [dev] | Δ | prod. excess % [V3] | [dev] | Δ (pp) |
|---|---|---|---|---|---|---|
| `xgb_A` | +0.024448 | +0.024448 | 0.000000 | +1.0500 | +1.0500 | 0.0000 |
| `ens_5` | +0.032060 | +0.032060 | 0.000000 | +0.0618 | +0.0618 | 0.0000 |
| `xgb_A_hl4` | +0.028170 | +0.028170 | 0.000000 | +0.3524 | +0.3524 | 0.0000 |
| `xgb_A_3seed` | +0.024850 | +0.024850 | 0.000000 | +1.0890 | +1.0890 | 0.0000 |
| `xgb_AEF_hl4` | +0.030614 | +0.030614 | 0.000000 | +0.4780 | +0.4780 | 0.0000 |
| `xgb_A_hl8` | +0.028680 | +0.028680 | 0.000000 | +0.5623 | +0.5623 | 0.0000 |
| `ens_A_AEF` | +0.026960 | +0.026960 | 0.000000 | −0.1020 | −0.1020 | 0.0000 |
| `xgb_A_mom` | +0.021475 | +0.021475 | 0.000000 | −0.4913 | −0.4913 | 0.0000 |
| `xgb_A_seed11` | +0.024108 | +0.024108 | 0.000000 | +0.8836 | +0.8836 | 0.0000 |
| `xgb_A_seed23` | +0.024947 | +0.024947 | 0.000000 | +1.0378 | +1.0378 | 0.0000 |

Also replicated exactly: every paired Δ IC and Δ excess and their month-block CIs (e.g. `ens_5`
Δ excess **[V3]** −0.99pp [−1.95, −0.08] vs **[dev]** −0.99pp [−1.95, −0.08]); the five turnover
figures (production rule 43.55% on 235 daily-era dates; `ens_5` 26.76% on 214); and every S3h
statistic (§2.4). **No difference to explain.**

The four *derived* configurations were rebuilt by this lane from their member prediction files rather
than read from the developer's saved derived parquets; the two constructions agree to
**max |diff| = 0.0** on 1.64M–1.70M rows (`ens_5`, `xgb_A_3seed`, `ens_A_AEF`, `xgb_A_mom`).

Stability of the inference, not just the point estimate: repeating every month-block bootstrap at
five seeds (7/101/202/303/404) leaves all seven champion-swap verdicts unchanged. The one CI that is
seed-fragile is `ens_5`'s Δ excess, whose upper bound is −0.08 at seed 7 but **+0.03 at seed 404**
(F-V3-07); the swap verdict does not depend on it because the IC leg already fails.

**Limitation (disclosed, not a finding):** the retrained configurations (`*_hl4`, `*_hl8`,
`*_seed11/23`) were validated on the developer's saved out-of-sample predictions. This lane did not
re-run the XGBoost training, so a defect *inside* the fitting loop would not be caught here. Two
independent checks of that loop were made instead: the recorded per-fold mean sample weights
(`results/wf2_train_*.json`, hl4 0.447→0.331, hl8 0.640→0.519 across folds) match a closed-form
`0.5^(age/HL)` over the same training spans to within the effect of rising row density, and the fold
cutoffs are 1 Jan − 90 days in every fold as specified.

### 2.2 V3-2 Mechanism — Lane U's claim is CONFIRMED, and it is the entire effect

The report's F2 attributes the ensembles' collapse under the production rule to a scale mismatch.
This lane tested that with an experiment that holds the information content exactly constant:
**replace `xgb_A`'s predictions with their within-date percentile rank** — a strictly monotone
transform, so the Spearman IC cannot move.

| statistic **[V3]** | `xgb_A` raw score | `xgb_A` rank-scaled |
|---|---|---|
| pooled IC | +0.0244475414 | +0.0244475414 (max per-date difference 0.0) |
| production-rule excess / entry | **+1.05%** | **−0.12%** [−0.66, +0.43] |
| paired Δ vs the raw score | — | **−1.17pp [−2.16, −0.26]** |
| median ATR of the picks | 2.73% | 1.49% |
| overlap of the two ten-name lists | — | **21.9%** |

−1.17pp from the transform alone is *larger* than the −0.99pp `ens_5` and −1.15pp `ens_A_AEF`
actually lost. The ensembles' economic penalty is therefore fully explained by the score scale; none
of it is evidence about the ensembles' information.

Supporting measurements **[V3]**, pooled OOS:

| config | median ATR of picks | within-date ρ(score/ATR, −ATR) | share of scores > 0 |
|---|---|---|---|
| `xgb_A` | 2.73% | **−0.135** | 46.7% |
| `xgb_A_hl4` | 2.68% | −0.093 | 47.3% |
| `xgb_A_3seed` | 2.68% | −0.141 | 46.7% |
| `ens_A_AEF` | 1.50% | +0.399 | 100% (rank scale) |
| `ens_5` | 1.53% | **+0.431** | 100% (rank scale) |
| `xgb_A_mom` | 1.45% | **+0.659** | 100% (rank scale) |
| universe median ATR | 2.84% | — | — |

The cleanest quantification is in logs, on the positive-score rows where the top-10 lives **[V3]**:
within-date sd of log(score) is **1.177** for `xgb_A` against sd of log(ATR) **0.394** (ratio 3.0×),
so `score/ATR` is dominated by the score; for `ens_5` the ratio falls to **1.56**. And the incumbent's
raw score is itself positively related to volatility (median within-date corr(log score, log ATR)
**+0.31**), so dividing by ATR *removes a genuine volatility tilt*; for the rank score that relation
is gone (**+0.04**), so the same division *imposes* a low-volatility tilt. That is the mechanism,
stated precisely.

*Correction to the report's wording:* US_V2_REPORT §F2 says ATR "varies ~10× across names". **[V3]**
the within-date dispersion of ATR is p99/p50 = **3.27×** and p99/p01 = **6.81×** (F-V3-09). The
mechanism is unaffected; the number should be fixed.

**Post-hoc exploration, labelled as such and used for no decision.** Mapping `ens_5`'s within-date
percentile onto the incumbent's own score distribution for that date (a pure re-scaling, no new
information) and then applying the unchanged production rule gives **[V3] +1.08% per entry
[+0.34, +1.81]**, median pick ATR 2.53%, vs the incumbent's +1.05%. This is **not** in SPEC §4.1, was
correctly left unrun by Lane U, and is reported here only as evidence for F-V3-06: the pre-registered
comparison could not have detected ensemble value even if it existed.

### 2.3 V3-4 Governance — the rules were applied as written

- SPEC §4.1 was committed at **05:09** (`e1bdae3`); `experiments.log` entries at 05:15 and 05:25; the
  first retrained prediction file is timestamped **05:51**. Pre-registration precedes every result.
- The only later SPEC edits (05:27, 05:29) extend **§4.3** with the V-S1/V-S1(b) survivorship stress.
  `git diff e1bdae3 88a11e6 -- SPEC.md` shows **§4.1 and §4.2 untouched**.
- Champion-swap code (`decisions()` in `code/wf_m022_v2.py`) requires
  `ic["ci"][0] > 0 and ex["ci"][0] > 0` — a faithful reading of "BOTH paired differences … have
  month-block bootstrap CIs above zero". **[V3]** confirms 0 of 7 challengers satisfy it.
- Rule-swap code requires `d["ci"][1] > 0` ("not lower: paired CI includes or exceeds zero") **and**
  `t0 − t ≥ 10` points. **[V3]** reproduces all four legs: `top10_ra_margin` +0.08pp [−0.06, +0.26]
  / −1.4 pts; `top10_rankblend` −1.01pp [−1.99, −0.19] / −6.2 pts; `top10_ra_floor100` −0.25pp
  [−0.86, +0.31] / −1.9 pts; `top5_ra_sector` +0.76pp [+0.36, +1.22] / −2.3 pts. **No rule swaps.**
  The `top5_ra_sector` case is the rule working as designed, not a miss: the turnover leg was written
  to buy churn reduction and top-5 churns *more*.
- Exactly nine prediction files were written on 2026-09-17 — five retrains plus four derived — so the
  report's "post-hoc configurations run: **none**" is verified by the file system, not only asserted.
- Two wording issues, both immaterial to the decision: SPEC §4.1 calls `xgb_A_hl8` a *sensitivity*
  while the report lists it as a challenger in the swap table (F-V3-11); and the feature-count
  documentation is inconsistent — SPEC §0 says block A is "89 features", §4.2 says "96", the model
  actually fits **94** (`results/dataset_a_meta.json` 96, minus `hist_days` and `n_names`).

### 2.4 V3-3 Gate S3h — FAIL confirmed, and the failure is understated

Hedged expression per tranche `r = SPY + mean(raw − β63·SPY) − 0.25% − 0.05%`, β63 clipped [0,3],
missing β = 1; 461 of 486 dates carry `spy_ret_21`.

| statistic | [V3] | [dev] | gate |
|---|---|---|---|
| hedged − SPY per tranche | +0.5014% | +0.5014% | > 0 |
| 95% month-block CI | **[−0.427, +1.585]** | [−0.427, +1.585] | **CI > 0 — FAILS** |
| years positive | 6/10 | 6/10 | ≥ 6/10 — passes |
| hedged / SPY annualised | +20.66% / +14.64% | identical | — |
| hedged / SPY Sharpe (per tranche) | 0.684 / 0.923 | identical | — |
| hedged / SPY max drawdown | −34.74% / −20.01% | identical | — |

The CI lower bound stays negative at all five bootstrap seeds (−0.43 … −0.28), so the FAIL is not a
seed artefact. Two further **[V3]** robustness cuts show the +0.50% is not a broad effect:

| window | hedged − SPY / tranche | 95% CI | dates |
|---|---|---|---|
| all | +0.50% | [−0.43, +1.58] | 461 |
| excluding 2020 | **+0.11%** | [−0.51, +0.82] | 410 |
| excluding 2016 and 2020 | +0.09% | [−0.69, +0.85] | 385 |
| 2021–2025 only | **−0.16%** | [−1.10, +0.75] | 234 |

Per-year hedged−SPY **[V3]**: 2016 +0.34 (only 25 dates — 2016 is truncated), 2017 −0.65,
2018 +1.41, 2019 +0.73, **2020 +3.68**, 2021 +0.38, 2022 +0.67, 2023 −1.33, 2024 −0.35, 2025 −0.19.
One of the six "positive years" is a half-year, and the mean is carried by 2020. Nothing here weakens
the FAIL; it strengthens it (F-V3-08).

### 2.5 The constraint that v2 did not move

The v1 validation's decisive economic condition (V-04) was that the champion does not demonstrably
beat a one-line 12-1 momentum rule. Re-measured here on the same 486 dates **[V3]**:

| config | pooled IC | production excess / entry | vs SPY |
|---|---|---|---|
| `bench_mom121` | +0.0071 [−0.0170, +0.0343] | **+1.30%** [+0.24, +2.52] | +1.24% |
| `xgb_A` | +0.0244 [+0.0067, +0.0435] | +1.05% [+0.32, +1.94] | +0.74% |
| `xgb_A_3seed` | +0.0249 | +1.09% | +0.78% |
| `ens_5` | +0.0321 | +0.06% | −0.11% |

Paired **[V3]**: `xgb_A` − `bench_mom121` = **−0.25pp** per entry [−1.81, +1.11] on excess and
+0.0174 [−0.0200, +0.0525] on IC. The model ranks the pond better than 12-1 momentum does (not
significantly), and its ten-name list still earns *less* (not significantly). None of the seven v2
challengers changes this: the only one with a materially better IC (`ens_5`) is −1.24pp per entry
against the momentum benchmark.

---

## 3. Part 2 — global coverage (SPEC §4.2)

### 3.1 V3-6 / V-S1(b) — the pre-registered survivorship test cannot measure survivorship

SPEC §4.3 makes V-S1(b) the **primary** estimator of the haircut applied to every non-US headline:
restrict the deep-panel US test rows to names in today's dashboard universe, and take
(survivors − all).

Result **[V3]**, on the US champion `xgb_A`'s own pooled OOS predictions, 486 dates:

| view | rows | pooled IC | production excess / entry |
|---|---|---|---|
| all | 749,465 | +0.02445 | +1.0500% |
| (a) survivors **as pre-registered** — symbol in today's `universe.csv`, region US | 743,876 | +0.02328 | +1.0749% |
| (b) survivors **panel-based** — the name is still in the panel at its end | 740,975 | +0.02339 | +1.1303% |
| (c) as (b), with the label **re-demeaned** within date (the correct survivor-only emulation) | 740,975 | +0.02339 | +1.1514% |

| inflation estimate = survivors − all, paired on 486 dates **[V3]** | Δ pooled IC (CI) | Δ production excess (CI) |
|---|---|---|
| (a) pre-registered definition | −0.00117 [−0.00176, −0.00061] | **+0.02pp** [−0.21, +0.21] |
| (b) panel-based | −0.00106 [−0.00176, −0.00039] | +0.08pp [−0.14, +0.30] |
| (c) panel-based, re-demeaned | −0.00106 [−0.00176, −0.00039] | **+0.10pp** [−0.14, +0.32] |

Definition (a) is barely a filter at all: of the 2,686 distinct names in the pond, **2,619 (97.5%)**
are in today's dashboard universe, and **99.9%** of the names still trading are kept — so (a) is a
mild *curation* filter, not a survivorship filter, and (b)/(c) are the honest versions.

**Why this is not a usable haircut.** The "all" reference view is itself ~99% survivor rows:

- 2,686 distinct names ever enter the floored OOS pond; **107 (4.0%)** leave the panel before it ends.
- Those names contribute **8,490 of 749,465 rows = 1.13%** of the pond.
- Across the whole 2016+ panel, **211 of 3,250 names (6.5%)** disappear over ten years. The US
  delisting base rate is several times that per decade, and the v1 lane already recorded the same
  fact (`validation/v2_survivorship.json`: 127 dead symbols, 0.61% of rows).
- A test that can only move 1.1% of the rows cannot bound the bias in a panel that omits **100%** of
  its delistings. The measured ≈ 0 is a statement about the test, not about survivorship.

Note also that V-S1(b) is mis-specified in one detail: a true survivor-only panel re-computes its
within-date cross-sectional mean over survivors, and the pre-registered variant keeps the full-pond
demeaning. Correcting that (view (c) above) moves the estimate from +0.08pp to +0.10pp — still inside
the noise, for the same reason of power.

**What the panel's own delisting cohort does say [V3].** Rows whose symbol stops trading within 12
months are 0.19% of the pond and average **y21 = −3.68%** (median −1.96%, 5th pct −39.0%). The
production rule picks them at **1.87% of its list slots**, where they return **−4.32%** against
**+1.15%** for the other picks. So:

- The directly measured survivorship inflation, *per the delisting exposure this panel contains*, is
  `0.0187 × (−4.32 − 1.15) = −0.10pp`, i.e. removing them adds **+0.10pp** — matching the paired
  estimate above and confirming the arithmetic.
- The non-US panels omit their delisting cohort **entirely**. If their true "dies within 12 months"
  exposure is *x* times this panel's 0.19%, the inflation of a per-entry top-10 excess scales roughly
  to `x × 0.10pp`: **≈ 1.0pp at 2% exposure, ≈ 2.6pp at 5%** (the same computation, run at the
  measured over-selection ratio). Even the low end is of the order of the whole S2g bar (+0.8pp).

**And V-S1(a), the fallback, will not rescue it either [V3].** The dashboard's US universe
(3,641 names ex-ETF, all with bars) and the deep panel's 2016+ universe (3,250 names) overlap on
3,106 names: V-S1(a) would be missing **144** of the deep panel's names and would add 535 it does not
have. On the floored OOS pond that is **0.75% of rows** — the *same* order as V-S1(b)'s 1.13%.
Both pre-registered variants compare two views of the same near-survivor-only panel family, so
neither can bound a bias whose whole magnitude lives in the delistings that panel family never
recorded. (`data/mkt/` contains 21 markets and no `dataset_us_dash.parquet`, so V-S1(a) has not in
fact been run — but running it would not close the finding.)

**Therefore the haircut band required by SPEC §4.3 is *Not measurable* from either pre-registered
variant.** See finding F-V3-01 (High) for what would close it.

One directional nuance worth recording, because it cuts against the SPEC's framing: the IC moves the
*other* way (survivors have a **lower** IC, −0.0011 with a CI below zero). Dying names are easy to
rank, so a survivor-only panel makes the ranking task slightly harder, not easier. The survivorship
bias in these panels sits in the **economics of the selected list**, not in the IC.

**The only per-market bound available is qualitative [V3/V3b].** With no delisting register for any
non-US market, the closest observable is how far each market's *survivor-only* eligible universe
out-runs its own headline index — equal-weight, 21-session, same window and floor
(`validation/v3_universe_vs_index.json`):

| ratio univ ÷ index | markets |
|---|---|
| **> 1.5×** | Hong Kong **4.22×** (+8.7%/yr vs +2.0%), Korea **2.05×** (+19.1% vs +9.0%), Poland 1.62×, China 1.57× |
| 1.1 – 1.5× | India 1.30×, Canada 1.27×, Switzerland 1.25×, Denmark 1.18×, Taiwan 1.12×, Australia 1.11×, Finland 1.11× |
| ≈ 1× | Sweden 1.00×, Italy 0.97× |
| **< 1×** | Japan 0.85×, Spain 0.85×, **US 0.74×**, Netherlands 0.71×, UK 0.69×, Singapore 0.67×, Norway 0.63×, France 0.54×, Germany 0.49× |

**This ratio cannot be converted into a haircut, and the US row is the proof.** The US deep panel is
the one view in this project that *does* carry recovered delistings — and its universe still returns
**0.74×** its index. The ratio is therefore dominated by universe-vs-index composition (a liquid,
equal-weighted, floored subset against a cap-weighted index) and, for Germany and probably Norway, by
the total-return index convention (F-V3-03). It orders the markets by *where a survivorship lift is
most plausible* — Hong Kong, Korea, China, India, Poland head the list, and every market where the
universe underperforms its index cannot be carrying a large one — and it does nothing more.

**Quantitative haircut per market: Not measurable.** Reason: `sp500-dashboard/data/universe.csv` is
today's listing for all 22 regions (no `delisted`/`dead`/`register` file exists anywhere in
`sp500-dashboard/data/`), so every non-US panel contains **zero** disappeared names by construction —
there is no cohort to measure a gap against. What would make it measurable, in increasing order of
effort: (a) a per-market delisting register (symbol, last trading date, reason) plus recovered OHLCV
for those names — the same recovery the US deep panel received in 2026-09 — which would let the
V-S1(b) comparison be run *within* each non-US market; (b) failing that, an exchange-published annual
delisting-count series per market, which would let the panel's own measured relationship
(−3.64pp mean excess on names that die within 12 months, selected at 1.87% of picks) be scaled to each
market's true exposure; (c) failing both, a documented conservative assumption carried on the card.
Until one of those exists, every non-US per-entry excess in §3.7–§3.9 is **unhaircut** and must be
labelled so.

### 3.2 V3-7 Point-in-time / leakage — PASS on the rows tested

42 rows (7 markets × 6 random rows, seed 20260917) re-derived from the raw dashboard panel, rebuilding
each market's session grid the way `code/build_dataset_mkt.py` does (the sparse-session filter, because
the ±21-bar offsets are counted on that grid). Features from bars ≤ fdate, label from bars > fdate.

| quantity | rows | max abs diff | max rel diff |
|---|---|---|---|
| `r_21d` (bars ≤ fdate) | 42 | 8.6e−08 | 3.8e−05 |
| `atr_pct14` (bars ≤ fdate) | 42 | 2.0e−08 | 6.6e−07 |
| `log_dv20` (bars ≤ fdate) | 42 | 9.7e−07 | 5.3e−08 |
| `r_o1_c21 = close[t+21]/open[t+1] − 1` (bars > fdate) | 42 | 1.3e−07 | 7.3e−06 |
| `entry_open = open[t+1]` | 42 | 9.7e−05 | 3.9e−08 |
| `mae_21` | 42 | 8.4e−08 | 3.5e−05 |

All differences are float32 round-off. **[V3]** `y21` has zero within-`(market, fdate)` mean on all
**14,872** non-US market-dates (max |mean| 2.7e−08). The stored ranked features `f_*` in
`dataset_global.parquet` reproduce an independent within-`(market, date)` re-rank of the raw
per-market values to 3.0e−08 on 3.3M checked rows across the 7 markets; the date-level features use a
causal expanding percentile (`build_global.expanding_pct`, ≥ 30 prior dates), which was read and is
correct by construction.

One non-PIT step, immaterial to returns but worth documenting (F-V3-10): the session grid is
`cnt >= 0.5 × cnt.rolling(21, center=True).median()`, a **centred** filter that uses future sessions
to decide whether a date is a valid session. It removes holidays and half-sessions; no return
information reaches a feature, but the formation-date grid is not strictly point-in-time.

**A second, independent draw on three markets the first draw did not touch [V3b]** — Korea, Hong Kong
and Taiwan, 14 rows each (42 rows, seed 20260918), same method, `validation/v3b_pit_nonus.json`:
`r_21d` max rel diff **1.9e−05**, `atr_pct14` **8.6e−07**, `log_dv20` **4.8e−08**, the label
`r_o1_c21` **5.7e−06**, `entry_open` **5.0e−08**, `mae_21` **6.2e−06**; **0 rows** with a relative
difference above 1e−3 and **0** grid/symbol errors. The `f_*` rank check reproduces to **3.0e−08** on
595,160 rows across the three markets. So 84 rows across 10 markets have now been re-derived from the
raw panel with no discrepancy beyond float32 round-off.

**The label-shuffle placebo, on the champion's own predictions [V3b].** Permuting `y21` within each
`(market, fdate)` cell and recomputing the same per-cell Spearman IC over the full pooled OOS set:

| | IC (all markets) | IC (non-US) | `(market, date)` cells |
|---|---|---|---|
| real | **+0.04607** | **+0.04720** | 5,234 (4,899 non-US) |
| label permuted within `(market, fdate)` | **+0.00054** | +0.00064 | 5,234 |

CI of the placebo `[−0.00217, +0.00305]` — indistinguishable from zero, and **1.2%** of the real IC. Combined
with Lane V3's earlier smoke-run result (placebo −0.0021 against a real +0.0534) and with the
re-derivation above, **no evidence of label leakage in the global pipeline.** Note what this test can
and cannot do: it destroys any within-cell association, so it catches a label that has leaked into a
feature; it cannot detect a *cross-sectional* look-ahead that is common to the whole cell, which is
what the PIT re-derivation covers.

### 3.3 V3-8 FX floor sensitivity

The FX series begins **2020-02-25**; earlier dates carry the first observation back. **[V3]** 16.7% of
all non-US rows and **12.7% of the non-US OOS rows (2019 → 2025-08)** sit in that carried-back window.

Shocking the carried-back rate by ±20% (eligibility only — the rate never enters a feature or label):

| shock | rows affected | eligibility flips | share of pre-2020 rows | share of all non-US rows | direction |
|---|---|---|---|---|---|
| FX +20% (local ccy weaker) | 721,748 | 80,609 | **11.17%** | 1.86% | 80,609 in → out |
| FX −20% | 721,748 | 51,159 | **7.09%** | 1.18% | 51,159 out → in |

Worst-affected markets (flip share of the pre-2020 *eligible* rows): FX +20% — China 20.8%,
Taiwan 17.7%, Hong Kong 16.9%, Korea 13.9%, Poland 13.4%, Norway 12.8%. FX −20% — Poland 24.1%,
Korea 16.8%, Taiwan 15.4%, Sweden 13.8%, Norway 13.4%, Canada 13.3%.

A ±20% move over 2016–2020 is well inside what KRW, PLN, NOK and TWD actually did, so this is a live
assumption, not a stress. It touches ≤ 1.9% of all non-US rows, so the pooled headline is robust; but
three of the headline markets (China, Taiwan, Hong Kong) have a fifth of their 2016–2019 eligible pond
riding on it. Finding F-V3-04 (Medium).

### 3.4 V3-9 Index benchmarks and the Europe-bloc rule

The panel (`sp500-dashboard/data/ohlcv.parquet`) is **split-adjusted only**, so every stock return in
this model — and every "book return" derived from it — **excludes dividends**. A *price* index is
therefore a like-for-like benchmark and a *total-return* index is not.

| market | symbol | last close **[V3]** | CAGR over the series **[V3]** | convention |
|---|---|---|---|
| Germany | XETR:DAX | 25,537.8 | +8.83% | **TOTAL RETURN** (DAX Performance-Index) |
| Norway | OSL:OBX | 2,043.6 | **+11.81%** — the highest in Europe | **uncertain; the OSL OBX feed is commonly the total-return variant** |
| Japan | TVC:NI225 | 63,922.8 | +11.15% | price |
| UK | FTSE:UKX | 10,688.5 | +4.55% | price |
| India | NSE:NIFTY | 23,217.6 | +9.37% | price |
| China | SSE:000001 | 3,891.6 | +0.92% | price |
| (15 others) | — | — | — | price |

The DAX level settles the German case on its own: the DAX *Kursindex* (price) trades near 7,500 while
this series is at 25,538. Consequences:

- `idx_ret_21` is used **(a)** as the benchmark in `vs_index_pct` and **(b)** — as `idx_r_5d` /
  `idx_r_21d`, ranked — as two features. Use (b) is harmless (a slow dividend drift under a rank).
  Use (a) is not: Germany's "vs index" is biased **against** the model by roughly the DAX dividend
  yield (~2.5–3%/yr ≈ **0.2–0.25pp per 21-session tranche**), and Norway's probably likewise.
- **The S1g and S2g gates are unaffected** — they use the within-market EW-demeaned label, which is
  internally consistent. Only the secondary `vs_index` column is affected. Finding F-V3-03 (Medium).
- Coverage: every index covers the first formation date (2016-07-01) **except Denmark**
  (OMXC25 starts 2016-12-19); the US has no entry here (it uses SPY from the deep panel). Every series
  has exactly 2,800 bars (the feed's bar cap) except Denmark's 2,433 — a feed limit, not a data fault.

**Europe-bloc composition (`code/score_global.py`).** The published rule is "one per sector, ≤ 3 per
country, up to 10". The implementation takes `ele.drop_duplicates("sector")` **first** — collapsing the
whole European pool to one name per sector (≈ 11 rows) — and only then applies the per-country cap,
with no way to backfill from the next name in an already-used sector. **[V3]** simulating the exact
loop on the real eligible European pool over the 267 daily-era dates with score-agnostic random
scores: the list is short on **5.6%** of dates (lengths 9 ×11, 8 ×2, 7 ×1, **3 ×1**). Median 469
eligible European names, 11 sectors, 7 countries represented.

**Corrected by §3.9 [V3b].** Re-run with the *champion's actual scores* over the OOS window under
production as-of semantics, the list averages **9.8 of 10** names and the fix (backfill to 10) is worth
only **+0.05pp** of excess. F-V3-05e stays **Low** with that number substituted.

Separately, `score_global.py` adds a **coverage condition not in SPEC §4.2** for the Europe bloc —
more than half the eligible European names must come from markets that passed S1g. Lane V3 read this
as conservative. **It is not [V3b]:** it *replaces* the SPEC's per-market COVERED test
(`S1g ∧ S2g ∧ ≥ 60 names`) with an S1g-only test, so the bloc is published as COVERED even though
**no** constituent market passes S2g and the bloc list itself does not either. See §3.9 and F-V3-14
(High).

### 3.5 V3-10 Sample sufficiency and the gate logic

`code/wf_global.group_ic` keeps only `(market, date)` cells with **more than 30** names, and
`evaluate()` drops a market entirely when fewer than 5 such cells exist. **[V3]**, on the OOS weekly
window (2019-01 → 2025-08) at the production floor (USD 5M/day, close ≥ USD 1):

| market | OOS dates | median eligible names | share of dates with > 30 (IC-usable) | share with ≥ 60 (COVERED needs median ≥ 60) |
|---|---|---|---|---|
| China | 323 | 2,236 | 100% | 100% |
| US | 335 | 1,658 | 100% | 100% |
| Japan | 325 | 503 | 100% | 100% |
| Taiwan | 323 | 203 | 100% | 100% |
| Korea | 327 | 193 | 100% | 100% |
| India | 330 | 185 | 100% | 100% |
| Hong Kong | 327 | 156 | 100% | 100% |
| Canada | 334 | 132 | 100% | 100% |
| UK | 336 | 118 | 100% | 100% |
| Australia | 337 | 101 | 100% | 100% |
| Germany | 339 | 78 | 100% | 100% |
| France | 342 | 77 | 100% | 100% |
| Switzerland | 335 | 52 | 100% | **16.4%** |
| Sweden | 335 | 42 | 96.1% | **1.8%** |
| Italy | 339 | 40 | 99.4% | **0%** |
| Netherlands | 342 | 30 | **47.1%** | 0% |
| Spain | 341 | 29 | **26.7%** | 0% |
| Singapore | 334 | 25 | **3.0%** | 0% |
| Denmark | 333 | 21 | **0%** | 0% |
| Norway | 335 | 19 | **0%** | 0% |
| Finland | 335 | 15 | **0%** | 0% |
| Poland | 334 | 10 | **0%** | 0% |

Consequences, before a single walk-forward number exists:

1. **Denmark, Finland, Norway and Poland produce no IC observations at all** (0% of dates clear the
   30-name minimum), so `evaluate()` will skip them and they will inherit "NOT FIT" by default. That
   is **Not measurable**, not a measured failure, and SPEC §4.2's promise that "every market gets one
   of the three [statuses]" cannot be honoured on evidence. Singapore (3.0%) and Spain (26.7%) are
   nearly as thin. F-V3-02 (High).
2. **Nine of the eleven continental-European markets can never reach COVERED**, because the
   `names_per_date_median ≥ 60` condition is a property of the market's size, not of the model. Only
   Germany and France qualify on size. This is by design, but it should be stated in the deliverable
   so the Europe bloc is not read as a pooled "COVERED Europe".
3. Gate wording vs code: `S1g` is coded `ic_years_pos >= min(5, n_years)` against SPEC's "IC > 0 in
   ≥ 5/7 years" — identical at 7 years, and *stricter* (all years) for a market with a short history.
   `S2g` and the COVERED/SIGNAL-ONLY/NOT FIT ladder match the SPEC. `S5g` is coded as
   `accept excess > 0` while SPEC says "acceptance same sign"; for a market whose pooled excess is
   negative the code's S5g can never be true. S5g does not enter the status ladder, so nothing turns
   on it — but the wording should be aligned.

### 3.6 Anchors measured before any walk-forward number exists

Two independent measurements that decide how a per-market model number should be *read*. Both were
computed by this lane from `data/dataset_global.parquet` with its own code, on the same OOS weekly
window (2019-01 → 2025-08) and the same production floor.

**(a) The free benchmark ladder, per market [V3]** — pooled per-`(market, date)` IC, and the
production rule (top-10 by score/ATR, one per sector) run on the benchmark score itself.
`IC / top-10 excess per entry`:

| market | 1-month reversal | 12-1 momentum | residual 6-1 mom | ATR% |
|---|---|---|---|---|
| **China** | **+0.0822** / −0.28% | −0.0050 / −0.19% | −0.0146 / −0.82% | −0.0805 / −1.15% |
| Japan | +0.0289 / −0.43% | −0.0104 / +0.20% | −0.0061 / +0.10% | −0.0106 / −0.02% |
| Taiwan | +0.0276 / −0.58% | −0.0032 / −0.10% | −0.0060 / +0.30% | −0.0068 / −0.52% |
| Korea | +0.0247 / −0.57% | +0.0159 / −0.17% | +0.0054 / −0.40% | −0.0560 / −0.13% |
| Germany | +0.0000 / −0.18% | **+0.0528** / +0.65% | +0.0286 / +0.31% | −0.0115 / −0.20% |
| France | +0.0198 / −0.11% | +0.0452 / +0.29% | +0.0225 / +0.02% | −0.0262 / −0.35% |
| Hong Kong | +0.0030 / −0.59% | +0.0356 / +1.27% | +0.0215 / +0.59% | −0.0237 / −0.11% |
| India | +0.0132 / −0.11% | +0.0239 / +0.44% | +0.0183 / +0.14% | −0.0096 / +0.05% |
| UK | +0.0110 / −0.26% | +0.0143 / −0.01% | +0.0239 / +0.10% | −0.0278 / +0.18% |
| **US (reference)** | +0.0122 / **+0.52%** | +0.0203 / **+1.90%** | +0.0086 / **+0.51%** | −0.0233 / −0.21% |
| pooled non-US | +0.0140 [−0.0024, +0.0309] | +0.0251 [−0.0009, +0.0528] | +0.0105 | −0.0213 |

(Netherlands, Spain, Sweden, Italy, Singapore and Switzerland are omitted here: their per-date
cross-sections are 25–52 names, so their benchmark ICs — e.g. Netherlands 12-1 momentum +0.125 —
are dominated by estimation noise. Denmark, Finland, Norway and Poland produce no cells at all.)

Two consequences for reading §3.7:

1. **A high per-market IC is often a property of the market.** China's one-line 1-month reversal
   rule already scores **+0.082** — nearly 7× the same rule in the US. Any model IC in China must be
   quoted *against that benchmark*, not against zero, or the SPEC's S1g threshold (IC ≥ 0.02) is a
   bar the market clears without a model.
2. **Outside the US, IC does not convert into list value.** The same benchmarks that earn
   **+0.52% to +1.90%** per entry under the production rule in the US earn **negative** per-entry
   excess in almost every non-US market — including the markets with the *highest* benchmark IC. The
   IC↔economics decoupling that US_V2_REPORT §F6 found on eight US configurations is, on this
   evidence, stronger abroad.

**(b) The survivor-only panels' absolute return level is not trustworthy [V3].** Mean 21-session
return of the floored eligible universe against the market's own headline index, same dates
(annualised at 252/21):

| market | universe | index | gap / tranche | market | universe | index | gap / tranche |
|---|---|---|---|---|---|---|---|
| Korea | **+19.1%/yr** | +9.0%/yr | **+0.75pp** | Japan | +11.9% | +14.1% | −0.17pp |
| Hong Kong | **+8.7%** | +2.0% | **+0.53pp** | Netherlands | +7.5% | +10.8% | −0.25pp |
| India | +19.7% | +14.8% | +0.35pp | France | +4.9% | +9.2% | −0.34pp |
| China | +12.0% | +7.5% | +0.35pp | US (deep panel) | +12.8% | +17.7% | −0.35pp |
| Poland | +9.9% | +6.0% | +0.30pp | **Norway** | +7.6% | +12.2% | **−0.36pp** |
| Canada | +14.7% | +11.5% | +0.24pp | **Germany** | +6.4% | +13.5% | **−0.54pp** |

The gap bundles three things — survivorship, the equal-weight/small-cap tilt, and the index's
dividend convention — so it is a **disclosure, not a survivorship estimate**. But it does two useful
jobs. First, it shows that in Korea and Hong Kong the survivor-only equal-weight universe more than
doubles (Korea 2.05×) or quadruples (Hong Kong 4.22×) the local index: no absolute-return or
"beats the local index" statement from these panels can be trusted. Second, the two markets sitting
at the bottom of the table are exactly the two whose index this lane classified as **total return**
(Germany −0.54pp, Norway −0.36pp), which corroborates F-V3-03 — though France is also negative on a
genuine price index, so the corroboration is supporting evidence, not proof.

Neither anchor touches S1g or S2g, which are computed on the within-market EW-demeaned label. They
govern how the resulting numbers may be *described*.

### 3.7 V3-5 Global replication — PASS, exact (tolerance ±0.001 IC / ±0.10pp excess)

Champion `G_pooled`, pooled OOS **2019-01 → 2025-08**, weekly cohorts only (`daily == 0`), production
floor (non-US: USD 5M/day and close ≥ USD 1; US: USD 10M/$5), per-`(market, date)` Spearman IC on
cells with **more than 30** eligible names, production rule = top-10 by `pred / max(ATR14, 0.01)`, one
name per sector, month-block bootstrap CI (400 draws, seed 7). **[V3b]** re-implemented from SPEC §4.2
and from the written definitions in `code/wf_global.py`; the developer's module was not imported.
`validation/v3_global_part2.json`; comparison against `results/walkforward_global.json`.

The seven markets named in the brief, plus the pooled figure (**[V3b]** left, **[dev]** right — they
are identical, so one column is shown with the difference beside it):

| market | IC [V3b] | ΔIC vs dev | 95% CI [V3b] | top-10 excess/entry [V3b] | Δexcess | 95% CI [V3b] | names/date | Δnames | acc IC | Δ | acc excess | Δ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| China | +0.0941 | 0.0 | [+0.0675, +0.1146] | +0.21% | 0.00pp | [−0.77, +1.08]% | 2,236 | 0 | +0.1097 | 0.0 | +0.64% | 0.00 |
| Japan | +0.0431 | 0.0 | [+0.0196, +0.0711] | +0.63% | 0.00pp | [+0.09, +1.15]% | 503 | 0 | +0.0534 | 0.0 | +0.54% | 0.00 |
| Germany | +0.0417 | 0.0 | [+0.0136, +0.0711] | +0.58% | 0.00pp | [+0.07, +1.11]% | 78 | 0 | +0.0546 | 0.0 | +0.43% | 0.00 |
| UK | +0.0354 | 0.0 | [+0.0071, +0.0648] | +0.48% | 0.00pp | [−0.04, +0.99]% | 118 | 0 | +0.0160 | 0.0 | +0.52% | 0.00 |
| India | +0.0374 | 0.0 | [+0.0136, +0.0607] | +1.10% | 0.00pp | [+0.54, +1.68]% | 185 | 0 | +0.0732 | 0.0 | +1.75% | 0.00 |
| Hong Kong | +0.0315 | 0.0 | [+0.0032, +0.0581] | +0.82% | 0.00pp | [+0.14, +1.53]% | 156 | 0 | +0.0749 | 0.0 | +0.69% | 0.00 |
| Korea | +0.0675 | 0.0 | [+0.0468, +0.0908] | +1.05% | 0.00pp | [+0.27, +1.76]% | 193 | 0 | +0.0231 | 0.0 | −0.83% | 0.00 |
| **pooled non-US** | **+0.047198** | **0.0** | [+0.030276, +0.062783] | +0.354% (mean of the 17 lists) | 0.00pp | — | 4,899 market-dates | 0 | — | — | — | — |

Across **all 18 markets that carry a walk-forward number**, and across IC, both IC CI bounds,
names/date, row counts, top-10 excess, both excess CI bounds, and the acceptance IC and excess:

> **max \|ΔIC\| = 0.000e+00 · max \|Δexcess\| = 0.000e+00 pp · max \|ΔCI bound\| = 5.7e−07 pp ·
> max \|Δrows\| = 0 · max \|Δnames/date\| = 0.**

Every headline number in `results/global/GLOBAL_REPORT.md` §3 and §4 therefore reproduces bit-for-bit
from the saved predictions and the dataset. The only residual differences are ≤ 6e−07 pp on bootstrap
CI *bounds*, from float32-vs-float64 accumulation inside the draw means — four orders of magnitude
inside the ±0.001 / ±0.10pp tolerance, and they move no gate.

**Differences requiring explanation: none.** Three implementation details had to match exactly and
were verified rather than assumed: (i) the IC cell floor is `n > 30`, i.e. ≥ 31 names, computed on the
full floored OOS frame, not on the selection; (ii) `pick()` sorts with pandas' multi-column lexsort,
which is stable, so ties in `ra` break by the loader's `(market, fdate, symbol)` order — this lane
sorts identically before selecting; (iii) the **acceptance** fold is scored *without* the `daily == 0`
filter (the OOS fold applies it), so the acceptance window is ~240 overlapping daily cohorts per
market, not ~50 weekly ones. Point (iii) matters for how the acceptance column may be read: with a
21-session horizon, 240 daily cohorts are roughly **11–12 independent tranches**, so `S5g` is a very
low-power test and should not be described as confirmation.

**Champion rule re-derived independently [V3b]** (`validation/v3_champion_rule.json`). Applying SPEC
§4.2's rule — highest pooled non-US IC with CI > 0, ties within 0.005 broken in the parsimony order
`G_ridge_pooled → G_transfer_US → G_pooled → G_pooled_exUS → G_pooled_hl4 → G_pooled_mkcat`:

| config | non-US IC | CI | eligible |
|---|---|---|---|
| G_ridge_pooled | +0.0229 | [+0.0110, +0.0336] | yes |
| G_transfer_US | +0.0239 | [+0.0089, +0.0402] | yes |
| **G_pooled** | **+0.0472** | [+0.0303, +0.0628] | yes — **highest** |
| G_pooled_exUS | +0.0395 | [+0.0199, +0.0592] | yes |
| G_pooled_hl4 | +0.0451 | [+0.0285, +0.0605] | yes (tie, Δ 0.0021) |
| G_pooled_mkcat | +0.0471 | [+0.0305, +0.0635] | yes (tie, Δ 0.0001) |

Ties within 0.005 = {`G_pooled`, `G_pooled_hl4`, `G_pooled_mkcat`}; parsimony order selects
**`G_pooled`** — matching `results/global/champion.json`. All six candidates have a CI above zero, so
the "no champion" branch was never in play.

**Per-market override test re-derived [V3b]**, paired on the identical `(market, date)` cells from the
two prediction files, month-block bootstrap on the paired difference:

| challenger | market | paired cells | champion IC | per-market IC | ΔIC | 95% CI | ≥ 0.01? | CI > 0? | replaces? |
|---|---|---|---|---|---|---|---|---|---|
| G_pm_China | China | 323 | +0.0941 | +0.1045 | **+0.0104** | [−0.0032, +0.0253] | **yes** | **no** | no |
| G_pm_Taiwan | Taiwan | 323 | +0.0281 | +0.0328 | +0.0047 | [−0.0169, +0.0250] | no | no | no |
| G_pm_Hong_Kong | Hong Kong | 327 | +0.0315 | +0.0354 | +0.0040 | [−0.0235, +0.0294] | no | no | no |
| G_pm_India | India | 330 | +0.0374 | +0.0358 | −0.0016 | [−0.0274, +0.0198] | no | no | no |
| G_pm_Japan | Japan | 325 | +0.0431 | +0.0193 | −0.0239 | [−0.0468, −0.0025] | no | no | no |
| G_pm_Canada | Canada | 334 | +0.0510 | +0.0165 | −0.0345 | [−0.0646, −0.0040] | no | no | no |
| G_pm_Korea | Korea | 327 | +0.0675 | +0.0270 | −0.0405 | [−0.0607, −0.0183] | no | no | no |

Same verdict as the developer: **no per-market override**. China is the one marginal case — its
magnitude leg passes by 0.0004 — so this lane checked it at five bootstrap seeds: the CI lower bound
is −0.0032 / −0.0066 / −0.0064 / −0.0046 / −0.0067, i.e. **negative at every seed**, and the
per-market fit is better on only 55.4% of dates. The "no override" decision is stable, not a
seed artefact. (Two per-market fits are *significantly worse* than the pooled model on their own
market — Japan and Korea — which is itself evidence that pooling across markets is doing real work.)

**Rule-application check.** `pick_champion_global.py` implements the rule as SPEC §4.2 writes it, with
one silent behaviour worth recording: it copies statuses only for markets present in
`wf[champ]["gates"]`, which is populated only for markets that produced ≥ 5 IC cells. Denmark,
Finland, Norway and Poland therefore appear in **neither** `champion.json` nor `GLOBAL_REPORT.md` §3/§5
— they are absent, not rated. See §3.10 and F-V3-02.

---

### 3.8 V3-5b — why S2g fails where S1g passes (the decomposition asked for)

`G_pooled` clears S1g in 14 of 18 markets but clears S2g in only **3** (Hong Kong, India, Korea). This
section separates the two candidate explanations: *the production selection rule destroys the signal*
versus *there is no excess in the top decile to begin with*. All figures **[V3b]**, same window and
floor as §3.7, from `validation/v3_global_part2.json`.

**(a) A 2×2 over the selection rule.** Same predictions, same pond, four lists:
A = top-10 by `pred/ATR`, one per sector (**the production rule, what S2g scores**);
B = top-10 by `pred`, one per sector; C = top-10 by `pred/ATR`, unconstrained;
D = top-10 by `pred`, unconstrained. E = top-10 by `rank(pred)/ATR`, one per sector — the rank-scaled
counterfactual that reproduced Lane U's US mechanism in §2.2.

Mean excess per entry, %; `S2g` = passes (≥ +0.8% and CI > 0) under that rule:

| market | IC | A (production) | B pred+sector | C ra only | D raw score | E rank-scaled | S2g A/B/C/D | D − A |
|---|---|---|---|---|---|---|---|---|
| China | +0.0941 | +0.21 | +0.32 | +0.29 | +0.30 | −0.43 | 0/0/0/0 | +0.09 |
| France | +0.0769 | +0.65 | +0.76 | +0.74 | **+0.89** | +0.41 | 0/0/0/**1** | +0.23 |
| Korea | +0.0675 | **+1.05** | +1.40 | +1.48 | **+2.42** | −0.09 | **1**/1/1/**1** | +1.37 |
| Switzerland | +0.0643 | +0.18 | +0.21 | +0.61 | +0.71 | +0.04 | 0/0/0/0 | +0.53 |
| Italy | +0.0599 | +0.14 | +0.11 | +0.41 | +0.56 | −0.10 | 0/0/0/0 | +0.43 |
| Canada | +0.0510 | +0.65 | +0.68 | +1.02 | **+1.38** | −0.27 | 0/0/1/**1** | +0.73 |
| Japan | +0.0431 | +0.63 | +1.28 | +0.57 | **+1.49** | +0.08 | 0/1/0/**1** | +0.86 |
| Germany | +0.0417 | +0.58 | +0.76 | +0.98 | **+1.12** | +0.04 | 0/0/1/**1** | +0.54 |
| India | +0.0374 | **+1.10** | +1.23 | +1.26 | **+1.71** | −0.15 | **1**/1/1/**1** | +0.61 |
| Netherlands | +0.0355 | −0.26 | −0.26 | +0.07 | +0.14 | −0.14 | 0/0/0/0 | +0.41 |
| UK | +0.0354 | +0.48 | +0.23 | +0.62 | +0.61 | +0.28 | 0/0/0/0 | +0.13 |
| Hong Kong | +0.0315 | **+0.82** | +0.87 | +0.98 | +1.05 | +0.41 | **1**/1/0/0 | +0.23 |
| US | +0.0295 | +0.54 | +1.81 | +0.64 | **+1.81** | −0.57 | 0/1/0/**1** | +1.27 |
| Taiwan | +0.0281 | −0.34 | +0.25 | +0.31 | **+0.82** | −0.91 | 0/0/0/**1** | +1.16 |
| Australia | +0.0245 | +0.07 | +0.03 | +0.33 | +0.40 | −0.11 | 0/0/0/0 | +0.32 |
| Sweden | +0.0208 | +0.06 | +0.06 | +0.17 | +0.25 | +0.03 | 0/0/0/0 | +0.19 |
| Spain | +0.0133 | −0.04 | −0.04 | +0.49 | +0.51 | −0.10 | 0/0/0/0 | +0.56 |
| Singapore | +0.0061 | +0.04 | +0.16 | +0.25 | +0.25 | +0.02 | 0/0/0/0 | +0.21 |

**D beats A in 18 of 18 markets**, by a median of **+0.48pp** and up to +1.37pp (Korea). Counting S2g passes:
**A → 3 markets** (exactly the developer's COVERED set, an independent confirmation of the gate
arithmetic); **D → 8 markets** (France, Korea, Canada, Japan, Germany, India, US, Taiwan; CI lower
bounds +0.46, +1.18, +0.44, +0.67, +0.44, +0.91, +0.05, +0.16). Simply ranking by the raw score would
more than double the COVERED count *and* would cover the US, which the production rule leaves
SIGNAL-ONLY.

Both constraints cost, and the 2×2 separates them (differences in pp per entry, over the 18 markets):

| step removed | comparison | median | mean | largest | markets improved |
|---|---|---|---|---|---|
| the ÷ATR division | D − C (both unconstrained) | +0.12 | +0.29 | **+1.17 (US)**, +0.94 Korea, +0.92 Japan | 16 / 18 |
| the ÷ATR division | B − A (both one-per-sector) | +0.08 | +0.18 | **+1.27 (US)** | 14 / 18 |
| the one-per-sector cap | D − B (both raw score) | **+0.38** | +0.37 | +1.02 (Korea) | 17 / 18 |
| the one-per-sector cap | C − A (both ÷ATR) | +0.23 | +0.26 | +0.65 (Taiwan) | 17 / 18 |

So the honest ordering is: **on the median the one-per-sector cap is the more expensive constraint
(+0.38pp vs +0.12pp), while the ÷ATR division owns the tail** — it is what costs the US 1.17pp, Korea
0.94pp and Japan 0.92pp, the three largest single losses in the table. The two do not add (mean
D − A = +0.55pp against +0.29 + +0.37 = +0.65pp), so there is a mild negative interaction: once the
list has been pushed down the score ranking by ÷ATR, the sector cap has less left to destroy.

E — the rank-scaled counterfactual — is catastrophic everywhere (median −0.03%, China −0.43%, US
−0.57%), which confirms §2.2's mechanism as a *property of the rule*, not of any particular model.

**(b) What the ÷ATR step actually does.** Across the whole cross-section the two orderings look almost
identical — mean within-`(market, date)` Spearman between `ra` and `pred` is **0.97–0.985** in every
market — but the top of the book is reshuffled completely, which is all the production rule sees:

| market | overlap A ∩ D (of 10) | mean score-percentile of A's picks | of D's picks | A's picks in the top score decile | mean ATR-percentile of A's picks | of D's picks | A's ATR ÷ market median | A's share in the market's lowest-ATR sector tercile ÷ base rate |
|---|---|---|---|---|---|---|---|---|
| China | 0.25 | 0.957 | 0.998 | 87.5% | 0.285 | 0.589 | 0.77× | **4.97×** |
| US | 0.21 | 0.961 | 0.997 | 91.2% | 0.388 | 0.851 | 0.72× | 1.19× |
| Japan | 0.34 | 0.938 | 0.991 | 80.6% | 0.439 | 0.735 | 0.92× | 1.25× |
| Korea | 0.39 | 0.827 | 0.975 | 53.8% | 0.430 | 0.675 | 0.89× | **2.78×** |
| India | 0.43 | 0.889 | 0.975 | 61.2% | 0.525 | 0.698 | 1.04× | 1.01× |
| Germany | 0.52 | 0.799 | 0.942 | 46.2% | 0.416 | 0.577 | 0.82× | **2.02×** |
| UK | 0.51 | 0.875 | 0.962 | 57.1% | 0.470 | 0.601 | 0.93× | 1.21× |
| Hong Kong | 0.48 | 0.902 | 0.970 | 63.3% | 0.448 | 0.627 | 0.91× | 1.35× |

So the production list overlaps the raw-score list on only **2–5 of 10 names**, sits materially lower
in the score ranking, and carries roughly **half the ATR percentile** of the raw-score list. In China
it lands in the market's three lowest-ATR sectors at **5.0× the base rate**. The rule does not merely
risk-adjust; it trades score rank for low volatility. This is the same mechanism §2.2 identified in
the US, weaker per unit of rank (the champion's scores are not rank-scaled, ρ ≈ 0.98) but just as
destructive at the top of the book.

**(c) Is there top-decile excess at all?** Per-`(market, date)` deciles of `pred` (markets with ≥ 40
eligible names on the date), mean 21-session excess per decile, pooled:

| market | D1 (worst) | D10 (best) | D10 − D1 | D10 95% CI | **top-side capture** = D10 ÷ (D10 − D1) |
|---|---|---|---|---|---|
| China | −2.26% | +0.67% | **+2.93pp** | [+0.14, +1.28] | **0.23** |
| Australia | −1.05% | +0.36% | +1.41pp | — | 0.26 |
| France | −1.65% | +0.88% | +2.53pp | — | 0.35 |
| US | −0.70% | +0.59% | +1.29pp | [+0.00, +1.35] | 0.46 |
| UK | −0.61% | +0.56% | +1.17pp | [−0.03, +1.31] | 0.48 |
| Japan | −0.69% | +0.70% | +1.38pp | [+0.27, +1.18] | 0.50 |
| Italy | −0.26% | +0.28% | +0.54pp | — | 0.52 |
| Canada | −1.11% | +1.33% | +2.44pp | — | 0.54 |
| Switzerland | −0.68% | +0.83% | +1.51pp | — | 0.55 |
| Korea | −1.42% | +1.84% | +3.26pp | [+1.14, +3.12] | 0.56 |
| Hong Kong | −0.57% | +0.81% | +1.39pp | [−0.05, +1.83] | 0.59 |
| India | −0.44% | +1.11% | +1.56pp | [+0.67, +1.97] | 0.71 |
| Germany | −0.32% | +1.23% | +1.55pp | [+0.53, +2.06] | 0.79 |
| Taiwan | +0.14% | +0.72% | +0.58pp | — | 1.24 |
| Sweden | −0.07% | −0.51% | −0.44pp | — | n/a (negative) |

(Netherlands, Spain and Singapore have too few names per date for deciles — **Not measurable**.)

**Verdict.** The two explanations are both true, in different markets, and they are separable:

1. **In 8 markets the selection rule is the binding constraint.** France, Korea, Canada, Japan,
   Germany, India, US and Taiwan all have a healthy top decile (D10 +0.59% to +1.84%, capture 0.46–1.24)
   and all pass S2g under rule D. Their S2g failures under rule A are caused by the rule, not by the
   signal. The cost is the ÷ATR step first and the one-per-sector cap second.
2. **In China it is genuine.** China has the highest IC (+0.0941) *and* the widest decile spread
   (+2.93pp) *and* the lowest top-side capture (**0.23**): 77% of the spread is the bottom decile at
   −2.26%. No selection rule recovers what is not there — D beats A by only +0.09pp, the smallest gap
   of any market. China's IC is an **avoidance** signal, and reading it as a candidate-list signal is a
   category error. Australia (0.26) and France (0.35) are milder versions of the same shape.
3. **A third, independent caution for China (and for Korea, Hong Kong, UK, US).** A pure
   *low-volatility* sort — rank by −ATR14, nothing else — scores **IC +0.0805 in China**, i.e. **86% of
   the champion's China IC**, and +0.056 Korea, +0.028 UK, +0.024 HK, +0.023 US. With Lane V3's
   benchmark ladder putting 1-month reversal at +0.082 in China, the champion's headline +0.094 is only
   0.012 above a one-line rule. This strengthens F-V3-12 rather than adding a new finding.

The actionable consequence is F-V3-15: the production rule is pre-registered, so it cannot be swapped
after the fact — but the *next* increment should pre-register the raw-score rule (or an explicitly
calibrated risk adjustment) as the production selection rule, because on this evidence the ÷ATR step
costs between 0.1pp and 1.4pp per entry in every one of 18 markets.

---

### 3.9 V3-9b — the Europe bloc as it would actually be published

`code/score_global.py` publishes a **pooled Europe list** (the 11 continental markets, one per sector,
≤ 3 per country, top 10) whenever ≥ 60 European names pass the production floor **and** the markets
that passed S1g hold more than half of them. That rule is not in SPEC §4.2, and the difference is not
a detail: SPEC's per-market COVERED test is `S1g ∧ S2g ∧ ≥ 60 names`, and the bloc rule **drops S2g
altogether**. **[V3b]** measured what the rule would have published, 2019-01 → 2025-08
(`validation/v3b_europe.json`; the reference grid is France's 342 formation dates, and each market
contributes its own latest formation date within the preceding 7 days — the same as-of convention the
production scorer uses, which a naive same-date pool would understate):

| variant | dates published | median eligible pool | names in list | excess/entry | 95% CI | passes S2g? |
|---|---|---|---|---|---|---|
| **as published** (`score_global.py`) | **340 of 342** | 408 | 9.8 | **+0.26%** | **[−0.36, +0.87]** | **no** |
| one-per-sector with backfill to 10 (the defect in F-V3-05e fixed) | 340 | 408 | 10.0 | +0.31% | [−0.28, +0.92] | no |
| bloc restricted to the four S1g markets (DE, FR, IT, CH) | 342 | 245 | 9.9 | +0.72% | [+0.21, +1.25] | no (bar is +0.80%) |

Three separate problems, in order of severity:

1. **The bloc publishes a list whose own economics fail S2g, and whose CI includes zero.** Not one of
   the eleven constituent markets passes S2g individually (`n_markets_in_bloc_passing_S2g = 0`), and
   the pooled list does not either. The bloc rule reaches COVERED anyway because it never tests S2g.
   **F-V3-14 (High).**
2. **43% of the published names come from markets that were never cleared.** **16.3%** come from
   Denmark, Finland, Norway and Poland — markets for which *no IC exists at any date* (§3.10) — and
   **26.5%** from Netherlands, Spain and Sweden, which the developer's own gates rate **NOT FIT**.
   Country frequency over the 340 published lists: France 297, Switzerland 287, Germany 271, **Spain
   248**, Italy 208, **Netherlands 203**, **Norway 195**, **Sweden 158**, **Finland 120**, **Denmark
   91**, **Poland 58** (bold = NOT FIT or unrated). The `≤ 3 per country` cap, intended as
   diversification, is exactly what forces the list down into the unrated markets — a three-name cap on
   four rated countries cannot fill ten slots.
3. **And the bloc list is not even reliably positive through time.** By year: +1.06%, +1.68%, −0.54%,
   −0.74%, −0.36%, +0.67%, −0.07% — **positive in 3 of 7 years**, negative in the four most recent
   full years except 2024. The whole +0.26% mean rests on 2019–2020.
4. **The short-list defect is real but mild** — this lane corrects Lane V3's earlier §3.4 estimate.
   Under production as-of semantics the list has 10 names on 296 of 340 dates (9 on 36, 8 on 8), mean
   **9.85**, short on 12.9% of dates — not the 5.6%-of-dates/3-name worst case simulated with
   score-agnostic scores on the thinner same-date pool. F-V3-05e stays **Low**, number corrected.

**This is not hypothetical — it has already fired once.** `code/score_global.py --refit` ran at
09:13–09:21 SGT on 2026-09-17, while this lane was working, and wrote a live Europe list to
`results/global/picks_latest.json` and `picks_log.jsonl`: status **COVERED**, 456 eligible names,
as-of 2026-09-15, ten picks with the country split **Switzerland 3, Spain 2, Germany 1, Italy 1,
Netherlands 1, Norway 1, Sweden 1** — i.e. **5 of the 10 names come from markets the developer's own
gates rate NOT FIT (Spain 2, Netherlands 1, Sweden 1) or that have no measured IC at all (Norway 1)**,
against 5 from S1g markets and none from France. The same run published Hong Kong, India and Korea.
Every row carries the `SHADOW —` prefix that `score_global.py` writes into its thesis string, which is
the mitigant that keeps this a High and not a Critical; but the bloc is live and its composition
matches the back-test's worst feature exactly.

The cleanest remedy is also the one the evidence supports: restrict the bloc to markets that passed
S1g (raising the list to +0.72% [+0.21, +1.25]) and publish it as **SIGNAL-ONLY**, not COVERED, until
a bloc-level S2g is defined in the SPEC and passed. Note that this lane is *not* proposing the
restriction as a post-hoc rule swap on this run — it is the measurement that shows the published rule
is the wrong one, and the replacement belongs in the SPEC before the next run.

---

### 3.10 V3-10b — gates re-derived, and the four markets that receive no verdict

**[V3b]** recomputed `S1g`, `S2g`, `S5g` and the status ladder for all 18 measurable markets from this
lane's own numbers, twice: once with the logic in `code/wf_global.py:gates()` and once with the literal
SPEC §4.2 wording (`validation/v3b_gates_bloc.json`).

- **Under the code's logic, all 18 statuses, and all 54 gate flags, match `results/global/champion.json`
  exactly** (`gates_match_developer = true`). COVERED = Hong Kong, India, Korea; SIGNAL-ONLY =
  Australia, Canada, China, France, Germany, Italy, Japan, Switzerland, Taiwan, UK, US; NOT FIT =
  Netherlands, Singapore, Spain, Sweden.
- **Under the literal SPEC wording, three S5g flags flip** — Taiwan and Spain from 0 to 1, Netherlands
  from 1 to 0 — because the code tests `acceptance excess > 0` while SPEC §4.2 says "acceptance **same
  sign**". For a market whose OOS excess is negative the code's S5g can never be true (Taiwan: OOS
  −0.34%, acceptance −2.41% — the same sign, so SPEC says pass) and for one whose OOS excess is
  negative and acceptance positive it is trivially true (Netherlands: −0.26% → +1.07%, opposite signs,
  so SPEC says fail). **No status changes**, because S5g does not enter the ladder. Medium, wording
  only — recorded under F-V3-16.
- **S1g's year leg** is coded `ic_years_pos >= min(5, n_years)` against SPEC's ">= 5/7 years". It is
  *weaker* than SPEC for a market with fewer than 7 OOS years. Only Singapore (3 years, 1 positive) and
  Spain (6 years, 3 positive) are affected and both fail anyway, so nothing turns on it today — but a
  future short-history market could be promoted on 3/3.
- **Denmark, Finland, Norway and Poland receive no status at all.** They have **0 IC-usable dates**
  (median 21 / 15 / 19 / 10 eligible names against a 31-name floor), so `evaluate()` skips them,
  `gates()` never sees them, and they are absent from `champion.json`, from GLOBAL_REPORT §3, and from
  the §5 coverage verdict — not listed as NOT FIT, simply missing. SPEC §4.2 promises "every market
  gets one of the three". This lane reports them as **NOT MEASURABLE (insufficient breadth)**:

| market | OOS dates | median eligible names | IC-usable dates | in `champion.json`? | still feeds the Europe bloc? |
|---|---|---|---|---|---|
| Denmark | 333 | 21 | **0 (0%)** | no | **yes** |
| Finland | 335 | 15 | **0 (0%)** | no | **yes** |
| Norway | 335 | 19 | **0 (0%)** | no | **yes** |
| Poland | 334 | 10 | **0 (0%)** | no | **yes** |

The last column is the part that matters: being unrated does not keep a market's names out of the
published Europe list (§3.9). F-V3-02 is therefore **not** a reporting-only finding, as Lane V3's
earlier wording implied — it has a live consequence, which F-V3-14 carries.


---

## 4. Findings

Owner of every finding: **the developer (M-022 lane)**. "Closure evidence" is what this lane needs to
see before the finding is marked closed.

| id | sev | finding | due | closure evidence |
|---|---|---|---|---|
| **F-V3-01** | **High** | **Neither** pre-registered survivorship estimator can measure survivorship. V-S1(b)'s reference view is 98.87% survivor rows (107 of 2,686 pond names ever leave the panel; 1.13% of rows) and returns +0.10pp [−0.14, +0.32]; V-S1(a) would differ from the same panel by only **0.75% of rows** (144 names). The panel's own dying-name cohort implies a haircut of order **1–2.6pp per entry** at a realistic delisting exposure — larger than the whole S2g bar. The ≈ 0 figure must **not** be published as a haircut. | before any non-US list leaves SHADOW | one of: (a) a delisting-complete US reference universe (the deep panel records 211 disappearances in 3,250 names over ten years, far below the US base rate) scored on the same folds, with the gap published as the band; or (b) an explicit, documented, conservative haircut assumption carried on the model card, with the non-US per-entry excess figures marked **unhaircut** and barred from supporting a COVERED rating. Running V-S1(a) as written does **not** close this. |
| **F-V3-02** | **High** | Four markets (Denmark, Finland, Norway, Poland) have **no IC-usable dates** at the production floor and two more (Singapore 3%, Spain 27%) are nearly as thin; nine of eleven continental-European markets can never satisfy the ≥ 60-names condition. **Confirmed on the completed run [V3b]:** they receive *no status at all* — absent from `results/global/champion.json`, from GLOBAL_REPORT §3 and from the §5 coverage verdict — because `gates()` only iterates markets that produced ≥ 5 IC cells, against SPEC §4.2's "every market gets one of the three". And being unrated does **not** keep them out of production: 16.0% of the Europe list's names come from these four markets (§3.9). | with the global report | those markets reported as **Not measurable (insufficient breadth)** with the dates/names table, in the report, the model card and `results/global/*`; `gates()` amended to emit an explicit NOT-MEASURABLE status for every market in the dataset; and their names excluded from the Europe bloc until an IC exists (see F-V3-14) |
| **F-V3-12** | **High** | The global status ladder never asks the model to beat a benchmark. S1g passes on `IC ≥ 0.02` with a CI above zero, but **[V3]** the free 1-month-reversal rule alone scores **+0.082** in China, and 12-1 momentum scores +0.053 in Germany and +0.045 in France — so a market can be labelled "SIGNAL-ONLY" on an IC that a one-line rule already exceeds. This is v1's finding V-04 repeating in the global design. | with the global report | every per-market IC and top-10 excess quoted **paired against the best of that market's own pre-registered benchmarks** (the ladder is already run by `code/wf_global.py`), and the status ladder amended so SIGNAL-ONLY requires a positive paired difference vs the best benchmark |
| **F-V3-14** | **High** | **The Europe bloc publishes a list that fails the SPEC's own economic gate.** `code/score_global.py` grants Europe COVERED on "≥ 60 eligible names AND the S1g markets hold a majority" — a rule that is not in SPEC §4.2 and that never tests S2g. **[V3b]** back-tested under production as-of semantics over 2019-01 → 2025-08, the rule fires on **340 of 342** dates and the list it publishes earns **+0.26%/entry, CI [−0.36, +0.87]** — below the +0.8% S2g bar with a CI spanning zero. **No constituent market passes S2g** (`n_markets_in_bloc_passing_S2g = 0`), and **43% of the published names** come from markets rated NOT FIT (26.5%: Netherlands, Spain, Sweden) or with no measurable IC at all (16.3%: Denmark, Finland, Norway, Poland). The list is positive in only **3 of 7 years**. Restricting the bloc to the four S1g markets gives +0.72% [+0.21, +1.25] — better, still under the bar. | before the Europe bloc leaves SHADOW | the Europe bloc demoted to **SIGNAL-ONLY** (no picks) until (a) a bloc-level S2g is written into the SPEC and passed on an independent window, and (b) names from markets without a measured IC are excluded from the pool; the coverage condition moved out of code and into the SPEC |
| **F-V3-15** | **High** | **The pre-registered production selection rule destroys most of the model's measurable edge, in every market.** **[V3b]** same predictions, same pond: top-10 by raw score beats top-10 by score/ATR-one-per-sector in **18 of 18 markets**, by a median +0.47pp and up to +1.37pp (Korea) / +1.27pp (US) per entry. Under the raw-score rule **8 markets** would pass S2g instead of 3 — including the US, currently SIGNAL-ONLY. On the median the one-per-sector cap is the more expensive constraint (+0.38pp against +0.12pp for the ÷ATR step) but the ÷ATR step owns the tail (US +1.17pp, Korea +0.94pp, Japan +0.92pp); the production list overlaps the raw-score list on only **2–5 of 10 names**, sits at roughly half its ATR percentile, and in China lands in the three lowest-ATR sectors at **5.0×** the base rate. This is §2.2's US mechanism generalised: the rule trades score rank for low volatility. | next programme increment (the rule is pre-registered and must **not** be swapped post-hoc on this run) | the raw-score rule, or an explicitly calibrated risk adjustment fitted on training folds only, **pre-registered** for the next increment and run on the same folds; the current COVERED set left unchanged for this run and the rule's measured cost disclosed on the card |
| **F-V3-16** | Medium | **S5g is coded differently from the SPEC.** `wf_global.gates()` tests `acceptance excess > 0`; SPEC §4.2 says "acceptance **same sign**". **[V3b]** three markets flip under the literal wording — Taiwan (OOS −0.34%, acceptance −2.41%: same sign, SPEC = pass, code = fail), Spain (same direction), Netherlands (−0.26% → +1.07%: opposite signs, SPEC = fail, code = pass). No status changes because S5g does not enter the ladder. Separately `S1g`'s year leg is coded `ic_years_pos >= min(5, n_years)`, which is *weaker* than SPEC's "≥ 5/7" for a short-history market (immaterial today: only Singapore and Spain qualify and both fail anyway). Also: the acceptance window is scored **without** the `daily == 0` filter, so its ~240 cohorts are ~11–12 independent 21-session tranches — far too few to describe as confirmation. | next report | S5g and the S1g year leg reworded in the SPEC or recoded to match it; the acceptance column labelled with its effective sample size |
| **F-V3-17** | Medium | **China's headline IC is an avoidance signal, and is nearly free.** **[V3b]** China has the highest per-market IC (+0.0941) and the widest decile spread (+2.93pp) but the **lowest top-side capture**: D10 = +0.67% against D1 = −2.26%, so 77% of the spread is the bottom decile (capture **0.23** vs 0.46–0.79 elsewhere). No selection rule recovers it — raw-score selection beats the production rule by only +0.09pp there, the smallest gap of any market. And a pure low-volatility sort (rank by −ATR14) scores **+0.0805 in China — 86% of the champion's IC**, with 1-month reversal at +0.082 (F-V3-12). Reading China's IC as candidate-list quality is a category error. | with the global report | China's IC reported with its decile profile and its top-side capture ratio beside it, and the market described as an **avoid-list** signal, not a candidate-list signal, wherever it appears |
| **F-V3-13** | Medium | Absolute-return statements from the non-US panels are not supportable: **[V3]** the survivor-only equal-weight eligible universe returns **+19.1%/yr vs the KOSPI's +9.0%** in Korea and **+8.7% vs +2.0%** in Hong Kong (2.05× and 4.22×). Survivorship, the equal-weight tilt and the index dividend convention are confounded, so the number is a disclosure, not an estimate. | with the global report | the universe-vs-index table published beside every non-US result, and every non-US claim restricted in writing to *relative ranking within the market* |
| **F-V3-03** | Medium | Index-benchmark conventions are mixed and undocumented: XETR:DAX is a **total-return** index while the panel's stock returns are price-only (OSL:OBX is probably the same). Any per-market `vs_index` figure is not like-for-like for those markets (≈ 0.2–0.25pp per tranche for Germany). Gates S1g/S2g are unaffected. | before any per-market "vs index" number is published | a table of index symbol → price/total-return per market, with price-index series substituted where a TR series is in use, or the `vs_index` column suppressed for the affected markets |
| **F-V3-04** | Medium | 12.7% of non-US OOS rows use the FX rate carried back before 2020-02-25. A ±20% shock flips **11.2% / 7.1%** of those rows' eligibility, concentrated in China (20.8%), Poland (24.1%), Taiwan (17.7%), Hong Kong (16.9%), Korea. Eligibility only — never a feature or label. | with the global report | either a pre-2020 FX history, or the per-market gates re-reported with pre-2020 rows excluded as a disclosed sensitivity |
| **F-V3-05** | Medium | SPEC §1 requires CSCV/PBO and deflated Sharpe "across every configuration in the ledger". v2 adds 7–9 configurations × 5 selection rules and recomputes **neither**. No v2 decision depends on it (nothing swapped), but the card's S4 numbers are now stale. | before the card is republished as v2 | PBO and deflated Sharpe recomputed over the combined v1 + v2 ledger and carried into `MODEL_CARD.json` |
| **F-V3-06** | Medium | The pre-registered ensemble challengers could not have shown value even if they had it: the whole −0.99pp / −1.15pp penalty is the score scale (a monotone rank transform of the *incumbent's own* predictions costs −1.17pp [−2.16, −0.26]). US_V2_REPORT §F2 says this, but "ensembling … destroys the production rule" invites the wrong reading; and the roadmap conclusion "improving IC is not the route" rests on a comparison the rule made uninterpretable. | next programme increment | a scale-normalised risk adjustment (e.g. rank-map the ensemble onto the incumbent's score distribution, or a rank-space blend with an ATR penalty calibrated on the training folds) **pre-registered** and run on the same folds; F2's wording tightened to "no usable expression *under the pre-registered rule*" |
| **F-V3-05e** | Low | `code/score_global.py` applies `drop_duplicates("sector")` to the whole European pool before the ≤ 3-per-country cap, with no backfill, so a sector leader blocked by the country cap cannot be replaced. **Measured on real scores under production as-of semantics [V3b]:** the list averages **9.8 of 10** names and the fix is worth **+0.05pp** of excess (+0.26% → +0.31%) — a real defect, mild in effect; Lane V3's earlier "short on 5.6% of dates, as few as 3 names" came from a thinner same-date pool with score-agnostic scores and is superseded. The coverage condition that lives only in code is **not** conservative — see F-V3-14. | before Europe leaves SHADOW | a fill loop that takes the next eligible name when the country cap blocks a sector leader, plus the coverage condition written into the SPEC |
| **F-V3-07** | Low | "CI below zero" statements are seed-fragile at the margin: `ens_5`'s Δ-excess CI upper bound is −0.08 at seed 7 and **+0.03** at seed 404. | next report | bootstrap draws raised (or a seed-sensitivity column added) wherever a CI bound is used as the decision |
| **F-V3-08** | Low | S3h's "6/10 years positive" leg counts a truncated 2016 (25 dates) and is carried by 2020 (+3.68%); ex-2020 the overlay is +0.11% and 2021–2025 it is −0.16%. The report's FAIL is right but reads as a near miss. | next report | the ex-2020 and 2021–2025 cuts shown beside the headline |
| **F-V3-09** | Low | US_V2_REPORT §F2's "ATR … varies ~10× across names" is loose: the measured within-date dispersion is p99/p50 3.27×, p99/p01 6.81×. | next report | the number corrected |
| **F-V3-10** | Low | The per-market session grid uses a **centred** rolling median of the daily name count, so the set of valid formation dates is chosen with future sessions. No return information leaks into a feature. | with the global report | documented in the dataset meta, or the filter made trailing |
| **F-V3-11** | Low | SPEC §4.1 calls `xgb_A_hl8` a *sensitivity*; the report lists it as a challenger in the swap table. Feature-count documentation is inconsistent (SPEC §0 "89", §4.2 "96", actual **94**). | next report | wording aligned in SPEC and the report |

Inherited and still open from v1 (re-confirmed by this lane, not re-opened): **V-04** — the champion's
production list earns **−0.25pp per entry [−1.81, +1.11]** against a plain 12-1 momentum rule, and no
v2 challenger changes it; **C6** — the EDGAR CIK→symbol map matches 0% of delisted names, which is the
same defect that makes the US panel effectively survivor-only (F-V3-01).

---

## 5. Ratings

### U1 — US ranked candidate list

> **FIT WITH CONDITIONS — unchanged from v1. The v2 programme produced no evidence that raises the
> rating and none that lowers it.**

**May be relied on for:** a ranked shortlist of US names as *one input* into a discretionary decision,
at a weekly cadence, on the floored pond, alongside (not instead of) a 12-1 momentum screen; and as a
measured ranking signal of pooled IC ≈ +0.024 (CI above zero, 9/10 years positive) whose per-entry
top-10 excess is +1.05% [+0.32, +1.94] before the survivorship caveat.

**Must not be used for:** an autopilot book (v1's Use B is **NOT FIT** and stands); a claim of beating
SPY — S3h fails, and the hedged overlay's higher mean comes with a worse Sharpe (0.68 vs 0.92) and a
worse drawdown (−34.7% vs −20.0%); a claim of beating a 12-1 momentum rule; any statement that the v2
challengers improved the model (0 of 7 passed); or any inference from `ens_5`'s higher IC — it has no
usable long-only expression under the pre-registered rule.

**Conditions:** (1) F-V3-05 — the card's S4 (PBO / deflated Sharpe) must be recomputed over the v1+v2
ledger before the card is republished as v2; (2) v1's C6 and V-04 disclosures remain on the card;
(3) every published list keeps the SHADOW prefix and the "one input, not a book" wording;
(4) **added by Lane V3b** — F-V3-15's measured cost of the production selection rule is disclosed on
the card. On the *global* dataset's US rows (2019→, USD 10M/$5 floor, `G_pooled`, a different model and
window from §2.1's `xgb_A` figure and not comparable to it), the production rule earns **+0.54%**
[−0.33, +1.37] per entry while top-10 by the raw score earns **+1.81%** [+0.05, +3.73] — and in the US
the **entire** gap is the ÷ATR step, since the one-per-sector cap costs essentially nothing there
(B = +1.808% [+0.29, +3.62] against D = +1.811%). That is §2.2's mechanism measured a second time, on a second model and a second
pond, and it is the single largest recoverable item this lane found in the whole v2 programme.

### U2 — non-US per-bloc SHADOW candidate lists

**Stated use being rated:** *a SHADOW candidate list per bloc, relative ranking only* — no absolute
return claim, no book, no cross-market allocation.

> **Overall: NOT FIT as a bloc-publishing system today.** Three markets — **India, Korea and Japan
> (ranking only)** — carry enough independently-verified evidence for **FIT WITH CONDITIONS**; five
> more are FIT WITH CONDITIONS for *ranking only, no published list*; **Hong Kong**, one of the three
> markets the developer rates COVERED, is **NOT FIT** because a free 12-1 momentum rule ranks better
> and picks better than the model there; and the **Europe bloc**, the one bloc that would publish a
> list without any market passing S2g, is **NOT FIT** (F-V3-14, High).

Basis for every row: **[V3b]** §3.7 (replication, exact), §3.8 (decomposition), §3.10 (gates), Lane
V3's benchmark ladder (§3.6a) and universe-vs-index table (§3.6b). "Best free benchmark" is the best
of that market's own pre-registered one-line rules (1-month reversal, 12-1 momentum, residual
momentum, ATR) on the same window, pond and selection rule — **an unpaired screen, not a test**; the
paired comparison F-V3-12 asks for has not been run, so a row that turns on a narrow margin says so.

| bloc / market | rating for the stated use | IC (CI) | top-10 excess (CI) | best free benchmark (IC / list) | acceptance (IC / excess) | why |
|---|---|---|---|---|---|---|
| **India** (dev: COVERED) | **FIT WITH CONDITIONS** | +0.0374 [+0.0136, +0.0607], 7/7 yrs | **+1.10%** [+0.54, +1.68] | mom121 +0.0239 / +0.44% | +0.0732 / +1.75% | clears S1g and S2g, beats the free ladder on **both** legs, positive in every OOS year, and the acceptance window agrees in sign and size. The strongest non-US case in the run. |
| **Korea** (dev: COVERED) | **FIT WITH CONDITIONS** | +0.0675 [+0.0468, +0.0908], 7/7 yrs | **+1.05%** [+0.27, +1.76] | rev1m +0.0247 / −0.57% | +0.0231 / **−0.83%** | largest margin over the ladder of any market (IC 2.7×, list +1.6pp). But the acceptance window's list is **negative**, and the survivor-universe/index gap is the second largest (2.05×). |
| **Japan** (dev: SIGNAL-ONLY) | **FIT WITH CONDITIONS — ranking only** | +0.0431 [+0.0196, +0.0711], 6/7 | +0.63% [+0.09, +1.15] | rev1m +0.0289 / +0.20% | +0.0534 / +0.54% | ranking value is clear and beats the ladder; the list misses S2g only because of the production rule (raw-score rule gives **+1.49%**, F-V3-15). Rank, do not publish a list. |
| **Canada** (SIGNAL-ONLY) | **FIT WITH CONDITIONS — ranking only** | +0.0510 [+0.0237, +0.0793], 7/7 | +0.65% [+0.19, +1.10] | mom121 +0.0117 / +0.11% | +0.0836 / −0.27% | IC 4.4× the best free rule, positive every year; list short of the bar under the production rule (+1.38% under raw score). |
| **France** (SIGNAL-ONLY) | **FIT WITH CONDITIONS — ranking only** | +0.0769 [+0.0507, +0.1043], 7/7 | +0.65% [+0.27, +1.09] | mom121 +0.0452 / +0.29% | +0.0558 / +0.83% | clear IC margin; ≥ 60-name condition is met but S2g is not; enters the Europe bloc, which is separately NOT FIT. |
| **Switzerland** (SIGNAL-ONLY) | **FIT WITH CONDITIONS — ranking only** | +0.0643 [+0.0354, +0.0960], 7/7 | +0.18% [−0.18, +0.54] | mom121 +0.0263 / −0.30% | −0.0290 / +0.14% | ranking is real; the list is economically flat and the market can **never** reach COVERED (52 names/date < 60). Acceptance IC is negative. |
| **Italy** (SIGNAL-ONLY) | **FIT WITH CONDITIONS — ranking only** | +0.0599 [+0.0232, +0.0979], 7/7 | +0.14% [−0.26, +0.49] | mom121 +0.0364 / −0.14% | +0.1296 / +1.53% | same shape as Switzerland, thinner margin over the ladder (+0.024) and only 40 names/date. |
| **UK** (SIGNAL-ONLY) | **FIT WITH CONDITIONS — ranking only** | +0.0354 [+0.0071, +0.0648], 6/7 | +0.48% [−0.04, +0.99] | resid_mom +0.0239 / +0.10% | +0.0160 / +0.52% | narrow margin over the ladder (+0.0115) and an IC CI lower bound of +0.007 — the weakest FIT-WITH-CONDITIONS row; revisit first if F-V3-12's paired test is run. |
| **Hong Kong** (dev: **COVERED**) | **NOT FIT** | +0.0315 [+0.0032, +0.0581], 6/7 | +0.82% [+0.14, +1.53] | **mom121 +0.0356 / +1.27%** | +0.0749 / +0.69% | a free 12-1 momentum rule **beats the model on both legs** — higher IC and a better list (+1.27% vs +0.82%). S2g clears by 0.02pp against a bar of 0.80. Largest survivor-universe/index gap of all markets (4.22×). The model adds nothing here that momentum does not. |
| **Germany** (SIGNAL-ONLY) | **NOT FIT** | +0.0417 [+0.0136, +0.0711], 5/7 | +0.58% [+0.07, +1.11] | **mom121 +0.0528 / +0.65%** | +0.0546 / +0.43% | free momentum beats it on both legs. Also the market whose `vs_index` column is biased by the total-return DAX (F-V3-03). |
| **China** (SIGNAL-ONLY) | **NOT FIT as a candidate list** (the ranking is usable as an **avoid-list** only) | +0.0941 [+0.0675, +0.1146], 7/7 | +0.21% [−0.77, +1.08] | rev1m +0.0822 / −0.28% | +0.1097 / +0.64% | highest IC in the run and the least usable: top-side capture **0.23**, 77% of the decile spread is D1; a pure low-vol sort reproduces **86%** of the IC and reversal alone reaches +0.082 (F-V3-17, F-V3-12). |
| **Taiwan** (SIGNAL-ONLY) | **NOT FIT** | +0.0281 [+0.0042, +0.0529], 6/7 | **−0.34%** [−1.08, +0.41] | rev1m +0.0276 / −0.58% | +0.0371 / **−2.41%** | IC statistically indistinguishable from 1-month reversal; the production list loses money in excess terms both OOS and in the acceptance window. |
| **Australia** (SIGNAL-ONLY) | **NOT FIT** | +0.0245 [+0.0023, +0.0516], 5/7 | +0.07% [−0.35, +0.45] | mom121 +0.0221 / −0.24% | −0.0076 / −0.36% | clears S1g by 0.0045 with a CI lower bound of +0.002 and ties the free ladder; list and acceptance both ≈ 0 or negative. |
| **Netherlands, Spain, Sweden, Singapore** (dev: NOT FIT) | **NOT FIT — concur** | +0.0355 / +0.0133 / +0.0208 / +0.0061, all CIs spanning zero | −0.26% / −0.04% / +0.06% / +0.04% | a free rule beats the model in all four | — | the developer's own gates and this lane's independent re-derivation agree. Netherlands/Spain/Singapore are additionally too thin for deciles — **Not measurable** at that level of detail. |
| **Denmark, Finland, Norway, Poland** | **NOT FIT — NOT MEASURABLE** | **no IC exists at any date** (0 of ~334 dates clear the 31-name floor) | not computable | not computable | not computable | must be *reported* as Not measurable, not omitted: today they appear in neither `champion.json` nor the report, yet supply **16%** of the Europe list's names (F-V3-02, F-V3-14). |
| **Europe (pooled bloc)** | **NOT FIT** | — (bloc has no IC of its own) | **+0.26%** [−0.36, +0.87] as published | — | — | published as COVERED by a rule that is not in SPEC §4.2 and never tests S2g; **zero** constituent markets pass S2g; 43% of names come from NOT FIT (26.5%) or unrated (16.3%) markets; positive in only 3 of 7 years. S1g-only restriction lifts it to +0.72% [+0.21, +1.25] — still under the +0.80% bar. **F-V3-14 (High).** |

**May be relied on for:** for the eight FIT-WITH-CONDITIONS markets — a **relative ranking** of names
within that single market, at the stated cadence, on the floored pond, carrying the SHADOW prefix; for
India and Korea only, a top-10 candidate *list* within that market, read as one input and never as a
book. Nothing else.

**Must not be used for:** any absolute-return or "beats the local index" claim (F-V3-13, F-V3-03);
any cross-market comparison or allocation — the ICs are within-market and the labels are within-market
demeaned, so a +0.094 in China and a +0.037 in India are not commensurable; any COVERED designation
while F-V3-01 is open (every per-entry figure above is **unhaircut**); any publication of the Europe
bloc's picks; any list from Hong Kong, Germany, China, Taiwan, Australia or the four NOT-MEASURABLE
markets; and any reading of the acceptance column as confirmation — it is ~11–12 independent tranches
(F-V3-16).

**Conditions (owner: the developer / M-022 lane in every case):**

| # | condition | applies to | due |
|---|---|---|---|
| U2-1 | F-V3-14 closed: the Europe bloc demoted to SIGNAL-ONLY, and names from markets with no measured IC excluded from its pool | Europe bloc | **before the next production scoring run** (`code/score_global.py` publishes picks today) |
| U2-2 | F-V3-01 closed or an explicit conservative haircut carried on the card, with every per-entry figure labelled *unhaircut* until then | India, Korea (the two list-publishing markets) | before either leaves SHADOW |
| U2-3 | F-V3-12 closed: the paired model-vs-best-benchmark difference computed per market with a CI, and SIGNAL-ONLY made conditional on a positive one. Hong Kong and Germany are expected to fail it; UK and Italy are the next most exposed | all markets | before any market leaves SHADOW |
| U2-4 | Korea's acceptance excess turns positive over the next two quarters of settled outcomes, or Korea reverts to ranking-only | Korea | 2026-12-31 |
| U2-5 | F-V3-02 closed: Denmark, Finland, Norway and Poland carried explicitly as NOT MEASURABLE in `champion.json`, GLOBAL_REPORT and the model card | all | with the global report |
| U2-6 | F-V3-15's measured cost of the production rule disclosed on the card, and a replacement selection rule pre-registered for the next increment (the current rule must **not** be swapped on this run) | all | next increment |
| U2-7 | Every published row keeps the SHADOW prefix and the "relative ranking within one market" wording | all | continuous |

---

*Report complete: Part 1 (US) and Part 2 (global) both closed. Raw outputs — Lane V3:
`validation/v3_us_raw.json`, `v3_mech.json`, `v3_extra.json`, `v3_surv.json`, `v3_surv2.json`,
`v3_mom121.json`, `v3_pit.json`, `v3_global_static.json`, `v3_global_bench.json`,
`v3_universe_vs_index.json`; Lane V3b: `v3_global_part2.json`, `v3_champion_rule.json`,
`v3b_gates_bloc.json`, `v3b_europe.json`, `v3b_pit_nonus.json`. Findings ledger:
`validation/v2_observations.json`. Code: `validation/v3_code/`.*
