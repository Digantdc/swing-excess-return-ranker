# M-022 v2 — Part A: US challengers (SPEC §4.1)

**Lane U · 2026-09-17 · harness `code/wf_m022_v2.py` (imports `code/wf_m022.py` as a library; that file was not edited)**
Every number in this report is read from `results/walkforward_m022_v2.json`.

## Protocol — identical folds to v1

The v1 harness is reused unchanged: expanding-window walk-forward, annual refits, out-of-sample 2016–2025, fold cutoff =
1 Jan − 90 days (21-session label purge + 21-session embargo), training rows are the weekly cohorts only (`daily == 0`),
label `y21` = 21-session return from the next open demeaned within the formation date, clipped to ±0.5 for fitting,
acceptance window (`fdate ≥ 2025-09-01`) scored once by the model fitted through 2025-06. All selection is done on the
floored pond (`log_dv20 ≥ ln(1e7)` = $10M/day; the `floor100` rule uses $100M/day). Costs 0.25% per tranche, plus 0.05%
hedge cost for the hedged expression. Confidence intervals are month-block bootstraps (400 draws, `W.boot`, seed 7),
paired on common dates where a paired statistic is quoted.

**Reproduction check (run before any retrain).** Re-evaluating the *saved v1 out-of-sample predictions* of `xgb_A` with
the v2 evaluation code reproduces the v1 pooled numbers exactly — pooled IC `+0.024447541417322357` vs v1
`+0.024447541417322357`, production-rule excess `+1.0499683618545532%` vs v1 `+1.0499683618545532%`, vs SPY
`+0.7384897470474243%`, top-5 `+1.8063772916793823%`, 486 formation dates in both. Maximum absolute difference **0.0**.
The v2 evaluation layer is therefore the v1 layer plus new rules, not a different measurement.

**Common evaluation cap.** The dataset was rebuilt on 2026-09-16, so the retrained configurations could score a few more
acceptance-window dates than the saved v1 predictions cover. Every configuration is therefore evaluated only up to the
last formation date the incumbent's saved predictions reach, so all comparisons run on identical rows.

**Hedged expression (SPEC §4.1).** Per tranche: `r = SPY + mean_i(raw_i − β63_i·SPY) − 0.25% − 0.05%`, β63 clipped to
[0, 3] with missing β set to 1 (the v1 beta-adjustment convention). Annualisation is 252/21 per tranche, as in v1.
Max drawdown is computed on 4 staggered compounded tranche curves averaged into one equity curve; because formation
dates are 5 sessions apart and the hold is 21 sessions, that construction carries a one-session overlap — it is applied
*identically* to SPY buy-and-hold so the two drawdowns are like-for-like, and no gate depends on it.

**Turnover.** Mean day-to-day overlap of the selected list over the daily era (`daily == 1`, `fdate ≥ 2025-09-01`,
accept-fold predictions); turnover = 100 − overlap.

---

## 1. Decisions (the pre-registered rules, applied literally)

### 1.1 Champion swap — **NO SWAP. `xgb_A` stays the US champion.**

> SPEC §4.1: *"A challenger replaces `xgb_A` only if BOTH paired differences (per-date IC, per-date production-rule
> excess) have month-block bootstrap CIs above zero; otherwise `xgb_A` stays and the challenger is logged."*

Seven pre-registered challengers were run. **Zero** satisfy the rule, and none is close to satisfying both legs at once
(T5). The pattern is consistent and is the main finding of this lane: the four levers that raise the *ranking* statistic
all lower the *production-rule economics*, and the one challenger that leaves the economics intact (the 3-seed average)
does not move the ranking.

| challenger | leg 1: paired Δ IC, 95% CI | leg 2: paired Δ production excess, 95% CI | verdict |
|---|---|---|---|
| `xgb_A_hl4` | +0.0037 [-0.0025, +0.0104] — includes 0 | −0.70pp [−1.29, −0.15] — **below 0** | fails both |
| `xgb_AEF_hl4` | +0.0062 [-0.0045, +0.0166] — includes 0 | −0.57pp [−1.31, +0.06] — includes 0 | fails both |
| `xgb_A_hl8` | +0.0042 [-0.0009, +0.0093] — includes 0 | −0.49pp [−0.93, −0.05] — **below 0** | fails both |
| `xgb_A_3seed` | +0.0004 [-0.0011, +0.0021] — includes 0 | +0.04pp [−0.25, +0.31] — includes 0 | fails both |
| `ens_A_AEF` | +0.0025 [-0.0022, +0.0073] — includes 0 | −1.15pp [−2.08, −0.28] — **below 0** | fails both |
| `ens_5` | +0.0076 [-0.0009, +0.0169] — includes 0 | −0.99pp [−1.95, −0.08] — **below 0** | fails both |
| `xgb_A_mom` | −0.0030 [-0.0219, +0.0182] — includes 0 | −1.54pp [−2.67, −0.55] — **below 0** | fails both |

### 1.2 Selection-rule swap — **NO SWAP. `top10_ra_sector` stays the production rule.**

> SPEC §4.1: *"A selection rule replaces the production rule only if its per-date excess is not lower (paired CI includes
> or exceeds zero) AND its daily-era turnover is lower by ≥ 10 points."*

Three of the four alternatives clear the excess leg; **none** clears the turnover leg — no alternative rule is even 10
points cheaper, and the two that earn more (`top10_ra_margin`, `top5_ra_sector`) churn *more*, not less (T6). Note in
particular `top5_ra_sector`: +0.76pp per entry over the production rule with a paired CI entirely above zero
[+0.36, +1.22] — but its turnover is 2.3 points **higher**, so the rule as written does not swap. That is the rule
working as intended: it was written to buy turnover reduction, not to chase the highest per-entry number, and a top-5
list is a different risk object (half the names, the same total capital) rather than a cheaper version of the same one.

