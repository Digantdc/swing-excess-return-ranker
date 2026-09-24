# Independent Validation Report — Swing Excess-Return Ranker (M-022), version 1

| | |
|---|---|
| **Model** | M-022 · Swing Excess-Return Ranker · champion `xgb_A` (XGBoost regressor, 94 block-A rank inputs, label `y21`, seed 7) |
| **Owner / developer** | Digant (built with Claude), 2026-09-09 |
| **Validator** | Lane V2 — independent; did not build, tune or advise on the model |
| **Validation date** | 2026-09-09 |
| **Scope** | Full model: conceptual soundness, data, implementation, replication, performance, calibration, robustness, governance (seven lanes) |
| **Materials** | SPEC.md v0.2 · docs/DEV_M-022_v1.md · MODEL_CARD.json · results/walkforward_m022.json (30 configurations) · validation/wf_preds/*.parquet · results/FEATURE_AUDIT_M022.md (Lane F2) · results/BACKTEST_M022.md + b2_daily_*.parquet (Lane B2) · results/CALIBRATION_M022.md + pbo_m022.json (Lane C2) · probe/PROBE.md + AUDIT.md · docs/BENCHMARK_PROTOCOL.md · code/* · data/dataset_m022.parquet · data/panel.parquet · growth-model EDGAR/XBRL stores |
| **Validator code** | `code/v2_lib.py`, `v2_01_replicate.py`, `v2_03_data.py`, `v2_03b_ef.py`, `v2_03c_surv.py`, `v2_04_perf.py`, `v2_05_robust.py`, `v2_06_score.py`, `v2_07_calib.py`, `v2_08_book.py` → `validation/*.json` |
| **Rating — use A** (ranked candidate list for discretionary swing selection) | **FIT WITH CONDITIONS** |
| **Rating — use B** (autopilot 10-name book to beat SPY) | **NOT FIT** |
| **Findings** | 6 High · 8 Medium · 5 Low (19 total) |

---

## 1. Executive summary

**Purpose.** M-022 ranks liquid US common stocks each week by expected 21-session return in excess of the equal-weight
eligible universe, so that a 10-name swing book can be drawn from the top of a measured ranking. It is the successor to
M-021, which an independent validation found NOT FIT because the trade plan itself was structurally unprofitable.

**Scope of this validation.** Everything the developer produced in the M-022 build: the specification and its
pre-registration discipline, the dataset and its point-in-time construction, the walk-forward harness, all 30
configurations, the champion choice, the exact-tranche book, the calibration and overfitting evidence, the production
scorer, the monitoring, the card and the vendor protocol. I re-derived every headline number from the saved
out-of-sample predictions with code I wrote myself, hand-recomputed labels and features from the raw price panel and
the EDGAR/XBRL stores, and re-fitted the champion configuration from scratch to reproduce today's pick list.

**Limitations of this validation.** I re-used the developer's saved out-of-sample predictions for the walk-forward
statistics rather than re-running all 30 walk-forwards end to end; I verified the harness by code inspection, by
hand-recomputing the inputs and labels those predictions were built from, and by re-fitting the champion configuration
independently (which reproduced the production scores exactly), but I did not independently re-execute the ten annual
refits for every configuration. Survivorship bias is bounded and characterised, not corrected — I can state that the
tested universe excludes almost all delistings, but not what the economics would be if it did not. The acceptance
window is too short and too overlapping to be an independent test of anything. No live out-of-sample record exists yet;
the first settled vintage is days old.

**Conclusion.** The model has a small, real and reproducible ranking capability, and no demonstrated ability to turn it
into money. Both halves of that sentence are supported by evidence that replicates exactly.

On the capability side: the pooled rank information coefficient over 2016–2025 is +0.0244 with a month-block confidence
interval of [+0.0055, +0.0431] and positive in 9 of 10 years; the top decile of scores earns +0.65% of 21-session excess
against −0.35% for the bottom decile; the acceptance window has the same sign. Every one of those numbers reproduced
from my own code to the fourth decimal.

On the money side: under the pre-registered production rule the champion earns +1.05% of excess per entry, which clears
the +0.8% bar — but a one-line 12-1 momentum benchmark earns +1.30% on the identical selection, and the paired
difference is −0.25pp with a confidence interval of [−1.77, +1.11]. The exact book has beta 0.94 to SPY and an
annualised alpha of −0.4% with a Newey–West t of −0.08. Split in half, the book returned +28.6% a year in 2016–2020 and
+0.28% a year in 2021–2026 against SPY's +14.9% — and, decisively, against its own equal-weight universe's +9.7%. The
developer's central defence, that the model beats its universe and only loses to SPY because the universe lagged SPY,
is true across the decade and false across the last five and a half years.

Underneath both sits a governance problem. The rule that selected `xgb_A` from 30 configurations is described as
pre-registered in the champion file, the development document and the model card. It is not in SPEC.md; it was written
at 16:51 on build day, after seven configurations' results were already on disk, and it consists of the first success
criterion with its threshold removed. Applied as actually pre-registered, the criteria select nothing at all: **zero of
30 configurations pass S1 and S2 together.**

**Rating for use A — ranked candidate list for discretionary swing selection: FIT WITH CONDITIONS.** The ranking
capability is real, independently replicated, and holds out of sample. For a use where a human makes the decision and
the model only orders a shortlist, an IC of 0.024 that survives a decade of annual refits is genuinely informative and
carries no mechanical downside. It is nonetheless below the developer's own registered threshold, it does not beat 12-1
momentum, and 2021–2023 produced three consecutive years with no top-decile lift.

**Rating for use B — autopilot 10-name book to beat SPY: NOT FIT.** Alpha −0.4% a year at t = −0.08; +0.28% a year over
2021–2026 against SPY's +14.9%; drawdown 1.23× SPY at 0.64× its Sharpe; S3 and S4 both fail; and the book does not beat
its own pond in the recent half.

**Reliance.** Limited, and conditional. Use A may be relied on as one input among several, alongside a 12-1 momentum
ranking, once C1–C5 below are cleared. Use B: no reliance.

**Conditions.**

| id | condition | owner | due |
|---|---|---|---|
| C1 | Withdraw "pre-registered" from the champion-selection rule everywhere it appears; re-state the champion as chosen after the fact from 30 configurations on a criterion that drops S1's threshold (V-01) | Digant | 2026-09-16 |
| C2 | Correct the card and DEV: drop "validated signal" from the status; add S4 with the champion's own book-level DSR; fix the inputs description and top-feature table to the champion's actual 94 block-A features; re-state materiality at $336k (V-02, V-03, V-07, V-10) | Digant | 2026-09-16 |
| C3 | Publish the paired benchmark result and stop claiming value over the single-feature ladder until the model beats it with a CI above it — the rule the project imposes on vendors (V-04) | Digant | 2026-09-30 |
| C4 | Replace the "bad pond" reconciliation with the 2016–2020 / 2021–2026 split, including the comparison against the equal-weight universe (V-05) | Digant | 2026-09-16 |
| C5 | Mark the live daily output as shadow/unvalidated until C1–C4 close; add settled-vintage IC, a PSI panel and a rolling benchmark comparison to the monitor (V-14, V-18) | Digant | 2026-09-16 |
| C6 | Before any economic claim is re-quoted: rebuild the EDGAR symbol map from historical filings (or drop the coverage flags), quantify true universe attrition, and lag XBRL filing dates by one session (V-06, V-13) | Digant | 2026-12-09 |
| C7 | Ship the 3-seed ensemble SPEC specifies and report the seed spread beside the headline (V-09) | Digant | 2026-09-30 |

**High findings, one line each.**

- **V-01** The champion-selection rule labelled pre-registered is absent from SPEC, was written at 16:51 after seven configurations' results existed, and is S1 with the IC ≥ 0.03 threshold removed plus a `label == y21` restriction — exactly the two edits that admit `xgb_A` and exclude the two better-performing configurations then visible.
- **V-02** Zero of 30 configurations pass S1 and S2 together; the champion fails S1, S3 and S4, so SPEC's own "validated signal" fallback does not apply — yet the card status claims it.
- **V-03** S4 is missing from the gate scorecard and the DSR quoted for it (1.00) belongs to a different configuration and is computed on 486 four-fold-overlapping tranches; the champion's book-level DSR is 0.75–0.85, and 0.32 counting the 5,184 grid cells.
- **V-04** Champion minus 12-1 momentum on the production selection is −0.248pp per entry, CI [−1.771, +1.113] (−6.5pp a year at book level) — a failure of the exact test `docs/BENCHMARK_PROTOCOL.md` §4 imposes on every outside vendor.
- **V-05** Since 2021 the book returned +0.28% a year against SPY's +14.9% **and** against its own equal-weight universe's +9.7%, underperforming its pond by 9.4pp a year; the "bad pond" reconciliation holds only on the decade average.
- **V-06** The panel is ~95% survivor-only across the whole test decade (0.65% of floored 2016–2025 rows come from names that ever delist), recovered delistings are flat-padded at zero volume, and the EDGAR symbol map matches 0% of the 153 delisted names — so `earn_covered` (a champion input) and `fund_covered` (F2's #5 feature) encode "still listed in 2026".

---

## 2. Conceptual soundness

**Is the estimand right?** `y21` is the 21-session return from the next session's open, minus the same-date
cross-sectional mean of that return over the eligible universe. For a *ranking* problem this is the correct object: it
is rank-equivalent to excess over any market benchmark, it removes the common factor that would otherwise dominate a
cross-sectional fit, and it is exactly what a within-date rank IC measures. The horizon is well chosen — M-021
established that the drift accrues from day 2 and is still accruing at day 14, and my own sensitivity confirms the
excess grows with horizon (+0.53% at 10 sessions, +1.05% at 21, +1.50% at 42) even though the excess *per session* is
flat, so 21 is a reasonable compromise between signal and trade count.

**Is it the right estimand for the stated decision?** No — and this is the model's defining tension. The decision is a
10-name long-only book judged against SPY. `y21` is silent about the level of the universe's own return. Over
2016–2025 the equal-weight eligible universe under the owner's own rules returned +9.2% a year against SPY's +15.9%,
so a model can be right about *which* names beat the pond and still lose to the index. The developer saw this clearly
and wrote it up honestly in Lane B2. What he did not do is notice that the defence expires: in 2021–2026 the book
returned +0.28% a year while the same equal-weight universe returned +9.7%. In the half of the sample a user would
actually live in, the model did not beat its pond either (V-05).

**Is the champion rule coherent?** The rule as executed is: among configurations with `label == y21`, a learner kind
other than benchmark/random/rule, an IC confidence interval strictly above zero and IC positive in ≥ 7 of 10 years,
take the highest pooled risk-adjusted top-10 excess; break ties within 0.3pp by parsimony. Three problems.

First, it is not in SPEC. SPEC §3 pre-registers the production selection, the objective, the book construction, the
success criteria S1–S5 and the feature blocks. It says nothing about choosing among configurations. Git shows two
commits: the scaffold with SPEC v0.2 at 15:36, and everything else at 18:48. `code/pick_champion.py` was written at
16:51 (V-01).

Second, the rule's two discriminating clauses are precisely the ones that change the answer. Dropping S1's 0.03
threshold admits `xgb_A` at IC 0.0244. Restricting to `label == y21` excludes `xgb_AEF_y10`, whose walk-forward
finished at 16:46 — five minutes before the rule was written — and which passes S2 *and* S3 *and* has 8 of 10 years
above SPY, against the champion's 6. Excluding benchmark kinds removes `bench_mom121`, which also passes S2 and S3 with
a higher excess. I do not claim intent; I claim the sequence is documented and the effect is unambiguous.

Third, and most importantly: the LambdaMART challenger question in the brief has a sharper answer than expected. On the
economic gates, `xgbrank_AEF` passes S2, S3 and S5 — the only configuration of 30 to pass all three — with +2.79% of
excess per entry against the champion's +1.05%. It fails the IC screen (IC +0.0014, CI [−0.0217, +0.0259], 5 of 10
years). Excluding it on the grounds that it shows no measurable ranking power is defensible on the merits; its book
also carries a −68% drawdown. But the asymmetry is stark: the rule keeps an IC condition strong enough to exclude the
best economic performer and weak enough to admit a champion the pre-registered version of that same condition rejects.

**Was the "capability versus money" lesson from M-021 learned?** Half. The plan-level lesson was learned completely:
the fixed take-profit is gone, the horizon is a month, the stop is a disaster stop only, and — crucially — Lane B2 built
the exact tranche book on $336k of capital and reported that no book beats SPY with a confidence interval above zero.
That is a real advance on M-021 and it is to the developer's credit. But the champion was then selected on per-entry
excess, which is a capability proxy, and the model was shipped with a status line asserting a "validated signal". The
project measured the money and then chose on the capability.

**Sanity of the pre-registered criteria themselves.** They are well constructed and appropriately hard. The problem is
what happens when they bind: nothing passes, and the response was a new rule rather than a null result. Since M-021 was
published as a documented negative result, the machinery to say "no" exists; it was not used here (V-02).

---

## 3. Data

**Point-in-time integrity — verified by hand.** I re-derived the trading-date grid from `data/panel.parquet` and
recomputed, for three randomly chosen matured weekly rows:

| check | row | stored | hand-recomputed | difference |
|---|---|---|---|---|
| label `r_o1_c21` | EOG 2009-08-20 | +0.096157 | +0.096157 | 0.0 |
| label `r_o1_c21` | APD 2007-12-27 | −0.103550 | −0.103550 | 0.0 |
| label `r_o1_c21` | AWI 2013-06-14 | −0.002969 | −0.002969 | 0.0 |
| A feature `r_21d` | all three | — | — | exact |
| A feature `atr_pct14` (Wilder) | all three | — | — | exact |
| F feature `sue` (XBRL, by filing date) | NRG, QSR, YUMC | — | — | < 2.2e-8 |
| E feature `ear` (8-K acceptance) | FIVN, FHN, FITB | — | — | 7e-5 – 2.6e-4 |

The entry is the next session's open and the exit the close 21 sessions later; the demeaning is over the same
formation date. The EAR residual is not an error in the reaction logic — it comes from a second equal-weight index in
the codebase (V-16).

**The after-open rule is correct.** 8-K acceptance timestamps are converted from UTC to New York time; an acceptance at
or after 09:30 reacts on the *next* session, an earlier one on the same session, and the feature only becomes joinable
at the close of the day after the reaction day. I confirmed all three cases by hand: FIVN accepted 16:16 ET reacted the
next session, FITB accepted 06:58 ET reacted the same session, and every `avail` date was ≤ its formation date. The
treatment is if anything conservative — an 8-K accepted intraday (19.9% of all 8-Ks, 12.5% of earnings 8-Ks) is pushed
to the next session.

**The fundamentals block has no equivalent guard.** `pit_join` takes the newest XBRL fact with `filed <= fdate`, and
the XBRL `filed` field carries no time of day. In this store 55% of 8-K acceptances are after 16:00 ET, and periodic
reports are typically filed after the close; 26.9% of the 112,000 diluted-EPS facts were filed on a date that is also a
formation date. Only rows whose *newest* fact is same-day are affected, so the exposure is small, but the asymmetry
with the E block is undisclosed (V-13). The champion does not use the F block; every AEF configuration and the whole
Lane F2 audit do.

**Code scan for look-ahead.** `shift(-` appears in exactly nine places, all inside the label block of
`build_dataset_m022.py` (lines 285–305). No feature uses a negative shift. The rank transform ranks cross-sectional
features within formation date and uses an expanding percentile over prior dates for the 14 date-level regime
features — no cross-date leakage. The purge is 90 calendar days before 1 January of each test year against a 21-session
label, which is adequate. Training uses only weekly rows (`daily == 0`); the 256 acceptance-era dates have zero overlap
with the 1,141 weekly dates and are never pooled into training or into an OOS-year fold. Cadence is a clean every-fifth-
session grid (median gap 7 days) with a rotating weekday.

**Survivorship — the disclosure understates the problem (V-06).** The claim in SPEC, DEV and the card is that
delistings are recovered from 2016 and only pre-2017 is survivor-only. Measured:

| era | floored weekly rows | names | names that ever die | share of rows from dying names | mean `y21`, survivors | mean `y21`, dying names |
|---|---|---|---|---|---|---|
| 2003–2010 | 274,661 | 1,211 | 17 | 0.59% | −0.077% | −0.969% |
| 2011–2015 | 245,631 | 1,483 | 23 | 0.91% | −0.020% | −0.188% |
| 2016–2020 | 333,196 | 1,975 | 34 | 0.72% | −0.036% | +0.474% |
| 2021–2025 | 416,292 | 2,617 | 28 | 0.25% | −0.033% | −5.735% |

Of 3,351 panel symbols, 184 stop trading before 2026-06. Of the 2,686 names in the floored 2016–2025 sample, 61 (2.3%)
ever die, and only 0.125% of rows sit within twelve months of a name's last real bar. A liquid US universe over a
decade loses far more than 2.3% of its names. The recovered delistings appear as TradingView `~D` tickers whose closes
are flat-padded at zero volume to the panel end, so the terminal move is truncated at the last traded bar rather than
carried to a delisting value. The `$10M/day` floor keeps those padded rows out of the sample, which protects the
labels — but it also means the recovery contributes almost nothing.

**Informative missingness is a survivorship channel, not just a feature.** Lane F2 reports that uncovered names
underperform and keeps missingness native. I tested the mechanism directly: the EDGAR 8-K store's symbol mapping
matches 59% of names still trading and **exactly 0% of the 153 delisted ones**. Consequently `earn_covered` and
`fund_covered` are 0.000 for every dying name in every era, against 0.50 and 0.57 for survivors. Both flags are
therefore partly a statement about 2026 listing status projected onto 2010 rows. `fund_covered` is F2's fifth feature
by |IC| (+0.0224) and `earn_covered` is one of the champion's 94 inputs. Univariately over the OOS decade,
`fund_covered` has IC +0.0162 and `earn_covered` +0.0070.

Two honest qualifications. The dead-row share is small enough that this cannot generate the +1.05% headline. And the
flags are computable in real time — the defect biases the *backtest*, not the production score. But a feature that can
never be 1 for a company that later delists should not be inside a model whose economics are quoted, and the
disclosure should say what the recovery actually achieved.

---

## 4. Assumptions

**Stated in the card, and correct as far as they go:** next-session entry with a 0.25% round trip; point-in-time joins
(bars ≤ formation date, EDGAR by acceptance, XBRL by filing); sector not point-in-time; survivorship recovered 2016→;
overlapping 21-session labels handled by purge, embargo and month-block bootstrap.

**Implicit assumptions the documentation does not state:**

1. *That a within-date-demeaned label is a sufficient objective for a book judged against SPY.* It is not; the universe's
   own level is an unmodelled term, and it dominated the outcome (§2, V-05).
2. *That the equal-weight tranche universe is the right comparator.* The card credits the champion with beating its
   universe by +2.5pp (Lane B2 says +5.4pp against the tranche version). Against the daily-rebalanced equal-weight index
   the champion's CAGR is 12.0% versus 12.1% — indistinguishable. Which comparator is "the pond" is an assumption, and
   the two answers differ by the rebalancing premium.
3. *That one name per sector is a selection rule.* It is a risk control, and a binding one: with only 12 sectors, K = 15,
   20 and 30 all return the identical +0.897%; the picks sit at the 2.4th percentile of the score rather than the 0.65th;
   only 24.5% of them also appear in the unconstrained top-10; and the constraint costs two thirds of the measured signal
   (+3.31% unconstrained → +2.59% score-per-sector → +1.05% score/ATR-per-sector). SPEC says "industry"; the code uses
   sector (V-11).
4. *That the coverage flags are point-in-time.* They are not (V-06).
5. *That 486 weekly entries are 486 observations.* With 21-session labels on a 5-session cadence they are roughly 121
   independent windows. The month-block bootstrap respects this; the deflated-Sharpe calculation in Lane C2 does not
   (V-03).
6. *That the seed is immaterial.* A seed change moves 3 of the 10 production picks (V-09).
7. *That the acceptance window is an untouched holdout.* It was scored once per configuration — 30 times — and S5 is
   reported for all 30 (V-12).

---

## 5. Implementation and replication

**Replication is complete.** I wrote my own rank-IC, selection, bootstrap and book code and re-derived every headline
from the saved out-of-sample predictions. Tolerance: ≤ 1e-4 absolute on returns and IC; selection membership and pick
lists exact; confidence-interval bounds differ only through bootstrap draw count (developer 400, validator 2,000).

| statistic | developer | validator | difference |
|---|---|---|---|
| Pooled rank IC, 2016–2025 | +0.0244 [+0.0067, +0.0435] | +0.0244 [+0.0055, +0.0431] | 0.0000 (CI: draw count) |
| Rank IC by year, 10 folds | 0.0593 … 0.0344 | identical to 4 dp | 0 |
| ra-top10 excess / entry | +1.050% | +1.050% | 0.000pp |
| ra-top10 vs SPY / entry | +0.738% | +0.739% | 0.001pp |
| Unconstrained top-10 excess | +3.312% | +3.312% | 0 |
| top-10 with ATR ≤ 5% | +0.763% | +0.763% | 0 |
| top-5 by score/ATR | +1.806% | +1.806% | 0 |
| Acceptance ra-top10 | +0.28% / +0.86% vs SPY | +0.282% / +0.861% | < 0.01pp |
| `bench_mom121` ra-top10 | +1.298% | +1.298% | 0 |
| `xgb_AEF_y10` / `y42` / `xgbrank_AEF` / `xgb_AEF` | all four selections each | identical to 3 dp | 0 |
| Book CAGR | +12.0% | +11.97% | 0.03pp |
| Book beta to SPY | 0.94 | 0.943 | 0.003 |
| Book alpha, Newey–West t (21 lags) | −0.08 | −0.08 | 0 |
| Paired book, champion − `bench_mom121` | −7.0pp/yr, CI [−23.7, +8.6] | −6.47pp/yr, CI [−23.3, +8.4] | bootstrap noise |
| Today's 10 picks | RNW, NAVN, ECO, ROST, IRDM, NESR, CBL, BFLY, CGAU, NP | identical | ρ = 1.0000 over 2,918 names |

The only material discrepancy I found anywhere was in my own first-pass helper (a rule name that matched a prefix
test), not in the developer's code.

**Production scorer.** I re-implemented the rank transform, re-fitted the champion configuration from the dataset with
my own XGBoost call at seed 7, and scored the last formation date (2026-09-08, 2,918 names, 1,943,304 training rows).
Spearman against `results/scores_today.csv` is 1.0000 across all names and 1.000 on a random 300; the ten production
picks are identical. The scorer is exactly what it claims to be. Refitting at seed 11 gives ρ = 0.919 and swaps three
picks (V-09).

**Production path — missing inputs and boundaries.**

- 310 of 2,248 eligible names (13.8%) have no point-in-time market cap; the thesis formatter prints it unguarded, so
  428 of 2,918 rows — including 3 of the 10 picks — read "mcap $nanB" (V-15).
- `score_ra = score / max(ATR14%, 1%)` inverts for negative scores. In practice 2 of 4,860 production picks over
  2016–2025 had a negative score, so this is a definitional wart rather than a live problem (V-17).
- The eligibility boundaries reproduce: floor `log_dv20 ≥ ln(1e7)`, close ≥ $5, one per sector, top 10 by `score_ra`.
  RNW enters at raw-score rank 18 but risk-adjusted rank 1 on the lowest ATR in the eligible set (1.13%/day) — the rule
  working as designed.
- The gap veto and the 3×ATR disaster stop are described in the thesis text but not applied to the CSV; they are
  instructions to the owner, which is defensible but should be explicit.
- `exp_days_to_earn` is a 91-day cadence proxy the builder itself flags as not knowable, and it drives the owner-facing
  line "next earnings expected in ~Nd", which reads as a scheduled fact (V-19).

**One decomposition worth recording because I expected the opposite.** I hypothesised that dividing by ATR would make
volatility, not the model, the dominant sort key. It does not: across OOS dates the rank correlation between
`score/ATR` and the raw score is +0.971, against −0.098 with the inverse-ATR rank. Two null selections confirm it —
running the identical one-per-sector rule with a constant score returns −0.74% per entry, and with a random score
−0.54%. The selection rule is not the source of the return. It is, however, the binding constraint on how much of the
return survives (§4, V-11).

---

## 6. Limitations

1. The measured edge is concentrated in the first half of the sample and in one year. Per entry: +1.90% average excess
   over 2016–2020 against +0.11% over 2021–2025; 2020 alone contributes +4.26%.
2. Roughly half of the production picks lose. Share of negative outcomes among the 4,860 picks is 50.5%; the median
   pick returns −0.09% of excess; the 5th percentile is −19.6% and the 95th +23.8%. Even the top 0.5% of scores wins
   only 48.7% of the time — the excess lives in the right tail, not in the hit rate.
3. Ranking is really a top-decile flag. Deciles 1 through 7 span −0.35% to −0.09%; only deciles 8–10 separate.
4. Turnover is high: mean week-to-week overlap of the ten picks is 34.7%, i.e. about 500 trades a year across the four
   overlapping tranches. The 21-session horizon is what makes 25bp costs tolerable.
5. Universe attrition is essentially absent (§3).
6. The acceptance window cannot distinguish +2% from −1%.
7. Sector is taken from a current universe file, so the one-per-sector constraint is not point-in-time.
8. Nothing here speaks to capacity, borrow, halts, or the behaviour of the list in a market the training set does not
   contain.

---

## 7. Alternatives and benchmarking

The benchmark ladder is well built — random, ATR%, 1-month reversal, 12-1 momentum, residual momentum, EAR, SUE,
insider buying, overnight return, the M-011 rule, SPY and the equal-weight universe, all on identical folds — and
`docs/BENCHMARK_PROTOCOL.md` is a fair, well-specified document to put in front of an outside vendor. It even requires
entrants to disclose "whether any threshold or selection rule was set after seeing OOS data" (§6).

Paired month-block tests on the production selection, same 486 dates:

| comparison | champion | benchmark | difference / entry | 95% CI | verdict |
|---|---|---|---|---|---|
| vs `bench_mom121` (12-1 momentum) | +1.05% | +1.30% | **−0.248pp** | [−1.771, +1.113] | does not beat |
| vs `bench_resid` (residual momentum) | +1.05% | +0.45% | +0.596pp | [−0.645, +1.890] | not resolvable |
| vs `bench_rev1m` (1-month reversal) | +1.05% | +0.04% | +1.013pp | [+0.115, +1.970] | beats |
| vs `bench_random` | +1.05% | −0.57% | +1.621pp | [+0.606, +2.789] | beats |
| vs `xgb_AEF_y10` (10-session label) | +1.05% | +0.87% | +0.176pp | [−0.497, +0.911] | not resolvable |
| vs `xgbrank_AEF` (LambdaMART) | +1.05% | +2.79% | −1.741pp | [−3.885, +0.142] | does not beat |

At book level, on the shared daily P&L: champion −6.47pp a year against `bench_mom121` (CI [−23.3, +8.4]), −12.47pp
against `xgbrank_AEF`, −4.36pp against `xgb_AEF_y10`. The champion beats only `xgb_AEF` (+2.27pp, CI spans zero).

`docs/BENCHMARK_PROTOCOL.md` §4: *"A vendor model must beat the best single-feature benchmark on the production
selection with a CI above it to claim value."* The champion fails that test on the point estimate and on the interval
(V-04). The protocol is fair to vendors; it was simply not applied to the incumbent.

Alternatives that were not tried and should be: residualising the model score on `r_12_1` to test whether anything is
added beyond momentum; a risk control other than one-per-sector that retains more signal; and a two-stage design
(rank, then size) which SPEC listed as a challenger and which was never built.

---

## 8. Monitoring

Better than the brief assumed: `code/monitor_m022.py` exists, runs, and has already written
`results/monitoring/latest.json`, `history.jsonl` and `picks_log.json`; a launchd job `com.digant.m022.daily` rebuilds,
scores, monitors and refreshes the platform feed each day. It checks freshness against the panel end (RED), scored
coverage against a trailing median (AMBER), top-30 overlap with the previous run (AMBER below 30%), and settles each
weekly vintage over 21 sessions with the 3×ATR stop, raising RED when 60 or more settled picks show a mean net return
with a confidence interval below zero.

**What must exist before any reliance:**

1. Settled-vintage rank IC. The documented retrain trigger is "two consecutive quarters of negative walk-forward IC on
   settled vintages" and the monitor never computes an IC, so the trigger cannot fire (V-18).
2. A rolling comparison of settled picks against `bench_mom121` on the same dates. This validation's decisive finding is
   a benchmark comparison; nothing in the monitor watches it.
3. Input drift. 94 rank inputs, several with coverage that has changed materially over time, and `psi_alerts` is empty.
4. A decile-lift check. The 2021–2023 stretch — three consecutive years with d10 ≤ d1 — is the failure mode that would
   actually occur, and no alert would have caught it.
5. A shadow/unvalidated label on the platform surface while `validation.rating` reads PENDING (V-14).
6. Retrain triggers should be stated as thresholds on measured series, not prose: quarterly refit, plus suspension on
   two consecutive quarters of settled IC ≤ 0, plus review if the settled picks trail 12-1 momentum over a rolling year.

---

## 9. Tests performed, with pass/fail criteria

| # | test | criterion | result |
|---|---|---|---|
| 1 | Replicate pooled and per-year rank IC from saved predictions | \|Δ\| ≤ 1e-4 | **Pass** — 0.0000 on all 11 statistics |
| 2 | Replicate all four selections' mean excess, 6 configurations | \|Δ\| ≤ 0.01pp | **Pass** — max 0.001pp |
| 3 | Re-fit champion and reproduce today's picks | ρ > 0.98 | **Pass** — ρ = 1.0000, 10/10 picks |
| 4 | Hand-recompute `y21` from the raw panel, 3 rows | exact | **Pass** — difference 0.0 |
| 5 | Hand-recompute one A feature (`r_21d`, `atr_pct14`) | exact | **Pass** |
| 6 | Hand-recompute one E feature (`ear`) incl. the after-open rule | rule correct, value ≈ | **Pass** on the rule; 7e-5–2.6e-4 on the value (V-16) |
| 7 | Hand-recompute one F feature (`sue`) by filing date | exact | **Pass** — < 2.2e-8 |
| 8 | `shift(-)` confined to labels | no feature uses it | **Pass** |
| 9 | Acceptance rows never pooled into training or OOS folds | zero overlap | **Pass** — 0 of 1,141 weekly dates |
| 10 | Purge/embargo covers the label horizon | ≥ 21 sessions | **Pass** — 90 calendar days |
| 11 | Survivorship: share of rows from names that ever delist | disclosed level | **Fail** — 0.65%, ~95% survivor-only decade (V-06) |
| 12 | Coverage flags independent of survival | no association | **Fail** — 0% EDGAR match for all 153 dead names (V-06) |
| 13 | S1 (IC ≥ 0.03, CI > 0, ≥ 7/10 years) | pass | **Fail** — IC 0.0244 |
| 14 | S2 (ra-top10 excess ≥ 0.8%, CI > 0) | pass | **Pass** — +1.05% [+0.26, +1.94] |
| 15 | S3 (book beats SPY, CI > 0, DD ≤ 1.5× SPY, ≥ 6/10 years) | pass | **Fail** — −1.3pp, CI [−10.3, +7.9]; DD 1.23× passes |
| 16 | S4 (DSR ≥ 0.9, PBO ≤ 0.3) | pass | **Fail** on DSR (0.75–0.85 book level, 0.32 with the full grid); PBO 0.10 passes |
| 17 | S5 (acceptance same sign) | pass | **Pass** — +0.28% / +0.86%, but CI [−1.32, +1.91] |
| 18 | Any configuration passing S1 and S2 together | ≥ 1 of 30 | **Fail** — 0 of 30 |
| 19 | Beat the best single-feature benchmark, CI above it | pass | **Fail** — −0.25pp, CI [−1.77, +1.11] |
| 20 | Book alpha to SPY significant | t > 2 | **Fail** — −0.4%/yr, t = −0.08 |
| 21 | Second-half stability (2021–2026 vs SPY and vs EW) | ≥ 0 | **Fail** — +0.28%/yr vs SPY +14.9%, EW +9.7% |
| 22 | Decile monotonicity by year (within date) | ≥ 6/10 | **Fail** — 0/10 fully monotone; 7/10 have d10 > d1 |
| 23 | Lift bands on the card reproduce | years_pos and accept match | **Pass** — exact on both columns |
| 24 | √(2 ln M) deflation, M = 30 configurations | excess > 0.78pp | **Pass** — +1.05pp |
| 25 | √(2 ln M) deflation, M = 5,214 (configs + grid) | excess > 1.23pp | **Fail** — +1.05pp |
| 26 | Cost robustness | positive vs SPY at 50bp | **Pass** — +0.24%; negative at 100bp |
| 27 | Entry robustness (close vs next open) | within 0.3pp | **Pass** — +1.07% vs +1.05% |
| 28 | Gap-up veto | not harmful | **Pass** — +1.11% |
| 29 | 3×ATR disaster stop | not harmful | **Fail** — vs SPY falls +0.74% → +0.48%, years above SPY 6 → 4 |
| 30 | ATR-cap robustness | S2 still met | **Fail** — ATR ≤ 5% gives +0.46%, ATR ≤ 3% gives +0.07% |
| 31 | Floor robustness ($50M, $100M) | S2 still met | **Pass** — +0.87%, +0.80% |
| 32 | K robustness | monotone/stable | **Partial** — K = 15/20/30 identical (only 12 sectors); K = 5 better (+1.81%) |
| 33 | Seed stability of the production list | ≥ 9/10 overlap | **Fail** — 7/10, ρ = 0.919 |
| 34 | Null selection: constant score / ATR, one per sector | ≤ 0 | **Pass** — −0.74% (rule adds nothing on its own) |
| 35 | Null selection: random score / ATR | ≤ 0 | **Pass** — −0.54% |
| 36 | Reverse stress: harm concentrated in an identifiable regime | identifiable | **Fail** — worst entries cluster in 2020 and late 2022, but entries after a >5% 63-day drawdown average +1.96pp and high-VIX entries +1.97pp; no regime filter would have avoided them |
| 37 | Card numeric accuracy, 8 spot checks | all correct | **Pass** — IC, ra-excess, vs SPY, top-10, acceptance, mom121, 2020 and 2022 IC all reproduce |
| 38 | Card descriptive accuracy | correct | **Fail** — inputs, top-feature table, feature count, universe size and materiality all wrong (V-07, V-10) |

---

## 10. Governance

**Documentation completeness against the 18-section standard.** Sections 1–17 are all present in
`docs/DEV_M-022_v1.md` and the card, which is unusual for a one-day build. Purpose, decision and materiality (1–2);
data and lineage (3); exclusions (4); target (5); feature evidence (6); methodology and benchmarks (7); training
protocol (8); overfitting (9); performance (10); calibration (11); assumptions and limitations (12–13); sensitivity
(14); implementation, monitoring and governance (15–17). Section 18 — the independent validation — is this document.
Supporting artefacts are unusually good: a trial ledger, an experiments log written before each run, a feasibility
probe with its own audit, a feature dictionary with expected signs, and a vendor protocol.

**Where governance fails is accuracy and self-application.**

- A rule described as pre-registered that is not (V-01).
- A status line the criteria do not support (V-02).
- A pre-registered criterion (S4) absent from the scorecard, with another configuration's statistic quoted for it (V-03).
- The champion's inputs misdescribed in three places, and a top-feature table belonging to a different model (V-07).
- Materiality stated at $80k against a tested book of $336k (V-10).
- SPEC says "one name per industry"; the code uses sector (V-11).
- A daily production job live while `validation.rating` reads PENDING (V-14).

**Tier.** Tier 2 is right for the *use*, but the materiality input to it is wrong by 4×. Re-set materiality on the
$336k figure and re-confirm; if the intended deployment is genuinely $80k, re-run the book at that size so the quoted
economics match the quoted exposure.

**"May use" and "must not" on the card.** The card's `may_use` ("ranked candidate list for the owner's discretionary
swing selection") is right. Its `must_not` ("autopilot book without the disaster stop; concentration in the
unconstrained top-10") is wrong in an important way: the disaster stop is not what makes the book acceptable — my
sensitivity shows the stop *costs* 0.26pp per entry against SPY and reduces years above SPY from 6 to 4. What must not
happen is the autopilot book at all, with or without the stop. See §12 of `validation/synthesis.json` for the corrected
lists.

**Retrain triggers.** Quarterly, plus "two consecutive quarters of negative walk-forward IC on settled vintages" — the
right idea, but unimplementable as written (§8). Add the benchmark trigger: if the settled picks trail 12-1 momentum
over a rolling year, the model's reason for existing is in question.

**Fairness of the benchmark protocol to outside vendors.** The protocol is fair and, if anything, generous: identical
folds, a published outcome definition, four fixed selections with no vendor-specific tuning, month-block CIs, an
explicit multiple-testing deflation, and required disclosures including post-hoc rule setting. Two fixes before it goes
out. First, disclose to entrants that the incumbent fails §4's own test against 12-1 momentum, and that the incumbent's
champion was chosen post hoc — otherwise the comparison is not symmetric. Second, the panel handed to vendors is
~95% survivor-only, which flatters every entrant equally but makes the absolute numbers unreliable; say so in §6.

---

## 11. Observations

| id | sev | area | observation | recommendation | owner | due | status |
|---|---|---|---|---|---|---|---|
| V-01 | High | Conceptual / governance | Champion rule called "pre-registered" is absent from SPEC and was written at 16:51 after 7 configurations' results existed; it is S1 with the 0.03 threshold removed plus `label == y21` | Withdraw the claim; re-state as post-hoc or freeze a real rule and re-run | Digant | 2026-09-16 | open |
| V-02 | High | Success criteria | 0 of 30 configurations pass S1 and S2 together; champion fails S1, S3, S4; SPEC's "validated signal" fallback does not apply but the card claims it | Correct the status; publish the S1∧S2 crosstab | Digant | 2026-09-16 | open |
| V-03 | High | Overfitting (S4) | S4 missing from the gates; DSR 1.00 quoted is another configuration's, computed on 486 four-fold-overlapping tranches; champion's book DSR 0.75–0.85, 0.32 with the grid; √(2 ln M) needs 1.23pp against +1.05pp | Add S4 with the book-level DSR; fix the effective sample size; state both deflation thresholds | Digant | 2026-09-30 | open |
| V-04 | High | Benchmarking | Champion − 12-1 momentum = −0.248pp/entry, CI [−1.771, +1.113]; −6.5pp/yr at book level — the test BENCHMARK_PROTOCOL §4 imposes on vendors | Publish it; drop any claim of value over the ladder; test the score residualised on `r_12_1` | Digant | 2026-09-30 | open |
| V-05 | High | Performance | The "bad pond" reconciliation reverses: 2021–2026 book +0.28%/yr vs SPY +14.9% and vs its own EW universe +9.7% (−9.4pp/yr); full-period CAGR 12.0% vs EW index 12.1% | Replace the reconciliation with the two-period split | Digant | 2026-09-16 | open |
| V-06 | High | Data / survivorship | ~95% survivor-only decade (0.65% of rows from names that ever die); delistings flat-padded at zero volume; EDGAR map matches 0% of 153 dead names, so `earn_covered`/`fund_covered` encode survival | Rebuild the map from historical filings or drop the flags; quantify true attrition; restrict claims | Digant | 2026-12-09 | open |
| V-07 | Medium | Documentation | Card says the 94 inputs include XBRL fundamentals (they do not); top-feature table is 8/10 EF features the champion never sees; "137 features"; "~2,300 names" vs 1,542 measured | Derive the description and table from the champion's own feature list | Digant | 2026-09-16 | open |
| V-08 | Medium | Calibration | C2 cuts deciles on year-pooled scores, not within date; within-date d10−d1 is +1.00pp pooled, median +1.15pp, worst year −0.68pp (C2: +1.58/−1.54); deciles 1–7 indistinguishable; 2021–2023 all d10 ≤ d1 | Recompute within date; publish the 2021–2023 gap; define the lift-band median column | Digant | 2026-09-30 | open |
| V-09 | Medium | Implementation | Single seed in production against SPEC's 3-seed ensemble; seed 11 swaps 3 of 10 picks (ρ 0.919); developer's own seed sweep spans +0.28% to +0.61% | Ship the 3-seed ensemble; report the seed spread | Digant | 2026-09-30 | open |
| V-10 | Medium | Governance | Materiality stated at ~$80k; the tested book runs $336k across 4.2 tranches / 42 positions | Re-state materiality and re-confirm the tier | Digant | 2026-09-16 | open |
| V-11 | Medium | Selection rule | One per *sector* (12 buckets) not industry; K inert above 12; picks at the 2.4th score percentile; rule costs two thirds of the signal; no alternative risk control tested | Correct the wording; pre-register a comparison of risk controls | Digant | 2026-10-15 | open |
| V-12 | Medium | Acceptance window | Scored once per configuration (30 times); ~11 independent windows; +0.282% CI [−1.32, +1.91] reported without a CI as confirmation | Publish the CI and the effective window count | Digant | 2026-09-16 | open |
| V-13 | Medium | Data / PIT | XBRL joined on `filed <= fdate` with no time-of-day guard while the 8-K block handles after-open correctly; 55% of acceptances are after 16:00 ET | Require `filed < fdate`; disclose the asymmetry | Digant | 2026-12-09 | open |
| V-14 | Medium | Governance | Daily launchd job live, feeding the platform, while status is "research" and the rating is PENDING | Label the surface shadow/unvalidated until C1–C4 close | Digant | 2026-09-16 | open |
| V-15 | Low | Output quality | 428 of 2,918 thesis strings read "mcap $nanB", including 3 of 10 picks; 310 of 2,248 eligible names lack PIT size | Guard the formatter; flag missing size explicitly | Digant | 2026-09-16 | open |
| V-16 | Low | Data consistency | Two different equal-weight indices (all panel symbols vs dataset symbols); EAR reproduces only to 2.6e-4; the EAR benchmark's constituents are not point-in-time | Build the index once from a PIT eligible set | Digant | 2026-12-09 | open |
| V-17 | Low | Selection rule | `score/ATR` inverts for negative scores (2 of 4,860 picks affected) | Define the key on the score percentile or max(score, 0) | Digant | 2026-10-15 | open |
| V-18 | Low | Monitoring | Monitor exists and runs, but computes no settled-vintage IC (so the documented retrain trigger cannot fire), has no PSI panel, and never compares picks with 12-1 momentum | Add all three before reliance | Digant | 2026-10-15 | open |
| V-19 | Low | Feature / text | `exp_days_to_earn = 91 − days_since_earn` is a proxy the builder flags as unknowable, yet the thesis prints "next earnings expected in ~Nd" as fact | Label it an estimate or source the confirmed date | Digant | 2026-09-30 | open |

---

## 12. Rating definitions

**FIT** — the model is suitable for the stated use as built. Evidence supports the claims, the implementation matches
the design, limitations are documented and bounded, and monitoring can detect the failure modes that matter. No
conditions beyond routine revalidation.

**FIT WITH CONDITIONS** — the model is suitable for the stated use once specified conditions are met. The core evidence
supports a narrower claim than the one made; the gaps are in documentation, calibration of claims, or controls rather
than in the model's fundamental validity. Reliance is limited and named. Conditions carry an owner and a due date; the
rating lapses if they are not met.

**NOT FIT** — the model must not be used for the stated use. Either the evidence does not support the claim, or a
defect materially invalidates the result, or the use requires performance the model has not demonstrated. A NOT FIT on
one use does not imply NOT FIT on another: M-022 is NOT FIT as an autopilot book and FIT WITH CONDITIONS as a ranked
candidate list, because those are different claims resting on different evidence.

**Severity.** *High* — affects the conclusion, the rating, or a claim made to a third party; must be resolved before
reliance. *Medium* — affects the accuracy or interpretation of a documented result; resolve before the next version.
*Low* — quality, consistency or hygiene; resolve on the normal cycle.

---

## 13. Materials examined

**Specification and documentation.** `SPEC.md` (v0.2, §0 brief, §1 protocol, §2 probe, §3 audit and pre-registered
production selection and S1–S5) · `docs/DEV_M-022_v1.md` · `MODEL_CARD.json` · `docs/BENCHMARK_PROTOCOL.md` ·
`PROJECT_STATE.md` · `experiments.log` · `results/trial_ledger.jsonl` · git history (2 commits: e0fc2a7 15:36,
04f2609 18:48) and file modification times across `code/`, `results/`, `state/` and `validation/wf_preds/`.

**Results.** `results/walkforward_m022.json` (30 configurations, per-year folds, acceptance, gates) ·
`results/champion.json` · `results/scores_today.csv` + `scores_meta.json` · `results/FEATURE_AUDIT_M022.md` +
`feature_audit_m022.json` · `results/BACKTEST_M022.md` + `backtest_m022_*.json` + `b2_grid_*.csv` +
30 × `b2_daily_*.parquet` · `results/CALIBRATION_M022.md` + `calibration_m022.json` + `lift_bands_*.json` +
`pbo_m022.json` · `results/dataset_meta.json` + `feature_dictionary.json` · `probe/PROBE.md` + `AUDIT.md` ·
`results/monitoring/latest.json` + `history.jsonl` + `picks_log.json`.

**Code.** `code/build_dataset_m022.py`, `build_blocks_m022.py`, `wf_m022.py`, `pick_champion.py`, `score_m022.py`,
`finalize_m022.py`, `c2_calib_pbo.py`, `monitor_m022.py`, `run_daily_m022.sh`, `b2_*.py`, `f2_*.py`.

**Data.** `data/dataset_m022.parquet` (2,546,895 rows × 160 columns) · `data/panel.parquet` (14,681,036 bars, 3,351
symbols, to 2026-09-08) · `validation/wf_preds/*.parquet` (30 files) · `$GROWTH_MODEL_DIR/data/edgar_8k_events.parquet` (default `../growth-model`)
· `$GROWTH_MODEL_DIR/data/sec_facts_wide.parquet`.

**Validator artefacts.** `code/v2_lib.py` and `code/v2_01_replicate.py`, `v2_03_data.py`, `v2_03b_ef.py`,
`v2_03c_surv.py`, `v2_04_perf.py`, `v2_05_robust.py`, `v2_06_score.py`, `v2_07_calib.py`, `v2_08_book.py` →
`validation/v2_replication.json`, `v2_data_part1.json`, `v2_data_ef.json`, `v2_survivorship.json`,
`v2_performance.json`, `v2_robustness.json`, `v2_calibration.json`, `v2_book.json`,
`v2_score_replication.json`, `validation/observations.json`, `validation/synthesis.json`.

---

*Lane V2, independent validation of M-022, 2026-09-09. Ratings: use A FIT WITH CONDITIONS, use B NOT FIT.
19 findings (6 High, 8 Medium, 5 Low). Every headline statistic in the development document replicated exactly;
the disagreement is not with the arithmetic, it is with the conclusion drawn from it.*
