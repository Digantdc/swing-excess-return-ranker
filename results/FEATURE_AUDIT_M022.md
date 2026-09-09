# M-022 · Lane F2 — feature audit

Dataset `dataset_m022.parquet` · **1,808,205 rows** (matured_21==1, daily==0, 2003-01-02 → 2025-08-28, 1141 weekly cohorts) · **124 features** (92 block A / 32 block EF). Liquidity floor `log_dv20 ≥ ln(1e7)` keeps **70.2%** of rows; every headline number below is the *floored* one, with the pooled (unfloored) IC shown beside it. Target `y21` = 21-session return from the next open, within-date demeaned. Daily cohorts (2025-09 →) are held out for acceptance and are **not** used anywhere here.

Method: per-date Spearman IC (each feature scored against the y-ranking of the names it actually covers, so a 40%-covered feature is not penalised for its gaps); mean over dates; 95% CI from a **month-block bootstrap, 300 draws** (calendar months resampled with replacement, which respects the 21-session overlap of adjacent weekly cohorts); ICIR = mean/sd across dates; t = ICIR·√(dates).

> **14 features are date-level** (constant within a cohort): `breadth_200`, `breadth_50`, `disp_21`, `ew_dd_252`, `ew_r_21d`, `ew_r_5d`, `ew_r_63d`, `ew_vol_21`, `newhigh_share`, `share_up_1d`, `spy_r_21d`, `spy_r_5d`, `vix`, `vix_pct_252`. A within-date Spearman IC is undefined for them by construction — they are regime/conditioning inputs that a tree uses in interactions, never rankers. They are excluded from every IC table below and only the named ones enter the core set.

## 1. Univariate IC

### 1.1 Top 30 by |IC| vs y21 (floored)

| # | feature | blk | IC | 95% CI | ICIR | t | yrs>0 | IC pooled | IC y10 | IC y42 | horizon | cov-note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `sbc_mcap` | EF | +0.0258 | [+0.0117, +0.0403] | +0.21 | +5.9 | 13/16 | +0.0256 | +0.0163 | +0.0387 | rising | ⚑ sign |
| 2 | `buyback_ttm` | EF | +0.0245 | [+0.0148, +0.0330] | +0.28 | +7.9 | 14/16 | +0.0220 | +0.0165 | +0.0355 | rising |  |
| 3 | `sales_yield` | EF | +0.0235 | [+0.0051, +0.0370] | +0.17 | +4.8 | 11/16 | +0.0238 | +0.0141 | +0.0321 | rising |  |
| 4 | `log_price` | A | -0.0235 | [-0.0340, -0.0110] | -0.21 | -7.2 | 9/21 | -0.0246 | -0.0136 | -0.0351 | falling |  |
| 5 | `fund_covered` | EF | +0.0224 | [+0.0102, +0.0328] | +0.24 | +6.7 | 12/17 | +0.0245 | +0.0163 | +0.0298 | rising |  |
| 6 | `share_chg_yoy` | EF | -0.0198 | [-0.0296, -0.0081] | -0.20 | -5.7 | 4/17 | -0.0175 | -0.0128 | -0.0273 | falling |  |
| 7 | `abn_vol_ear` | EF | +0.0172 | [+0.0085, +0.0246] | +0.21 | +6.8 | 16/21 | +0.0159 | +0.0114 | +0.0232 | rising |  |
| 8 | `px_ath` | A | +0.0164 | [-0.0020, +0.0363] | +0.09 | +3.1 | 15/21 | +0.0151 | +0.0151 | +0.0187 | rising |  |
| 9 | `rd_mcap` | EF | +0.0156 | [+0.0003, +0.0308] | +0.12 | +3.5 | 11/16 | +0.0117 | +0.0078 | +0.0237 | rising |  |
| 10 | `gm_trend_yoy` | EF | +0.0156 | [+0.0039, +0.0259] | +0.16 | +4.4 | 12/16 | +0.0166 | +0.0099 | +0.0143 | hump/mixed |  |
| 11 | `cfo_yield` | EF | +0.0151 | [+0.0006, +0.0299] | +0.12 | +3.3 | 9/16 | +0.0163 | +0.0095 | +0.0189 | rising |  |
| 12 | `rev_yoy_q` | EF | +0.0150 | [+0.0020, +0.0283] | +0.13 | +3.7 | 10/17 | +0.0139 | +0.0112 | +0.0156 | rising |  |
| 13 | `earn_yield` | EF | +0.0146 | [-0.0004, +0.0271] | +0.12 | +3.3 | 8/16 | +0.0174 | +0.0110 | +0.0199 | rising |  |
| 14 | `ni_sue` | EF | +0.0143 | [+0.0042, +0.0236] | +0.17 | +4.8 | 12/16 | +0.0150 | +0.0132 | +0.0147 | rising |  |
| 15 | `sue` | EF | +0.0137 | [+0.0032, +0.0221] | +0.17 | +4.8 | 12/16 | +0.0116 | +0.0128 | +0.0152 | rising |  |
| 16 | `mcap_pit` | EF | -0.0136 | [-0.0277, -0.0005] | -0.11 | -3.1 | 9/17 | -0.0135 | -0.0076 | -0.0220 | falling |  |
| 17 | `log_mcap_pit` | EF | -0.0136 | [-0.0277, -0.0005] | -0.11 | -3.1 | 9/17 | -0.0135 | -0.0076 | -0.0220 | falling |  |
| 18 | `overnight_63` | A | -0.0127 | [-0.0232, -0.0043] | -0.12 | -4.1 | 9/21 | -0.0116 | -0.0096 | -0.0181 | falling | ⚑ sign |
| 19 | `overnight_21` | A | -0.0124 | [-0.0217, -0.0046] | -0.12 | -4.1 | 8/21 | -0.0126 | -0.0116 | -0.0132 | falling | ⚑ sign |
| 20 | `r_12_1` | A | +0.0113 | [-0.0049, +0.0300] | +0.06 | +2.1 | 15/21 | +0.0111 | +0.0140 | +0.0090 | falling |  |
| 21 | `sma200_slope` | A | +0.0113 | [-0.0057, +0.0296] | +0.06 | +2.0 | 13/21 | +0.0103 | +0.0117 | +0.0133 | hump/mixed |  |
| 22 | `ins_net_90` | A | -0.0112 | [-0.0208, -0.0001] | -0.16 | -3.7 | 3/11 | -0.0126 | -0.0099 | -0.0138 | falling | ⚑ sign |
| 23 | `gross_margin_q` | EF | +0.0108 | [-0.0068, +0.0281] | +0.07 | +2.0 | 9/16 | +0.0121 | +0.0073 | +0.0160 | rising |  |
| 24 | `days_since_52wh` | A | -0.0108 | [-0.0256, +0.0037] | -0.08 | -2.6 | 7/21 | -0.0095 | -0.0105 | -0.0119 | falling |  |
| 25 | `days_since_ear` | EF | +0.0101 | [+0.0036, +0.0166] | +0.14 | +4.5 | 15/21 | +0.0118 | +0.0069 | +0.0054 | hump/mixed |  |
| 26 | `r_5d` | A | -0.0100 | [-0.0181, -0.0027] | -0.08 | -2.6 | 9/21 | -0.0112 | -0.0149 | -0.0098 | rising |  |
| 27 | `rs_1w` | A | -0.0100 | [-0.0181, -0.0027] | -0.08 | -2.6 | 9/21 | -0.0112 | -0.0149 | -0.0098 | rising |  |
| 28 | `exp_days_to_earn` | A | -0.0097 | [-0.0159, -0.0038] | -0.14 | -4.4 | 6/21 | -0.0117 | -0.0071 | -0.0055 | hump/mixed |  |
| 29 | `r_2d` | A | -0.0096 | [-0.0180, -0.0017] | -0.07 | -2.5 | 4/21 | -0.0102 | -0.0123 | -0.0082 | rising |  |
| 30 | `px_52wl` | A | +0.0095 | [-0.0047, +0.0241] | +0.06 | +2.1 | 10/21 | +0.0063 | +0.0051 | +0.0151 | rising |  |