### 1.3 Gate S3h (hedged overlay) — **FAIL. The v1 rating stands.**

> SPEC §4.1: *"Gate S3h (new): the SPY+overlay book of the production rule beats SPY buy-and-hold per tranche with
> CI > 0 and positive in ≥ 6/10 years — pass → the model may be re-rated 'hedged overlay candidate' (validation lane
> required); fail → the v1 rating stands."*

| statistic | champion `xgb_A`, `top10_ra_sector` | gate |
|---|---|---|
| hedged − SPY per tranche | **+0.50%** | > 0 |
| 95% month-block CI | **[−0.43, +1.58]** — includes zero | **CI > 0 — FAILS** |
| years positive | 6/10 | ≥ 6/10 — passes |
| hedged annualised / SPY annualised | +20.7% / +14.6% | — |
| hedged Sharpe / SPY Sharpe (per tranche) | 0.68 / 0.92 | — |
| hedged max drawdown / SPY max drawdown | **−34.7% / −20.0%** | — |

The first leg fails, so S3h fails and M-022 is **not** re-rated. The two extra rows are the reason the failure is not a
near miss: the hedged overlay's higher mean comes with *more* risk, not less — Sharpe falls from 0.92 to 0.68 and the
drawdown nearly doubles. Buying SPY and stapling a 10-name idiosyncratic overlay on top adds the overlay's variance to
SPY's without removing anything. (`top5_ra_sector` is the only rule whose hedged CI clears zero, +1.23% [+0.12, +2.50],
8/10 years — but its drawdown is worse still, −38.1%, and S3h is defined on the production rule, so it is reported, not
claimed.)

---

## 2. Findings

**F1 — Recency decay is the strongest of the four levers on ranking, and it costs money.** Half-life 4y lifts pooled IC
from +0.0244 to +0.0282 (A) and +0.0306 (A+E+F), and the lift is concentrated exactly where Lane F2 said the decay was
(2017 +0.023→+0.043, 2019 +0.043→+0.059, 2020 +0.013→+0.039, 2025 +0.034→+0.050; T8). But the production top-10 falls
from +1.05% to +0.35% per entry, a paired −0.70pp with a CI below zero. Half-life 8y is the same story at half strength
(IC +0.0287, excess +0.56%, paired −0.49pp CI below zero) — a clean monotone dose-response, which is why this is a real
effect and not noise. The decayed models rank the *pond* better and the *top of the pond* worse. Their picks are not a
different risk class (median ATR 2.68% vs 2.73%), so this is not a volatility artifact: down-weighting 2003–2015 removes
training mass from the only regimes in which the extreme tail of the score behaved, and the top-10 is an extreme-tail
object.

**F2 — Ensembling raises IC the most and destroys the production rule, for a mechanical reason.** `ens_5` has the best
ranking statistic of anything tested (IC +0.0321, CI [+0.0121, +0.0508], 9/10 years, d10−d1 +1.36%) — but its production
top-10 earns +0.06%. The cause is a scale mismatch that the pre-registered definitions made inevitable: the ensembles
score on a within-date percentile rank in (0, 1], so the production rule `score / ATR14%` divides a quantity whose best
and median values differ by ~2× by one that varies ~10× across names. The rule degenerates into a low-volatility sort —
median ATR of the picks drops from 2.73% to 1.53% (T3) — and the ranking information is simply not being used. The
scale-invariant pre-registered rule (`top10_rankblend`) confirms this reading rather than rescuing it: on rankblend the
ensembles do beat the incumbent (`ens_5` +0.32% vs `xgb_A` +0.04%), but rankblend is a *bad rule for everybody*
(−1.01pp vs production on the champion, CI below zero), so the comparison decides nothing economically. Honest summary:
`ens_5` is the best-ranking configuration in the ledger and has no usable long-only expression as pre-registered. Putting
the ensemble back on a return scale is **not** in SPEC §4.1 and was not run; it would be a post-hoc configuration.

**F3 — Seed variance is not where the noise is.** `xgb_A_seed11` and `xgb_A_seed23` (two full extra walk-forwards) land
at IC +0.0241 and +0.0249 against the incumbent's +0.0244; within-date Spearman between seed 7 and seed 11 predictions
is 0.92 on the 1.03M pooled rows. Averaging the three (`xgb_A_3seed`) therefore changes almost nothing: IC +0.0249
(paired +0.0004), production excess +1.09% (paired +0.04pp), both CIs straddling zero. It does cut list churn a little
(turnover 41.2% vs 43.5%) and every one of its economics numbers is a hair above the incumbent's, but nothing is
distinguishable from zero. The production scorer already averages 3 seeds, so this measures the gap between the shipped
scorer and the single-seed walk-forward: **it is immaterial**, which is a useful negative result for the model card.

**F4 — The momentum blend is the worst idea of the five.** `xgb_A_mom` is the only configuration whose IC *falls*
(+0.0215) and its production top-10 loses −0.49% per entry (paired −1.54pp, CI below zero). Half the weight goes to a
rank of 12-1 momentum, which is itself a weak stand-alone signal here and is already inside feature block A, so the
blend mostly dilutes the model with one of its own inputs — and, like the ensembles, it puts the score on a rank scale,
so `score/ATR` degenerates the same way (median ATR 1.45%). Its 2016 IC of −0.023 against the incumbent's +0.059 is the
momentum crash of early 2016 arriving undiluted.

**F5 — The acceptance window says nothing decisive, and was not used for any decision.** Scored once, the incumbent's
production rule is +0.28% per entry [−1.30, +2.02], +0.86% vs SPY (T7). The decayed models have the best acceptance IC
(+0.041, +0.039) — consistent with F1's claim that decay helps ranking — and mediocre-to-negative acceptance economics.
With 235 dates and CIs ~3.5pp wide, nothing here separates any two configurations.

