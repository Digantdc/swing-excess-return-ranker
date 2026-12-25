# M-022 v2 — global coverage report (full walk-forward)

> **Superseded in part on 2026-12-25.** The champion below, `G_pooled`, read the split-adjusted share price, which carries later splits into old rows. `G_pooled_noP` (85 inputs) serves instead: rank correlation +0.041 [+0.023, +0.058]
> across the 21 markets, and no market passes the gates for a list (India +0.66 and Korea +0.68 per entry against +0.80). Figures by market: `docs/CHG_M-022_2026-12-23_nonus_price.md`. The tables below stay as the record of the September run.

Source `results/walkforward_global.json`; dataset `data/dataset_global.parquet` built 2026-09-17 05:24 (6,889,428 rows, 22 markets, 86 features pre-ranked within (market, date)). Protocol SPEC §4.2: expanding annual refits, OOS 2019–2025 (cutoff 1 Jan − 90 days), acceptance 2025-09→ fitted through 2025-06; floors USD 5M/day and USD 1 (US $10M/$5); production selection = top-10 by score/ATR14, one per sector, per market; month-block bootstrap CIs.

**Survivorship.** Every non-US universe is today's listing (TradingView dashboard panel, no delistings) — an upward bias on absolute returns and on any 'avoid distress' signal; the claims below are about *relative* ranking quality only, and V-S1 (SPEC §4.2) quantifies the inflation on the US rows.

## 1. Data per market

| market | rows | names | names/date ≥ USD 5M (median / last) | first cohort | index | ccy |
|---|---|---|---|---|---|---|
| Australia | 109,804 | 266 | 106 / 139 | 2016-09-02 | ASX:XJO | AUD |
| Canada | 147,778 | 352 | 143 / 196 | 2016-09-07 | TSX:TSX | CAD |
| China | 2,077,545 | 4861 | 2509 / 3443 | 2016-07-01 | SSE:000001 | CNY |
| Denmark | 19,532 | 38 | 22 / 26 | 2016-10-07 | OMXCOP:OMXC25 | DKK |
| Finland | 14,470 | 35 | 16 / 15 | 2016-10-21 | OMXHEX:OMXH25 | EUR |
| France | 70,219 | 139 | 79 / 71 | 2016-12-16 | EURONEXT:PX1 | EUR |
| Germany | 72,516 | 168 | 79 / 74 | 2016-11-28 | XETR:DAX | EUR |
| Hong Kong | 162,338 | 598 | 170 / 258 | 2016-07-04 | HSI:HSI | HKD |
| India | 238,695 | 900 | 229 / 298 | 2016-07-25 | NSE:NIFTY | INR |
| Italy | 41,363 | 102 | 42 / 46 | 2016-07-01 | INDEX:FTSEMIB | EUR |
| Japan | 577,996 | 1351 | 536 / 652 | 2016-07-01 | TVC:NI225 | JPY |
| Korea | 215,588 | 545 | 212 / 247 | 2016-07-01 | KRX:KOSPI | KRW |
| Netherlands | 27,941 | 55 | 32 / 34 | 2016-12-23 | EURONEXT:AEX | EUR |
| Norway | 24,006 | 74 | 19 / 28 | 2016-09-30 | OSL:OBX | NOK |
| Poland | 15,795 | 43 | 12 / 23 | 2016-10-03 | GPW:WIG20 | PLN |
| Singapore | 24,123 | 69 | 26 / 29 | 2016-10-05 | TVC:STI | SGD |
| Spain | 28,397 | 69 | 31 / 31 | 2016-12-23 | BME:IBC | EUR |
| Sweden | 52,952 | 154 | 42 / 43 | 2016-10-21 | OMXSTO:OMXS30 | SEK |
| Switzerland | 56,758 | 124 | 57 / 65 | 2016-10-24 | SIX:SMI | CHF |
| Taiwan | 217,234 | 679 | 224 / 313 | 2016-07-01 | TWSE:TAIEX | TWD |
| UK | 132,927 | 305 | 127 / 148 | 2016-11-14 | FTSE:UKX | GBP |

## 2. Configurations — pooled non-US rank IC (mean of per-(market, date) ICs)

