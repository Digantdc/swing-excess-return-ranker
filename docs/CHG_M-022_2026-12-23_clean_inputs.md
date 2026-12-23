# Change memo: M-022 US list, inputs that carried the future (2026-12-23)

**Materiality: high.** The served US fit is replaced (`xgb_A`, 94 inputs → `xgb_A86`, 86 inputs) and every published US
figure is restated. The rule, universe, horizon, learner settings and seeds are unchanged. The use is unchanged too:
research only, not to be traded alone (decision D-024). Approved by the owner on 2026-12-23.

## 1. The two defects
Found by the VAR1 study (cockpit `docs/revalidation/VARIABLES_2026-12.md`, pre-registered in `docs/prereg/VAR1/`).

1. **`log_price` was the split-adjusted close.** An adjusted price from 2016 is already divided by every split that came
   later. A stock that went on to split 10 for 1 therefore looked cheap years before the split, and stocks split after they
   have risen. The input told the model which names would win.
2. **Seven earnings and insider inputs were blank for companies that later died** (`days_since_earn, exp_days_to_earn,
   earn_window, earn_recent, earn_covered, ins_net_90, ins_nbuy_90`). They were built from the filings of companies that
   still trade. A blank marked a name that would disappear.

All eight are now listed as `LOOKAHEAD` in `code/wf_m022.py`. They stay in the dataset for context columns and never reach a fit.

## 2. What the clean fit does
Same folds, rows and learner; mean of seeds 7, 11 and 23; 95% intervals from 2,000 month-block draws.
Source: `results/clean_fit_2026q4.json`, `results/backtest_m022_xgb_A86.json`.

| 2016 to Aug 2025, per entry held 21 sessions | old fit | clean fit |
|---|---|---|
| Top-10 list against the average stock, points | +1.25 [+0.41, +2.15] | **+0.29 [−0.40, +0.95]** |
| Rank correlation with the outcome | 0.024 | 0.017 [−0.004, +0.037] |
| Top-10 list against SPY, points | | −0.03 [−0.82, +0.75] |
| Clean minus old, same rows | | −0.97 [−1.89, −0.21] |
| Clean minus a plain 12-1 momentum list | | −0.91 [−2.28, +0.41] |

- **By era:** +0.68 [−0.25, +1.79] in 2016-20, −0.13 [−1.09, +0.76] in 2021-25.
- **Since September 2025** (309 dates that no fit was chosen on): clean +0.56 [−0.54, +1.59], old −0.28, momentum −1.72.
- **As a traded book after costs:** 7.8% a year, Sharpe 0.31, deepest fall −59%, 7.2 points a year behind SPY. The old fit
  shows 15.0%, 0.59 and −42% on the same prices.
- **Market-hedged 50-name book:** Sharpe −0.11 [−0.65, +0.43] and a −73% fall (published before: 0.28 and −57%). Against the
  average stock +2.6 points a year [−9.2, +14.3] (published before: +12.3).
- **Deflated Sharpe:** 0.54 per entry and 0.41 as a book over 213 trials. The usual bar is 0.95.

## 3. Gates (SPEC §3)
S1 (rank correlation) fails, S2 (list excess) fails, S3 (book) fails, S4 (deflated Sharpe) fails and S5 (same sign on unseen
dates) passes. The old fit's S2 pass came from the two defects.

## 4. Reading
About three quarters of the old excess was hindsight. What is left is small, positive and not proven, and it does not beat a
free momentum sort. It is an ordering to study, not a list to act on. The unseen period since September 2025 is better than
the old fit's, but 15 non-overlapping holding periods cannot settle it.

## 5. A second fix found on the way
`code/b2_lib.py` cached the price matrix and never refreshed it. The September cache was on a different split basis from
today's entry prices for SanDisk (10 for 1, 2026-12-01) and Embraer, so three trades read as 12-fold gains and the first
clean book showed 19.4% a year. The cache is now rebuilt whenever the price panel is newer. After the rebuild no fill
differs from the cached opens, and both books above are on that one basis.

## 6. What a reader will notice
- About 5 of the 10 names change from seed to seed (score agreement 0.91), so single names mean little.
- `results/picks_log.json` keeps the lists that were issued, including the morning list of 2026-12-22 from the old fit.
- Live results are judged from the first clean list onward, and the monitor starts a new series for it.

## 7. Limits
- Prices of dead companies are almost absent from the history, so even the clean figures are upper limits.
- The trailing-volatility and market inputs were checked for the same faults and are clean. Nothing new was added: filing
  variables helped until August 2025 and not since (VAR1), so they stay in shadow.

## 8. Rollback
Set `config` in `results/champion.json` back to `previous.config` and rerun `code/score_m022.py`. This is for reproducing
old output only: the old fit must not be served again.