**F6 — Two mechanisms, one lesson.** F1 (decay) and F2 (ensembles) fail for different reasons — one economic, one a
scale artifact — but both point at the same weakness: this model's value is delivered by a 10-name extreme-tail
selection whose behaviour is only loosely coupled to the pooled IC that every challenger was designed to improve. Across
the eight incumbent-plus-challenger configurations the rank correlation between pooled IC and production-rule excess is
**0.00** (−0.21 if the two seed components are included). On eight points that is not a statistic — but it is the
conspicuous absence of the one relationship every challenger in §4.1 assumed. Improving IC is not, on this evidence,
the route to improving M-022.

---

## 3. What this means, in plain English

We tried the four ideas we had written down in advance for making the US swing ranker better: train it to care more
about recent years, average several models together, mix in classic 12-month momentum, and change the way the ten names
are picked out of the score. None of them earned a promotion, and the reason is more interesting than the verdict. Three
of the four made the model's *ordering* of the whole stock universe better — ranking quality rose from 0.024 to as high
as 0.032 — and every one of them made the *actual ten-stock list* worse, because the list lives in the extreme top of
the score where the improvements do not reach. The one change that left the list alone (averaging three random seeds)
also left everything else alone, which at least tells us the shipped scorer and the tested model are the same thing.
We also tested the "hedge it" idea — buy SPY, add the ten-name book minus its market exposure — because that is the only
honest way a signal this size could be said to "beat SPY". It earns about half a percent more per 21-day tranche, but
the range around that number still includes zero, and it gets there by adding risk: Sharpe falls from 0.92 to 0.68 and
the worst drawdown goes from −20% to −35%. So M-022's verdict is unchanged: a real but small ranking signal, worth
using as one input into a discretionary decision, not a book that beats the index. The next real gain will not come
from another learner or another average — it will come from information the model does not have.

---

## 4. Tables

All numbers below are read from `results/walkforward_m022_v2.json`. Pooled = OOS 2016-01→2025-08, 486 formation dates,
weekly cohorts only. `xgb_A_seed11` / `xgb_A_seed23` are components of `xgb_A_3seed`, not challengers in their own
right, and are excluded from the swap decision. Hedged statistics use 461 of the 486 dates (`spy_ret_21` is missing on
the first 25 formation dates of 2016); the drawdown columns drop those dates for both the book and SPY. Turnover is
measured on 235 daily-era dates for every configuration except `ens_5` (214 — its `xgb_AEF_y42` member needs a 42-session
label, so the most recent dates drop out), whose turnover is therefore on a slightly shorter window.

### T1 — What was run

| config | role | source | definition | pooled rows |
|---|---|---|---|---|
| `xgb_A` | incumbent | saved_v1 | v1 champion (saved preds) | 1,026,905 |
| `xgb_A_hl4` | challenger | retrain | recency decay, half-life 4y | 1,026,905 |
| `xgb_AEF_hl4` | challenger | retrain | recency decay on A+E+F, half-life 4y | 1,026,905 |
| `xgb_A_hl8` | challenger | retrain | recency decay, half-life 8y (sensitivity) | 1,026,905 |
| `xgb_A_3seed` | challenger | derived | mean of raw xgb_A OOS preds at seeds 7/11/23 | 1,026,905 |
| `ens_A_AEF` | challenger | derived | mean within-date pct-rank of the saved v1 preds | 1,026,905 |
| `ens_5` | challenger | derived | mean within-date pct-rank of the saved v1 preds (list fixed in SPEC) | 1,026,696 |
| `xgb_A_mom` | challenger | derived | 0.5*rank(xgb_A pred) + 0.5*rank(r_12_1) within date | 1,009,432 |
| `xgb_A_seed11` | component | retrain | xgb_A seed 11 (component of xgb_A_3seed) | 1,026,905 |
| `xgb_A_seed23` | component | retrain | xgb_A seed 23 (component of xgb_A_3seed) | 1,026,905 |

### T2 — Ranking quality, pooled OOS 2016-2025 (486 formation dates, floored pond)

| config | pooled IC | 95% CI | ICIR | IC yrs > 0 | d10-d1 |
|---|---|---|---|---|---|
| `xgb_A` | +0.0244 | [+0.0067, +0.0435] | 0.18 | 9/10 | +1.00% |
| `xgb_A_hl4` | +0.0282 | [+0.0104, +0.0486] | 0.19 | 8/10 | +0.76% |
| `xgb_AEF_hl4` | +0.0306 | [+0.0097, +0.0498] | 0.22 | 8/10 | +0.75% |
| `xgb_A_hl8` | +0.0287 | [+0.0097, +0.0470] | 0.20 | 9/10 | +0.86% |
| `xgb_A_3seed` | +0.0249 | [+0.0064, +0.0436] | 0.18 | 9/10 | +1.03% |
| `ens_A_AEF` | +0.0270 | [+0.0076, +0.0460] | 0.20 | 9/10 | +1.02% |
| `ens_5` | +0.0321 | [+0.0121, +0.0508] | 0.23 | 9/10 | +1.36% |
| `xgb_A_mom` | +0.0215 | [+0.0049, +0.0393] | 0.16 | 8/10 | +1.05% |
| `xgb_A_seed11` | +0.0241 | [+0.0053, +0.0424] | 0.18 | 9/10 | +1.00% |
| `xgb_A_seed23` | +0.0249 | [+0.0070, +0.0429] | 0.19 | 9/10 | +0.95% |

### T3 — config x rule: selection economics per entry, pooled OOS 2016-2025

