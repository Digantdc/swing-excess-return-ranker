# LANE B2 — book backtest / sensitivity / scenarios / Monte Carlo
Code: code/b2_lib.py (sim kernel) code/b2_book.py (book + 5,184-cell grid + scenarios + MC)
code/b2_report.py (writes results/BACKTEST_M022.md) code/b2_poll.py (running to ~19:26: polls
every 5 min, backtests each new config, full grid for the champion / top-IC stand-in, regenerates).
Outputs: results/backtest_m022_<config>.json, results/b2_grid_<config>.csv,
results/b2_daily_<config>.parquet (daily book/SPY/EW returns), results/BACKTEST_M022.md.

ENGINE VALIDATION (exact): reproduces the dataset's r_o1_c21 / r_c0_c21 / r_o1_c10 / r_o1_c42 to
<1e-6 on the real picks; daily mark-to-market reconciles to trade P&L to the cent. 0.29% of windows
ffilled, 0 zero-share or data-truncated positions. Book 2016-07-07 -> 2026-09-01 (SPY daily history
starts then); capital 21/5 x 10 x $8,000 = $336,000 fixed; stop on CLOSES (25%) not intraday (33%).

FINDINGS (champion.json had not appeared; stand-in = top pooled IC = xgb_AEF_secneutral)
- Champion book +11.7%/yr, Sharpe 0.52, DD -54.3%; SPY +15.9%/yr Sharpe 0.89. vs SPY -4.3pp
  CI [-12.3,+3.2] -> S3 FAILS (and DD 1.61x SPY breaches the 1.5x limit). DSR 0.74 -> S4 fails.
- 0 of 16 books beat SPY with CI>0; 0 have a Sharpe above SPY's. Verdict invariant across all four
  candidate champions (IC 0.021-0.029, all -1 to -4pp vs SPY). bench_mom121 +21.6%/yr Sharpe 0.71
  is the only book above SPY on return; paired champion-vs-momentum CI straddles zero.
- KEY RECONCILIATION: the label's own benchmark (EW universe under the owner's rules) made only
  +9.2%/yr vs SPY +15.9%. Champion beats it +2.5pp (CI [-5.6,+11.0]). The selection works in the
  direction the label predicts; the pond lost to SPY by 6.7pp/yr.
- THE SPLIT: above SPY in 4/5 years 2016-2020 (mean trade +2.08%), 0/6 since 2021 (-0.06%).
- Grid: 95% of 5,184 cells inside the primary cell's own CI; 10 best cells are one corner with
  75% drawdowns. Only risk-reducing moves worth taking: ATR<=5% cap, $50M floor.
- MC (1,000 month-block draws): 12m median +10.8%, P(<0) 31%, P(<-10%) 13%, P(> SPY) 32%.
LANE_B2 DONE
