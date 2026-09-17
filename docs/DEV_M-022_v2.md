# Model Development Document — Swing Excess-Return Ranker (M-022), version 2

Owner/developer: Digant (built with Claude) · date 2026-09-17 · tier 2 · US champion `xgb_A` (unchanged from v1) · global champion `G_pooled` · pre-registration `SPEC.md` §4 (committed 2026-09-17 05:15 SGT, before any v2 run; errata §4.4) · change memo `docs/CHG_M-022_2026-09-17.md` · independent validation `docs/VAL_M-022_v2.md`.

Data snapshots: US `data/dataset_m022.parquet` (rebuilt 2026-09-16); global `data/dataset_global.parquet` built 2026-09-17 05:24, 6,889,428 rows, 22 markets, 86 features (`results/global/dataset_global_meta.json`).

Files this document describes: `code/wf_m022_v2.py` (US challengers), `code/build_dataset_mkt.py`, `code/pull_indices.py`, `code/build_global.py`, `code/wf_global.py`, `code/pick_champion_global.py`, `code/score_global.py`, `code/monitor_global.py`, `code/run_global_wf.sh`, `code/run_global_daily.sh`, `code/docs_global.py`. The v1 files (`code/build_dataset_m022.py`, `code/build_blocks_m022.py`, `code/wf_m022.py`, `code/score_m022.py`, `code/finalize_m022.py`, `code/monitor_m022.py`) are unchanged; v1 is documented in `docs/DEV_M-022_v1.md` and remains the record for the US production path.

Result files every number below is read from: `results/US_V2_REPORT.md` and `results/walkforward_m022_v2.json` (Part A); `results/global/GLOBAL_REPORT.md` and `results/walkforward_global.json` (Part B); `results/global/champion.json` (developer gate status); `results/global/validation_status.json` and `docs/VAL_M-022_v2.md` (independent ratings and conditions); `results/global/dataset_global_meta.json` (lineage).

---

## 1–2. Purpose, decision, business need, materiality

**Owner's ask (2026-09-17).** "Enhance the Swing Excess-Return Ranker for the US, then expand its coverage to other countries."

**What v1 left on the table.** v1 delivered a real but small US cross-sectional signal (pooled rank IC +0.0244 [+0.0067, +0.0435], 9/10 years positive) whose 10-name long-only expression does **not** beat SPY, and whose production list does not beat a plain 12-1 momentum rule (paired −0.25pp per entry, CI [−1.81, +1.11]). Independent validation rated it FIT WITH CONDITIONS as a ranked candidate list and NOT FIT as a book. Two questions were therefore open, and §4 of the SPEC pre-registered both **before any v2 run**:

1. *Can the US result be improved by the levers the v1 evidence pointed at?* — recency (the IC decayed from +0.033 in 2016–21 to +0.017 in 2022–25), variance (ensembles/seeds), the selection rule, and the expression (a beta-hedged overlay, the only honest way this signal could "beat SPY").
2. *Does the price/volume signal exist outside the US?* — a data exercise: the dashboard's TradingView-seeded panel holds ~10 years of split-adjusted daily bars for 21 non-US markets, enough for a 2019–2025 walk-forward on the price block.

**The decision this model supports, unchanged.** A weekly ranked shortlist of names for the owner's 25% momentum-swing sleeve, read as *one input* beside a 12-1 momentum screen — never an autopilot book. v2 does not change the size of that decision (the tested US book is 21/5 × 10 × $8k = $336k of notional across overlapping tranches); the non-US lists are **SHADOW** and size nothing. Materiality stays **Medium**, complexity **High**, tier **2**.

**Explicitly out of scope after v2.** A global book; cross-market allocation; any FX or access decision (China A-shares need Stock Connect); any absolute-return or "beats the local index" claim outside the US; any use of the four markets with no measurable IC; and any publication of the Europe bloc's picks.

---

## 3. What changed vs v1