| config | rule | n/date | excess/entry | 95% CI | median | share neg | median ATR | vs SPY | beta-adj | turnover |
|---|---|---|---|---|---|---|---|---|---|---|
| `xgb_A` | top10_ra_sector | 10.00 | +1.05% | [+0.32, +1.94] | -0.00% | 50.5% | 2.73% | +0.74% | +0.80% | 43.5% |
| `xgb_A` | top10_ra_margin | 9.88 | +1.13% | [+0.38, +1.99] | -0.02% | 50.3% | 2.78% | +0.82% | +0.85% | 45.0% |
| `xgb_A` | top10_rankblend | 10.00 | +0.04% | [-0.45, +0.56] | -0.15% | 51.1% | 1.74% | -0.14% | +0.34% | 49.7% |
| `xgb_A` | top10_ra_floor100 | 10.00 | +0.80% | [+0.24, +1.43] | +0.08% | 50.1% | 2.40% | +0.59% | +0.74% | 45.4% |
| `xgb_A` | top5_ra_sector | 5.00 | +1.81% | [+0.81, +2.92] | +0.31% | 48.8% | 2.51% | +1.48% | +1.53% | 45.8% |
| `xgb_A_hl4` | top10_ra_sector | 10.00 | +0.35% | [-0.27, +1.07] | -0.14% | 51.1% | 2.68% | +0.08% | +0.07% | 47.4% |
| `xgb_A_hl4` | top10_ra_margin | 9.85 | +0.36% | [-0.30, +1.04] | -0.13% | 51.0% | 2.73% | +0.08% | +0.06% | 48.2% |
| `xgb_A_hl4` | top10_rankblend | 10.00 | +0.04% | [-0.48, +0.59] | -0.20% | 51.5% | 1.79% | -0.13% | +0.35% | 54.4% |
| `xgb_A_hl4` | top10_ra_floor100 | 10.00 | +0.55% | [+0.00, +1.09] | -0.07% | 50.8% | 2.30% | +0.33% | +0.49% | 48.6% |
| `xgb_A_hl4` | top5_ra_sector | 5.00 | +0.45% | [-0.31, +1.33] | -0.08% | 50.5% | 2.43% | +0.23% | +0.22% | 49.2% |
| `xgb_AEF_hl4` | top10_ra_sector | 10.00 | +0.48% | [-0.21, +1.18] | -0.24% | 51.6% | 2.28% | +0.21% | +0.30% | 40.2% |
| `xgb_AEF_hl4` | top10_ra_margin | 9.85 | +0.54% | [-0.11, +1.24] | -0.22% | 51.6% | 2.32% | +0.27% | +0.37% | 41.1% |
| `xgb_AEF_hl4` | top10_rankblend | 10.00 | +0.01% | [-0.56, +0.59] | +0.01% | 51.2% | 1.71% | -0.17% | +0.35% | 42.1% |
| `xgb_AEF_hl4` | top10_ra_floor100 | 10.00 | +0.45% | [-0.20, +1.07] | +0.02% | 50.4% | 2.20% | +0.26% | +0.50% | 41.6% |
| `xgb_AEF_hl4` | top5_ra_sector | 5.00 | +0.79% | [-0.01, +1.54] | -0.14% | 50.5% | 2.15% | +0.56% | +0.73% | 40.8% |
| `xgb_A_hl8` | top10_ra_sector | 10.00 | +0.56% | [-0.14, +1.24] | -0.00% | 50.6% | 2.60% | +0.28% | +0.37% | 45.8% |
| `xgb_A_hl8` | top10_ra_margin | 9.83 | +0.53% | [-0.15, +1.20] | +0.13% | 50.6% | 2.62% | +0.25% | +0.34% | 47.4% |
| `xgb_A_hl8` | top10_rankblend | 10.00 | +0.13% | [-0.38, +0.65] | -0.12% | 51.3% | 1.78% | -0.05% | +0.42% | 50.3% |
| `xgb_A_hl8` | top10_ra_floor100 | 10.00 | +0.70% | [+0.10, +1.21] | +0.20% | 49.8% | 2.35% | +0.43% | +0.60% | 49.0% |
| `xgb_A_hl8` | top5_ra_sector | 5.00 | +0.90% | [-0.05, +1.86] | +0.26% | 49.1% | 2.40% | +0.63% | +0.68% | 48.5% |
| `xgb_A_3seed` | top10_ra_sector | 10.00 | +1.09% | [+0.24, +2.04] | -0.17% | 50.8% | 2.68% | +0.78% | +0.86% | 41.2% |
| `xgb_A_3seed` | top10_ra_margin | 9.85 | +1.14% | [+0.34, +2.05] | -0.09% | 50.5% | 2.71% | +0.84% | +0.91% | 42.6% |
| `xgb_A_3seed` | top10_rankblend | 10.00 | +0.01% | [-0.50, +0.64] | -0.21% | 51.6% | 1.78% | -0.18% | +0.29% | 44.8% |
| `xgb_A_3seed` | top10_ra_floor100 | 10.00 | +0.85% | [+0.29, +1.46] | +0.02% | 50.1% | 2.40% | +0.66% | +0.81% | 42.4% |
| `xgb_A_3seed` | top5_ra_sector | 5.00 | +1.82% | [+0.78, +3.05] | +0.16% | 48.8% | 2.51% | +1.53% | +1.68% | 43.9% |
| `ens_A_AEF` | top10_ra_sector | 10.00 | -0.10% | [-0.66, +0.47] | -0.17% | 52.1% | 1.50% | -0.28% | +0.28% | 30.2% |
| `ens_A_AEF` | top10_ra_margin | 9.85 | +0.05% | [-0.40, +0.55] | -0.10% | 51.2% | 1.77% | -0.13% | +0.30% | 45.2% |
| `ens_A_AEF` | top10_rankblend | 10.00 | +0.07% | [-0.42, +0.65] | -0.15% | 50.4% | 1.76% | -0.12% | +0.36% | 44.0% |
| `ens_A_AEF` | top10_ra_floor100 | 10.00 | +0.08% | [-0.49, +0.66] | +0.04% | 50.0% | 1.58% | -0.11% | +0.41% | 32.7% |
| `ens_A_AEF` | top5_ra_sector | 5.00 | +0.06% | [-0.59, +0.82] | -0.31% | 52.1% | 1.41% | -0.16% | +0.52% | 27.1% |
| `ens_5` | top10_ra_sector | 10.00 | +0.06% | [-0.48, +0.62] | +0.03% | 51.0% | 1.53% | -0.11% | +0.44% | 26.8% |
| `ens_5` | top10_ra_margin | 9.91 | +0.32% | [-0.11, +0.84] | +0.12% | 49.8% | 1.79% | +0.14% | +0.51% | 38.8% |
| `ens_5` | top10_rankblend | 10.00 | +0.32% | [-0.14, +0.90] | +0.19% | 49.8% | 1.80% | +0.10% | +0.55% | 35.9% |
| `ens_5` | top10_ra_floor100 | 10.00 | +0.14% | [-0.38, +0.70] | +0.28% | 49.4% | 1.63% | -0.07% | +0.43% | 26.9% |
| `ens_5` | top5_ra_sector | 5.00 | +0.24% | [-0.43, +0.98] | +0.03% | 50.1% | 1.42% | +0.04% | +0.65% | 23.3% |
| `xgb_A_mom` | top10_ra_sector | 10.00 | -0.49% | [-1.15, +0.15] | -0.32% | 52.6% | 1.45% | -0.68% | -0.05% | 24.2% |
| `xgb_A_mom` | top10_ra_margin | 9.97 | -0.32% | [-0.92, +0.26] | -0.28% | 53.0% | 1.72% | -0.49% | -0.02% | 44.9% |
| `xgb_A_mom` | top10_rankblend | 10.00 | -0.31% | [-0.91, +0.30] | -0.37% | 52.8% | 1.76% | -0.51% | -0.04% | 38.8% |
| `xgb_A_mom` | top10_ra_floor100 | 10.00 | -0.17% | [-0.84, +0.56] | +0.01% | 50.6% | 1.56% | -0.35% | +0.27% | 27.8% |
| `xgb_A_mom` | top5_ra_sector | 5.00 | -0.56% | [-1.25, +0.15] | -0.13% | 52.5% | 1.31% | -0.78% | -0.07% | 23.1% |
| `xgb_A_seed11` | top10_ra_sector | 10.00 | +0.88% | [+0.12, +1.73] | -0.22% | 51.5% | 2.70% | +0.64% | +0.77% | 40.6% |
| `xgb_A_seed11` | top10_ra_margin | 9.87 | +0.97% | [+0.16, +1.93] | -0.25% | 51.5% | 2.73% | +0.73% | +0.86% | 41.7% |
| `xgb_A_seed11` | top10_rankblend | 10.00 | +0.10% | [-0.40, +0.65] | -0.23% | 51.6% | 1.77% | -0.09% | +0.36% | 45.4% |
| `xgb_A_seed11` | top10_ra_floor100 | 10.00 | +0.81% | [+0.25, +1.40] | -0.00% | 50.4% | 2.40% | +0.62% | +0.78% | 42.7% |
| `xgb_A_seed11` | top5_ra_sector | 5.00 | +1.75% | [+0.84, +2.84] | +0.15% | 49.5% | 2.56% | +1.44% | +1.62% | 44.4% |
| `xgb_A_seed23` | top10_ra_sector | 10.00 | +1.04% | [+0.13, +2.12] | -0.38% | 51.3% | 2.64% | +0.74% | +0.81% | 46.6% |
| `xgb_A_seed23` | top10_ra_margin | 9.86 | +1.07% | [+0.17, +2.12] | -0.24% | 51.2% | 2.65% | +0.77% | +0.84% | 46.9% |
| `xgb_A_seed23` | top10_rankblend | 10.00 | +0.15% | [-0.36, +0.75] | -0.15% | 51.2% | 1.78% | -0.00% | +0.47% | 49.4% |
| `xgb_A_seed23` | top10_ra_floor100 | 10.00 | +0.73% | [+0.16, +1.36] | -0.12% | 50.6% | 2.39% | +0.55% | +0.71% | 45.9% |
| `xgb_A_seed23` | top5_ra_sector | 5.00 | +1.50% | [+0.46, +2.65] | -0.08% | 50.2% | 2.44% | +1.23% | +1.39% | 46.7% |

