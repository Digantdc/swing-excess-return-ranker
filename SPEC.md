# M-022 — SWING EXCESS-RETURN RANKER — SPEC v0.1 (refined brief, 2026-09-09; probe numbers appended when the run lands)

## 0. The brief, refined
**Owner's ask.** Turn M-021 into a high-performing model that picks the top 5–10 stocks for swing trading; I may choose the
holding period, the target (beat SPY if possible), the method, the features, the training period — anything. The result will
be benchmarked against other vendors' models on the same exercise.

**What the evidence forces.** M-021 (independently validated NOT FIT) established three facts that any successor must respect:
(1) a fixed-% take-profit with a volatility-scaled stop is structurally unprofitable at every volatility level — the break-even
hit rate rises with volatility faster than the achievable hit rate (VAL V-01); (2) price/volume features alone carry ~0.01
rank-IC of *direction* at 10 sessions (Lane F "IC dir"; edge-lab AUC 0.505) — the learner is not the constraint, the
information is; (3) the drift that exists accrues from day 2 onward and is still accruing at day 14 (Lane Q §Q4), while day 1
is negative and gap-up opens lose (−0.48pp) — so the horizon should lengthen and the entry should move to the close.

**The model problem, restated.**
| element | statement |
|---|---|
| Decision | Every Friday close (weekly cadence; a daily variant is a sensitivity), choose 10 (report 5 too) US names to enter at the close, hold **21 sessions** as one tranche (four overlapping weekly tranches make the book), exit at the horizon; a disaster stop only (close < entry − 3×ATR14, or −20%); no take-profit cap. |
| Target / label | `y21` = 21-session return from entry, **within-date demeaned** (= excess over the equal-weight universe; rank-equivalent to any market benchmark); reported against SPY. Graded relevance for a rank objective (quintile of y21). |
| Why 21 sessions | Signal-to-noise improves with horizon for cross-sectional signals (PEAD, revisions, reversal, residual momentum peak at 2–8 weeks); trade count falls 5–10× so the 0.25% round trip stops mattering; the measured drift is still accruing at day 14. 10 and 42 sessions are pre-registered sensitivities. |
| Universe | US common stocks ≥ $10M/day, ≥ $5, ≥ 6 months listed, ex-ETF; training on ≥ $2M/day; 2016→ includes recovered delistings, pre-2017 is survivor-only (disclosed; claims restricted to 2016→ where it matters). |
| Information (the change that can matter) | A = M-021's 89 price/volume/regime features (ranks) · **E = events**: earnings-announcement reaction (EAR = 3-day abnormal return around the 8-K item 2.02, abnormal volume, days since), XBRL standardised unexpected earnings (SUE) and revenue growth by *filing* date, FINRA short interest (level, change; 2020→), Form 4 insider net buying, 8-K financing (2.03/3.02) and officer-change (5.02) flags · **F = fundamentals (PIT, XBRL)**: accruals, asset growth, gross-margin trend, shares-outstanding change (buybacks/dilution), cash runway · **X = cross-sectional structure**: industry momentum, residual (idiosyncratic) 6-1 momentum, 52-week-high proximity, overnight-vs-intraday return split, IPO age · **regime as features** (no hard gate). News/sentiment (Alpaca–Benzinga, owner approval) and analyst revisions (paid) are phase 2. |
| Method | Champion class: gradient-boosted trees on within-date ranks — XGBoost regressor on clipped y21 and LambdaMART (rank:ndcg) with graded relevance, 3-seed ensemble; challengers: ridge on ranks, industry-neutralised ranks, a two-stage (stage 1 rank, stage 2 sizing/meta-label). Hyperparameters frozen from M-001/M-021 unless a logged search is run (≤ 20 trials). |
| Execution rules carried from evidence | enter at the close (not the next open); veto a gap-up ≥ 1×ATR at the next open for the daily variant; one name per industry; equal $ weights; no earnings-window exclusion (a PEAD-driven model *wants* post-announcement names — the exclusion is tested, not assumed). |
| Benchmark ladder (identical folds; the vendor comparison uses the same ladder) | random · ATR% · 1-month reversal (−r_21d) · 12-1 momentum · residual momentum · EAR top decile · SUE top decile · insider-buying · the M-011 momentum rule · SPY buy-and-hold · equal-weight universe. |
| Pre-registered success criteria (walk-forward 2016–2025, floored, plus the untouched acceptance window) | S1 pooled rank IC ≥ 0.03 with month-block CI > 0 and IC > 0 in ≥ 7/10 years · S2 floored top-10 mean excess return per entry ≥ +0.8% (≈ +10%/yr gross) with CI > 0 · S3 staggered top-10 book: net return above SPY over 2016–2025 with CI > 0, max drawdown ≤ 1.5× SPY's, positive in ≥ 6/10 years · S4 deflated-Sharpe probability ≥ 0.9 given the trial count; CSCV PBO ≤ 0.3 · S5 same sign in the acceptance window. If S1–S2 pass but S3 fails, the deliverable is a validated *signal* (for the owner's discretionary use) and not a book. |
| Honest expectation (from the literature and this project's priors) | monthly rank IC 0.03–0.05 is a real, sustainable signal for a full ML cross-sectional model; top-decile long-only excess of ~0.5–1%/month gross is typical in small caps and roughly half that above a $10M/day floor; a 10-name book carries large idiosyncratic noise, so year-by-year outperformance of SPY is a coin flip even for a good model. Any vendor claiming daily-horizon "accuracy" above ~53% will be run through this ladder. |

## 1. Protocol (unchanged discipline)
Chronological expanding walk-forward, annual refits 2016–2025, purge 21 sessions + embargo 21 sessions, acceptance window
2025-09→2026-07 scored once; training cohorts every 5th session (weekly) with a weekday rotation; month-block bootstrap CIs;
CSCV/PBO and deflated Sharpe across every configuration in the ledger; independent validation (7 lanes) before any use;
platform card M-022 with the same honesty rules (NOT FIT stays NOT FIT).

## 2. Feasibility probe (pre-registered 2026-09-09, `probe/m022_probe.py`)
Before building, measure the ceiling on the *existing* data: XGB/ridge on ranks, feature sets A vs A+E vs E, 21-session
EW-excess label, walk-forward 2016–2025 + acceptance. Decision rule: build M-022 only if A+E reaches pooled IC ≥ 0.02 with
CI > 0 (half of S1 — the remaining half is expected from the F/X blocks and the weekly cadence); otherwise the honest answer
to "can this be made high-performing" is "not with free point-in-time data" and the next step is a paid information source
(analyst revisions, news archive), not a new learner.

### Probe results (run 2026-09-09 15:40–16:25 SGT)


| config | feats | pooled IC | ICIR | IC years>0 | top-10 excess vs EW (per entry) | 95% CI | top-10 vs SPY | d10−d1 | accept IC | accept top-10 vs SPY |
|---|---|---|---|---|---|---|---|---|---|---|
| xgb_A | 89 | +0.0261 | 0.20 | 9/10 | +2.39% | [+1.00, +3.95] | +1.83% | +0.92% | +0.0197 | +2.41% |
| xgb_AE | 98 | +0.0302 | 0.24 | 9/10 | +3.36% | [+1.74, +5.09] | +2.89% | +1.10% | +0.0161 | +2.58% |
| xgb_E | 9 | +0.0118 | 0.17 | 8/10 | +0.81% | [-0.16, +1.82] | +0.62% | +0.09% | -0.0050 | +4.58% |
| ridge_AE | 98 | +0.0186 | 0.19 | 9/10 | +1.94% | [+0.86, +3.15] | +1.63% | +1.14% | +0.0026 | +2.27% |
| ridge_E | 9 | +0.0119 | 0.16 | 6/10 | +0.26% | [-0.41, +1.00] | +0.06% | +0.18% | +0.0058 | +0.11% |

## Events block, univariate (per-date rank IC vs the 21-session excess return, 2005→)

| feature | IC | ICIR | coverage |
|---|---|---|---|
| ear | -0.0003 | -0.00 | 0.51 |
| abn_vol_ear | +0.0171 | 0.21 | 0.51 |
| days_since_ear | +0.0089 | 0.13 | 0.51 |
| ear_recent | -0.0007 | -0.02 | 1.00 |
| sue | +0.0088 | 0.12 | 0.62 |
| rev_yoy_q | +0.0135 | 0.13 | 0.54 |
| ni_sue | +0.0094 | 0.13 | 0.62 |
| si_dtc | +nan | nan | 0.00 |
| si_chg | +nan | nan | 0.00 |

Decision rule met (A+E pooled IC 0.030 > 0.02). Audit of tails, volatility tilt, floors, beta, sectors and a tranche book follows before the build (`probe/AUDIT.md`).


## 3. Audit of the probe (2026-09-09 17:10) and the pre-registered production selection rule — SPEC v0.2
Audit on the saved predictions (`probe/AUDIT.md`): the IC survives inside every ATR tercile (+0.034 / +0.023 / +0.032) and at
$50M and $100M floors (+0.031 / +0.032), so it is not a volatility proxy. But the unconstrained top-10 is a lottery basket:
median trade −0.15%, 50% negative, 5th percentile −28%, median ATR 6.7% vs 2.7% for the universe, beta 1.8, and 2020 alone
worth +12.5% vs SPY. Volatility-tiered selection on the same predictions: top-10 by **score / ATR** → +1.40% per entry
[+0.58, +2.13], median +0.29%, 8/10 years above SPY, median ATR 2.2%; top-10 with ATR ≤ 5% → +1.15% [+0.56, +1.68], median +0.62%.
Ten selection variants were inspected, so these are inflated by selection; they are hypotheses for the build, not results.

**Pre-registered for the build (written before any M-022 walk-forward result):**
- Production selection = top-10 by `score / ATR14%` among names ≥ $10M/day, ≥ $5, one per industry (the risk-adjusted rule);
  the unconstrained top-10 and the ATR ≤ 5% rule are reported beside it, never chosen after the fact.
- Objective = 21-session excess return (regression on clipped y21) and LambdaMART on graded y21; challengers ridge, industry-neutral.
- Book = weekly tranches held 21 sessions, equal $, disaster stop at close < entry − 3×ATR14 (tested vs none), cost 0.25%.
- Success criteria S1–S5 as in §0, applied to the risk-adjusted selection; the acceptance window is scored once, after the choice.
- Blocks: A (89 price/volume/regime) + E (events) + F (PIT fundamentals) + X (cross-sectional structure); short interest needs the
  FINRA history pull (only a snapshot exists locally) — phase 2 unless pulled in time.

## 4. v2 programme — US enhancement + global coverage (SPEC v0.3, pre-registered 2026-09-17 05:15 SGT, before any v2 run)
Owner's ask (2026-09-17): "enhance the Swing Excess-Return Ranker for the US, then expand its coverage to other countries."
Assessment. The v1 verdict stands: a real but small cross-sectional signal (IC +0.024) whose 10-name long-only expression does not beat SPY
(the pond lagged SPY; 10 names are noisy; score/ATR flips low-ATR sectors in and out). Four levers can move the *US* result, none of them a
new learner: (1) recency — the IC decayed 0.033 → 0.017, so time-decayed training is the first hypothesis; (2) variance — ensembles across
feature sets, horizons and seeds (the production scorer already averages 3 seeds, the walk-forward numbers are single-seed); (3) the
selection rule — a positive-margin or rank-blend risk adjustment should cut the list churn without giving up the per-entry excess; (4) the
expression — a beta-hedged overlay on top of SPY turns the measured *excess* into the P&L, which is the only honest way this signal can
"beat SPY". Coverage expansion is a *data* exercise: the dashboard's TradingView panel holds ~10 years of split-adjusted daily bars for
21 non-US markets (seeded over the anonymous TradingView websocket, never-Yahoo compliant; survivor-only — no delistings), enough for
a 2019–2025 walk-forward on the price/volume block (block A; the EDGAR/XBRL blocks are US-only and did not help the US production rule).

### 4.1 Part A — US challengers (identical folds to v1; harness `code/wf_m022_v2.py`; incumbent `xgb_A`)
| id | hypothesis | definition |
|---|---|---|
| xgb_A_hl4 / xgb_AEF_hl4 | recency decay | sample weight 0.5^(age/4y), age = fold cutoff − fdate; hl8 = sensitivity |
| xgb_A_3seed | seed variance | mean of xgb_A OOS predictions at seeds 7/11/23 (two extra walk-forwards) |
| ens_A_AEF | feature-set ensemble | mean within-date pct-rank of the saved v1 OOS preds {xgb_A, xgb_AEF} |
| ens_5 | learner/horizon ensemble | same over {xgb_A, xgb_AEF, ridge_AEF, xgb_AEF_y42, xgb_AEF_y10} (list fixed here) |
| xgb_A_mom | momentum blend | 0.5·rank(xgb_A pred) + 0.5·rank(r_12_1) within date (the validator's "one input beside 12-1 momentum", made formal) |
Selection rules, reported for the incumbent and every challenger: `top10_ra_sector` (production), `top10_ra_margin` (pred > 0 and in the top
20% by pred, then score/ATR, one per sector), `top10_rankblend` (rank(pred) − 0.5·rank(ATR%), one per sector), `top10_ra_floor100` (pond
≥ $100M/day), `top5_ra_sector`. Turnover = mean day-to-day overlap of the list over the daily era (2025-09→), reported per rule.
Hedged expression, reported for every configuration/rule: per-entry beta-adjusted excess vs SPY and the SPY+overlay tranche book
(r = SPY + (raw − β63·SPY) − 0.25% − 0.05% hedge cost per tranche): annualised return, Sharpe, max drawdown vs SPY buy-and-hold.
**Champion-swap rule (US, written before results).** A challenger replaces xgb_A only if BOTH paired differences (per-date IC, per-date
production-rule excess) have month-block bootstrap CIs above zero; otherwise xgb_A stays and the challenger is logged. A selection rule
replaces the production rule only if its per-date excess is not lower (paired CI includes or exceeds zero) AND its daily-era turnover is
lower by ≥ 10 points. Gate S3h (new): the SPY+overlay book of the production rule beats SPY buy-and-hold per tranche with CI > 0 and
positive in ≥ 6/10 years — pass → the model may be re-rated "hedged overlay candidate" (validation lane required); fail → the v1 rating stands.

### 4.2 Part B — global coverage (new files `code/build_dataset_mkt.py`, `code/build_global.py`, `code/wf_global.py`)
Markets (22): US (its own deep panel, unchanged) + China, Japan, India, Hong Kong, Taiwan, Korea, Canada, Australia, UK, Singapore,
Germany, France, Switzerland, Netherlands, Italy, Spain, Sweden, Denmark, Norway, Poland, Finland from `sp500-dashboard/data/ohlcv.parquet`.
Lists are produced per bloc: each market above, with the 11 continental-European markets pooled into one "Europe" list (≤ 3 per country).
Data rules: local-currency bars; UK pence ÷ 100; USD floors via `fx_series.parquet` (ccy per USD, point-in-time from 2020-02-25, the first
observation carried back before that — affects only eligibility, never a feature or label); training floor USD 2M/day and close ≥ USD 1,
≥ 126 sessions; production floor USD 5M/day (US keeps $10M / $5); a bloc publishes a list only when ≥ 60 names pass the production floor
on the date (else "signal-only"). Formation dates every 5th session from 2016-07 (weekday rotating), every session from 2025-09-01.
Features `A_g` = the 96 block-A features minus the 7 EDGAR event/insider features and the 5 US date-level features (SPY, VIX), plus
`idx_r_5d`/`idx_r_21d` from the market's headline index when the TradingView websocket serves it (NaN otherwise) = 86; cross-sectional
features ranked within (market, date); date-level features as an expanding percentile within market. Labels as v1 (y21 = 21-session
return from the next open minus the (market, date) mean; y10/y42/close-entry variants), MFE/MAE 21 for the disaster stop.
Survivorship: every non-US universe is today's listing (no delistings) — an upward bias on absolute returns and on any "avoid distress"
signal; claims are therefore restricted to *relative* ranking quality, and the acceptance window (2025-09→) is the closest thing to live.
Protocol: expanding walk-forward, annual refits, OOS 2019–2025 (cutoff 1 Jan − 90 days), acceptance 2025-09→ scored once by the model
fitted through 2025-06; month-block bootstrap CIs; the US rows (2003→) join the pooled training set.
Configurations (all pre-registered): benchmarks per market {random, ATR%, 1-month reversal, 12-1 momentum, residual momentum};
`G_transfer_US` (trained on US rows only, applied to every market — does the US signal transfer?); `G_pooled` (all markets);
`G_pooled_exUS`; `G_pooled_hl4` (time decay); `G_pooled_mkcat` (pooled + integer market code); `G_ridge_pooled`; per-market fits
`G_pm_<market>` for China, Japan, India, Hong Kong, Taiwan, Korea, Canada (challengers per market only).
Metrics per market: per-date rank IC (CI, years > 0), floored top-10 by score/ATR one per sector: mean/median excess per entry (CI), share
negative, 5th percentile, vs the market index where available, 3×ATR disaster-stop variant; pooled: mean of per-(market, date) ICs.
**Gates per market.** S1g: IC ≥ 0.02, CI > 0, IC > 0 in ≥ 5/7 years · S2g: top-10 excess ≥ +0.8%/entry, CI > 0 · S5g: acceptance same sign.
Status: COVERED = S1g ∧ S2g ∧ median ≥ 60 eligible names; SIGNAL-ONLY = S1g only; NOT FIT otherwise — every market gets one of the three.
**Champion rule (global, written before results).** Among {G_ridge_pooled, G_transfer_US, G_pooled, G_pooled_exUS, G_pooled_hl4,
G_pooled_mkcat}: highest pooled non-US IC with CI > 0; ties within 0.005 resolved in that (parsimony) order. A per-market fit replaces the
global champion for its market only if its IC beats the champion's by ≥ 0.01 with a paired month-block CI > 0.

### 4.3 Part C — deployment and governance
Weekly/daily scoring per bloc (`code/score_global.py`) into `results/global/`; Model Hub card M-022 v2 (regions = the covered blocs,
scope multi-country, the US champion unchanged unless §4.1 swaps it); change memo `docs/CHG_M-022_2026-09-17.md`; DEV v2 and an
independent validation lane (replication of the headline global numbers from the per-market datasets with independent code, leakage
and survivorship tests) before any non-US list leaves SHADOW; monitoring extended per bloc (freshness, coverage, list turnover, settled
outcomes). Tier stays 2. Pre-registered validation stress for the survivor-only panels (V-S1): build a survivor-only US dataset from the dashboard panel (MARKET=US in
`build_dataset_mkt.py`, 2016→) and score it with the same walk-forward models as the deep-panel US rows (which include recovered delistings
2016→); the IC and top-10 excess gap between the two US views is the survivorship inflation estimate and is subtracted from every non-US
headline as a haircut band. V-S1(b), cheaper and on the champion's OWN predictions: restrict the deep-panel US test rows to the names in
today's dashboard universe (= survivors as of 2026-09-17) and recompute the pooled IC and the production-rule excess; (survivors − all) is the
inflation estimate. Both variants are pre-registered; (b) is the primary. Anything not listed in §4.1–4.2 that gets run is a post-hoc exploration and is labelled so in the ledger.

## 4.4 Post-validation errata and the next increment (2026-09-17, after Lane V3/V3b — nothing here changes a v2 decision)
- F-V3-16: S1g's year leg is ≥ 5 years ABSOLUTE (the code used min(5, n) — weaker for short-history markets; no status changed); S5g is
  implemented as "acceptance-window excess positive" (the v1 S5 reading) because the literal "same sign" would pass a negative–negative pair.
- F-V3-02 / U2-5: Denmark, Finland, Norway and Poland are carried explicitly as NOT MEASURABLE (no (market, date) cell with > 30 floored names).
- F-V3-14 / U2-1: the Europe bloc rule in `score_global.py` (majority-of-eligible-names) was not in this SPEC and skipped S2g — withdrawn.
  The Europe bloc is SIGNAL-ONLY (scores, no picks) until a bloc-level back-test passes S1g ∧ S2g under a pre-registered rule.
- U2-3: publication requires the independent rating (`results/global/validation_status.json`); markets a free benchmark beats on both
  legs (Hong Kong, Germany) publish no list regardless of the developer gates.
- **Pre-registered for the next increment (U2-6 / F-V3-15), not run on v2:** rule challenger R-raw = top-10 by RAW score, one per sector
  (and R-raw-u = unconstrained), against the production rule R-ra = score/ATR one per sector. Evidence = (i) the identical walk-forward folds
  (already stored under `sel.top10` in results/walkforward_global.json — NOT used for a v2 decision) and (ii) settled shadow outcomes of both
  lists published side by side from 2026-09-17 (`challenger_picks` in results/global/picks_log.jsonl) over ≥ 2 quarters. Swap rule = §4.1's:
  paired per-date excess CI > 0 AND turnover not worse by > 10 points, per market; decided at the next validation cycle, never in between.
  Note 2026-12-25: no market shows a list since the clean refit, so `challenger_picks` is empty. The rules stay in the log under `u26` for every market whose ranking passes S1g
  (`ra` = score/ATR one per sector, `raw` = R-raw, `raw_u` = R-raw-u, which had no live log before). Entries before that date came from `G_pooled`, which read the split-adjusted price: report the two stretches separately.
