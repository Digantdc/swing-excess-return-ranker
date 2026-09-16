# VALIDATION REPORT — M-022 Swing Excess-Return Ranker, v2 (SPEC §4)

**Lane V3 · independent validation · 2026-09-17 · validator: Lane V3 agent (did not build the model)**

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

---

## 1. As-performed record

| ref | work | inputs | status |
|---|---|---|---|
| V3-1 | Replicate pooled IC + production-rule excess + paired month-block CIs for `xgb_A`, `ens_5`, `xgb_A_hl4`, `xgb_A_3seed` (and the other 6 configurations) with own code | `validation/wf_preds/*.parquet`, `data/dataset_m022.parquet` (12 columns) | DONE |
| V3-2 | Test the rank-scale mechanism claim | same | DONE |
| V3-3 | Recompute S3h and daily-era turnover | same | DONE |
| V3-4 | Governance: were the swap rules applied as written? | SPEC.md, `experiments.log`, git history, file timestamps | DONE |
| V3-6 | V-S1(b) survivorship on the champion's own predictions | `sp500-dashboard/data/universe.csv` | DONE (result: test underpowered) |
| V3-7 | Point-in-time / leakage re-derivation, 42 rows × 7 markets | `sp500-dashboard/data/ohlcv.parquet`, `data/mkt/*.parquet`, `data/dataset_global.parquet` | DONE (placebo pending) |
| V3-8 | FX floor sensitivity (±20% on the carried-back rate) | `data/dataset_global.parquet` | DONE |
| V3-9 | Index-benchmark sanity + the Europe-bloc composition rule | `data/mkt/indices.parquet`, `code/score_global.py` | DONE |
| V3-10 | Per-market sample sufficiency and the S1g/S2g gate logic | `data/dataset_global.parquet`, `code/wf_global.py` | DONE |
| V3-A | Independent per-market benchmark ladder (reversal / 12-1 / residual / ATR), IC and production-rule economics | `data/dataset_global.parquet` | DONE (added by this lane; §3.6a) |
| V3-B | Survivor-only universe return vs each market's headline index | `data/dataset_global.parquet` | DONE (added by this lane; §3.6b) |
| V3-5 | Replicate the global champion's per-market IC and production excess (China, Japan, Germany, UK, India) + the label-shuffle placebo | `results/walkforward_global.json`, `validation/global_preds/*` | PENDING — the developer's walk-forward is gated to 08:00 SGT; harness written and smoke-tested |

Environment: Python 3.13, pandas 2.2.3, numpy, pyarrow; `OMP_NUM_THREADS=4`. Every script loads only
the columns it needs — 12 of the 162 in `dataset_m022.parquet`, 10–12 of the 118 in
`dataset_global.parquet` — and no V3 script was run while the developer's global walk-forward held
memory.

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

The within-`(market, date)` label-shuffle placebo needs the champion's predictions and is **pending**
the developer's walk-forward.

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
eligible European names, 11 sectors, 7 countries represented. So the defect is real but mild: on about
one date in eighteen the Europe bloc would publish fewer than ten names with no flag (F-V3-05, Low).

Separately, `score_global.py` adds a **coverage condition not in SPEC §4.2** for the Europe bloc —
more than half the eligible European names must come from markets that passed S1g. It is *stricter*
than the SPEC's "≥ 60 names pass the production floor", so it is conservative; it should be written
into the SPEC rather than living only in code.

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

### 3.7 V3-5 Global replication — PENDING

The developer's global walk-forward is gated to start at 08:00 SGT (job `com.digant.m022.globalwf`).
This section will carry the independent replication of the champion's per-market IC and
production-rule excess for China, Japan, Germany, UK and India, plus the label-shuffle placebo, when
`state/GLOBAL_WF_DONE` appears. The replication harness (`validation/v3_code/v3_global_repl.py`) is
written and was smoke-tested end to end against the developer's 2-fold smoke predictions; on that
smoke run the within-`(market, date)` **label-shuffle placebo returns IC −0.0021 against a real
+0.0534**, and Denmark, Finland, Norway, Poland and Singapore return **0 IC cells**, confirming
F-V3-02 empirically.

---

## 4. Findings

Owner of every finding: **the developer (M-022 lane)**. "Closure evidence" is what this lane needs to
see before the finding is marked closed.