### T4 — hedged expression (SPY + overlay), pooled OOS 2016-2025

| config | rule | hedged ann | SPY ann | hedged Sharpe | SPY Sharpe | hedged maxDD | SPY maxDD | hedged - SPY /tranche | 95% CI | yrs > 0 |
|---|---|---|---|---|---|---|---|---|---|---|
| `xgb_A` | top10_ra_sector | +20.7% | +14.6% | 0.68 | 0.92 | -34.7% | -20.0% | +0.50% | [-0.43, +1.58] | 6/10 |
| `xgb_A` | top10_ra_margin | +21.3% | +14.6% | 0.69 | 0.92 | -34.3% | -20.0% | +0.55% | [-0.39, +1.60] | 6/10 |
| `xgb_A` | top10_rankblend | +15.1% | +14.6% | 0.68 | 0.92 | -31.9% | -20.0% | +0.04% | [-0.41, +0.46] | 6/10 |
| `xgb_A` | top10_ra_floor100 | +19.9% | +14.6% | 0.76 | 0.92 | -28.0% | -20.0% | +0.44% | [-0.20, +1.15] | 8/10 |
| `xgb_A` | top5_ra_sector | +29.5% | +14.6% | 0.78 | 0.92 | -38.1% | -20.0% | +1.23% | [+0.12, +2.50] | 8/10 |
| `xgb_A_hl4` | top10_ra_sector | +11.9% | +14.6% | 0.42 | 0.92 | -37.1% | -20.0% | -0.23% | [-1.12, +0.62] | 4/10 |
| `xgb_A_hl4` | top10_ra_margin | +11.7% | +14.6% | 0.41 | 0.92 | -36.8% | -20.0% | -0.24% | [-1.09, +0.61] | 4/10 |
| `xgb_A_hl4` | top10_rankblend | +15.2% | +14.6% | 0.68 | 0.92 | -32.0% | -20.0% | +0.05% | [-0.38, +0.45] | 4/10 |
| `xgb_A_hl4` | top10_ra_floor100 | +16.9% | +14.6% | 0.66 | 0.92 | -30.8% | -20.0% | +0.19% | [-0.44, +0.76] | 5/10 |
| `xgb_A_hl4` | top5_ra_sector | +13.7% | +14.6% | 0.42 | 0.92 | -40.2% | -20.0% | -0.08% | [-1.02, +0.85] | 4/10 |
| `xgb_AEF_hl4` | top10_ra_sector | +14.7% | +14.6% | 0.57 | 0.92 | -32.8% | -20.0% | +0.00% | [-0.81, +0.77] | 4/10 |
| `xgb_AEF_hl4` | top10_ra_margin | +15.5% | +14.6% | 0.57 | 0.92 | -33.6% | -20.0% | +0.07% | [-0.69, +0.89] | 4/10 |
| `xgb_AEF_hl4` | top10_rankblend | +15.3% | +14.6% | 0.71 | 0.92 | -31.7% | -20.0% | +0.05% | [-0.32, +0.40] | 5/10 |
| `xgb_AEF_hl4` | top10_ra_floor100 | +17.0% | +14.6% | 0.66 | 0.92 | -41.2% | -20.0% | +0.20% | [-0.46, +0.88] | 6/10 |
| `xgb_AEF_hl4` | top5_ra_sector | +19.8% | +14.6% | 0.64 | 0.92 | -35.1% | -20.0% | +0.43% | [-0.42, +1.30] | 6/10 |
| `xgb_A_hl8` | top10_ra_sector | +15.5% | +14.6% | 0.54 | 0.92 | -33.9% | -20.0% | +0.07% | [-0.79, +1.02] | 3/10 |
| `xgb_A_hl8` | top10_ra_margin | +15.1% | +14.6% | 0.52 | 0.92 | -34.4% | -20.0% | +0.04% | [-0.83, +0.98] | 3/10 |
| `xgb_A_hl8` | top10_rankblend | +16.1% | +14.6% | 0.73 | 0.92 | -30.1% | -20.0% | +0.12% | [-0.27, +0.51] | 6/10 |
| `xgb_A_hl8` | top10_ra_floor100 | +18.3% | +14.6% | 0.72 | 0.92 | -35.8% | -20.0% | +0.30% | [-0.30, +0.97] | 5/10 |
| `xgb_A_hl8` | top5_ra_sector | +19.2% | +14.6% | 0.55 | 0.92 | -38.2% | -20.0% | +0.38% | [-0.64, +1.56] | 5/10 |
| `xgb_A_3seed` | top10_ra_sector | +21.3% | +14.6% | 0.70 | 0.92 | -35.5% | -20.0% | +0.56% | [-0.42, +1.62] | 6/10 |
| `xgb_A_3seed` | top10_ra_margin | +22.0% | +14.6% | 0.72 | 0.92 | -33.3% | -20.0% | +0.61% | [-0.35, +1.71] | 6/10 |
| `xgb_A_3seed` | top10_rankblend | +14.5% | +14.6% | 0.64 | 0.92 | -31.4% | -20.0% | -0.01% | [-0.46, +0.49] | 5/10 |
| `xgb_A_3seed` | top10_ra_floor100 | +20.8% | +14.6% | 0.78 | 0.92 | -35.7% | -20.0% | +0.51% | [-0.17, +1.24] | 7/10 |
| `xgb_A_3seed` | top5_ra_sector | +31.2% | +14.6% | 0.81 | 0.92 | -35.8% | -20.0% | +1.38% | [+0.16, +2.68] | 8/10 |
| `ens_A_AEF` | top10_ra_sector | +14.4% | +14.6% | 0.62 | 0.92 | -34.0% | -20.0% | -0.02% | [-0.44, +0.38] | 5/10 |
| `ens_A_AEF` | top10_ra_margin | +14.7% | +14.6% | 0.63 | 0.92 | -33.1% | -20.0% | +0.00% | [-0.45, +0.46] | 6/10 |
| `ens_A_AEF` | top10_rankblend | +15.4% | +14.6% | 0.67 | 0.92 | -32.1% | -20.0% | +0.06% | [-0.38, +0.52] | 6/10 |
| `ens_A_AEF` | top10_ra_floor100 | +16.0% | +14.6% | 0.73 | 0.92 | -30.6% | -20.0% | +0.11% | [-0.28, +0.47] | 7/10 |
| `ens_A_AEF` | top5_ra_sector | +17.3% | +14.6% | 0.67 | 0.92 | -31.7% | -20.0% | +0.22% | [-0.31, +0.79] | 6/10 |
| `ens_5` | top10_ra_sector | +16.3% | +14.6% | 0.72 | 0.92 | -33.7% | -20.0% | +0.14% | [-0.28, +0.54] | 7/10 |
| `ens_5` | top10_ra_margin | +17.1% | +14.6% | 0.74 | 0.92 | -31.5% | -20.0% | +0.21% | [-0.26, +0.68] | 6/10 |
| `ens_5` | top10_rankblend | +17.6% | +14.6% | 0.73 | 0.92 | -34.0% | -20.0% | +0.25% | [-0.23, +0.73] | 7/10 |
| `ens_5` | top10_ra_floor100 | +16.2% | +14.6% | 0.73 | 0.92 | -32.3% | -20.0% | +0.13% | [-0.25, +0.50] | 4/10 |
| `ens_5` | top5_ra_sector | +18.8% | +14.6% | 0.74 | 0.92 | -34.9% | -20.0% | +0.35% | [-0.25, +0.89] | 7/10 |
| `xgb_A_mom` | top10_ra_sector | +10.5% | +14.6% | 0.49 | 0.92 | -33.0% | -20.0% | -0.35% | [-0.76, +0.02] | 4/10 |
| `xgb_A_mom` | top10_ra_margin | +10.9% | +14.6% | 0.48 | 0.92 | -32.3% | -20.0% | -0.32% | [-0.68, +0.07] | 3/10 |
| `xgb_A_mom` | top10_rankblend | +10.5% | +14.6% | 0.49 | 0.92 | -32.0% | -20.0% | -0.34% | [-0.74, +0.01] | 3/10 |
| `xgb_A_mom` | top10_ra_floor100 | +14.2% | +14.6% | 0.65 | 0.92 | -30.4% | -20.0% | -0.03% | [-0.39, +0.30] | 4/10 |
| `xgb_A_mom` | top5_ra_sector | +10.2% | +14.6% | 0.46 | 0.92 | -36.0% | -20.0% | -0.37% | [-0.79, +0.03] | 3/10 |
| `xgb_A_seed11` | top10_ra_sector | +20.2% | +14.6% | 0.66 | 0.92 | -31.2% | -20.0% | +0.47% | [-0.52, +1.57] | 6/10 |
| `xgb_A_seed11` | top10_ra_margin | +21.3% | +14.6% | 0.68 | 0.92 | -33.0% | -20.0% | +0.56% | [-0.42, +1.82] | 6/10 |
| `xgb_A_seed11` | top10_rankblend | +15.4% | +14.6% | 0.66 | 0.92 | -34.5% | -20.0% | +0.06% | [-0.36, +0.50] | 6/10 |
| `xgb_A_seed11` | top10_ra_floor100 | +20.4% | +14.6% | 0.76 | 0.92 | -30.2% | -20.0% | +0.48% | [-0.13, +1.25] | 6/10 |
| `xgb_A_seed11` | top5_ra_sector | +30.4% | +14.6% | 0.86 | 0.92 | -26.1% | -20.0% | +1.32% | [+0.19, +2.55] | 8/10 |
| `xgb_A_seed23` | top10_ra_sector | +20.8% | +14.6% | 0.64 | 0.92 | -33.7% | -20.0% | +0.51% | [-0.51, +1.71] | 5/10 |
| `xgb_A_seed23` | top10_ra_margin | +21.2% | +14.6% | 0.65 | 0.92 | -31.1% | -20.0% | +0.54% | [-0.45, +1.75] | 6/10 |
| `xgb_A_seed23` | top10_rankblend | +16.7% | +14.6% | 0.72 | 0.92 | -31.1% | -20.0% | +0.17% | [-0.31, +0.61] | 5/10 |
| `xgb_A_seed23` | top10_ra_floor100 | +19.5% | +14.6% | 0.74 | 0.92 | -32.3% | -20.0% | +0.41% | [-0.26, +1.12] | 6/10 |
| `xgb_A_seed23` | top5_ra_sector | +27.8% | +14.6% | 0.77 | 0.92 | -32.7% | -20.0% | +1.09% | [-0.12, +2.29] | 7/10 |