| area | v1 (2026-09-09) | v2 (2026-09-17) |
|---|---|---|
| Scope | US only — 3,268 names, deep panel with recovered delistings 2016→ | US unchanged **+ 21 non-US markets** from the dashboard panel (survivor-only, 2016→); 22 markets pooled in training |
| US champion | `xgb_A` (94 block-A features), top-10 by score/ATR one per sector | **unchanged** — 7 pre-registered challengers and 4 alternative selection rules all failed the pre-registered swap rules; gate S3h (hedged overlay) FAILED |
| Global champion | — | `G_pooled`: one XGBoost regressor on 86 within-(market, date)-ranked price/volume/regime features, trained on all 22 markets; non-US pooled rank IC **+0.0472 [+0.0303, +0.0628]** (OOS 2019–2025) |
| Features | A (96) + E/F (EDGAR events, XBRL) = 138 built, 94 used by the champion | non-US: `A_g` = **86** price/volume/regime features only (no events, no fundamentals — those blocks are US-only and did not help the US production rule) |
| Gates | S1–S5 (US) | S1g / S2g / S5g per market + a 60-names-a-day floor → COVERED / SIGNAL-ONLY / NOT FIT, plus an explicit NOT MEASURABLE status (SPEC §4.2 and §4.4) |
| Publication control | validation rating on the card | `results/global/validation_status.json` — the independent rating gates publication per market; only markets rated *list* publish picks |
| Production path | `code/score_m022.py` daily (09:40 SGT) | + `code/score_global.py` (weekly refit, daily scoring of each market's last complete session), `code/monitor_global.py`, job `code/run_global_daily.sh` (10:05/12:05 SGT) |
| Data plumbing | EDGAR/XBRL blocks (US) | non-US price/volume only; USD floors via `fx_series` (PIT from 2020-02-25, first observation carried back); UK pence ÷ 100; a headline index per market over the TradingView websocket |

---

## 4. Data and lineage — per market

Population: every non-US market's full listed universe as the dashboard panel holds it (survivor-only), plus the US deep panel. Split: formation dates every 5th session from 2016-07 (weekday rotating) and **every** session from 2025-09-01; walk-forward OOS 2019–2025; acceptance window 2025-09→ scored once. Source `results/global/GLOBAL_REPORT.md` §1 and `results/global/dataset_global_meta.json`.

| market | rows | names | names/date ≥ USD 5M (median / last) | first cohort | index | ccy |
|---|---|---|---|---|---|---|
| Australia | 109,804 | 266 | 106 / 139 | 2016-09-02 | ASX:XJO | AUD |
| Canada | 147,778 | 352 | 143 / 196 | 2016-09-07 | TSX:TSX | CAD |
| China | 2,077,545 | 4,861 | 2,509 / 3,443 | 2016-07-01 | SSE:000001 | CNY |
| Denmark | 19,532 | 38 | 22 / 26 | 2016-10-07 | OMXCOP:OMXC25 | DKK |
| Finland | 14,470 | 35 | 16 / 15 | 2016-10-21 | OMXHEX:OMXH25 | EUR |
| France | 70,219 | 139 | 79 / 71 | 2016-12-16 | EURONEXT:PX1 | EUR |
| Germany | 72,516 | 168 | 79 / 74 | 2016-11-28 | XETR:DAX | EUR |
| Hong Kong | 162,338 | 598 | 170 / 258 | 2016-07-04 | HSI:HSI | HKD |
| India | 238,695 | 900 | 229 / 298 | 2016-07-25 | NSE:NIFTY | INR |
| Italy | 41,363 | 102 | 42 / 46 | 2016-07-01 | INDEX:FTSEMIB | EUR |
| Japan | 577,996 | 1,351 | 536 / 652 | 2016-07-01 | TVC:NI225 | JPY |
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
| **US** (deep panel) | 2,561,451 | 3,268 | 1,658 (median, USD 10M floor) | 2003-01-02 | SPY / VIX as date-level inputs | USD |

**Survivor-only disclosure.** Every non-US universe is *today's* listing — the panel carries no delistings. That is an upward bias on absolute returns and on any "avoid distress" signal. Every non-US figure in this document is therefore a statement about **relative ranking within one market**, is **unhaircut for survivorship**, and no absolute-return claim is made anywhere. The pre-registered estimator of the haircut (SPEC §4.2, V-S1) did not work — see §12, finding F-V3-01.

**FX and eligibility.** USD floors use `fx_series` (currency per USD), point-in-time from 2020-02-25 with the **first observation carried back** before that date. FX touches eligibility only — never a feature, never a label. Independent measurement (F-V3-04): 12.7% of non-US OOS rows sit on the carried-back rate, and a ±20% shock flips 11.2% / 7.1% of those rows' eligibility, concentrated in Poland (24.1%), China (20.8%), Taiwan (17.7%) and Hong Kong (16.9%).

**Other lineage rules.** Local-currency bars; UK pence ÷ 100; training floor USD 2M/day, close ≥ USD 1, ≥ 126 sessions of history; production floor USD 5M/day (US keeps $10M/$5); sector map is today's map; the per-market session grid uses a *centred* rolling median of the daily name count, so the set of valid formation dates is chosen with future sessions — no return information leaks into a feature (F-V3-10, Low).

---

## 5. Features `A_g` (86) and the ranking scheme

`A_g` = the 96 block-A features **minus** the 7 EDGAR event/insider features and the 5 US date-level features (SPY, VIX), **plus** `idx_r_5d` / `idx_r_21d` from the market's headline index where the websocket served one (NaN otherwise) = **86** (`results/global/dataset_global_meta.json` → `n_features`). Blocks: returns over 1d–252d and 12-1; price position (SMA 20/50/200 and their slopes, 52-week high/low, range position, all-time-high distance, 20-day high, days since the 52-week high); volatility (ATR%, realised vol 10/21/63/252, vol ratios, Bollinger width, Parkinson and gap vol, 21-session max/min return, skew/kurtosis, vol-of-vol, beta 63, idiosyncratic vol); microstructure (close location value, gap, daily range, up-share 10/21); liquidity and size; and the two index-return features.

(Feature-count wording is inconsistent across the older documents — SPEC §0 says 89 and §4.2 says 96 for block A, while the US champion actually uses **94** and `A_g` **86**; F-V3-11, Low. The two counts used in this document are the measured ones, from `results/walkforward_m022_v2.json` and `results/global/dataset_global_meta.json`.)

**Ranking scheme.** Cross-sectional features are converted to within-`(market, date)` ranks; date-level features are an expanding percentile **within market**. That is what makes a pooled fit across 22 markets legitimate: a Korean name's rank and a French name's rank mean the same thing, and no market's raw scale enters the model. The label is demeaned the same way (below), so the model never learns cross-market level differences — and, by the same token, an IC of +0.094 in China and +0.037 in India are **not commensurable**.

**Label.** `y21` = the 21-session return from the next session's open minus the `(market, date)` cross-sectional mean (= excess over the equal-weight eligible universe of that market on that date), clipped to ±0.5 for fitting. `y10` / `y42` / close-entry variants and MFE/MAE 21 (for the 3×ATR disaster stop) are built and carried as pre-registered sensitivities.

---

## 6. Method and protocol

| element | setting |
|---|---|
| Learner (champion class) | XGBoost regressor, `reg:pseudohubererror`, 500 trees, depth 4, η 0.03, subsample 0.8, colsample 0.6, min_child_weight 200, λ 5.0, `hist`; hyper-parameters **frozen from v1** — no search was run |
| Seeds | walk-forward single-seed (7); production scores are the mean of seeds 7 / 11 / 23 |
| Folds | expanding window, annual refits, OOS **2019–2025**; fold cutoff = 1 Jan − 90 days (21-session label purge + 21-session embargo) |
| Training rows | matured weekly cohorts; US rows from 2003 join the pooled training set |
| Acceptance window | 2025-09→, scored **once** by the model fitted through 2025-06 (never used for a decision) |
| Uncertainty | month-block bootstrap, 400 draws, seed 7; paired on common dates wherever a paired statistic is quoted |
| Selection (production) | top-10 by score / ATR14, one per sector, per market, on the floored pond |
| Costs | 0.25% per tranche (plus 0.05% hedge cost in the US hedged expression) |

**Configurations (all pre-registered, SPEC §4.2).** Benchmarks per market {random, ATR%, 1-month reversal, 12-1 momentum, residual momentum}; `G_transfer_US` (trained on US rows only); `G_pooled`; `G_pooled_exUS`; `G_pooled_hl4`; `G_pooled_mkcat`; `G_ridge_pooled`; and per-market fits `G_pm_<market>` for China, Japan, India, Hong Kong, Taiwan, Korea, Canada. 18 configurations were run; the ledger is `results/global/trial_ledger.jsonl`. No post-hoc configuration was run in either part.

---

## 7. Part A — US challengers (SPEC §4.1)

Population: the US floored pond ($10M/day), pooled OOS 2016-01→2025-08, **486 formation dates**, 1,026,905 rows; weekly cohorts only. Source `results/US_V2_REPORT.md` (every figure read from `results/walkforward_m022_v2.json`).

**Reproduction check before any retrain.** Re-evaluating the *saved v1 out-of-sample predictions* of `xgb_A` with the v2 evaluation code reproduces v1 exactly: pooled IC +0.024447541417322357 both times, production-rule excess +1.0499683618545532% both times; maximum absolute difference **0.0**. The v2 evaluation layer is the v1 layer plus new rules, not a different measurement.

### 7.1 Ranking quality (pooled OOS 2016–2025, 486 dates, floored pond)

| config | pooled IC | 95% CI | ICIR | IC yrs > 0 | d10−d1 |
|---|---|---|---|---|---|
| `xgb_A` (incumbent) | +0.0244 | [+0.0067, +0.0435] | 0.18 | 9/10 | +1.00% |
| `xgb_A_hl4` | +0.0282 | [+0.0104, +0.0486] | 0.19 | 8/10 | +0.76% |
| `xgb_AEF_hl4` | +0.0306 | [+0.0097, +0.0498] | 0.22 | 8/10 | +0.75% |
| `xgb_A_hl8` (sensitivity) | +0.0287 | [+0.0097, +0.0470] | 0.20 | 9/10 | +0.86% |
| `xgb_A_3seed` | +0.0249 | [+0.0064, +0.0436] | 0.18 | 9/10 | +1.03% |
| `ens_A_AEF` | +0.0270 | [+0.0076, +0.0460] | 0.20 | 9/10 | +1.02% |
| `ens_5` | +0.0321 | [+0.0121, +0.0508] | 0.23 | 9/10 | +1.36% |
| `xgb_A_mom` | +0.0215 | [+0.0049, +0.0393] | 0.16 | 8/10 | +1.05% |

### 7.2 Champion swap — **NO SWAP. `xgb_A` stays the US champion.**

> SPEC §4.1: *"A challenger replaces `xgb_A` only if BOTH paired differences (per-date IC, per-date production-rule excess) have month-block bootstrap CIs above zero; otherwise `xgb_A` stays and the challenger is logged."*

Paired differences vs the incumbent, same dates, month-block bootstrap:

| challenger | Δ IC, 95% CI | Δ production excess, 95% CI | verdict |
|---|---|---|---|
| `xgb_A_hl4` | +0.0037 [−0.0025, +0.0104] — includes 0 | −0.70pp [−1.29, −0.15] — below 0 | fails both |
| `xgb_AEF_hl4` | +0.0062 [−0.0045, +0.0166] — includes 0 | −0.57pp [−1.31, +0.06] — includes 0 | fails both |
| `xgb_A_hl8` | +0.0042 [−0.0009, +0.0093] — includes 0 | −0.49pp [−0.93, −0.05] — below 0 | fails both |
| `xgb_A_3seed` | +0.0004 [−0.0011, +0.0021] — includes 0 | +0.04pp [−0.25, +0.31] — includes 0 | fails both |
| `ens_A_AEF` | +0.0025 [−0.0022, +0.0073] — includes 0 | −1.15pp [−2.08, −0.28] — below 0 | fails both |
| `ens_5` | +0.0076 [−0.0009, +0.0169] — includes 0 | −0.99pp [−1.95, −0.08] — below 0 | fails both |
| `xgb_A_mom` | −0.0030 [−0.0219, +0.0182] — includes 0 | −1.54pp [−2.67, −0.55] — below 0 | fails both |

**0 of 7** satisfy the rule, and none is close to satisfying both legs at once. The pattern is the lane's main finding: every lever that raises the *ranking* statistic lowers the *production-rule economics*, and the one challenger that leaves the economics intact (the 3-seed average) does not move the ranking. The mechanism was isolated and independently confirmed: dividing a *rank-scaled* score by ATR degenerates the list into a low-volatility sort — a monotone rank transform of the incumbent's **own** predictions costs −1.17pp [−2.16, −0.26] per entry (VAL §2.2, F-V3-06). So the ensembles were not given a fair test of their economics; they have no usable long-only expression *under the pre-registered rule*, which is a different and weaker statement than "ensembling destroys the edge".

### 7.3 Selection-rule swap — **NO SWAP. `top10_ra_sector` stays the production rule.**

> SPEC §4.1: *"A selection rule replaces the production rule only if its per-date excess is not lower (paired CI includes or exceeds zero) AND its daily-era turnover is lower by ≥ 10 points."*

| rule | excess/entry | Δ vs production | 95% CI | not lower | turnover | drop vs production | swap |
|---|---|---|---|---|---|---|---|
| `top10_ra_sector` (production) | +1.05% | — | — | — | 43.5% | — | — |
| `top10_ra_margin` | +1.13% | +0.08pp | [−0.06, +0.26] | yes | 45.0% | −1.4 pts | no |
| `top10_rankblend` | +0.04% | −1.01pp | [−1.99, −0.19] | NO | 49.7% | −6.2 pts | no |
| `top10_ra_floor100` | +0.80% | −0.25pp | [−0.86, +0.31] | yes | 45.4% | −1.9 pts | no |
| `top5_ra_sector` | +1.81% | +0.76pp | [+0.36, +1.22] | yes | 45.8% | −2.3 pts | no |

Three of four clear the excess leg; **none** clears the turnover leg. `top5_ra_sector` earns +0.76pp more per entry with a CI entirely above zero but churns 2.3 points *more* — the rule was written to buy turnover reduction, not to chase the highest per-entry number, and a top-5 list is a different risk object rather than a cheaper version of the same one.

### 7.4 Gate S3h (hedged overlay) — **FAIL. The v1 rating stands.**

| statistic | `xgb_A` · `top10_ra_sector` | gate |
|---|---|---|
| hedged − SPY per tranche | +0.50% | > 0 |
| 95% month-block CI | **[−0.43, +1.58]** — includes zero | **CI > 0 — FAILS** |
| years positive | 6/10 | ≥ 6/10 — passes |
| hedged / SPY annualised | +20.7% / +14.6% | — |
| hedged / SPY Sharpe (per tranche) | **0.68 / 0.92** | — |
| hedged / SPY max drawdown | **−34.7% / −20.0%** | — |

The first leg fails, so S3h fails and M-022 is **not** re-rated. The two extra rows are why this is not a near miss: the higher mean comes with *more* risk, not less. Independent validation sharpened it further — ex-2020 the overlay is **+0.11%** and over 2021–2025 it is **−0.16%** (F-V3-08). The acceptance window (235 dates, scored once) was not used for any decision: the incumbent's acceptance excess is +0.28% [−1.30, +2.02].

**Net of Part A: the US champion, the production rule and the v1 rating are unchanged.**

---

## 8. Part B — global results per market

Population per row: that market's floored pond (USD 5M/day, close ≥ USD 1; US USD 10M/$5), champion `G_pooled`. Split: OOS 2019–2025 walk-forward, plus the acceptance window 2025-09→ scored once. Source `results/global/GLOBAL_REPORT.md` §3, read from `results/walkforward_global.json`.

### 8.1 Configuration ladder — pooled non-US rank IC (mean of per-`(market, date)` ICs)

| config | kind | train markets | non-US IC | 95% CI | US IC | non-US lists mean excess/entry |
|---|---|---|---|---|---|---|
| `G_bench_random` | random | all | +0.0013 | [−0.0021, +0.0048] | −0.0005 | −0.28% |
| `G_bench_atr` | bench | all | −0.0213 | [−0.0481, +0.0053] | −0.0233 | −0.18% |
| `G_bench_rev1m` | bench | all | +0.0140 | [−0.0024, +0.0309] | +0.0122 | −0.27% |
| `G_bench_mom121` | bench | all | +0.0251 | [−0.0009, +0.0528] | +0.0203 | +0.12% |
| `G_bench_resid` | bench | all | +0.0105 | [−0.0112, +0.0304] | +0.0086 | −0.01% |
| `G_ridge_pooled` | ridge | all | +0.0229 | [+0.0110, +0.0336] | +0.0030 | +0.02% |
| `G_transfer_US` | xgb_reg | US only | +0.0239 | [+0.0089, +0.0402] | +0.0158 | +0.12% |
| **`G_pooled`** | xgb_reg | all 22 | **+0.0472** | **[+0.0303, +0.0628]** | +0.0295 | +0.35% |
| `G_pooled_exUS` | xgb_reg | 21 non-US | +0.0395 | [+0.0199, +0.0592] | +0.0148 | +0.19% |
| `G_pooled_hl4` | xgb_reg | all · hl 4.0y | +0.0451 | [+0.0285, +0.0605] | +0.0267 | +0.25% |
| `G_pooled_mkcat` | xgb_reg | all + market code | +0.0471 | [+0.0305, +0.0635] | +0.0303 | +0.32% |

Two results matter here. **The US signal transfers**: a model trained on US rows only scores +0.0239 [+0.0089, +0.0402] out of sample on 21 markets it never saw. **Pooling roughly doubles it**: +0.0472. Adding a market code (`G_pooled_mkcat`, +0.0471) buys nothing, and time-decay (`G_pooled_hl4`, +0.0451) costs a little — the opposite sign to the US recency result. The free 12-1 momentum benchmark reaches +0.0251 but with a CI that spans zero.

**Champion by the pre-registered rule (SPEC §4.2 — highest pooled non-US IC with CI > 0, ties within 0.005 resolved in parsimony order): `G_pooled`, per-market overrides: none.** The rule and the empty override set were independently re-derived and match exactly (VAL §3.7).

### 8.2 Per-market results — `G_pooled`

| market | names/date | IC | 95% CI | yrs>0 | top-10 excess/entry | 95% CI | median | vs index | ATR med | 3×ATR-stop | accept IC | accept excess | S1g | S2g | S5g | developer status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| China | 2,236 | +0.0941 | [+0.0675, +0.1146] | 7/7 | +0.21% | [−0.77, +1.08] | −0.62% | +0.67% | 3.3% | +1.33% | +0.1097 | +0.64% | 1 | 0 | 1 | SIGNAL-ONLY |
| US | 1,658 | +0.0295 | [+0.0070, +0.0546] | 6/7 | +0.54% | [−0.33, +1.37] | −0.62% | +0.26% | 2.1% | +1.45% | +0.0167 | −1.02% | 1 | 0 | 0 | SIGNAL-ONLY |
| Japan | 503 | +0.0431 | [+0.0196, +0.0711] | 6/7 | +0.63% | [+0.09, +1.15] | −0.03% | +0.46% | 2.3% | +1.43% | +0.0534 | +0.54% | 1 | 0 | 1 | SIGNAL-ONLY |
| Taiwan | 203 | +0.0281 | [+0.0042, +0.0529] | 6/7 | −0.34% | [−1.08, +0.41] | −1.33% | −0.23% | 2.5% | +1.24% | +0.0371 | −2.41% | 1 | 0 | 0 | SIGNAL-ONLY |
| Korea | 193 | +0.0675 | [+0.0468, +0.0908] | 7/7 | +1.05% | [+0.27, +1.76] | −1.04% | +1.96% | 3.5% | +2.69% | +0.0231 | −0.83% | 1 | 1 | 0 | COVERED |
| India | 185 | +0.0374 | [+0.0136, +0.0607] | 7/7 | +1.10% | [+0.54, +1.68] | −0.43% | +1.58% | 3.3% | +2.23% | +0.0732 | +1.75% | 1 | 1 | 1 | COVERED |
| Hong Kong | 156 | +0.0315 | [+0.0032, +0.0581] | 6/7 | +0.82% | [+0.14, +1.53] | −0.18% | +1.33% | 3.6% | +1.31% | +0.0749 | +0.69% | 1 | 1 | 1 | COVERED |
| Canada | 132 | +0.0510 | [+0.0237, +0.0793] | 7/7 | +0.65% | [+0.19, +1.10] | −0.15% | +0.98% | 1.9% | +1.61% | +0.0836 | −0.27% | 1 | 0 | 0 | SIGNAL-ONLY |
| UK | 118 | +0.0354 | [+0.0071, +0.0648] | 6/7 | +0.48% | [−0.04, +0.99] | +0.69% | +0.31% | 2.3% | +0.90% | +0.0160 | +0.52% | 1 | 0 | 1 | SIGNAL-ONLY |
| Australia | 101 | +0.0245 | [+0.0023, +0.0516] | 5/7 | +0.07% | [−0.35, +0.45] | −0.07% | +0.21% | 2.2% | +0.76% | −0.0076 | −0.36% | 1 | 0 | 0 | SIGNAL-ONLY |
| Germany | 78 | +0.0417 | [+0.0136, +0.0711] | 5/7 | +0.58% | [+0.07, +1.11] | +0.22% | +0.07% | 2.1% | +0.99% | +0.0546 | +0.43% | 1 | 0 | 1 | SIGNAL-ONLY |
| France | 77 | +0.0769 | [+0.0507, +0.1043] | 7/7 | +0.65% | [+0.27, +1.09] | +0.60% | +0.28% | 2.1% | +0.85% | +0.0558 | +0.83% | 1 | 0 | 1 | SIGNAL-ONLY |
| Switzerland | 52 | +0.0643 | [+0.0354, +0.0960] | 7/7 | +0.18% | [−0.18, +0.54] | +0.10% | +0.37% | 2.0% | +0.74% | −0.0290 | +0.14% | 1 | 0 | 1 | SIGNAL-ONLY |
| Sweden | 42 | +0.0208 | [−0.0164, +0.0525] | 5/7 | +0.06% | [−0.39, +0.57] | −0.32% | +0.11% | 2.4% | +0.91% | +0.0687 | +0.70% | 0 | 0 | 1 | NOT FIT |
| Italy | 40 | +0.0599 | [+0.0232, +0.0979] | 7/7 | +0.14% | [−0.26, +0.49] | −0.06% | +0.02% | 2.2% | +0.99% | +0.1296 | +1.53% | 1 | 0 | 1 | SIGNAL-ONLY |
| Netherlands | 30 | +0.0355 | [−0.0256, +0.0910] | 5/7 | −0.26% | [−0.70, +0.19] | −0.10% | −0.42% | 2.2% | +0.63% | +0.1037 | +1.07% | 0 | 0 | 1 | NOT FIT |
| Spain | 29 | +0.0133 | [−0.0668, +0.0949] | 3/6 | −0.04% | [−0.29, +0.26] | −0.34% | −0.22% | 2.2% | +0.53% | +0.0280 | −0.08% | 0 | 0 | 0 | NOT FIT |
| Singapore | 25 | +0.0061 | [−0.1062, +0.1080] | 1/3 | +0.04% | [−0.29, +0.34] | −0.26% | −0.20% | 1.8% | +0.45% | −0.0710 | −0.14% | 0 | 0 | 0 | NOT FIT |
| Denmark, Finland, Norway, Poland | < 31 | — | — | — | — | — | — | — | — | — | — | — | — | — | — | **NOT MEASURABLE** |

Every per-entry figure in this table is **unhaircut for survivorship** (F-V3-01). The four NOT MEASURABLE markets have **no (market, date) cell with more than 30 floored names**, so a per-date rank IC is undefined for them at any date — they are carried explicitly in `results/global/champion.json` rather than silently omitted (condition U2-5).

### 8.3 Benchmark ladder by market (pooled IC; production-rule excess/entry in brackets)

| market | random | ATR | rev1m | mom121 | resid | `G_pooled` |
|---|---|---|---|---|---|---|
| China | −0.001 (−0.5%) | −0.081 (−1.2%) | **+0.082** (−0.3%) | −0.005 (−0.2%) | −0.015 (−0.8%) | +0.094 (+0.2%) |
| US | −0.000 (−0.7%) | −0.023 (−0.2%) | +0.012 (+0.5%) | +0.020 (**+1.9%**) | +0.009 (+0.5%) | +0.030 (+0.5%) |
| Japan | −0.001 (−0.2%) | −0.011 (−0.0%) | +0.029 (−0.4%) | −0.010 (+0.2%) | −0.006 (+0.1%) | +0.043 (+0.6%) |
| Taiwan | +0.000 (−1.0%) | −0.007 (−0.5%) | +0.028 (−0.6%) | −0.003 (−0.1%) | −0.006 (+0.3%) | +0.028 (−0.3%) |
| Korea | +0.002 (−0.8%) | −0.056 (−0.1%) | +0.025 (−0.6%) | +0.016 (−0.2%) | +0.005 (−0.4%) | +0.068 (+1.0%) |
| India | +0.004 (−0.3%) | −0.010 (+0.0%) | +0.013 (−0.1%) | +0.024 (+0.4%) | +0.018 (+0.1%) | +0.037 (+1.1%) |
| Hong Kong | −0.010 (−0.2%) | −0.024 (−0.1%) | +0.003 (−0.6%) | **+0.036 (+1.3%)** | +0.021 (+0.6%) | +0.031 (+0.8%) |
| Canada | +0.002 (−0.4%) | −0.006 (−0.3%) | +0.001 (−0.5%) | +0.012 (+0.1%) | −0.003 (−0.1%) | +0.051 (+0.6%) |
| UK | +0.004 (−0.1%) | −0.028 (+0.2%) | +0.011 (−0.3%) | +0.014 (−0.0%) | +0.024 (+0.1%) | +0.035 (+0.5%) |
| Australia | +0.004 (+0.0%) | −0.002 (+0.1%) | +0.005 (−0.3%) | +0.022 (−0.2%) | +0.002 (−0.3%) | +0.025 (+0.1%) |
| Germany | +0.012 (−0.1%) | −0.011 (−0.2%) | +0.000 (−0.2%) | **+0.053 (+0.7%)** | +0.029 (+0.3%) | +0.042 (+0.6%) |
| France | −0.004 (−0.1%) | −0.026 (−0.3%) | +0.020 (−0.1%) | +0.045 (+0.3%) | +0.022 (+0.0%) | +0.077 (+0.7%) |
| Switzerland | +0.002 (−0.1%) | −0.012 (−0.2%) | +0.013 (−0.0%) | +0.026 (−0.3%) | +0.017 (−0.1%) | +0.064 (+0.2%) |
| Sweden | −0.004 (−0.2%) | −0.036 (−0.0%) | +0.009 (−0.2%) | +0.039 (−0.1%) | +0.015 (−0.1%) | +0.021 (+0.1%) |
| Italy | +0.011 (−0.3%) | +0.015 (−0.2%) | +0.004 (−0.2%) | +0.036 (−0.1%) | −0.003 (−0.1%) | +0.060 (+0.1%) |
| Netherlands | −0.007 (−0.3%) | −0.006 (−0.1%) | −0.026 (−0.2%) | **+0.125** (−0.0%) | +0.033 (−0.2%) | +0.036 (−0.3%) |
| Spain | +0.015 (−0.2%) | −0.064 (−0.3%) | −0.067 (−0.2%) | +0.041 (+0.1%) | +0.051 (+0.1%) | +0.013 (−0.0%) |
| Singapore | −0.088 (+0.1%) | −0.134 (+0.2%) | −0.068 (+0.3%) | −0.068 (+0.3%) | +0.063 (+0.2%) | +0.006 (+0.0%) |

The ladder is the most important table in Part B, because the pre-registered gates never ask the model to beat it (F-V3-12, High). Read it and three developer verdicts change: in **Hong Kong** 12-1 momentum has a higher IC *and* a better list (+0.036 / +1.27% vs +0.031 / +0.82%); in **Germany** the same is true (+0.053 / +0.65% vs +0.042 / +0.58%); in **China** 1-month reversal alone reaches +0.082 against the model's +0.094. These are unpaired screens, not paired tests — the paired difference F-V3-12 asks for has not been run, and is condition U2-3.

### 8.4 Per-market fits vs the pooled champion (same market, same folds)

| market | per-market IC | CI | champion IC | top-10 excess (per-market / champion) |
|---|---|---|---|---|
| China | +0.1045 | [+0.0791, +0.1292] | +0.0941 | +0.17% / +0.21% |
| Japan | +0.0193 | [−0.0020, +0.0402] | +0.0431 | +0.04% / +0.63% |
| India | +0.0358 | [+0.0095, +0.0638] | +0.0374 | +0.41% / +1.10% |
| Hong Kong | +0.0354 | [+0.0113, +0.0609] | +0.0315 | +0.75% / +0.82% |
| Taiwan | +0.0328 | [+0.0075, +0.0570] | +0.0281 | −0.16% / −0.34% |
| Korea | +0.0270 | [+0.0052, +0.0469] | +0.0675 | +0.81% / +1.05% |
| Canada | +0.0165 | [−0.0143, +0.0439] | +0.0510 | −0.20% / +0.65% |

**No per-market fit replaces the champion.** The override rule requires beating the champion's IC by ≥ 0.01 with a paired month-block CI above zero; the largest gap is China's +0.0104 (and its list is *worse*), while Japan, Korea and Canada fitted on their own data are markedly worse than the pooled model. Pooling is doing real work: a single market's 7-year history is not enough to fit 86 features.

### 8.5 IC by year — champion, per market

| market | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | accept |
|---|---|---|---|---|---|---|---|---|
| China | +0.072 | +0.141 | +0.035 | +0.070 | +0.090 | +0.153 | +0.098 | +0.110 |
| US | +0.065 | +0.030 | +0.011 | −0.005 | +0.021 | +0.047 | +0.042 | +0.017 |
| Japan | +0.056 | +0.033 | −0.026 | +0.049 | +0.076 | +0.063 | +0.055 | +0.053 |
| Taiwan | −0.007 | +0.038 | +0.004 | +0.030 | +0.041 | +0.040 | +0.060 | +0.037 |
| Korea | +0.051 | +0.040 | +0.027 | +0.087 | +0.096 | +0.082 | +0.103 | +0.023 |
| India | +0.050 | +0.048 | +0.068 | +0.005 | +0.050 | +0.007 | +0.032 | +0.073 |
| Hong Kong | −0.001 | +0.010 | +0.021 | +0.099 | +0.050 | +0.008 | +0.036 | +0.075 |
| Canada | +0.059 | +0.112 | +0.049 | +0.060 | +0.006 | +0.023 | +0.047 | +0.084 |
| UK | +0.045 | −0.002 | +0.052 | +0.001 | +0.063 | +0.020 | +0.085 | +0.016 |
| Australia | +0.042 | −0.017 | +0.011 | +0.017 | −0.003 | +0.084 | +0.044 | −0.008 |
| Germany | +0.051 | +0.048 | −0.009 | −0.004 | +0.021 | +0.071 | +0.151 | +0.055 |
| France | +0.061 | +0.076 | +0.130 | +0.044 | +0.030 | +0.093 | +0.120 | +0.056 |
| Switzerland | +0.115 | +0.081 | +0.093 | +0.020 | +0.010 | +0.064 | +0.070 | −0.029 |
| Sweden | +0.068 | +0.054 | +0.068 | −0.046 | −0.035 | +0.016 | +0.019 | +0.069 |
| Italy | +0.056 | +0.054 | +0.005 | +0.046 | +0.013 | +0.149 | +0.113 | +0.130 |
| Netherlands | +0.094 | −0.158 | +0.047 | +0.012 | −0.059 | +0.196 | +0.137 | +0.104 |
| Spain | n/a | −0.108 | +0.215 | −0.128 | −0.073 | +0.044 | +0.148 | +0.028 |
| Singapore | n/a | +0.138 | −0.031 | −0.058 | n/a | n/a | n/a | −0.071 |

The acceptance column is **not** confirmation: it is scored without the weekly filter, so its ~240 cohorts are roughly **11–12 independent 21-session tranches** (F-V3-16). The thin markets' year cells swing by ±0.15 and should be read as noise.

### 8.6 Why S2g fails where S1g passes — the decomposition

Independently measured (VAL §3.8, F-V3-15, High), on the same predictions and the same pond: **top-10 by raw score beats the production rule (top-10 by score/ATR, one per sector) in 18 of 18 markets**, by a median **+0.47pp** and up to +1.37pp (Korea) and +1.27pp (US) per entry. Under the raw-score rule **8 markets** would pass S2g instead of 3 — including the US. On the median the one-per-sector cap is the more expensive constraint (+0.38pp vs +0.12pp for the ÷ATR step), but the ÷ATR step owns the tail. In the US rows of the global dataset the *entire* gap is the ÷ATR step: production +0.54% [−0.33, +1.37] against raw-score +1.81% [+0.05, +3.73], while the sector cap costs essentially nothing there.

This is the same mechanism as §7.2, measured a second time on a second model and a second pond. **It was not acted on in v2**: the rule is pre-registered and must not be swapped post-hoc on the run that discovered the cost. SPEC §4.4 pre-registers the replacement (`R-raw`, and unconstrained `R-raw-u`) for the next increment, with the evidence to be the identical stored folds *plus* ≥ 2 quarters of settled shadow outcomes; a shadow challenger list under the raw-score rule is published beside the production list from today (`challenger_picks` in `results/global/picks_log.jsonl`).

One market fails S2g for an entirely different reason. **China's IC is an avoidance signal** (F-V3-17): the decile spread is the widest in the run (+2.93pp) but D10 = +0.67% against D1 = −2.26%, so 77% of the spread is the bottom decile (top-side capture **0.23** against 0.46–0.79 elsewhere); a pure low-volatility sort reproduces **86%** of the IC. No selection rule recovers it, and reading China's IC as candidate-list quality is a category error.

---

## 9. Calibration

**Rank-valid only; no level claim is made anywhere in v2.** v1's calibration work (`results/CALIBRATION_M022.md`) found the decile realised excess monotone in 0 of 10 years with `rank_valid: false`, and v2 changes nothing about that: the global scorer emits a score, a within-market rank and a risk-adjusted rank, and the card and every published row carry the rank reading. No probability, no expected-return level, and no decile-level forecast is published for any market. Decile *profiles* are used only diagnostically (§8.6) and only where the pond is thick enough to support ten buckets — Netherlands, Spain and Singapore are **Not measurable** at that level of detail.

Overfitting evidence carried from v1 (`results/pbo_m022.json`): CSCV PBO 0.10 across the 30 v1 configurations on the production selection's per-entry net return; the champion's deflated-Sharpe probability 0.99 at tranche level, 0.75–0.85 at book level, and 0.32 once the 5,184 grid cells are counted as trials (gate S4 fails). **These numbers are now stale**: v2 adds 7–9 US configurations × 5 rules and 18 global configurations and recomputes neither (F-V3-05, Medium). Recomputing PBO and the deflated Sharpe over the combined v1 + v2 ledger is condition (1) on the US rating.

---

## 10. Implementation

**Scorer `code/score_global.py`.** Reads `results/global/champion.json` (champion, per-market overrides, per-market gate status) and `results/global/validation_status.json` (the independent rating). Boosters are refit **weekly** (Mondays, or `--refit`) on every matured weekly row plus the daily era thinned to every 5th session, 3 seeds (7/11/23) saved as `models/global_<cfg>_s<seed>.ubj`; daily runs load them.

**Last-complete-session rule.** Each market is scored on its own **last complete session**: a session counts as complete once the market's local clock is 30 minutes past its close (a per-market timezone/close table in the scorer). That is what lets one 10:05 SGT job serve Sydney, Shanghai, Frankfurt and Toronto without ever scoring a half-formed bar.

**What publishes, and what does not.** A market publishes a list only when **all three** hold: the developer gate status is COVERED, the independent validation rating says `use: list`, and ≥ 60 names clear the production floor on the date. Today that is **India and Korea only**. Every other market is scored and published **with its status and rating attached but with no picks**. The **Europe bloc is SIGNAL-ONLY** — scores only, never picks (F-V3-14 / U2-1); the 11 continental markets are scored as one bloc, so the SPEC's ≤ 3-per-country list cap is never exercised, and the four NOT MEASURABLE markets are excluded from the bloc's ranked pool. Every published row carries the **SHADOW** prefix and the wording "relative ranking within one market … unhaircut for survivorship" (U2-2 / U2-7). Beside the production list, a **shadow challenger list** (top-10 by raw score, one per sector) is published for the same markets under SPEC §4.4 — logged, never traded, never a swap.

**Outputs.** `results/global/scores_latest.csv` (every scored name, with `bloc`, `status`, `validation`, `pick`, `challenger_pick`, `thesis`), `results/global/picks_latest.json` (per-bloc status and lists), `results/global/scores_meta.json`, and an append to `results/global/picks_log.jsonl`.

**First production run — 2026-09-17 10:01 SGT.** `G_pooled` refit on 4,621,170 matured rows through 2026-08-14 (seeds 7/11/23); **7,805 names scored across 11 blocs**, each on its own last complete session (2026-09-15; Australia 2026-09-14). **Two blocs published a list, both SHADOW — India (10 names, 298 eligible) and Korea (10 names, 247 eligible).** Every other bloc was scored with its status and rating attached and no picks: Canada, Japan, UK (ranking only); Hong Kong, China, Taiwan, Australia, Singapore (NOT FIT); Europe SIGNAL-ONLY (364 eligible across its 7 measurable markets). The shadow challenger list overlaps the production list on 6 of 10 names in India and 8 of 10 in Korea. Monitor **GREEN**, no alerts: panel lag 1 day (Australia 2), coverage 1.16–1.65× the walk-forward median, seed rank agreement 0.950–0.979, no settled outcomes yet. An earlier run at 09:21 — before the validation conditions were applied — published a Europe list and is superseded; it must not be quoted.

**Job `code/run_global_daily.sh`** (10:05 SGT, second rung 12:05, after the US job): rebuild the 21 market datasets from the dashboard panel → re-assemble `data/dataset_global.parquet` → refit on Mondays → score → monitor → refresh the platform feed. Idempotent on the panel date; the monitor runs on every exit path via a trap. The US path (`code/score_m022.py`, 09:40 SGT) is untouched.

**Rollback.** Delete `results/global/champion.json` — the daily job then exits without scoring — and unload the global job. The US path is unaffected; v1 artefacts, predictions and the v1 card block are retained under `versions`.

---

## 11. Monitoring

`code/monitor_global.py` writes `results/monitoring/global_latest.json` and appends `global_history.jsonl`. Owner: the M-022 lane (Digant). It never raises — a failure is logged, and the job's trap runs it on every exit path.

| metric | definition | threshold | action |
|---|---|---|---|
| Freshness | bloc `as_of` vs the market's last session in the dashboard panel | > 5 days → **RED** | check the panel build for that market before reading any list |
| Coverage | eligible names vs the market's walk-forward median names/date | < 70% → AMBER | the pond has thinned; a list built on it is out of population |
| Seed agreement | mean pairwise Spearman ρ of the 3 seeds' scores on the date | < 0.70 → AMBER | do not read the ordering as stable |
| List turnover | overlap of the current picks with the previous logged vintage | informational | v1's lesson: the day-to-day list has short memory; weekly vintages are the operating convention |
| Settled outcomes | every logged vintage whose 21st session has passed, net of 0.25% with a 3×ATR disaster stop on closes, for **both** the production and the challenger list | reported per bloc: mean net %, share positive, stopped share | feeds U2-4 (Korea's acceptance excess) and the SPEC §4.4 rule comparison |

Verdict = **RED** if any freshness alert fires, **AMBER** if any other alert fires, else **GREEN**. Re-validation triggers: a 2-quarter negative pooled IC, or any bloc's coverage below 70%; retrain cadence = weekly booster refit (the US path keeps its quarterly retrain).

---

## 12. Assumptions and limitations

**Survivorship — NOT MEASURABLE, and this is the binding limitation.** Both pre-registered estimators failed. Quoting the finding (F-V3-01, High, `docs/VAL_M-022_v2.md` §4):

> "**Neither** pre-registered survivorship estimator can measure survivorship. V-S1(b)'s reference view is 98.87% survivor rows (107 of 2,686 pond names ever leave the panel; 1.13% of rows) and returns +0.10pp [−0.14, +0.32]; V-S1(a) would differ from the same panel by only **0.75% of rows** (144 names). The panel's own dying-name cohort implies a haircut of order **1–2.6pp per entry** at a realistic delisting exposure — larger than the whole S2g bar. The ≈ 0 figure must **not** be published as a haircut."

Consequence: every non-US per-entry figure in this document is an **unhaircut upper bound**, the ≈ 0 estimate is not published anywhere, and no market may be described as COVERED-for-use while the finding is open (condition U2-2).

**Four markets have no measurable IC.** Denmark, Finland, Norway and Poland never have a `(market, date)` cell with more than 30 floored names, so a per-date rank IC is undefined at every date. They are carried explicitly as **NOT MEASURABLE** in `results/global/champion.json`, in the global report and on the model card, and they are excluded from the Europe bloc's ranked pool (F-V3-02 / U2-5).

**Index conventions are mixed.** `XETR:DAX` is a **total-return** index while the panel's stock returns are price-only (`OSL:OBX` is probably the same), so Germany's `vs index` column is not like-for-like (≈ 0.2–0.25pp per tranche). Every other index in §4 is a **price index** with no dividends, while the model's label is a within-market excess return — so `vs index` is a disclosure, not a performance claim, and the gates do not use it (F-V3-03).

**Absolute returns from these panels are not supportable.** The survivor-only equal-weight eligible universe returns +19.1%/yr against the KOSPI's +9.0% in Korea and +8.7% against +2.0% in Hong Kong (2.05× and 4.22×). Survivorship, the equal-weight tilt and the index dividend convention are confounded; the number is a disclosure, not an estimate (F-V3-13).

**Other limitations carried forward.** The production selection rule costs the model most of its measurable edge in every market (F-V3-15, §8.6) and is not swapped on this run. The gates never require beating a free benchmark (F-V3-12), so SIGNAL-ONLY overstates three markets until the paired test is run. The acceptance window is ~11–12 independent tranches, not confirmation (F-V3-16). PBO and deflated Sharpe are stale for the v2 ledger (F-V3-05). The first global fold trains on ~2 years of non-US history. Sector maps are today's maps. The non-US blocks carry **no** events or fundamentals. Lists are local-currency, single-market cross-sections — nothing in v2 is a book, and cross-market comparison of two markets' ICs is invalid by construction (§5). v1's open items stand: the EDGAR CIK→symbol map matches 0% of delisted names (C6), and the US champion does not beat 12-1 momentum under the production rule (V-04).

---

## 13. Governance

Tier **2** (materiality Medium × complexity High), unchanged. Independent validation `docs/VAL_M-022_v2.md` (Lane V3 Part 1 — US; Lane V3b Part 2 — global; the validator did not build the model, and re-implemented the IC, the selection rules, the bootstrap and the gate logic from the written definitions). Replication was **exact** in both parts: US 10 configurations × 2 metrics to 6+ decimals, max absolute difference 0.0; global 18 markets × (IC, CI, top-10 excess, acceptance) with max |ΔIC| **0.0**.

**Ratings per use.**

| use | rating | basis |
|---|---|---|
| **U1 — US ranked candidate list** | **FIT WITH CONDITIONS** — unchanged from v1 | v2 produced no evidence that raises the rating and none that lowers it |
| US autopilot book | **NOT FIT** (v1's Use B stands) | S3h fails; the hedged overlay's higher mean comes with a worse Sharpe (0.68 vs 0.92) and a worse drawdown (−34.7% vs −20.0%) |
| **U2 — non-US per-bloc SHADOW lists** | **NOT FIT as a bloc-publishing system today** | only 2 markets carry enough evidence to publish a list; the one bloc that would have published has no constituent passing S2g |

**Per-market and per-bloc ratings** (`results/global/validation_status.json`, which is read by the scorer and gates publication):

| rating | markets / blocs | what may be used |
|---|---|---|
| FIT WITH CONDITIONS — **list** | India, Korea | a top-10 SHADOW candidate list within that single market, read as one input, never a book |
| FIT WITH CONDITIONS — **ranking only** | Japan, Canada, France, Switzerland, Italy, UK | the within-market ranking; **no published list** |
| NOT FIT | Hong Kong, Germany (a free 12-1 momentum rule beats the model on both legs), China (avoidance signal), Taiwan, Australia, Netherlands, Spain, Sweden, Singapore | nothing |
| NOT MEASURABLE | Denmark, Finland, Norway, Poland | nothing; reported, not omitted |
| NOT FIT (bloc) | **Europe** — bloc back-test +0.26%/entry [−0.36, +0.87], 0/11 markets pass S2g | SIGNAL-ONLY: scores, no picks |

Note the two places where the independent rating **overrides** the developer gates: Hong Kong is rated COVERED by the gates and NOT FIT by validation, and the Europe bloc published a list once at 09:21 today under a coverage rule that was never in the SPEC — both are now blocked in code by `validation_status.json`.

**Open conditions** (owner: the M-022 lane / Digant in every case):

| # | condition | applies to | due |
|---|---|---|---|
| U2-1 | Europe bloc demoted to SIGNAL-ONLY and markets with no measured IC excluded from its pool | Europe bloc | **done 2026-09-17**, before the next production scoring run |
| U2-2 | F-V3-01 closed, or an explicit conservative haircut carried on the card, with every per-entry figure labelled *unhaircut* until then | India, Korea | before either leaves SHADOW |
| U2-3 | F-V3-12 closed: paired model-vs-best-benchmark difference per market with a CI; SIGNAL-ONLY made conditional on a positive one | all markets | before any market leaves SHADOW |
| U2-4 | Korea's acceptance excess turns positive over the next two quarters of settled outcomes, or Korea reverts to ranking-only | Korea | 2026-12-31 |
| U2-5 | Denmark, Finland, Norway, Poland carried explicitly as NOT MEASURABLE in `champion.json`, the global report and the card | all | **done 2026-09-17**, with the global report |
| U2-6 | F-V3-15's measured cost of the production rule disclosed on the card, and a replacement rule pre-registered for the next increment (no swap on this run) | all | next increment (pre-registration **done**, SPEC §4.4) |
| U2-7 | Every published row keeps the SHADOW prefix and the "relative ranking within one market" wording | all | continuous |

**Open High findings at publication (3 of 5):** F-V3-01 (survivorship not measurable), F-V3-12 (the gates never require beating a benchmark), F-V3-15 (the production rule's measured cost — disclosed, not acted on). F-V3-14 (Europe bloc) and F-V3-02 (the four unmeasurable markets) are closed by the U2-1 / U2-5 changes applied before this run. Six v1 conditions (C1–C7) remain on the card. Next validation cycle: the open conditions above, then the SPEC §4.4 rule challenger on ≥ 2 quarters of settled shadow outcomes.

---

_Written 2026-09-17 by the Lane D documentation lane; every number read from the result files named in the header._