| id | sev | finding | due | closure evidence |
|---|---|---|---|---|
| **F-V3-01** | **High** | **Neither** pre-registered survivorship estimator can measure survivorship. V-S1(b)'s reference view is 98.87% survivor rows (107 of 2,686 pond names ever leave the panel; 1.13% of rows) and returns +0.10pp [−0.14, +0.32]; V-S1(a) would differ from the same panel by only **0.75% of rows** (144 names). The panel's own dying-name cohort implies a haircut of order **1–2.6pp per entry** at a realistic delisting exposure — larger than the whole S2g bar. The ≈ 0 figure must **not** be published as a haircut. | before any non-US list leaves SHADOW | one of: (a) a delisting-complete US reference universe (the deep panel records 211 disappearances in 3,250 names over ten years, far below the US base rate) scored on the same folds, with the gap published as the band; or (b) an explicit, documented, conservative haircut assumption carried on the model card, with the non-US per-entry excess figures marked **unhaircut** and barred from supporting a COVERED rating. Running V-S1(a) as written does **not** close this. |
| **F-V3-02** | **High** | Four markets (Denmark, Finland, Norway, Poland) have **no IC-usable dates** at the production floor and two more (Singapore 3%, Spain 27%) are nearly as thin; nine of eleven continental-European markets can never satisfy the ≥ 60-names condition. Assigning them "NOT FIT" reads as a measured verdict when it is an absence of measurement. | with the global report | those markets reported as **Not measurable (insufficient breadth)** with the dates/names table, in the report, the model card and `results/global/*`; the Europe bloc explicitly described as a pooled list dominated by DE/FR/CH, not as coverage of eleven markets |
| **F-V3-12** | **High** | The global status ladder never asks the model to beat a benchmark. S1g passes on `IC ≥ 0.02` with a CI above zero, but **[V3]** the free 1-month-reversal rule alone scores **+0.082** in China, and 12-1 momentum scores +0.053 in Germany and +0.045 in France — so a market can be labelled "SIGNAL-ONLY" on an IC that a one-line rule already exceeds. This is v1's finding V-04 repeating in the global design. | with the global report | every per-market IC and top-10 excess quoted **paired against the best of that market's own pre-registered benchmarks** (the ladder is already run by `code/wf_global.py`), and the status ladder amended so SIGNAL-ONLY requires a positive paired difference vs the best benchmark |
| **F-V3-13** | Medium | Absolute-return statements from the non-US panels are not supportable: **[V3]** the survivor-only equal-weight eligible universe returns **+19.1%/yr vs the KOSPI's +9.0%** in Korea and **+8.7% vs +2.0%** in Hong Kong (2.05× and 4.22×). Survivorship, the equal-weight tilt and the index dividend convention are confounded, so the number is a disclosure, not an estimate. | with the global report | the universe-vs-index table published beside every non-US result, and every non-US claim restricted in writing to *relative ranking within the market* |
| **F-V3-03** | Medium | Index-benchmark conventions are mixed and undocumented: XETR:DAX is a **total-return** index while the panel's stock returns are price-only (OSL:OBX is probably the same). Any per-market `vs_index` figure is not like-for-like for those markets (≈ 0.2–0.25pp per tranche for Germany). Gates S1g/S2g are unaffected. | before any per-market "vs index" number is published | a table of index symbol → price/total-return per market, with price-index series substituted where a TR series is in use, or the `vs_index` column suppressed for the affected markets |
| **F-V3-04** | Medium | 12.7% of non-US OOS rows use the FX rate carried back before 2020-02-25. A ±20% shock flips **11.2% / 7.1%** of those rows' eligibility, concentrated in China (20.8%), Poland (24.1%), Taiwan (17.7%), Hong Kong (16.9%), Korea. Eligibility only — never a feature or label. | with the global report | either a pre-2020 FX history, or the per-market gates re-reported with pre-2020 rows excluded as a disclosed sensitivity |
| **F-V3-05** | Medium | SPEC §1 requires CSCV/PBO and deflated Sharpe "across every configuration in the ledger". v2 adds 7–9 configurations × 5 selection rules and recomputes **neither**. No v2 decision depends on it (nothing swapped), but the card's S4 numbers are now stale. | before the card is republished as v2 | PBO and deflated Sharpe recomputed over the combined v1 + v2 ledger and carried into `MODEL_CARD.json` |
| **F-V3-06** | Medium | The pre-registered ensemble challengers could not have shown value even if they had it: the whole −0.99pp / −1.15pp penalty is the score scale (a monotone rank transform of the *incumbent's own* predictions costs −1.17pp [−2.16, −0.26]). US_V2_REPORT §F2 says this, but "ensembling … destroys the production rule" invites the wrong reading; and the roadmap conclusion "improving IC is not the route" rests on a comparison the rule made uninterpretable. | next programme increment | a scale-normalised risk adjustment (e.g. rank-map the ensemble onto the incumbent's score distribution, or a rank-space blend with an ATR penalty calibrated on the training folds) **pre-registered** and run on the same folds; F2's wording tightened to "no usable expression *under the pre-registered rule*" |
| **F-V3-05e** | Low | `code/score_global.py` applies `drop_duplicates("sector")` to the whole European pool before the ≤ 3-per-country cap, with no backfill, so the Europe list is short on **5.6%** of dates (as few as 3 names). It also adds an S1g-majority coverage condition that is not in SPEC §4.2 (stricter, hence conservative). | before Europe leaves SHADOW | a fill loop that takes the next eligible name when the country cap blocks a sector leader, plus the coverage condition written into the SPEC |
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
(3) every published list keeps the SHADOW prefix and the "one input, not a book" wording.