### T5 — paired differences vs the incumbent xgb_A (same dates, month-block bootstrap)

| challenger | d IC | 95% CI | d excess (production rule) | 95% CI | d hedged (production) | 95% CI | both CIs > 0 |
|---|---|---|---|---|---|---|---|
| `xgb_A_hl4` | +0.0037 | [-0.0025, +0.0104] | -0.70pp | [-1.29, -0.15] | -0.73pp | [-1.32, -0.23] | no |
| `xgb_AEF_hl4` | +0.0062 | [-0.0045, +0.0166] | -0.57pp | [-1.31, +0.06] | -0.50pp | [-1.21, +0.20] | no |
| `xgb_A_hl8` | +0.0042 | [-0.0009, +0.0093] | -0.49pp | [-0.93, -0.05] | -0.43pp | [-0.85, +0.02] | no |
| `xgb_A_3seed` | +0.0004 | [-0.0011, +0.0021] | +0.04pp | [-0.25, +0.31] | +0.06pp | [-0.22, +0.37] | no |
| `ens_A_AEF` | +0.0025 | [-0.0022, +0.0073] | -1.15pp | [-2.08, -0.28] | -0.53pp | [-1.58, +0.35] | no |
| `ens_5` | +0.0076 | [-0.0009, +0.0169] | -0.99pp | [-1.95, -0.08] | -0.36pp | [-1.42, +0.54] | no |
| `xgb_A_mom` | -0.0030 | [-0.0219, +0.0182] | -1.54pp | [-2.67, -0.55] | -0.85pp | [-1.89, +0.10] | no |
| `xgb_A_seed11` | -0.0003 | [-0.0038, +0.0030] | -0.17pp | [-0.60, +0.21] | -0.04pp | [-0.45, +0.46] | no |
| `xgb_A_seed23` | +0.0005 | [-0.0022, +0.0028] | -0.01pp | [-0.40, +0.40] | +0.01pp | [-0.40, +0.49] | no |