| config | kind | train markets | non-US IC | 95% CI | US IC | non-US lists mean excess/entry |
|---|---|---|---|---|---|---|
| G_bench_random | random | all | +0.0013 | [-0.0021, +0.0048] | -0.0005 | -0.28% |
| G_bench_atr | bench | all | -0.0213 | [-0.0481, +0.0053] | -0.0233 | -0.18% |
| G_bench_rev1m | bench | all | +0.0140 | [-0.0024, +0.0309] | +0.0122 | -0.27% |
| G_bench_mom121 | bench | all | +0.0251 | [-0.0009, +0.0528] | +0.0203 | +0.12% |
| G_bench_resid | bench | all | +0.0105 | [-0.0112, +0.0304] | +0.0086 | -0.01% |
| G_ridge_pooled | ridge | all | +0.0229 | [+0.0110, +0.0336] | +0.0030 | +0.02% |
| G_transfer_US | xgb_reg | US | +0.0239 | [+0.0089, +0.0402] | +0.0158 | +0.12% |
| G_pooled | xgb_reg | all | +0.0472 | [+0.0303, +0.0628] | +0.0295 | +0.35% |
| G_pooled_exUS | xgb_reg | Australia, Canada, China, Denmark, Finland, France, Germany, Hong Kong, India, Italy, Japan, Korea, Netherlands, Norway, Poland, Singapore, Spain, Sweden, Switzerland, Taiwan, UK | +0.0395 | [+0.0199, +0.0592] | +0.0148 | +0.19% |
| G_pooled_hl4 | xgb_reg | all · hl 4.0y | +0.0451 | [+0.0285, +0.0605] | +0.0267 | +0.25% |
| G_pooled_mkcat | xgb_reg | all | +0.0471 | [+0.0305, +0.0635] | +0.0303 | +0.32% |
| G_pm_China | xgb_reg | China | +0.1045 | [+0.0791, +0.1292] | n/a | n/a |
| G_pm_Japan | xgb_reg | Japan | +0.0193 | [-0.0020, +0.0402] | n/a | n/a |
| G_pm_India | xgb_reg | India | +0.0358 | [+0.0095, +0.0638] | n/a | n/a |
| G_pm_Hong_Kong | xgb_reg | Hong Kong | +0.0354 | [+0.0113, +0.0609] | n/a | n/a |
| G_pm_Taiwan | xgb_reg | Taiwan | +0.0328 | [+0.0075, +0.0570] | n/a | n/a |
| G_pm_Korea | xgb_reg | Korea | +0.0270 | [+0.0052, +0.0469] | n/a | n/a |
| G_pm_Canada | xgb_reg | Canada | +0.0165 | [-0.0143, +0.0439] | n/a | n/a |

**Champion by the pre-registered rule (SPEC §4.2):** `G_pooled`; per-market overrides: none.

## 3. Per-market results — `G_pooled` (OOS pooled) and the benchmark ladder