### U2 — non-US per-bloc SHADOW candidate lists

> **NOT FIT for any use beyond SHADOW, on today's evidence — and the binding reason is not the
> model's measured performance, which does not yet exist in this lane's hands, but F-V3-01 and
> F-V3-02.**

Per-bloc ratings are **deferred to §3.6** for every market where a walk-forward number will exist;
what can already be fixed without it:

| bloc | rating now | basis |
|---|---|---|
| Denmark, Finland, Norway, Poland | **NOT FIT — Not measurable** | 0% of OOS dates carry > 30 eligible names; no IC can be computed at the production floor (V3-10) |
| Singapore, Spain, Netherlands | **NOT FIT — Not measurable (thin)** | 3% / 27% / 47% of dates IC-usable; median eligible names 25 / 29 / 30 |
| Italy, Sweden, Switzerland | **at best SIGNAL-ONLY** | IC computable, but median eligible names 40 / 42 / 52 — the ≥ 60 condition for COVERED can never be met |
| Europe (pooled bloc) | **SHADOW only** | the pooled list is dominated by Germany / France / Switzerland; composition defect F-V3-05e; short lists on 5.6% of dates |
| China | **pending §3.7**, and any IC there must be read against a **+0.082** free benchmark | 1-month reversal alone clears S1g four-fold (F-V3-12) |
| Japan, India, Hong Kong, Taiwan, Korea, Canada, Australia, UK, Germany, France | **pending §3.7**, ceiling **SIGNAL-ONLY** until F-V3-01 and F-V3-12 close | breadth is sufficient (V3-10) and the data is point-in-time (V3-7), but no non-US excess figure can be rated COVERED while the survivorship haircut is unmeasured and plausibly ≥ the S2g bar, and no IC can be read as model value until it is paired against that market's own benchmark |

**May be relied on for (all blocs):** nothing outside SHADOW research use today.

**Must not be used for:** any absolute-return or "beats the local index" claim — the survivor-only
equal-weight universe returns 2.05× the KOSPI and 4.22× the Hang Seng on this panel (F-V3-13), and
Germany's and probably Norway's index is total return against price-return stock bars (F-V3-03); any
COVERED designation while F-V3-01 is open; any reading of a per-market IC as model value before it is
paired against that market's own benchmark ladder (F-V3-12); and any per-market verdict for the
markets listed as Not measurable.

---

*This report is updated in place when §3.7 lands. Raw outputs: `validation/v3_us_raw.json`,
`v3_mech.json`, `v3_extra.json`, `v3_surv.json`, `v3_surv2.json`, `v3_mom121.json`, `v3_pit.json`,
`v3_global_static.json`, `v3_global_bench.json`, `v3_universe_vs_index.json`, `v2_observations.json`. Code: `validation/v3_code/`.*