### T6 — selection rules on the champion (paired vs the production rule)

| rule | excess/entry | d vs production | 95% CI | not lower | turnover | drop vs production | lower by >= 10pts | swap |
|---|---|---|---|---|---|---|---|---|
| top10_ra_sector (production) | +1.05% | - | - | - | 43.5% | - | - | - |
| top10_ra_margin | +1.13% | +0.08pp | [-0.06, +0.26] | yes | 45.0% | -1.4pts | NO | no |
| top10_rankblend | +0.04% | -1.01pp | [-1.99, -0.19] | NO | 49.7% | -6.2pts | NO | no |
| top10_ra_floor100 | +0.80% | -0.25pp | [-0.86, +0.31] | yes | 45.4% | -1.9pts | NO | no |
| top5_ra_sector | +1.81% | +0.76pp | [+0.36, +1.22] | yes | 45.8% | -2.3pts | NO | no |

### T7 — acceptance window (fdate >= 2025-09-01, scored once), production rule

| config | IC | excess/entry | 95% CI | vs SPY | beta-adj | hedged - SPY | dates |
|---|---|---|---|---|---|---|---|
| `xgb_A` | +0.0265 | +0.28% | [-1.30, +2.02] | +0.86% | +0.71% | +0.41% | 235 |
| `xgb_A_hl4` | +0.0408 | +0.47% | [-1.33, +2.66] | +1.05% | +0.31% | +0.01% | 235 |
| `xgb_AEF_hl4` | +0.0393 | -0.80% | [-2.81, +1.23] | -0.22% | -0.62% | -0.92% | 235 |
| `xgb_A_hl8` | +0.0296 | -0.16% | [-1.49, +1.36] | +0.42% | +0.05% | -0.25% | 235 |
| `xgb_A_3seed` | +0.0228 | -0.27% | [-2.00, +1.58] | +0.31% | +0.08% | -0.22% | 235 |
| `ens_A_AEF` | +0.0237 | -1.29% | [-2.94, +0.48] | -0.71% | +0.36% | +0.06% | 235 |
| `ens_5` | +0.0343 | -1.05% | [-2.48, +0.52] | -0.47% | +0.57% | +0.27% | 214 |
| `xgb_A_mom` | +0.0184 | -1.26% | [-2.75, +0.46] | -0.68% | +0.38% | +0.08% | 235 |
| `xgb_A_seed11` | +0.0190 | -0.61% | [-2.12, +1.32] | -0.03% | -0.28% | -0.58% | 235 |
| `xgb_A_seed23` | +0.0213 | -0.17% | [-1.66, +1.50] | +0.41% | +0.13% | -0.17% | 235 |