| market | names/date | IC | 95% CI | yrs>0 | top-10 excess/entry | 95% CI | median | vs index | ATR med | 3×ATR-stop | accept IC | accept excess | S1g | S2g | S5g | status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| China | 2236 | +0.0941 | [+0.0675, +0.1146] | 7/7 | +0.21% | [-0.77, +1.08]% | -0.62% | +0.67% | 3.3% | +1.33% | +0.1097 | +0.64% | 1 | 0 | 1 | SIGNAL-ONLY |
| US | 1658 | +0.0295 | [+0.0070, +0.0546] | 6/7 | +0.54% | [-0.33, +1.37]% | -0.62% | +0.26% | 2.1% | +1.45% | +0.0167 | -1.02% | 1 | 0 | 0 | SIGNAL-ONLY |
| Japan | 503 | +0.0431 | [+0.0196, +0.0711] | 6/7 | +0.63% | [+0.09, +1.15]% | -0.03% | +0.46% | 2.3% | +1.43% | +0.0534 | +0.54% | 1 | 0 | 1 | SIGNAL-ONLY |
| Taiwan | 203 | +0.0281 | [+0.0042, +0.0529] | 6/7 | -0.34% | [-1.08, +0.41]% | -1.33% | -0.23% | 2.5% | +1.24% | +0.0371 | -2.41% | 1 | 0 | 0 | SIGNAL-ONLY |
| Korea | 193 | +0.0675 | [+0.0468, +0.0908] | 7/7 | +1.05% | [+0.27, +1.76]% | -1.04% | +1.96% | 3.5% | +2.69% | +0.0231 | -0.83% | 1 | 1 | 0 | COVERED |
| India | 185 | +0.0374 | [+0.0136, +0.0607] | 7/7 | +1.10% | [+0.54, +1.68]% | -0.43% | +1.58% | 3.3% | +2.23% | +0.0732 | +1.75% | 1 | 1 | 1 | COVERED |
| Hong Kong | 156 | +0.0315 | [+0.0032, +0.0581] | 6/7 | +0.82% | [+0.14, +1.53]% | -0.18% | +1.33% | 3.6% | +1.31% | +0.0749 | +0.69% | 1 | 1 | 1 | COVERED |
| Canada | 132 | +0.0510 | [+0.0237, +0.0793] | 7/7 | +0.65% | [+0.19, +1.10]% | -0.15% | +0.98% | 1.9% | +1.61% | +0.0836 | -0.27% | 1 | 0 | 0 | SIGNAL-ONLY |
| UK | 118 | +0.0354 | [+0.0071, +0.0648] | 6/7 | +0.48% | [-0.04, +0.99]% | +0.69% | +0.31% | 2.3% | +0.90% | +0.0160 | +0.52% | 1 | 0 | 1 | SIGNAL-ONLY |
| Australia | 101 | +0.0245 | [+0.0023, +0.0516] | 5/7 | +0.07% | [-0.35, +0.45]% | -0.07% | +0.21% | 2.2% | +0.76% | -0.0076 | -0.36% | 1 | 0 | 0 | SIGNAL-ONLY |
| Germany | 78 | +0.0417 | [+0.0136, +0.0711] | 5/7 | +0.58% | [+0.07, +1.11]% | +0.22% | +0.07% | 2.1% | +0.99% | +0.0546 | +0.43% | 1 | 0 | 1 | SIGNAL-ONLY |
| France | 77 | +0.0769 | [+0.0507, +0.1043] | 7/7 | +0.65% | [+0.27, +1.09]% | +0.60% | +0.28% | 2.1% | +0.85% | +0.0558 | +0.83% | 1 | 0 | 1 | SIGNAL-ONLY |
| Switzerland | 52 | +0.0643 | [+0.0354, +0.0960] | 7/7 | +0.18% | [-0.18, +0.54]% | +0.10% | +0.37% | 2.0% | +0.74% | -0.0290 | +0.14% | 1 | 0 | 1 | SIGNAL-ONLY |
| Sweden | 42 | +0.0208 | [-0.0164, +0.0525] | 5/7 | +0.06% | [-0.39, +0.57]% | -0.32% | +0.11% | 2.4% | +0.91% | +0.0687 | +0.70% | 0 | 0 | 1 | NOT FIT |
| Italy | 40 | +0.0599 | [+0.0232, +0.0979] | 7/7 | +0.14% | [-0.26, +0.49]% | -0.06% | +0.02% | 2.2% | +0.99% | +0.1296 | +1.53% | 1 | 0 | 1 | SIGNAL-ONLY |
| Netherlands | 30 | +0.0355 | [-0.0256, +0.0910] | 5/7 | -0.26% | [-0.70, +0.19]% | -0.10% | -0.42% | 2.2% | +0.63% | +0.1037 | +1.07% | 0 | 0 | 1 | NOT FIT |
| Spain | 29 | +0.0133 | [-0.0668, +0.0949] | 3/6 | -0.04% | [-0.29, +0.26]% | -0.34% | -0.22% | 2.2% | +0.53% | +0.0280 | -0.08% | 0 | 0 | 0 | NOT FIT |
| Singapore | 25 | +0.0061 | [-0.1062, +0.1080] | 1/3 | +0.04% | [-0.29, +0.34]% | -0.26% | -0.20% | 1.8% | +0.45% | -0.0710 | -0.14% | 0 | 0 | 0 | NOT FIT |

### Benchmark ladder by market (pooled IC; production-rule excess/entry in brackets)