*Sign convention: IC is of the raw feature, so a negative IC on a reversal or size feature is the expected direction. `yrs>0` counts calendar years whose mean IC was **positive**, so for a negative-IC feature the consistent reading is a low count (e.g. `share_chg_yoy` at 4/17 was negative in 13 of 17 years). The denominator is the number of years the feature actually existed — 21 for block A, 16-17 for the XBRL block, which only reaches usable coverage from 2010.*

### 1.2 Sign disagreements with the feature dictionary (8)

| feature | dictionary expects | measured IC | t | reading |
|---|---|---|---|---|
| `rvol5` | + | -0.0038 | -2.1 | 5-day / 60-day volume ratio |
| `overnight_21` | + | -0.0124 | -4.1 | sum of overnight log returns, 21 sessions |
| `overnight_63` | + | -0.0127 | -4.1 | sum of overnight log returns, 63 sessions |
| `sec_r_21d` | + | -0.0087 | -2.0 | sector median r_21d |
| `earn_window` | - | +0.0057 | +3.1 | 1 if the next earnings is expected inside the 14-session window (days_ |
| `ins_net_90` | + | -0.0112 | -3.7 | Form 4 open-market net buy value (P minus S) over 90 days / 20-day med |
| `agreement_8k_90` | + | -0.0031 | -2.3 | count of material-agreement 8-Ks in 90 days |
| `sbc_mcap` | - | +0.0258 | +5.9 | annual SBC / market cap |

### 1.3 Horizon profile (10 / 21 / 42 sessions, floored)

| profile | n | features (top by |IC|) |
|---|---|---|
| rising | 44 | `sbc_mcap`, `buyback_ttm`, `sales_yield`, `fund_covered`, `abn_vol_ear`, `px_ath`, `rd_mcap`, `cfo_yield`, `rev_yoy_q`, `earn_yield`, `ni_sue`, `sue` … |
| falling | 34 | `log_price`, `share_chg_yoy`, `mcap_pit`, `log_mcap_pit`, `overnight_63`, `overnight_21`, `r_12_1`, `ins_net_90`, `days_since_52wh`, `r_252d`, `sec_r_21d`, `bbw_pct` … |
| hump/mixed | 32 | `gm_trend_yoy`, `sma200_slope`, `days_since_ear`, `exp_days_to_earn`, `days_since_earn`, `px_sma20`, `opm_trend_yoy`, `r_21d`, `rs_1m`, `rng52w_pos`, `r_10d`, `accel` … |

## 2. EF coverage and missingness

| EF feature | 2005 | 2010 | 2013 | 2016 | 2019 | 2022 | 2025 | low? |
|---|---|---|---|---|---|---|---|---|
| `abn_vol_ear` | 0.48 | 0.50 | 0.50 | 0.51 | 0.51 | 0.50 | 0.51 |  |
| `accruals_q` | 0.00 | 0.16 | 0.63 | 0.46 | 0.74 | 0.75 | 0.78 |  |
| `agreement_8k_90` | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |  |
| `asset_growth_yoy` | 0.00 | 0.18 | 0.80 | 0.83 | 0.85 | 0.84 | 0.87 |  |
| `bm_pit` | 0.00 | 0.27 | 0.73 | 0.73 | 0.72 | 0.77 | 0.81 |  |
| `buyback_ttm` | 0.00 | 0.13 | 0.50 | 0.53 | 0.52 | 0.50 | 0.54 |  |
| `cash_runway_q` | 0.00 | 0.17 | 0.65 | 0.48 | 0.75 | 0.71 | 0.72 |  |
| `cfo_yield` | 0.00 | 0.16 | 0.65 | 0.47 | 0.69 | 0.78 | 0.82 |  |
| `days_since_ear` | 0.48 | 0.50 | 0.50 | 0.51 | 0.51 | 0.50 | 0.51 |  |
| `debt_mcap` | 0.00 | 0.04 | 0.41 | 0.41 | 0.40 | 0.43 | 0.42 |  |
| `ear` | 0.48 | 0.50 | 0.50 | 0.51 | 0.51 | 0.50 | 0.51 |  |
| `ear5` | 0.48 | 0.50 | 0.50 | 0.51 | 0.51 | 0.50 | 0.51 |  |
| `ear_recent` | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |  |
| `earn_yield` | 0.00 | 0.14 | 0.67 | 0.68 | 0.69 | 0.73 | 0.79 |  |
| `fin_8k_90` | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |  |
| `fund_covered` | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |  |
| `gm_trend_yoy` | 0.00 | 0.02 | 0.11 | 0.12 | 0.36 | 0.33 | 0.33 | **<30%** |
| `gross_margin_q` | 0.00 | 0.03 | 0.13 | 0.13 | 0.38 | 0.33 | 0.33 | **<30%** |
| `issuance_ttm` | 0.00 | 0.06 | 0.28 | 0.24 | 0.23 | 0.26 | 0.24 | **<30%** |
| `log_mcap_pit` | 0.00 | 0.31 | 0.77 | 0.77 | 0.77 | 0.81 | 0.85 |  |
| `mcap_pit` | 0.00 | 0.31 | 0.77 | 0.77 | 0.77 | 0.81 | 0.85 |  |
| `n_8k_90` | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |  |
| `ni_sue` | 0.00 | 0.03 | 0.67 | 0.71 | 0.74 | 0.71 | 0.77 |  |
| `officer_8k_90` | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |  |
| `op_margin_q` | 0.00 | 0.13 | 0.30 | 0.30 | 0.62 | 0.60 | 0.61 |  |
| `opm_trend_yoy` | 0.00 | 0.09 | 0.26 | 0.28 | 0.59 | 0.59 | 0.60 |  |
| `rd_mcap` | 0.00 | 0.03 | 0.27 | 0.27 | 0.28 | 0.32 | 0.35 | **<30%** |
| `rev_yoy_q` | 0.00 | 0.14 | 0.34 | 0.36 | 0.60 | 0.51 | 0.51 |  |
| `sales_yield` | 0.00 | 0.08 | 0.33 | 0.35 | 0.41 | 0.32 | 0.32 | **<30%** |
| `sbc_mcap` | 0.00 | 0.12 | 0.63 | 0.64 | 0.65 | 0.69 | 0.73 |  |
| `share_chg_yoy` | 0.00 | 0.21 | 0.74 | 0.74 | 0.73 | 0.76 | 0.81 |  |
| `sue` | 0.00 | 0.03 | 0.70 | 0.72 | 0.71 | 0.66 | 0.78 |  |

**Coverage < 30% overall (5):** `gm_trend_yoy`, `gross_margin_q`, `issuance_ttm`, `rd_mcap`, `sales_yield`.

### 2.0 Binary EF flags — mean by year (these are never *missing*; what ramps is their incidence)

| flag | 2005 | 2010 | 2013 | 2016 | 2019 | 2022 | 2025 |
|---|---|---|---|---|---|---|---|
| `ear_recent` | 0.065 | 0.069 | 0.063 | 0.067 | 0.062 | 0.068 | 0.078 |
| `fund_covered` | 0.000 | 0.034 | 0.696 | 0.716 | 0.706 | 0.663 | 0.777 |

**First year each EF feature clears 10% coverage** (the availability ramp): `ear_recent` 2003, `fin_8k_90` 2003, `officer_8k_90` 2003, `agreement_8k_90` 2003, `n_8k_90` 2003, `fund_covered` 2003, `ear` 2005, `ear5` 2005, `abn_vol_ear` 2005, `days_since_ear` 2005, `rev_yoy_q` 2010, `op_margin_q` 2010, `asset_growth_yoy` 2010, `share_chg_yoy` 2010, `accruals_q` 2010, `cash_runway_q` 2010, `mcap_pit` 2010, `log_mcap_pit` 2010, `buyback_ttm` 2010, `earn_yield` 2010, `sbc_mcap` 2010, `cfo_yield` 2010, `bm_pit` 2010, `sue` 2011, `ni_sue` 2011, `opm_trend_yoy` 2011, `issuance_ttm` 2011, `sales_yield` 2011, `rd_mcap` 2011, `debt_mcap` 2011, `gross_margin_q` 2012, `gm_trend_yoy` 2013.

### 2.1 Informative missingness

Per date, the mean within-date percentile rank of `y21` for the names **missing** the feature minus the names **covered** by it. A gap far from zero means the gap itself carries return information, so a plain median-fill would leak that information into the imputed value.

| feature | coverage | rank gap (missing − covered) | t | reading |
|---|---|---|---|---|
| `buyback_ttm` | 0.39 | -0.0141 | -8.7 | uncovered names underperform |
| `gross_margin_q` | 0.21 | -0.0142 | -8.6 | uncovered names underperform |
| `gm_trend_yoy` | 0.19 | -0.0141 | -8.5 | uncovered names underperform |
| `mcap_pit` | 0.61 | -0.0153 | -7.4 | uncovered names underperform |
| `log_mcap_pit` | 0.61 | -0.0153 | -7.4 | uncovered names underperform |
| `bm_pit` | 0.57 | -0.0134 | -7.3 | uncovered names underperform |
| `sue` | 0.52 | -0.0155 | -7.1 | uncovered names underperform |
| `asset_growth_yoy` | 0.63 | -0.0170 | -7.1 | uncovered names underperform |
| `sbc_mcap` | 0.50 | -0.0117 | -7.1 | uncovered names underperform |
| `earn_yield` | 0.53 | -0.0117 | -6.8 | uncovered names underperform |
| `share_chg_yoy` | 0.57 | -0.0145 | -6.8 | uncovered names underperform |
| `ni_sue` | 0.53 | -0.0127 | -6.7 | uncovered names underperform |
| `cash_runway_q` | 0.51 | -0.0100 | -6.5 | uncovered names underperform |
| `cfo_yield` | 0.52 | -0.0108 | -6.4 | uncovered names underperform |
| `sales_yield` | 0.26 | -0.0077 | -6.2 | uncovered names underperform |
| `op_margin_q` | 0.38 | -0.0084 | -5.7 | uncovered names underperform |
| `rev_yoy_q` | 0.35 | -0.0066 | -5.6 | uncovered names underperform |
| `opm_trend_yoy` | 0.35 | -0.0080 | -5.6 | uncovered names underperform |
| `accruals_q` | 0.51 | -0.0089 | -5.5 | uncovered names underperform |
| `ear5` | 0.48 | -0.0054 | -5.4 | uncovered names underperform |

## 3. Correlation clusters, representatives and VIF

Spearman on within-date percentile ranks, pairwise-complete, **362,983-row** sample; single-link clusters at |ρ| ≥ 0.8. 12 multi-member clusters; **85 representatives** kept, 39 dropped. The representative is chosen on economic grounds first (canonical, lowest lag, most interpretable) with |IC| as the tie-break — not on IC alone, which would pick the in-sample winner of a near-identical pair.

**`rng52w_pos`** (IC +0.0073) ← `r_63d` ρ+0.67, `r_126d` ρ+0.77, `px_sma200` ρ+0.86, `sma50_slope` ρ+0.61, `px_52wh` ρ+0.91, `resid_mom_6_1` ρ+0.62, `rs_3m` ρ+0.67, `rs_6m` ρ+0.77, `mom_score` ρ+0.78
**`atr_pct14`** (IC -0.0012) ← `rvol_10` ρ+0.83, `rvol_21` ρ+0.90, `rvol_63` ρ+0.91, `rvol_252` ρ+0.89, `park_vol_21` ρ+0.96, `max_ret_21` ρ+0.72, `min_ret_21` ρ-0.76, `idio_vol_63` ρ+0.87, `cs_atr_rank` ρ+1.00
**`r_21d`** (IC -0.0074) ← `r_10d` ρ+0.64, `px_sma20` ρ+0.81, `px_sma50` ρ+0.85, `intraday_21` ρ+0.81, `rs_1m` ρ+1.00, `sec_rs_21d` ρ+0.94
**`log_mcap_pit`** (IC -0.0136) ← `log_dv20` ρ+0.83, `amihud_21` ρ-0.85, `cs_dv_rank` ρ+0.83, `mcap_pit` ρ+1.00
**`r_12_1`** (IC +0.0113) ← `r_252d` ρ+0.95, `sma200_slope` ρ+0.87
**`obv_slope_20`** (IC -0.0043) ← `up_share_21` ρ+0.82, `updown_vol_20` ρ+1.00
**`exp_days_to_earn`** (IC -0.0097) ← `days_since_earn` ρ-1.00, `days_since_ear` ρ-0.88
**`r_5d`** (IC -0.0100) ← `rs_1w` ρ+1.00
**`dv_ratio_5_60`** (IC -0.0072) ← `rvol5` ρ+0.96
**`earn_covered`** (IC +0.0086) ← `n_8k_90` ρ+0.89
**`ear`** (IC +0.0001) ← `ear5` ρ+0.85
**`sue`** (IC +0.0137) ← `ni_sue` ρ+0.87

### 3.1 VIF on the representative set (highest 15)

| feature | VIF |
|---|---|
| `rng52w_pos` | 7.49 |
| `atr_pct14` | 7.34 |
| `r_21d` | 5.82 |
| `px_20dh` | 5.07 |
| `px_52wl` | 4.67 |
| `max_dd_63` | 4.67 |
| `sales_yield` | 4.27 |
| `accel` | 3.26 |
| `r_1d` | 3.12 |
| `r_12_1` | 3.02 |
| `sbc_mcap` | 2.87 |
| `op_margin_q` | 2.83 |
| `gross_margin_q` | 2.77 |
| `range_pct_1d` | 2.69 |
| `px_ath` | 2.59 |

VIF > 5: `r_21d`, `rng52w_pos`, `px_20dh`, `atr_pct14`. Trees are indifferent to collinearity; this matters only for the ridge challenger, where the flagged pairs should be orthogonalised or one side dropped.

## 4. The ATR control and the size control

IC of the top-20 features inside within-date terciles of `atr_pct14` and of `log_mcap_pit` (floored rows). *Survives* = same sign in all three terciles and |t| ≥ 2 in at least two — i.e. the feature is not a repackaged volatility or size bet.

| feature | IC all | ATR low | ATR mid | ATR high | size small | size mid | size large | ATR ✓ | size ✓ |
|---|---|---|---|---|---|---|---|---|---|
| `sbc_mcap` | +0.0258 | +0.0454 | +0.0225 | +0.0199 | +0.0181 | +0.0158 | +0.0328 | yes | yes |
| `buyback_ttm` | +0.0245 | +0.0324 | +0.0176 | +0.0216 | +0.0130 | +0.0182 | +0.0310 | yes | yes |
| `sales_yield` | +0.0235 | +0.0223 | +0.0141 | +0.0324 | +0.0178 | +0.0223 | +0.0223 | yes | yes |
| `log_price` | -0.0235 | -0.0156 | -0.0207 | -0.0337 | -0.0146 | +0.0034 | -0.0058 | yes | — |
| `fund_covered` | +0.0224 | +0.0180 | +0.0131 | +0.0202 | +0.0080 | +0.0118 | +0.0107 | yes | yes |
| `share_chg_yoy` | -0.0198 | -0.0244 | -0.0113 | -0.0180 | -0.0027 | -0.0196 | -0.0265 | yes | yes |
| `abn_vol_ear` | +0.0172 | +0.0199 | +0.0220 | +0.0167 | +0.0219 | +0.0107 | +0.0053 | yes | yes |
| `px_ath` | +0.0164 | +0.0130 | +0.0187 | +0.0208 | +0.0192 | +0.0196 | +0.0150 | yes | yes |
| `rd_mcap` | +0.0156 | +0.0301 | +0.0147 | +0.0287 | +0.0187 | +0.0059 | +0.0303 | yes | yes |
| `gm_trend_yoy` | +0.0156 | +0.0022 | +0.0074 | +0.0252 | +0.0124 | +0.0179 | +0.0010 | — | yes |
| `cfo_yield` | +0.0151 | +0.0078 | +0.0034 | +0.0130 | +0.0042 | +0.0094 | +0.0154 | — | — |
| `rev_yoy_q` | +0.0150 | +0.0162 | +0.0236 | +0.0192 | +0.0080 | +0.0157 | +0.0073 | yes | — |
| `earn_yield` | +0.0146 | +0.0129 | +0.0101 | +0.0001 | -0.0000 | +0.0119 | +0.0150 | yes | — |
| `ni_sue` | +0.0143 | +0.0094 | +0.0121 | +0.0156 | +0.0111 | +0.0060 | +0.0142 | yes | yes |
| `sue` | +0.0137 | +0.0145 | +0.0121 | +0.0162 | +0.0034 | +0.0093 | +0.0173 | yes | yes |
| `mcap_pit` | -0.0136 | -0.0160 | -0.0101 | -0.0232 | -0.0004 | -0.0049 | -0.0085 | yes | — |
| `log_mcap_pit` | -0.0136 | -0.0160 | -0.0101 | -0.0232 | -0.0005 | -0.0049 | -0.0085 | yes | — |
| `overnight_63` | -0.0127 | -0.0072 | -0.0105 | -0.0142 | -0.0047 | -0.0016 | -0.0160 | yes | — |
| `overnight_21` | -0.0124 | -0.0066 | -0.0138 | -0.0140 | -0.0186 | -0.0113 | -0.0111 | yes | yes |
| `r_12_1` | +0.0113 | +0.0139 | +0.0164 | +0.0192 | +0.0225 | +0.0116 | +0.0096 | yes | — |

**Survive both (11/20):** `abn_vol_ear`, `buyback_ttm`, `fund_covered`, `ni_sue`, `overnight_21`, `px_ath`, `rd_mcap`, `sales_yield`, `sbc_mcap`, `share_chg_yoy`, `sue`.

### 4.1 The same controls on the strongest EF features

| EF feature | IC all | ATR low | ATR mid | ATR high | size small | size mid | size large | ATR ✓ | size ✓ |
|---|---|---|---|---|---|---|---|---|---|
| `buyback_ttm` | +0.0245 | +0.0324 | +0.0176 | +0.0216 | +0.0130 | +0.0182 | +0.0310 | yes | yes |
| `abn_vol_ear` | +0.0172 | +0.0199 | +0.0220 | +0.0167 | +0.0219 | +0.0107 | +0.0053 | yes | yes |
| `fund_covered` | +0.0224 | +0.0180 | +0.0131 | +0.0202 | +0.0080 | +0.0118 | +0.0107 | yes | yes |
| `sbc_mcap` | +0.0258 | +0.0454 | +0.0225 | +0.0199 | +0.0181 | +0.0158 | +0.0328 | yes | yes |
| `share_chg_yoy` | -0.0198 | -0.0244 | -0.0113 | -0.0180 | -0.0027 | -0.0196 | -0.0265 | yes | yes |
| `sales_yield` | +0.0235 | +0.0223 | +0.0141 | +0.0324 | +0.0178 | +0.0223 | +0.0223 | yes | yes |
| `sue` | +0.0137 | +0.0145 | +0.0121 | +0.0162 | +0.0034 | +0.0093 | +0.0173 | yes | yes |
| `ni_sue` | +0.0143 | +0.0094 | +0.0121 | +0.0156 | +0.0111 | +0.0060 | +0.0142 | yes | yes |
| `days_since_ear` | +0.0101 | +0.0002 | +0.0064 | +0.0185 | +0.0224 | +0.0093 | +0.0095 | — | yes |
| `gm_trend_yoy` | +0.0156 | +0.0022 | +0.0074 | +0.0252 | +0.0124 | +0.0179 | +0.0010 | — | yes |

**EF surviving both:** `abn_vol_ear`, `buyback_ttm`, `fund_covered`, `ni_sue`, `sales_yield`, `sbc_mcap`, `share_chg_yoy`, `sue`.

### 4.2 Does EF add information *beyond* A?

Each EF feature scored against the **within-date residual of the y21 rank after an A-only pooled linear score** (built from `log_price`, `earn_covered`, `overnight_63`, `overnight_21`, `ins_net_90`, `bbw_pct`, `dv_ratio_5_60`, `px_ath`, fit 2005–2015 and applied throughout, floored rows). `retained` = residual IC ÷ raw IC: 1.0 means the A block knew nothing about it, 0 means A already had it.

| EF feature | raw IC | IC vs residual-of-A | t | 95% CI | retained | cov |
|---|---|---|---|---|---|---|
| `buyback_ttm` | +0.0245 | +0.0209 | +6.84 | [+0.0115, +0.0294] | 0.85 | 0.39 |
| `share_chg_yoy` | -0.0198 | -0.0208 | -6.07 | [-0.0306, -0.0093] | 1.05 | 0.57 |
| `fund_covered` | +0.0224 | +0.0199 | +6.17 | [+0.0086, +0.0297] | 0.89 | 1.00 |
| `sbc_mcap` | +0.0258 | +0.0192 | +4.25 | [+0.0050, +0.0340] | 0.74 | 0.50 |
| `sales_yield` | +0.0235 | +0.0173 | +3.53 | [-0.0011, +0.0320] | 0.74 | 0.26 |
| `abn_vol_ear` | +0.0172 | +0.0169 | +6.70 | [+0.0085, +0.0243] | 0.98 | 0.48 |
| `gm_trend_yoy` | +0.0156 | +0.0140 | +3.99 | [+0.0020, +0.0238] | 0.90 | 0.19 |
| `rev_yoy_q` | +0.0150 | +0.0130 | +3.26 | [+0.0002, +0.0264] | 0.86 | 0.35 |
| `sue` | +0.0137 | +0.0117 | +4.22 | [+0.0013, +0.0197] | 0.85 | 0.52 |
| `ni_sue` | +0.0143 | +0.0113 | +3.91 | [+0.0016, +0.0204] | 0.79 | 0.53 |
| `rd_mcap` | +0.0156 | +0.0109 | +2.36 | [-0.0041, +0.0265] | 0.70 | 0.22 |
| `issuance_ttm` | -0.0076 | -0.0108 | -3.49 | [-0.0185, -0.0001] | 1.43 | 0.19 |
| `cfo_yield` | +0.0151 | +0.0098 | +2.17 | [-0.0046, +0.0241] | 0.65 | 0.52 |
| `gross_margin_q` | +0.0108 | +0.0091 | +1.68 | [-0.0085, +0.0264] | 0.84 | 0.21 |
| `earn_yield` | +0.0146 | +0.0089 | +2.04 | [-0.0062, +0.0208] | 0.61 | 0.53 |
| `days_since_ear` | +0.0101 | +0.0087 | +3.88 | [+0.0019, +0.0155] | 0.86 | 0.48 |
| `agreement_8k_90` | -0.0031 | -0.0074 | -5.39 | [-0.0117, -0.0029] | 2.42 | 1.00 |
| `opm_trend_yoy` | +0.0078 | +0.0068 | +2.41 | [-0.0023, +0.0165] | 0.88 | 0.35 |
| `fin_8k_90` | -0.0033 | -0.0067 | -5.15 | [-0.0108, -0.0024] | 2.02 | 1.00 |
| `n_8k_90` | +0.0024 | -0.0058 | -3.52 | [-0.0112, -0.0004] | -2.38 | 1.00 |

**Survivors (|t| ≥ 2 and CI excluding 0): 14** — `buyback_ttm`, `abn_vol_ear`, `fund_covered`, `share_chg_yoy`, `agreement_8k_90`, `fin_8k_90`, `sbc_mcap`, `sue`, `gm_trend_yoy`, `ni_sue`, `days_since_ear`, `n_8k_90`, `issuance_ttm`, `rev_yoy_q`.

## 5. Segmentation of a pooled linear score

Top-8 representatives by |IC| with ≥ 50% coverage — `sbc_mcap`, `log_price`, `fund_covered`, `share_chg_yoy`, `px_ath`, `cfo_yield`, `earn_yield`, `sue` — as within-date percentile ranks, OLS on the within-date y21 rank, **fit 2005-2015 (floored)**, **measured 2016-2025 (floored)**. This is a deliberately weak stand-in for the eventual model; the point is where its IC lives, not its level.

| feature | β |
|---|---|
| `sbc_mcap` | +0.0232 |
| `log_price` | -0.0472 |
| `fund_covered` | +0.0541 |
| `share_chg_yoy` | -0.0164 |
| `px_ath` | +0.0367 |
| `cfo_yield` | -0.0062 |
| `earn_yield` | -0.0137 |
| `sue` | +0.0169 |

**Whole out-of-sample window 2016–2025: IC +0.0270** (ICIR +0.34, t +7.39).

**By ATR tercile / size tercile**

| segment | IC | ICIR | t | dates | rows/date |
|---|---|---|---|---|---|
| ATR low | +0.0230 | +0.26 | +5.83 | 486 | 590 |
| ATR mid | +0.0156 | +0.18 | +3.98 | 486 | 508 |
| ATR high | +0.0351 | +0.33 | +7.24 | 486 | 444 |
| size small | +0.0267 | +0.26 | +5.74 | 486 | 200 |
| size mid | +0.0154 | +0.21 | +4.54 | 486 | 519 |
| size large | +0.0334 | +0.36 | +7.96 | 486 | 550 |

**By regime, event state and fundamental coverage**

| segment | IC | ICIR | t | dates | rows/date |
|---|---|---|---|---|---|
| universe 63d up | +0.0293 | +0.36 | +6.51 | 326 | 1512 |
| universe 63d down | +0.0221 | +0.28 | +3.58 | 160 | 1603 |
| earnings reaction < 10d | +0.0242 | +0.18 | +3.09 | 298 | 173 |
| no recent reaction | +0.0271 | +0.33 | +7.21 | 486 | 1436 |
| XBRL covered | +0.0202 | +0.29 | +6.41 | 486 | 1150 |
| no XBRL | +0.0295 | +0.40 | +8.90 | 486 | 392 |

**By sector**

| segment | IC | ICIR | t | dates | rows/date |
|---|---|---|---|---|---|
| Communication Services | +0.0438 | +0.27 | +5.97 | 486 | 55 |
| Consumer Staples | +0.0323 | +0.23 | +5.03 | 486 | 71 |
| Health Care | +0.0295 | +0.23 | +5.11 | 486 | 183 |
| Information Technology | +0.0281 | +0.22 | +4.75 | 486 | 230 |
| Industrials | +0.0239 | +0.23 | +5.14 | 486 | 235 |
| Consumer Discretionary | +0.0192 | +0.17 | +3.72 | 486 | 191 |
| Energy | +0.0184 | +0.10 | +2.23 | 486 | 79 |
| Financials | +0.0159 | +0.15 | +3.22 | 486 | 222 |
| Utilities | +0.0155 | +0.10 | +2.29 | 486 | 54 |
| Materials | +0.0051 | +0.03 | +0.75 | 486 | 108 |
| Real Estate | +0.0037 | +0.03 | +0.66 | 486 | 102 |

## 6. Drift (PSI)

PSI of each feature's distribution in the later period against the earlier one, on **levels** and on **within-date percentile ranks**, over two window pairs. PSI > 0.25 is the usual 'the population has moved' threshold; > 0.10 is worth watching.

> **Read the two PSI columns together.** The headline PSI puts NaN in its own bin, so any feature whose coverage grew registers as 'unstable' even when the covered values never moved. The *_covered columns repeat the PSI on covered rows only; drift_verdict compares the two. Almost every EF feature fails the headline test purely because XBRL and 8-K coverage grew from near zero before 2009 to 20–70% after 2016 — that is a known, one-directional data-availability ramp, not a regime change in the feature itself. What would actually break a model is the *covered-only* PSI.

### 6.1 True distribution drift — covered-rows-only rank PSI > 0.25 (10)

| feature | rank PSI (raw) | rank PSI (covered) | cov 05-15 | cov 16-25 | IC | verdict |
|---|---|---|---|---|---|---|
| `fund_covered` | 6.409 | 6.409 | 1.0 | 1.0 | +0.0224 | true distribution drift |
| `earn_covered` | 5.856 | 5.856 | 1.0 | 1.0 | +0.0086 | true distribution drift |
| `cash_runway_q` | 2.739 | 4.973 | 0.307 | 0.69 | +0.0034 | true distribution drift |
| `hist_days` | 4.29 | 4.29 | 1.0 | 1.0 | -0.0045 | true distribution drift |
| `ins_nbuy_90` | 3.639 | 3.639 | 1.0 | 1.0 | +0.0037 | true distribution drift |
| `agreement_8k_90` | 2.082 | 2.082 | 1.0 | 1.0 | -0.0031 | true distribution drift |
| `fin_8k_90` | 1.558 | 1.558 | 1.0 | 1.0 | -0.0033 | true distribution drift |
| `n_8k_90` | 0.868 | 0.868 | 1.0 | 1.0 | +0.0024 | true distribution drift |
| `officer_8k_90` | 0.73 | 0.73 | 1.0 | 1.0 | +0.0023 | true distribution drift |
| `ins_net_90` | 0.678 | 0.678 | 1.0 | 1.0 | -0.0112 | true distribution drift |

Read that list carefully: `fund_covered`, `earn_covered`, `ins_net_90`, `ins_nbuy_90` and the four `*_8k_90` counters are **flags and counts that are never missing**, so the covered-only test cannot separate a data ramp from a real shift for them — and for all of them the shift *is* the ramp (`fund_covered` mean 0.00 in 2005 → 0.78 in 2025; Form 4 features are empty before 2015; the 8-K item counters grow with EDGAR's tagging). The reason this is survivable rather than fatal is the model's frame: a feature that is **constant within a date contributes nothing to a within-date ranking**, which is why `fund_covered` has no IC at all before 2009 and only becomes a ranker once part of the universe is covered and part is not. A pooled learner on *levels* would happily use these as a date proxy; a within-date rank model cannot. Keep the within-date framing, and start any EF-using fit no earlier than **2011** so the flags mean 'this company does not file' rather than 'EDGAR had not started tagging'.

### 6.2 Coverage-driven only (17) — headline PSI > 0.25 but covered-only PSI ≤ 0.10

`accruals_q`, `asset_growth_yoy`, `bm_pit`, `buyback_ttm`, `cfo_yield`, `earn_yield`, `gm_trend_yoy`, `gross_margin_q`, `log_mcap_pit`, `mcap_pit`, `ni_sue`, `op_margin_q`, `opm_trend_yoy`, `rev_yoy_q`, `sbc_mcap`, `share_chg_yoy`, `sue`

These are safe to use provided the model sees the coverage flag (`fund_covered`, `earn_covered`) so it can tell 'no filing' from 'a filing that says zero' — a plain median-fill would blend the two.

### 6.3 Largest coverage shifts, 2005–2015 → 2016–2025

| feature | cov 05-15 | cov 16-25 | Δ |
|---|---|---|---|
| `vix` | 0.0 | 0.96 | +0.960 |
| `spy_r_5d` | 0.0 | 0.959 | +0.959 |
| `spy_r_21d` | 0.0 | 0.952 | +0.952 |
| `vix_pct_252` | 0.0 | 0.92 | +0.920 |
| `asset_growth_yoy` | 0.391 | 0.845 | +0.454 |
| `ni_sue` | 0.293 | 0.738 | +0.445 |
| `accruals_q` | 0.293 | 0.706 | +0.413 |
| `op_margin_q` | 0.158 | 0.569 | +0.411 |
| `sue` | 0.307 | 0.71 | +0.403 |
| `cfo_yield` | 0.307 | 0.7 | +0.393 |
| `earn_yield` | 0.325 | 0.716 | +0.391 |
| `opm_trend_yoy` | 0.139 | 0.528 | +0.389 |
| `mcap_pit` | 0.407 | 0.795 | +0.388 |
| `log_mcap_pit` | 0.407 | 0.795 | +0.388 |
| `share_chg_yoy` | 0.372 | 0.755 | +0.383 |
| `cash_runway_q` | 0.307 | 0.69 | +0.383 |
| `bm_pit` | 0.377 | 0.751 | +0.374 |
| `sbc_mcap` | 0.304 | 0.675 | +0.371 |
| `rev_yoy_q` | 0.185 | 0.491 | +0.306 |
| `buyback_ttm` | 0.248 | 0.518 | +0.270 |
| `gross_margin_q` | 0.064 | 0.32 | +0.256 |
| `gm_trend_yoy` | 0.054 | 0.294 | +0.240 |

**Level-unstable (headline PSI > 0.25): 30** — `accruals_q`, `asset_growth_yoy`, `bm_pit`, `breadth_200`, `buyback_ttm`, `cash_runway_q`, `cfo_yield`, `debt_mcap`, `disp_21`, `earn_yield`, `ew_dd_252`, `ew_vol_21`, `gm_trend_yoy`, `gross_margin_q`, `hist_days`, `ins_net_90`, `log_mcap_pit`, `mcap_pit`, `newhigh_share`, `ni_sue`, `op_margin_q`, `opm_trend_yoy`, `rev_yoy_q`, `sbc_mcap`, `share_chg_yoy`, `spy_r_21d`, `spy_r_5d`, `sue`, `vix`, `vix_pct_252`. A level shift with a stable *rank* is harmless for a rank model — which is what this model is; the reverse would not be.

### 6.4 Is the core set still working? IC by era

Per-feature mean IC (floored, y21) by era. 'early/mid' are in-sample for the F block only where coverage exists; a feature that flips sign in 2022-2025 is a live risk for the 2025-09-> acceptance window, which this lane never touches.

| feature | 2005-09 | 2010-15 | 2016-21 | 2022-25 | recent−late | flips? |
|---|---|---|---|---|---|---|
| `sbc_mcap` | — | +0.0347 (t +6.1) | +0.0365 (t +5.0) | -0.0060 (t -0.6) | -0.0425 | ⚑ |
| `log_mcap_pit` | — | -0.0312 (t -5.3) | -0.0130 (t -1.6) | +0.0231 (t +2.5) | +0.0361 | ⚑ |
| `hist_days` | -0.0168 (t -3.4) | -0.0027 (t -0.7) | -0.0047 (t -0.7) | +0.0305 (t +3.5) | +0.0352 | ⚑ |
| `beta_63` | +0.0288 (t +2.1) | -0.0096 (t -0.7) | +0.0052 (t +0.4) | -0.0180 (t -1.0) | -0.0232 | ⚑ |
| `log_price` | -0.0573 (t -9.7) | -0.0170 (t -3.7) | -0.0059 (t -0.8) | +0.0166 (t +2.2) | +0.0225 | ⚑ |
| `rev_yoy_q` | — | +0.0231 (t +3.9) | +0.0193 (t +2.5) | -0.0028 (t -0.4) | -0.0221 | ⚑ |
| `dv_ratio_5_60` | -0.0086 (t -1.6) | -0.0082 (t -2.1) | -0.0114 (t -3.1) | +0.0049 (t +0.9) | +0.0163 | ⚑ |
| `log_dv20` | -0.0117 (t -2.5) | -0.0094 (t -2.2) | +0.0051 (t +1.0) | +0.0213 (t +3.4) | +0.0162 | ⚑ |
| `sec_rs_21d` | -0.0050 (t -0.7) | +0.0013 (t +0.2) | -0.0110 (t -1.8) | +0.0016 (t +0.2) | +0.0126 | ⚑ |
| `atr_pct14` | +0.0191 (t +1.4) | -0.0173 (t -1.3) | +0.0029 (t +0.2) | -0.0348 (t -2.2) | -0.0377 |  |
| `idio_vol_63` | +0.0108 (t +0.9) | -0.0203 (t -2.0) | -0.0043 (t -0.4) | -0.0395 (t -3.2) | -0.0352 |  |
| `cfo_yield` | — | +0.0105 (t +1.9) | +0.0093 (t +1.1) | +0.0319 (t +3.4) | +0.0226 |  |
| `overnight_21` | -0.0029 (t -0.5) | +0.0005 (t +0.1) | -0.0312 (t -4.7) | -0.0104 (t -1.1) | +0.0208 |  |
| `abn_vol_ear` | +0.0228 (t +4.8) | +0.0157 (t +3.3) | +0.0218 (t +4.5) | +0.0029 (t +0.5) | -0.0189 |  |
| `share_chg_yoy` | — | -0.0164 (t -3.3) | -0.0151 (t -2.4) | -0.0332 (t -4.8) | -0.0181 |  |
| `r_5d` | -0.0089 (t -1.1) | -0.0050 (t -0.7) | -0.0177 (t -2.2) | -0.0019 (t -0.2) | +0.0158 |  |
| `exp_days_to_earn` | -0.0043 (t -0.9) | -0.0111 (t -3.0) | -0.0074 (t -1.6) | -0.0206 (t -4.5) | -0.0132 |  |
| `r_2d` | +0.0011 (t +0.1) | -0.0050 (t -0.7) | -0.0189 (t -2.2) | -0.0087 (t -1.0) | +0.0102 |  |
| `sue` | — | +0.0219 (t +5.0) | +0.0056 (t +1.1) | +0.0149 (t +2.9) | +0.0093 |  |
| `ins_net_90` | — | -0.0547 (t -4.5) | -0.0101 (t -2.3) | -0.0012 (t -0.3) | +0.0089 |  |
| `fund_covered` | — | +0.0349 (t +7.3) | +0.0191 (t +3.0) | +0.0115 (t +1.9) | -0.0076 |  |
| `agreement_8k_90` | -0.0026 (t -0.7) | +0.0046 (t +1.7) | -0.0055 (t -3.1) | -0.0120 (t -5.7) | -0.0065 |  |
| `earn_covered` | -0.0113 (t -2.5) | +0.0262 (t +7.9) | +0.0088 (t +2.9) | +0.0039 (t +1.2) | -0.0049 |  |
| `fin_8k_90` | -0.0102 (t -3.0) | +0.0049 (t +1.9) | -0.0043 (t -2.4) | -0.0079 (t -3.6) | -0.0036 |  |
| `overnight_63` | -0.0111 (t -1.7) | +0.0041 (t +0.8) | -0.0211 (t -3.5) | -0.0187 (t -2.2) | +0.0024 |  |
| `buyback_ttm` | — | +0.0247 (t +4.7) | +0.0240 (t +4.4) | +0.0251 (t +5.6) | +0.0011 |  |
| `bbw_pct` | -0.0138 (t -2.4) | -0.0122 (t -2.6) | -0.0056 (t -1.1) | -0.0066 (t -1.2) | -0.0010 |  |
| `earn_recent` | -0.0012 (t -0.3) | -0.0090 (t -3.0) | -0.0031 (t -1.1) | -0.0021 (t -0.7) | +0.0010 |  |
| `days_since_maxvol_63` | -0.0030 (t -1.0) | +0.0073 (t +2.8) | +0.0057 (t +2.5) | +0.0051 (t +1.7) | -0.0006 |  |
| `ew_r_63d` | — | — | — | — | n/a |  |
| `vix_pct_252` | — | — | — | — | n/a |  |

**The 8-feature linear score, same eras:** early +0.0455 (t +9.2) · mid +0.0640 (t +12.4) · late +0.0329 (t +6.8) · recent +0.0173 (t +3.2).

**Core features whose 2022–2025 IC has the opposite sign to their full-sample IC (9):** `sbc_mcap`, `log_mcap_pit`, `hist_days`, `beta_63`, `log_price`, `rev_yoy_q`, `dv_ratio_5_60`, `log_dv20`, `sec_rs_21d`. These are not grounds for dropping them — a 4-year window is ~200 weekly cohorts and the standard error is wide — but they are the features to watch first if the walk-forward underperforms in the late folds, and the reason the model should not be fitted on 2010–2021 alone.

## 7. Recommendation

### 7.1 Core set — 31 features (20 A / 11 EF)

Selection rule (stated before the numbers were read): structural conditioning features kept by name (trees need them even at IC~0); then cluster representatives with |t|>=2, month-block CI excluding 0, coverage>=0.30; then up to 6 EF features that keep signal against the residual of an A-only score; cap 40.

| # | feature | why |
|---|---|---|
| 1 | `atr_pct14` | STRUCTURAL - risk denominator of the production rule (score/ATR14%) and the main conditioning axis |
| 2 | `log_dv20` | STRUCTURAL - liquidity floor and cost proxy; conditions every other signal [structural override: rho 0.83 with the cluster representative `log_mcap_pit`, but coverage 1.00 vs 0.61 and it is the conditioning axis the production rule needs] |
| 3 | `log_mcap_pit` | STRUCTURAL - PIT size; the classic conditioning variable and an EF-block anchor |
| 4 | `beta_63` | STRUCTURAL - market exposure of the basket; needed to avoid a beta-only book |
| 5 | `idio_vol_63` | STRUCTURAL - idiosyncratic risk, separates true alpha rank from noise rank [structural override: rho 0.87 with the cluster representative `atr_pct14`, but coverage 1.00 vs 1.00 and it is the conditioning axis the production rule needs] |
| 6 | `log_price` | STRUCTURAL - price level ($5 floor, tick/spread regime) |
| 7 | `hist_days` | STRUCTURAL - listing age (IPO effect, and gates the long-window features) |
| 8 | `ew_r_63d` | STRUCTURAL - regime as a feature (no hard gate) - trend state of the universe |
| 9 | `vix_pct_252` | STRUCTURAL - regime as a feature - volatility state |
| 10 | `sec_rs_21d` | STRUCTURAL - industry momentum (the X block); also enforces the one-name-per-industry rule [structural override: rho 0.94 with the cluster representative `r_21d`, but coverage 1.00 vs 1.00 and it is the conditioning axis the production rule needs] |
| 11 | `buyback_ttm` | EF | IC +0.0245 (t +7.9, 14/16 yrs, CI [+0.0148,+0.0330]), cov 0.39, survives ATR+size, rising in horizon |
| 12 | `abn_vol_ear` | EF | IC +0.0172 (t +6.8, 16/21 yrs, CI [+0.0085,+0.0246]), cov 0.48, survives ATR+size, rising in horizon |
| 13 | `fund_covered` | EF | IC +0.0224 (t +6.7, 12/17 yrs, CI [+0.0102,+0.0328]), cov 1.00, survives ATR+size, WATCH covered-rank-PSI 6.41, rising in horizon |
| 14 | `sbc_mcap` | EF | IC +0.0258 (t +5.9, 13/16 yrs, CI [+0.0117,+0.0403]), cov 0.50, survives ATR+size, rising in horizon |
| 15 | `share_chg_yoy` | EF | IC -0.0198 (t -5.7, 4/17 yrs, CI [-0.0296,-0.0081]), cov 0.57, survives ATR+size, falling in horizon |
| 16 | `sue` | EF | IC +0.0137 (t +4.8, 12/16 yrs, CI [+0.0032,+0.0221]), cov 0.52, survives ATR+size, rising in horizon |
| 17 | `earn_covered` | A | IC +0.0086 (t +4.6, 13/21 yrs, CI [+0.0031,+0.0155]), cov 1.00, WATCH covered-rank-PSI 5.86, rising in horizon |
| 18 | `exp_days_to_earn` | A | IC -0.0097 (t -4.4, 6/21 yrs, CI [-0.0159,-0.0038]), cov 0.48, hump/mixed in horizon |
| 19 | `overnight_63` | A | IC -0.0127 (t -4.1, 9/21 yrs, CI [-0.0232,-0.0043]), cov 1.00, falling in horizon |
| 20 | `overnight_21` | A | IC -0.0124 (t -4.1, 8/21 yrs, CI [-0.0217,-0.0046]), cov 1.00, survives ATR+size, falling in horizon |
| 21 | `rev_yoy_q` | EF | IC +0.0150 (t +3.7, 10/17 yrs, CI [+0.0020,+0.0283]), cov 0.35, rising in horizon |
| 22 | `ins_net_90` | A | IC -0.0112 (t -3.7, 3/11 yrs, CI [-0.0208,-0.0001]), cov 1.00, WATCH covered-rank-PSI 0.68, falling in horizon |
| 23 | `bbw_pct` | A | IC -0.0086 (t -3.4, 7/21 yrs, CI [-0.0162,-0.0017]), cov 1.00, falling in horizon |
| 24 | `dv_ratio_5_60` | A | IC -0.0072 (t -3.4, 7/21 yrs, CI [-0.0136,-0.0012]), cov 1.00, rising in horizon |
| 25 | `cfo_yield` | EF | IC +0.0151 (t +3.3, 9/16 yrs, CI [+0.0006,+0.0299]), cov 0.52, rising in horizon |
| 26 | `days_since_maxvol_63` | A | IC +0.0040 (t +3.0, 15/21 yrs, CI [+0.0003,+0.0079]), cov 1.00, falling in horizon |
| 27 | `r_5d` | A | IC -0.0100 (t -2.6, 9/21 yrs, CI [-0.0181,-0.0027]), cov 1.00, rising in horizon |
| 28 | `r_2d` | A | IC -0.0096 (t -2.5, 4/21 yrs, CI [-0.0180,-0.0017]), cov 1.00, rising in horizon |
| 29 | `earn_recent` | A | IC -0.0041 (t -2.4, 8/21 yrs, CI [-0.0074,-0.0002]), cov 0.49, falling in horizon |
| 30 | `agreement_8k_90` | EF | incremental over A: resid IC -0.0074 (t -5.4), cov 1.00 |
| 31 | `fin_8k_90` | EF | incremental over A: resid IC -0.0067 (t -5.2), cov 1.00 |

### 7.2 Dropped — 93 features

**redundant (36)** — `r_10d` (|rho| 0.64 with r_21d); `r_63d` (|rho| 0.67 with rng52w_pos); `r_126d` (|rho| 0.77 with rng52w_pos); `r_252d` (|rho| 0.95 with r_12_1); `px_sma20` (|rho| 0.81 with r_21d); `px_sma50` (|rho| 0.85 with r_21d); `px_sma200` (|rho| 0.86 with rng52w_pos); `sma50_slope` (|rho| 0.61 with rng52w_pos); `sma200_slope` (|rho| 0.87 with r_12_1); `px_52wh` (|rho| 0.91 with rng52w_pos); `rvol_10` (|rho| 0.83 with atr_pct14); `rvol_21` (|rho| 0.90 with atr_pct14); `rvol_63` (|rho| 0.91 with atr_pct14); `rvol_252` (|rho| 0.89 with atr_pct14); `park_vol_21` (|rho| 0.96 with atr_pct14); `max_ret_21` (|rho| 0.72 with atr_pct14); `min_ret_21` (|rho| 0.76 with atr_pct14); `up_share_21` (|rho| 0.82 with obv_slope_20); `rvol5` (|rho| 0.96 with dv_ratio_5_60); `updown_vol_20` (|rho| 1.00 with obv_slope_20); `amihud_21` (|rho| 0.85 with log_mcap_pit); `intraday_21` (|rho| 0.81 with r_21d); `resid_mom_6_1` (|rho| 0.62 with rng52w_pos); `rs_1w` (|rho| 1.00 with r_5d); `rs_1m` (|rho| 1.00 with r_21d); `rs_3m` (|rho| 0.67 with rng52w_pos); `rs_6m` (|rho| 0.77 with rng52w_pos); `mom_score` (|rho| 0.78 with rng52w_pos); `cs_atr_rank` (|rho| 1.00 with atr_pct14); `cs_dv_rank` (|rho| 0.83 with log_mcap_pit); `days_since_earn` (|rho| 1.00 with exp_days_to_earn); `ear5` (|rho| 0.85 with ear); `days_since_ear` (|rho| 0.88 with exp_days_to_earn); `n_8k_90` (|rho| 0.89 with earn_covered); `ni_sue` (|rho| 0.87 with sue); `mcap_pit` (|rho| 1.00 with log_mcap_pit)

**no univariate signal (28)** — `r_1d` (IC -0.0046, t -1.3); `r_21d` (IC -0.0074, t -1.9); `rng52w_pos` (IC +0.0073, t +1.4); `px_20dh` (IC -0.0038, t -0.8); `vol_ratio_10_63` (IC -0.0036, t -1.6); `vol_ratio_21_252` (IC -0.0043, t -1.5); `gap_vol_21` (IC -0.0024, t -0.5); `skew_63` (IC -0.0037, t -1.8); `kurt_63` (IC +0.0026, t +1.3); `volvol_63` (IC +0.0037, t +1.7); `clv_1d` (IC -0.0006, t -0.2); `gap_1d` (IC -0.0066, t -1.8); `range_pct_1d` (IC -0.0039, t -0.8); `up_share_10` (IC -0.0026, t -0.9); `streak` (IC -0.0038, t -1.4); `obv_slope_20` (IC -0.0043, t -1.5); `vol_z_1d` (IC -0.0016, t -0.9); `max_dd_63` (IC -0.0033, t -0.6); `accel` (IC -0.0062, t -1.6); `sec_r_5d` (IC -0.0059, t -1.4); `ear` (IC +0.0001, t +0.1); `ear_recent` (IC -0.0010, t -0.8); `officer_8k_90` (IC +0.0023, t +1.8); `op_margin_q` (IC -0.0016, t -0.3); `asset_growth_yoy` (IC +0.0036, t +1.1); `accruals_q` (IC -0.0023, t -0.9); `cash_runway_q` (IC +0.0034, t +1.1); `bm_pit` (IC +0.0026, t +0.6)

**below the 40-feature cap (12)** — `r_12_1` (below the 40-feature cap (IC +0.0113, t +2.1)); `px_52wl` (below the 40-feature cap (IC +0.0095, t +2.1)); `px_ath` (below the 40-feature cap (IC +0.0164, t +3.1)); `days_since_52wh` (below the 40-feature cap (IC -0.0108, t -2.6)); `n_3sig_vol_21` (below the 40-feature cap (IC -0.0037, t -2.5)); `sec_r_21d` (below the 40-feature cap (IC -0.0087, t -2.0)); `sec_breadth_50` (below the 40-feature cap (IC -0.0085, t -2.0)); `earn_window` (below the 40-feature cap (IC +0.0057, t +3.1)); `ins_nbuy_90` (below the 40-feature cap (IC +0.0037, t +2.1)); `opm_trend_yoy` (below the 40-feature cap (IC +0.0078, t +2.7)); `earn_yield` (below the 40-feature cap (IC +0.0146, t +3.3)); `debt_mcap` (below the 40-feature cap (IC +0.0089, t +2.0))

**date-level (12)** — `ew_r_5d` (constant within a date, no cross-sectional IC (kept only where named structural)); `ew_r_21d` (constant within a date, no cross-sectional IC (kept only where named structural)); `ew_vol_21` (constant within a date, no cross-sectional IC (kept only where named structural)); `ew_dd_252` (constant within a date, no cross-sectional IC (kept only where named structural)); `breadth_50` (constant within a date, no cross-sectional IC (kept only where named structural)); `breadth_200` (constant within a date, no cross-sectional IC (kept only where named structural)); `disp_21` (constant within a date, no cross-sectional IC (kept only where named structural)); `share_up_1d` (constant within a date, no cross-sectional IC (kept only where named structural)); `newhigh_share` (constant within a date, no cross-sectional IC (kept only where named structural)); `spy_r_5d` (constant within a date, no cross-sectional IC (kept only where named structural)); `spy_r_21d` (constant within a date, no cross-sectional IC (kept only where named structural)); `vix` (constant within a date, no cross-sectional IC (kept only where named structural))

**coverage 0.21 < 0.30; missingness rank gap -0.0142 (1)** — `gross_margin_q` (coverage 0.21 < 0.30; missingness rank gap -0.0142 (t -8.6) -> carried by fund_covered/ear_recent instead)

**coverage 0.19 < 0.30; missingness rank gap -0.0141 (1)** — `gm_trend_yoy` (coverage 0.19 < 0.30; missingness rank gap -0.0141 (t -8.5) -> carried by fund_covered/ear_recent instead)

**coverage 0.19 < 0.30; missingness rank gap +0.0008 (1)** — `issuance_ttm` (coverage 0.19 < 0.30; missingness rank gap +0.0008 (t +0.7) -> carried by fund_covered/ear_recent instead)

**coverage 0.26 < 0.30; missingness rank gap -0.0077 (1)** — `sales_yield` (coverage 0.26 < 0.30; missingness rank gap -0.0077 (t -6.2) -> carried by fund_covered/ear_recent instead)

**coverage 0.22 < 0.30; missingness rank gap -0.0090 (1)** — `rd_mcap` (coverage 0.22 < 0.30; missingness rank gap -0.0090 (t -4.5) -> carried by fund_covered/ear_recent instead)

### 7.3 Data-criticality order for monitoring

Ranked by how much of the core set a source carries, weighted by the |IC| it contributes and by its coverage fragility (a thin source that many core features depend on is the top risk). Break the source at the top and the model stops; break the one at the bottom and it degrades.

| # | source | core features | sum abs IC | worst coverage | features |
|---|---|---|---|---|---|
| 1 | SEC XBRL companyfacts (PIT fundamentals) | 8 | 0.150 | 0.35 | `log_mcap_pit`, `buyback_ttm`, `fund_covered`, `sbc_mcap`, `share_chg_yoy`, `sue`, `rev_yoy_q`, `cfo_yield` |
| 2 | price/volume panel (TradingView) | 13 | 0.109 | 1.00 | `atr_pct14`, `log_dv20`, `beta_63`, `idio_vol_63`, `log_price`, `hist_days`, `overnight_63`, `overnight_21`, `bbw_pct`, `dv_ratio_5_60` … |
| 3 | earnings calendar (panel) | 3 | 0.022 | 0.48 | `earn_covered`, `exp_days_to_earn`, `earn_recent` |
| 4 | SEC 8-K full index (item flags) | 2 | 0.006 | 1.00 | `agreement_8k_90`, `fin_8k_90` |
| 5 | SEC 8-K item 2.02 (earnings reaction) | 1 | 0.017 | 0.48 | `abn_vol_ear` |
| 6 | SPY / VIX series | 1 | 0.000 | 0.52 | `vix_pct_252` |
| 7 | SEC Form 4 (insider) | 1 | 0.011 | 1.00 | `ins_net_90` |
| 8 | sector map x price panel | 1 | 0.005 | 1.00 | `sec_rs_21d` |
| 9 | EW index (derived from the price panel) | 1 | 0.000 | 1.00 | `ew_r_63d` |