### T8 — IC by year, pooled folds

| config | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|---|---|---|---|
| `xgb_A` | +0.059 | +0.023 | +0.034 | +0.043 | +0.013 | +0.008 | -0.030 | +0.024 | +0.039 | +0.034 |
| `xgb_A_hl4` | +0.057 | +0.043 | +0.032 | +0.059 | +0.039 | -0.005 | -0.032 | +0.026 | +0.021 | +0.050 |
| `xgb_AEF_hl4` | +0.056 | +0.052 | +0.027 | +0.065 | +0.058 | -0.006 | -0.033 | +0.021 | +0.025 | +0.044 |
| `xgb_A_hl8` | +0.052 | +0.040 | +0.030 | +0.061 | +0.039 | +0.000 | -0.032 | +0.033 | +0.026 | +0.043 |
| `xgb_A_3seed` | +0.058 | +0.021 | +0.032 | +0.049 | +0.018 | +0.008 | -0.033 | +0.027 | +0.035 | +0.036 |
| `ens_A_AEF` | +0.063 | +0.025 | +0.033 | +0.056 | +0.025 | +0.000 | -0.034 | +0.031 | +0.040 | +0.033 |
| `ens_5` | +0.069 | +0.033 | +0.030 | +0.058 | +0.055 | +0.002 | -0.048 | +0.038 | +0.046 | +0.038 |
| `xgb_A_mom` | -0.023 | +0.034 | +0.013 | +0.048 | +0.036 | -0.020 | +0.024 | +0.015 | +0.055 | +0.037 |
| `xgb_A_seed11` | +0.057 | +0.021 | +0.024 | +0.051 | +0.027 | +0.011 | -0.039 | +0.021 | +0.034 | +0.040 |
| `xgb_A_seed23` | +0.052 | +0.018 | +0.036 | +0.052 | +0.017 | +0.005 | -0.026 | +0.033 | +0.031 | +0.033 |

---

## 5. Ledger and reproduction

| item | value |
|---|---|
| pre-registration | SPEC.md §4.1, written 2026-09-17 05:15 SGT before any v2 run |
| ledger line | `experiments.log` 2026-09-17 05:25, appended before the first retrain |
| harness | `code/wf_m022_v2.py` (imports `code/wf_m022.py` as `W`; `wf_m022.py` unchanged) |
| job | `code/run_wf_v2.sh submit` → launchd `com.digant.m022.wfv2`, log `state/wf_v2.log`, marker `state/WF_V2_DONE`, job removes itself |
| retrains | 5 walk-forwards × 11 folds, xgboost `n_jobs=6`, 05:42→06:29 SGT; peak process footprint 3.96 GB |
| predictions | `validation/wf_preds/{xgb_A_hl4, xgb_AEF_hl4, xgb_A_hl8, xgb_A_seed11, xgb_A_seed23, xgb_A_3seed, ens_A_AEF, ens_5, xgb_A_mom}.parquet` |
| post-hoc configurations run | **none** — every configuration in this report is in SPEC §4.1 |

Everything not in SPEC §4.1 was left unrun: no rescaled ensemble, no new selection rule, no hyperparameter search, no
alternative horizon. The one judgement call not fixed by the SPEC is the tie-break if several challengers had qualified
for the champion swap (largest paired-IC CI lower bound); it was never exercised, because none qualified.