| market | random | atr | rev1m | mom121 | resid | G_pooled |
|---|---|---|---|---|---|---|
| China | -0.001 (-0.5%) | -0.081 (-1.2%) | +0.082 (-0.3%) | -0.005 (-0.2%) | -0.015 (-0.8%) | +0.094 (+0.2%) |
| US | -0.000 (-0.7%) | -0.023 (-0.2%) | +0.012 (+0.5%) | +0.020 (+1.9%) | +0.009 (+0.5%) | +0.030 (+0.5%) |
| Japan | -0.001 (-0.2%) | -0.011 (-0.0%) | +0.029 (-0.4%) | -0.010 (+0.2%) | -0.006 (+0.1%) | +0.043 (+0.6%) |
| Taiwan | +0.000 (-1.0%) | -0.007 (-0.5%) | +0.028 (-0.6%) | -0.003 (-0.1%) | -0.006 (+0.3%) | +0.028 (-0.3%) |
| Korea | +0.002 (-0.8%) | -0.056 (-0.1%) | +0.025 (-0.6%) | +0.016 (-0.2%) | +0.005 (-0.4%) | +0.068 (+1.0%) |
| India | +0.004 (-0.3%) | -0.010 (+0.0%) | +0.013 (-0.1%) | +0.024 (+0.4%) | +0.018 (+0.1%) | +0.037 (+1.1%) |
| Hong Kong | -0.010 (-0.2%) | -0.024 (-0.1%) | +0.003 (-0.6%) | +0.036 (+1.3%) | +0.021 (+0.6%) | +0.031 (+0.8%) |
| Canada | +0.002 (-0.4%) | -0.006 (-0.3%) | +0.001 (-0.5%) | +0.012 (+0.1%) | -0.003 (-0.1%) | +0.051 (+0.6%) |
| UK | +0.004 (-0.1%) | -0.028 (+0.2%) | +0.011 (-0.3%) | +0.014 (-0.0%) | +0.024 (+0.1%) | +0.035 (+0.5%) |
| Australia | +0.004 (+0.0%) | -0.002 (+0.1%) | +0.005 (-0.3%) | +0.022 (-0.2%) | +0.002 (-0.3%) | +0.025 (+0.1%) |
| Germany | +0.012 (-0.1%) | -0.011 (-0.2%) | +0.000 (-0.2%) | +0.053 (+0.7%) | +0.029 (+0.3%) | +0.042 (+0.6%) |
| France | -0.004 (-0.1%) | -0.026 (-0.3%) | +0.020 (-0.1%) | +0.045 (+0.3%) | +0.022 (+0.0%) | +0.077 (+0.7%) |
| Switzerland | +0.002 (-0.1%) | -0.012 (-0.2%) | +0.013 (-0.0%) | +0.026 (-0.3%) | +0.017 (-0.1%) | +0.064 (+0.2%) |
| Sweden | -0.004 (-0.2%) | -0.036 (-0.0%) | +0.009 (-0.2%) | +0.039 (-0.1%) | +0.015 (-0.1%) | +0.021 (+0.1%) |
| Italy | +0.011 (-0.3%) | +0.015 (-0.2%) | +0.004 (-0.2%) | +0.036 (-0.1%) | -0.003 (-0.1%) | +0.060 (+0.1%) |
| Netherlands | -0.007 (-0.3%) | -0.006 (-0.1%) | -0.026 (-0.2%) | +0.125 (-0.0%) | +0.033 (-0.2%) | +0.036 (-0.3%) |
| Spain | +0.015 (-0.2%) | -0.064 (-0.3%) | -0.067 (-0.2%) | +0.041 (+0.1%) | +0.051 (+0.1%) | +0.013 (-0.0%) |
| Singapore | -0.088 (+0.1%) | -0.134 (+0.2%) | -0.068 (+0.3%) | -0.068 (+0.3%) | +0.063 (+0.2%) | +0.006 (+0.0%) |

### Per-market fits vs the champion (same market, same folds)

| market | per-market IC | CI | champion IC | top-10 excess (pm / champion) |
|---|---|---|---|---|
| China | +0.1045 | [+0.0791, +0.1292] | +0.0941 | +0.17% / +0.21% |
| Japan | +0.0193 | [-0.0020, +0.0402] | +0.0431 | +0.04% / +0.63% |
| India | +0.0358 | [+0.0095, +0.0638] | +0.0374 | +0.41% / +1.10% |
| Hong Kong | +0.0354 | [+0.0113, +0.0609] | +0.0315 | +0.75% / +0.82% |
| Taiwan | +0.0328 | [+0.0075, +0.0570] | +0.0281 | -0.16% / -0.34% |
| Korea | +0.0270 | [+0.0052, +0.0469] | +0.0675 | +0.81% / +1.05% |
| Canada | +0.0165 | [-0.0143, +0.0439] | +0.0510 | -0.20% / +0.65% |

## 4. IC by year — champion, per market

| market | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | accept |
|---|---|---|---|---|---|---|---|---|
| China | +0.072 | +0.141 | +0.035 | +0.070 | +0.090 | +0.153 | +0.098 | +0.110 |
| US | +0.065 | +0.030 | +0.011 | -0.005 | +0.021 | +0.047 | +0.042 | +0.017 |
| Japan | +0.056 | +0.033 | -0.026 | +0.049 | +0.076 | +0.063 | +0.055 | +0.053 |
| Taiwan | -0.007 | +0.038 | +0.004 | +0.030 | +0.041 | +0.040 | +0.060 | +0.037 |
| Korea | +0.051 | +0.040 | +0.027 | +0.087 | +0.096 | +0.082 | +0.103 | +0.023 |
| India | +0.050 | +0.048 | +0.068 | +0.005 | +0.050 | +0.007 | +0.032 | +0.073 |
| Hong Kong | -0.001 | +0.010 | +0.021 | +0.099 | +0.050 | +0.008 | +0.036 | +0.075 |
| Canada | +0.059 | +0.112 | +0.049 | +0.060 | +0.006 | +0.023 | +0.047 | +0.084 |
| UK | +0.045 | -0.002 | +0.052 | +0.001 | +0.063 | +0.020 | +0.085 | +0.016 |
| Australia | +0.042 | -0.017 | +0.011 | +0.017 | -0.003 | +0.084 | +0.044 | -0.008 |
| Germany | +0.051 | +0.048 | -0.009 | -0.004 | +0.021 | +0.071 | +0.151 | +0.055 |
| France | +0.061 | +0.076 | +0.130 | +0.044 | +0.030 | +0.093 | +0.120 | +0.056 |
| Switzerland | +0.115 | +0.081 | +0.093 | +0.020 | +0.010 | +0.064 | +0.070 | -0.029 |
| Sweden | +0.068 | +0.054 | +0.068 | -0.046 | -0.035 | +0.016 | +0.019 | +0.069 |
| Italy | +0.056 | +0.054 | +0.005 | +0.046 | +0.013 | +0.149 | +0.113 | +0.130 |
| Netherlands | +0.094 | -0.158 | +0.047 | +0.012 | -0.059 | +0.196 | +0.137 | +0.104 |
| Spain | n/a | -0.108 | +0.215 | -0.128 | -0.073 | +0.044 | +0.148 | +0.028 |
| Singapore | n/a | +0.138 | -0.031 | -0.058 | n/a | n/a | n/a | -0.071 |

## 5. Coverage verdict (developer gates) and the independent validation rating

COVERED (S1g ∧ S2g ∧ ≥ 60 names/date): Hong Kong, India, Korea

SIGNAL-ONLY (S1g only): Australia, Canada, China, France, Germany, Italy, Japan, Switzerland, Taiwan, UK, US

NOT FIT: Netherlands, Singapore, Spain, Sweden

NOT MEASURABLE (no (market, date) cell with more than 30 floored names — IC undefined): Denmark, Finland, Norway, Poland

Independent validation (docs/VAL_M-022_v2.md (Lane V3 / V3b, 2026-09-17)) — what each market's scores may be used for:

| market | rating | use |
|---|---|---|
| India | FIT WITH CONDITIONS | list |
| Korea | FIT WITH CONDITIONS | list |
| Japan | FIT WITH CONDITIONS — ranking only | ranking-only |
| Canada | FIT WITH CONDITIONS — ranking only | ranking-only |
| France | FIT WITH CONDITIONS — ranking only | ranking-only |
| Switzerland | FIT WITH CONDITIONS — ranking only | ranking-only |
| Italy | FIT WITH CONDITIONS — ranking only | ranking-only |
| UK | FIT WITH CONDITIONS — ranking only | ranking-only |
| Hong Kong | NOT FIT | none — a free 12-1 momentum rule beats it on both legs (IC +0.036 vs +0.031; list +1.27% vs +0.82%) — F-V3-12 / U2-3 |
| Germany | NOT FIT | none — beaten by 12-1 momentum on both legs — U2-3 |
| China | NOT FIT | none — avoidance signal: 77% of the decile spread is the bottom decile; a low-vol sort reproduces 86% of the IC — F-V3-17 |
| Taiwan | NOT FIT | none |
| Australia | NOT FIT | none |
| Netherlands | NOT FIT | none |
| Spain | NOT FIT | none |
| Sweden | NOT FIT | none |
| Singapore | NOT FIT | none |
| Denmark | NOT MEASURABLE | none |
| Finland | NOT MEASURABLE | none |
| Norway | NOT MEASURABLE | none |
| Poland | NOT MEASURABLE | none |
| Europe bloc | NOT FIT | none — bloc back-test +0.26% [-0.36, +0.87] per entry, 0/11 markets pass S2g; demoted to SIGNAL-ONLY, no picks (F-V3-14 / U2-1); NOT MEASURABLE markets excluded from its pool |

Europe bloc: SIGNAL-ONLY — scores only, no picks (F-V3-14 / U2-1); NOT MEASURABLE markets are excluded from its pool.

## 6. Limitations

- Survivor-only non-US panels (no delistings); FX for the USD floors carried back before 2020-02-25; sector map is today's; the first fold trains on ~2 years of non-US history; index benchmarks are price indices (no dividends) while bars are split-adjusted only.
- Lists are local-currency, single-market cross-sections; nothing here is a global book — cross-market allocation, FX and access (China A-shares need Stock Connect) are outside the model.
