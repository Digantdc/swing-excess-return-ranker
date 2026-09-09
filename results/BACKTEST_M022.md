# M-022 — LANE B2: the owner's book, backtested

*Generated 2026-09-09 16:47 · champion = **xgb_A** (results/champion.json) · engine `code/b2_book.py` (validated: the simulator reproduces the dataset's `r_o1_c21`/`r_c0_c21`/`r_o1_c10`/`r_o1_c42` to 1e-6, and daily mark-to-market P&L reconciles to trade P&L to the cent).*

## Headline

Running the owner's exact rules — every Friday-equivalent close pick the top 10 by `pred / ATR14%`, one per sector, ≥$10M/day, ≥$5; buy $8,000 of each at the **next session's open**; hold 21 sessions; disaster-stop at a close below entry − 3×ATR14 (exit next open); 0.25% round trip — on a fixed capital base of **$336,000** (21/5 × 10 × $8,000) over **2016-07-07 → 2026-09-01**:

| book | ann. | CAGR | vs SPY | Sharpe | max DD | vol | win | mean trade | med trade | PF | expos. | trades/yr |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **xgb_A** (champion book) | +14.6% | +12.0% | -1.3pp | 0.57 | -41.3% | +25.6% | +50.9% | +1.20% | +0.12% | 1.29 | +91% | 501 |
| SPY buy-and-hold | +15.9% | +15.4% | — | 0.89 | -33.7% | +17.8% | — | — | — | — | — | — |
| EW universe, owner's rules (equal-$, no stop) | +9.2% | +7.4% | — | 0.46 | -37.5% | +20.1% | — | — | — | — | +100% | — |
| EW universe, daily-rebalanced index | +13.7% | +12.1% | — | 0.64 | -42.0% | +21.3% | — | — | — | — | — | — |
| bench_mom121 book (12-1 momentum/ATR) | +21.6% | +18.4% | +5.7pp | 0.71 | -55.7% | +30.5% | +48.9% | +1.82% | -0.25% | 1.33 | +91% | 501 |


- **Champion vs SPY:** -1.33pp a year, month-block 95% CI **[-10.3, +7.9]pp** → the CI **straddles** zero. S3 (book beats SPY with CI > 0) is **not** met on this book.

- **Annual return** +14.59% CI [+1.4, +27.5]% · **Sharpe** 0.57 CI [0.05, 1.03] vs SPY 0.89 · **max drawdown** -41.3% vs SPY -33.7% (= 1.23× SPY's; S3 asks ≤1.5× — met).

- **Mean trade** +1.20% net, CI [+0.22, +2.26]% · median +0.12% · win rate 50.9% · profit factor 1.29 · 24% of trades stop out.

- **Market exposure:** beta to SPY **0.94** (NW t 7.4), annualised alpha **-0.42%** with Newey–West t = **-0.08** (21 lags); alpha is **not** significant.

- **The key reconciliation.** The label is excess over the *equal-weight universe*, and that universe — bought under the owner's own rules (equal-$, 21 sessions, 0.25%) — returned only **+9.19%/yr** over this decade against SPY's +15.92%. The champion book beats it by **+5.40pp/yr** (CI [-3.5, +14.4]pp) — the same direction its label predicts, though that gap is not resolvable at 95% either. So the model's selection adds return where its label says it should — the book still loses to SPY because the pond it fishes in lost to SPY by -6.7pp/yr. A daily-rebalanced equal-weight index of the same names returns +13.7%/yr; the gap to +9.2% is the rebalancing premium, which a 21-session buy-and-hold tranche book cannot collect.

- **Deflated Sharpe** 0.754 on 17 logged trials (S4 asks ≥0.90 — **not met**); 0.320 if every one of the 5,184 sensitivity cells is counted as a trial. Using the dispersion of the 30 books actually built here (σ(Sharpe) = 0.14) rather than the harness's tranche Sharpes, DSR = 0.847 — the same conclusion from either variance estimate.


### Does it beat the benchmarks it must beat?

| book | ann. | Sharpe | max DD | vs SPY | vs SPY 95% CI | mean trade | mean-trade 95% CI | alpha (ann.) | alpha t (NW) |
|---|---|---|---|---|---|---|---|---|---|
| xgb_A | +14.6% | 0.57 | -41.3% | -1.3pp | [-10.3, +7.9] | +1.20% | [+0.22, +2.26] | -0.4% | -0.08 |
| bench_mom121 | +21.6% | 0.71 | -55.7% | +5.7pp | [-8.7, +21.4] | +1.82% | [+0.53, +3.06] | +6.7% | 0.78 |
| xgb_AEF | +12.3% | 0.50 | -37.0% | -3.6pp | [-12.9, +6.4] | +1.02% | [+0.09, +1.95] | -2.4% | -0.46 |


Paired daily-P&L differences (same sessions, month-block 95% CI):

| pair | Δ ann. | 95% CI | champion better? | daily corr |
|---|---|---|---|---|
| xgb_A − bench_mom121 | -7.0pp | [-23.7, +8.6] | not distinguishable | 0.42 |
| xgb_A − xgb_AEF | +2.3pp | [-3.5, +7.6] | not distinguishable | 0.92 |


**Champion vs 12-1 momentum/ATR: -7.00pp a year.** The plain momentum benchmark wins on headline return — though see the drawdown column: it does so with a much deeper drawdown, and the paired CI above says the difference is not statistically resolvable either way.


### Every config's book at the primary cell (same rules, same dates)

| config | ann. | Sharpe | max DD | vs SPY | mean trade | med trade | win | beta | alpha | alpha t (NW) |
|---|---|---|---|---|---|---|---|---|---|---|
| ridge_core31 | +15.5% | 0.89 | -25.3% | -0.4pp | +1.29% | +0.55% | +52.6% | 0.68 | +4.7% | 1.31 |
| bench_ear | +15.3% | 0.81 | -25.4% | -0.6pp | +1.28% | +0.66% | +53.2% | 0.71 | +4.1% | 0.96 |
| xgbrank_AEF | +30.1% | 0.75 | -68.4% | +14.2pp | +2.42% | -0.20% | +49.4% | 1.13 | +12.2% | 1.13 |
| xgb_AEF_y10 | +18.4% | 0.72 | -34.4% | +2.4pp | +1.53% | +0.33% | +51.3% | 0.92 | +3.7% | 0.71 |
| bench_mom121 | +21.6% | 0.71 | -55.7% | +5.7pp | +1.82% | -0.25% | +48.9% | 0.94 | +6.7% | 0.78 |
| ridge_AEF | +11.7% | 0.69 | -31.0% | -4.2pp | +0.96% | +0.44% | +52.7% | 0.69 | +0.7% | 0.21 |
| xgb_AEF_y42 | +14.8% | 0.64 | -44.2% | -1.4pp | +1.23% | +0.10% | +50.4% | 0.89 | +0.4% | 0.08 |
| xgb_core31_from2011 | +13.4% | 0.62 | -29.2% | -2.5pp | +1.11% | +0.21% | +51.3% | 0.80 | +0.6% | 0.14 |
| xgbrank_core31 | +30.2% | 0.59 | -81.3% | +14.3pp | +2.47% | -0.83% | +48.4% | 1.24 | +10.5% | 0.81 |
| xgb_core31 | +14.0% | 0.58 | -44.1% | -1.9pp | +1.16% | +0.00% | +50.1% | 0.89 | -0.2% | -0.04 |
| **xgb_A** | +14.6% | 0.57 | -41.3% | -1.3pp | +1.20% | +0.12% | +50.9% | 0.94 | -0.4% | -0.08 |
| xgb_AEF_seed23 | +13.3% | 0.55 | -43.9% | -2.6pp | +1.10% | +0.12% | +50.6% | 0.90 | -1.1% | -0.20 |
| xgb_AEF_c0 | +13.5% | 0.53 | -40.9% | -2.4pp | +1.13% | +0.18% | +50.7% | 0.95 | -1.6% | -0.30 |
| xgb_AEF_from2016 | +13.1% | 0.53 | -45.0% | -2.8pp | +1.08% | -0.07% | +49.6% | 0.89 | -1.1% | -0.21 |
| xgb_AEF_secneutral | +11.7% | 0.52 | -54.3% | -4.3pp | +0.96% | +0.13% | +50.8% | 0.84 | -1.7% | -0.33 |
| xgb_AEF_from2009 | +12.7% | 0.51 | -47.0% | -3.2pp | +1.04% | +0.14% | +50.7% | 0.92 | -1.9% | -0.37 |
| bench_insider | +10.9% | 0.50 | -38.3% | -5.0pp | +0.90% | -0.14% | +49.5% | 0.79 | -1.6% | -0.28 |
| xgb_AEF | +12.3% | 0.50 | -37.0% | -3.6pp | +1.02% | +0.14% | +50.6% | 0.92 | -2.4% | -0.46 |
| xgb_AEF_1000t | +11.6% | 0.48 | -45.9% | -4.3pp | +0.96% | -0.11% | +49.6% | 0.93 | -3.1% | -0.58 |
| bench_rev1m | +8.4% | 0.47 | -30.9% | -7.5pp | +0.67% | +0.19% | +50.9% | 0.65 | -2.0% | -0.49 |
| xgb_AEF_deep6 | +11.7% | 0.47 | -48.6% | -4.3pp | +0.96% | -0.10% | +49.7% | 0.92 | -3.0% | -0.58 |
| bench_resid | +12.8% | 0.46 | -50.8% | -3.1pp | +1.05% | -0.27% | +48.2% | 0.85 | -0.6% | -0.08 |
| xgb_AEF_seed11 | +11.5% | 0.46 | -42.4% | -4.4pp | +0.95% | -0.19% | +49.2% | 0.94 | -3.4% | -0.63 |
| xgb_AEF_from2011 | +10.2% | 0.45 | -41.4% | -5.7pp | +0.85% | -0.07% | +49.8% | 0.87 | -3.6% | -0.76 |
| bench_atr | +8.5% | 0.41 | -42.1% | -7.4pp | +0.70% | -0.05% | +49.8% | 0.77 | -3.7% | -0.75 |
| xgb_EF | +6.8% | 0.40 | -27.9% | -9.2pp | +0.56% | +0.20% | +50.9% | 0.65 | -3.6% | -0.96 |
| bench_sue | +5.3% | 0.39 | -24.4% | -10.6pp | +0.44% | +0.31% | +51.6% | 0.58 | -3.9% | -1.41 |
| bench_overnight | +6.8% | 0.37 | -48.2% | -9.1pp | +0.54% | +0.03% | +50.2% | 0.59 | -2.6% | -0.61 |
| rule_m011_mom | +13.6% | 0.37 | -80.5% | -2.3pp | +1.07% | -1.42% | +47.2% | 1.24 | -6.1% | -0.68 |
| bench_random | +3.0% | 0.36 | -20.7% | -12.9pp | +0.26% | +0.07% | +50.5% | 0.33 | -2.3% | -1.14 |


SPY over the same window: +15.9%/yr, Sharpe 0.89, max DD -33.7%. Equal-weight universe: +13.7%/yr, Sharpe 0.64, max DD -42.0%.


## Primary cell, year by year

| year | days | book | SPY | EW univ. | vs SPY | book Sharpe | book max DD | trades | win | mean trade | med trade | PF |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2016 | 124 | +6.1% | +7.8% | +10.4% | -1.7pp | 0.83 | -6.8% | 250 | +52% | +1.22% | +0.20% | 1.32 |
| 2017 | 251 | +10.2% | +21.7% | +21.5% | -11.5pp | 0.87 | -6.6% | 500 | +54% | +0.98% | +0.47% | 1.35 |
| 2018 | 251 | -5.6% | -4.6% | -10.0% | -1.0pp | -0.22 | -28.0% | 510 | +48% | +0.61% | -0.25% | 1.13 |
| 2019 | 252 | +59.5% | +31.2% | +27.5% | +28.2pp | 2.57 | -7.8% | 500 | +59% | +3.12% | +1.51% | 2.02 |
| 2020 | 253 | +76.0% | +18.3% | +22.9% | +57.6pp | 1.45 | -29.8% | 509 | +55% | +5.52% | +2.19% | 2.30 |
| 2021 | 252 | +19.0% | +28.7% | +18.5% | -9.7pp | 1.28 | -8.0% | 500 | +54% | +1.00% | +1.03% | 1.33 |
| 2022 | 251 | -36.2% | -18.2% | -18.9% | -18.0pp | -0.65 | -40.3% | 500 | +40% | -1.85% | -5.59% | 0.80 |
| 2023 | 250 | +8.5% | +26.2% | +18.2% | -17.6pp | 0.72 | -12.1% | 500 | +46% | -0.07% | -0.60% | 0.97 |
| 2024 | 252 | +7.5% | +24.9% | +10.4% | -17.4pp | 0.57 | -8.5% | 510 | +52% | +1.07% | +0.44% | 1.28 |
| 2025 | 250 | +7.1% | +17.7% | +14.1% | -10.7pp | 0.46 | -18.3% | 498 | +50% | +0.65% | +0.04% | 1.14 |
| 2026 | 167 | +7.0% | +12.3% | +17.5% | -5.3pp | 0.80 | -7.3% | 297 | +51% | +0.73% | +0.07% | 1.24 |


Full years above SPY: **2/10** (S3 asks ≥6/10). 2016 and the final year are partial (the book starts 2016-07-07, the first session with SPY daily history).


**The split is the finding.** 2016–2020: above SPY in 2/5 years, mean trade +2.29%. 2021–2026: above SPY in 0/6 years, mean trade +0.25%. Whatever the model is reading, it paid before 2021 and has not since — and the untouched acceptance window sits on the wrong side of that break. Any claim about this book's forward performance rests on believing the first half rather than the second.


## The four pre-registered selections (everything else at the primary settings)

| selection | ann. | CAGR | vs SPY | Sharpe | max DD | vol | win | mean trade | med trade | PF | expos. | trades/yr |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| top10_ra_sector ← primary | +14.6% | +12.0% | -1.3pp | 0.57 | -41.3% | +25.6% | +50.9% | +1.20% | +0.12% | 1.29 | +91% | 501 |
| top10 | +26.2% | +18.8% | +10.3pp | 0.62 | -69.6% | +42.3% | +49.0% | +2.15% | -0.36% | 1.31 | +95% | 501 |
| top10_atr5 | +16.4% | +15.4% | +0.5pp | 0.80 | -37.8% | +20.5% | +51.4% | +1.35% | +0.37% | 1.32 | +91% | 501 |
| top5_ra_sector | +16.0% | +12.7% | +0.1pp | 0.56 | -46.6% | +28.4% | +50.6% | +1.33% | +0.06% | 1.33 | +90% | 250 |


## Sensitivity grid — 5,184 cells

selection (score × ATR filter) × K (5/10/20) × hold (10/21/42) × stop (none / 2×ATR / 3×ATR / trailing 3×ATR) × entry (next open / signal close / next open with a ≥1×ATR gap-up veto) × floor ($10M/$50M) × cost (0.10/0.25/0.50%) × sector cap on/off.


35% of cells beat SPY on annualised return; median cell +13.17%/yr; **92% of all cells sit inside the primary cell's own annual-return CI [+1.4, +27.5]% — i.e. most of this grid is noise, not choice.**


### 10 best cells

| score | ATR flt | K | sec cap | floor | hold | entry | stop | cost | ann. | Sharpe | max DD | vs SPY | mean trade | vs primary CI |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pred | ≤5% | 5 | N | $10M | 10 | close | none | 0.10% | +52.7% | 0.96 | -70.6% | +36.6pp | +2.06% |  |
| pred | ≤5% | 5 | N | $10M | 10 | close | none | 0.25% | +48.9% | 0.89 | -71.3% | +32.8pp | +1.91% |  |
| pred | ≤5% | 5 | N | $10M | 10 | close | 3atr | 0.10% | +47.8% | 0.89 | -74.2% | +31.7pp | +1.86% |  |
| pred | ≤5% | 5 | N | $10M | 10 | close | trail3atr | 0.10% | +47.0% | 0.88 | -76.2% | +30.9pp | +1.83% |  |
| pred | ≤5% | 5 | N | $10M | 10 | open | none | 0.10% | +46.8% | 0.87 | -70.4% | +30.7pp | +1.84% |  |
| pred | ≤5% | 5 | N | $10M | 21 | close | none | 0.10% | +44.9% | 0.83 | -72.2% | +29.0pp | +3.68% |  |
| pred | ≤5% | 5 | N | $10M | 10 | close | 3atr | 0.25% | +44.0% | 0.81 | -76.6% | +27.9pp | +1.71% |  |
| pred | ≤5% | 5 | N | $10M | 10 | open_gapveto | none | 0.10% | +44.0% | 0.83 | -70.1% | +27.9pp | +1.74% |  |
| pred | ≤5% | 5 | N | $10M | 10 | close | 2atr | 0.10% | +43.9% | 0.83 | -77.2% | +27.8pp | +1.70% |  |
| pred | ≤5% | 5 | Y | $10M | 10 | close | none | 0.10% | +43.7% | 0.84 | -68.7% | +27.6pp | +1.71% |  |


### 10 worst cells

| score | ATR flt | K | sec cap | floor | hold | entry | stop | cost | ann. | Sharpe | max DD | vs SPY | mean trade | vs primary CI |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pred | ≤5% | 20 | N | $10M | 10 | open_gapveto | 2atr | 0.50% | +0.7% | 0.04 | -51.7% | -15.4pp | +0.02% |  |
| pred | ≤5% | 20 | N | $10M | 10 | open | 2atr | 0.50% | +0.6% | 0.03 | -52.2% | -15.5pp | +0.02% |  |
| pred | ≤5% | 20 | Y | $50M | 10 | open | 2atr | 0.50% | +0.5% | 0.05 | -28.3% | -15.6pp | +0.03% |  |
| pred | ≤5% | 10 | N | $50M | 10 | open_gapveto | 2atr | 0.50% | +0.5% | 0.02 | -60.1% | -15.7pp | +0.01% |  |
| pred | ≤5% | 20 | Y | $50M | 10 | open_gapveto | 2atr | 0.50% | +0.4% | 0.04 | -27.9% | -15.7pp | +0.02% |  |
| ra | ≤5% | 20 | N | $50M | 10 | open_gapveto | 2atr | 0.50% | +0.2% | 0.01 | -39.0% | -15.9pp | +0.00% |  |
| ra | ≤5% | 20 | N | $50M | 10 | open | 2atr | 0.50% | +0.2% | 0.01 | -38.7% | -16.0pp | +0.00% |  |
| pred | ≤5% | 20 | N | $50M | 10 | open_gapveto | 2atr | 0.50% | -0.0% | -0.00 | -51.9% | -16.2pp | -0.01% |  |
| pred | ≤5% | 20 | N | $50M | 10 | open | 2atr | 0.50% | -0.1% | -0.01 | -52.7% | -16.3pp | -0.01% |  |
| pred | ≤5% | 10 | N | $50M | 10 | open | 2atr | 0.50% | -0.2% | -0.01 | -61.3% | -16.3pp | -0.02% |  |


### The same grid run on the other books

| config | cells | cells beating SPY | median cell | best cell | best cell DD | worst cell | cells inside its own CI |
|---|---|---|---|---|---|---|---|
| bench_mom121 | 5,184 | 43% | +14.4% | +47.9% | -71% | -4.2% | 94% |
| xgb_A | 5,184 | 35% | +13.2% | +52.7% | -71% | -0.2% | 92% |
| xgb_AEF | 5,184 | 26% | +11.5% | +51.4% | -75% | -1.6% | 95% |
| xgb_AEF_secneutral | 5,184 | 20% | +10.7% | +31.2% | -70% | -1.7% | 97% |
| xgb_AEF_y42 | 5,184 | 30% | +11.9% | +46.4% | -75% | -2.6% | 94% |


The shape is identical across configs: a wide spread of outcomes, a best corner with catastrophic drawdowns, and the large majority of cells statistically indistinguishable from the pre-registered one. That is what a grid over a 500-trade-a-year book looks like when the underlying edge is small.


### One-at-a-time marginals from the primary cell

| knob | move | ann. | Δ ann. | Sharpe | Δ Sharpe | max DD | vs SPY | flag |
|---|---|---|---|---|---|---|---|---|
| score | ra → pred | +26.2% | +11.6pp | 0.69 | 0.12 | -66.2% | +10.2pp | noise |
| stop | 3atr → none | +17.5% | +2.9pp | 0.61 | 0.05 | -39.2% | +1.6pp | noise |
| cost | 0.0025 → 0.001 | +16.4% | +1.8pp | 0.64 | 0.07 | -40.1% | +0.5pp | noise |
| sector_cap | True → False | +16.3% | +1.7pp | 0.58 | 0.01 | -53.6% | +0.4pp | noise |
| K | 10 → 5 | +16.0% | +1.4pp | 0.56 | -0.01 | -46.6% | +0.1pp | noise |
| entry | open → close | +15.6% | +1.0pp | 0.60 | 0.03 | -43.5% | -0.3pp | noise |
| entry | open → open_gapveto | +15.0% | +0.4pp | 0.59 | 0.03 | -40.4% | -0.9pp | noise |
| floor | 10000000.0 → 50000000.0 | +14.8% | +0.2pp | 0.58 | 0.01 | -38.9% | -1.2pp | noise |
| hold | 21 → 10 | +14.1% | -0.5pp | 0.49 | -0.08 | -37.9% | -2.0pp | noise |
| atr_max | None → 0.05 | +14.0% | -0.6pp | 0.90 | 0.33 | -27.6% | -1.9pp | noise |
| hold | 21 → 42 | +13.9% | -0.7pp | 0.62 | 0.05 | -42.0% | -2.1pp | noise |
| stop | 3atr → trail3atr | +12.3% | -2.2pp | 0.51 | -0.06 | -42.0% | -3.6pp | noise |
| stop | 3atr → 2atr | +11.7% | -2.8pp | 0.50 | -0.06 | -38.4% | -4.2pp | noise |
| cost | 0.0025 → 0.005 | +11.6% | -3.0pp | 0.45 | -0.12 | -43.8% | -4.3pp | noise |
| K | 10 → 20 | +8.4% | -6.2pp | 0.57 | -0.00 | -25.2% | -7.5pp | noise |


## Scenarios

| scenario | window | days | book | SPY | EW univ. | vs SPY | book DD | SPY DD |
|---|---|---|---|---|---|---|---|---|
| 2016-17 | 2016-07-07 → 2017-12-29 | 375 | +16.8% | +31.2% | +34.1% | -14.3pp | -6.8% | -4.3% |
| 2018Q4 | 2018-10-01 → 2018-12-31 | 63 | -24.8% | -13.5% | -16.7% | -11.2pp | -26.0% | -19.2% |
| covid_2020 | 2020-02-03 → 2020-06-30 | 104 | +15.3% | -3.2% | -7.0% | +18.5pp | -29.8% | -33.7% |
| reflation_21_22 | 2021-02-01 → 2022-01-31 | 253 | +9.9% | +23.2% | +6.1% | -13.3pp | -13.1% | -9.7% |
| bear_2022 | 2022-01-03 → 2022-12-30 | 251 | -36.2% | -18.2% | -18.9% | -18.0pp | -40.3% | -24.5% |
| bull_23_24 | 2023-01-03 → 2024-12-31 | 502 | +16.7% | +57.6% | +30.6% | -40.9pp | -12.1% | -10.0% |
| acceptance | 2025-09-02 → 2026-09-01 | 252 | +5.7% | +19.4% | +22.7% | -13.7pp | -10.2% | -8.9% |


### The 10 worst SPY sessions and the 10 sessions after each

| date | SPY day | book day | SPY next 10 | book next 10 |
|---|---|---|---|---|
| 2020-02-27 | -4.49% | -1.75% | -16.6% | -11.9% |
| 2020-03-09 | -7.81% | -4.23% | -18.2% | -8.7% |
| 2020-03-11 | -4.87% | -2.03% | -9.5% | -3.7% |
| 2020-03-12 | -9.57% | -4.92% | +5.9% | +4.0% |
| 2020-03-16 | -10.94% | -2.58% | +9.7% | +1.6% |
| 2020-03-18 | -5.06% | -3.82% | +3.2% | +0.7% |
| 2020-04-01 | -4.50% | -4.71% | +13.4% | +8.8% |
| 2020-06-11 | -5.76% | -14.21% | +2.7% | +1.3% |
| 2025-04-03 | -4.93% | -6.34% | -1.9% | -4.5% |
| 2025-04-04 | -5.85% | -5.03% | +1.7% | -1.1% |


## Acceptance window (2025-09 → 2026-09, scored once)

- **Weekly entries** (the production cadence): book +5.7% vs SPY +19.4% vs EW universe +22.7% (**-13.7pp**), book max DD -10.2%.

- **Daily entries** (10 new names every session, 21 overlapping tranches, capital $1,680,000): +17.0%/yr, Sharpe 1.17, max DD -8.2%, 2308 trades/yr, mean trade +1.55%, exposure 84%, turnover 22.0×. Entering every session rather than weekly multiplies trades ~5× and the capital base 5×; over this one window it returned more than the weekly cadence, but on one year of data that is not evidence for the change.


## Monte Carlo — what a single 12-month year could look like

| method (1,000 draws) | median | 5th | 95th | P(<0) | P(<−10%) |
|---|---|---|---|---|---|
| month-block resample of daily book P&L | +13.2% | -21.2% | +64.5% | 28% | 15% |
| same blocks, SPY | +15.7% | -9.3% | +49.1% | 15% | 5% |
| trade bootstrap (501 trades at $8k) | +14.6% | +2.0% | +28.6% | 3% | 0% |


**P(book beats SPY over the same resampled 12 months) = 42%** (the SPY draws use the *same* resampled months, so the comparison is paired). A single year is close to a coin flip even where the pooled edge is positive — exactly the honest expectation written into SPEC §0.


Use the month-block row, not the trade row. The trade bootstrap resamples trades independently, which throws away both the correlation between the 10 names held at once and their common market factor; it is why it shows P(<0) = 3% against the month-block 28%. It is a lower bound on dispersion, useful only as a check that the per-trade edge is positive on its own.


## Capacity

$8,000 is **1.5 bp** of the median pick's 20-day median dollar volume ($55M/day) and 6.8 bp at the 95th percentile. Share of picks where $8,000 exceeds 0.1% of median dollar volume: **0.00%**. At the owner's size the $10M/day floor makes capacity a non-issue. The 0.1%-of-volume rule starts to bite at roughly $10k a name in the very thinnest name the floor admits ($10M/day), $55k at the median pick. So the headroom is **~1.25× current size in the thinnest picks and ~7× at the median** — the floor, not the model, is what makes execution safe here, and raising it to $50M/day (Amendment B below) multiplies that headroom by five.


## Method, and what it does not cover

- **Sizing is fixed, not compounded.** $8,000 a name whatever the equity curve has done, on a constant $336,000 capital base. `ann.` is the arithmetic 252×mean of daily return-on-capital; `CAGR` is the compounded path. SPY and the equal-weight benchmarks are measured the same way over the same sessions, so the columns are comparable.

- **Window starts 2016-07-07** — the first session of local SPY daily history. The walk-forward's own OOS starts 2016-01; the 26 weekly formations before July 2016 are in the harness's per-entry statistics but not in this daily book.

- **Two equal-weight benchmarks, deliberately.** The *daily-rebalanced index* is the conventional EW benchmark and collects a rebalancing premium. The *owner's-rules* version buys the whole floored universe equal-$ on the same formation dates and holds 21 sessions, which is the only like-for-like comparison for this book. They differ by several points a year; quoting the wrong one flatters or damns the model by roughly the size of the effect being measured.

- **The stop triggers on closes, not intraday lows** — the owner's rule as written. On the same picks, 24.6% of trades break a 3×ATR close stop against 32.7% that break it intraday, so an intraday-stop variant would trade more and cut more winners.

- **Fills are the printed open (or close), plus the modelled round trip.** No queue, no market impact, no borrow. At $8,000 a name that is defensible (see Capacity); at institutional size it is not.

- **Data hygiene.** 0.29% of position windows contain a missing bar and are forward-filled inside the window; no position exits early for want of data; the worst single trade in the champion book is −49% and the best +89%, so no price artefact is driving the result.

- **This book is not the walk-forward harness's tranche summary.** The harness floors only on $10M/day; the pre-registered production rule in SPEC §3 also requires a $5 close, which changes about a quarter of the pick-slots (sub-$5 names are disproportionately high-ATR). The harness also annualises a per-entry mean by ×12; this book is a real overlapping-tranche P&L with stops, whole shares and daily marks. The two will not tie out, and this one is the one the owner would actually experience.

- **Not covered:** short side, overnight gap risk beyond the modelled fill, taxes, dividends (price returns only, which understates every long book here including SPY by roughly its yield), and any live-trading slippage above 0.25% round trip.


## Is the verdict specific to this champion?

No. Of the **30 books** built here (20 model configs and 10 benchmark rules), **0 beat SPY with a bootstrap CI that clears zero** and **1 have a higher Sharpe than SPY's 0.89**.

| candidate champion (by pooled IC) | pooled IC | ann. | Sharpe | max DD | vs SPY | vs SPY 95% CI |
|---|---|---|---|---|---|---|
| xgb_AEF_y42 | +0.0432 | +14.8% | 0.64 | -44.2% | -1.4pp | [-10.1, +8.5] |
| xgb_AEF_from2011 | +0.0331 | +10.2% | 0.45 | -41.4% | -5.7pp | [-14.3, +3.1] |
| xgb_AEF_from2009 | +0.0311 | +12.7% | 0.51 | -47.0% | -3.2pp | [-11.7, +6.5] |
| xgb_AEF_deep6 | +0.0307 | +11.7% | 0.47 | -48.6% | -4.3pp | [-12.5, +4.5] |


And the highest-returning book in the whole exercise is the warning, not the answer: **xgbrank_core31** makes +30.2%/yr — but on a pooled rank IC of -0.0072 (i.e. no measurable ranking skill), with a median trade of -0.83%, a 5th-percentile trade of -29.6%, daily kurtosis 114, a -81% drawdown (2.4× SPY's, so S3's drawdown limit is breached), and a vs-SPY CI of [-7.8, +40.1]pp that straddles zero. That is a fat right tail bought with a negative median, which is precisely the failure mode SPEC §0 was written to avoid. Judge these books on Sharpe, drawdown and median trade, not on the headline number.


The verdict is therefore a property of the 10-name $8,000 implementation and of this decade, not of which learner won the walk-forward.


## Rules the evidence supports (production defaults)

**The three settings that move risk-adjusted performance most.** Ranked on Sharpe:

1. `atr_max: None → 0.05` — Sharpe +0.33 (to 0.90), annual -0.6pp, max DD -28% vs -41%, return/DD 0.51 vs 0.35.
2. `score: ra → pred` — Sharpe +0.12 (to 0.69), annual +11.6pp, max DD -66% vs -41%, return/DD 0.40 vs 0.35.
3. `cost: 0.25% → 0.10%` — Sharpe +0.07 (to 0.64), annual +1.8pp, max DD -40% vs -41%, return/DD 0.41 vs 0.35.

Ranked on return-per-unit-of-drawdown instead: `atr_max: None → 0.05` (0.51), `stop: 3atr → none` (0.45), `cost: 0.25% → 0.10%` (0.41) against the primary cell's 0.35. 2 of the three appear on both lists (`atr_max: None → 0.05`, `cost: 0.25% → 0.10%`), which is the only part of this grid worth acting on.

Every one of these sits **inside** the primary cell's own annual-return CI [+1.4, +27.5]%, so they are directional hints, not measured improvements. They are recommended only where they also reduce risk.

### Production defaults

1. **Selection: top-10 by `pred / ATR14%`, one name per sector, ≥$10M/day, ≥$5 — KEEP (unchanged from the pre-registration).** Not because it maximises return, but because it is the only knob that changes the book's *shape*:
   - drop the /ATR volatility tiering (`ra` → raw `pred`) → ann +11.6pp, Sharpe +0.12, max DD -66% (base -41%), return/DD 0.40 (base 0.35) — noise (inside the primary cell's CI).
   - drop the one-per-sector cap → ann +1.7pp, Sharpe +0.01, max DD -54% (base -41%), return/DD 0.30 (base 0.35) — noise (inside the primary cell's CI).
   The raw-`pred` book earns more headline return and hands it back in drawdown — the lottery basket the probe audit already flagged (median trade negative, beta ~1.8). The /ATR tiering roughly halves the maximum drawdown at the same Sharpe. That is the trade the owner should want.
2. **Amendment A (weak, risk-reducing): add an ATR ≤5% cap on top of the /ATR score.** It is the largest Sharpe gain in the grid and the largest drawdown cut, at the cost of some headline return:
   - add the ATR ≤5% cap → ann -0.6pp, Sharpe +0.33, max DD -28% (base -41%), return/DD 0.51 (base 0.35) — noise (inside the primary cell's CI).
3. **Amendment B (weak, risk-reducing): raise the liquidity floor to $50M/day.** Free at $8,000 of size — capacity is nowhere near binding — and it drops the thinnest, least reliably priced names:
   - floor $10M → $50M a day → ann +0.2pp, Sharpe +0.01, max DD -39% (base -41%), return/DD 0.38 (base 0.35) — noise (inside the primary cell's CI).
4. **Entry at the next session's open — KEEP.** Neither alternative is distinguishable from it, so keep the one that is easiest to execute:
   - enter at the signal close instead → ann +1.0pp, Sharpe +0.03, max DD -43% (base -41%), return/DD 0.36 (base 0.35) — noise (inside the primary cell's CI).
   - veto next-open gap-ups ≥1×ATR → ann +0.4pp, Sharpe +0.03, max DD -40% (base -41%), return/DD 0.37 (base 0.35) — noise (inside the primary cell's CI).
5. **21-session hold — KEEP.** Both neighbours are worse on Sharpe and on return/DD, which is the horizon argument in SPEC §0 surviving its own test:
   - shorten to 10 sessions → ann -0.5pp, Sharpe -0.08, max DD -38% (base -41%), return/DD 0.37 (base 0.35) — noise (inside the primary cell's CI).
   - lengthen to 42 sessions → ann -0.7pp, Sharpe +0.05, max DD -42% (base -41%), return/DD 0.33 (base 0.35) — noise (inside the primary cell's CI).
6. **Disaster stop at a close below entry − 3×ATR14 (exit next open) — KEEP, but know what it is.** The evidence does *not* say the stop makes money:
   - no stop at all → ann +2.9pp, Sharpe +0.05, max DD -39% (base -41%), return/DD 0.45 (base 0.35) — noise (inside the primary cell's CI).
   - tighten to 2×ATR → ann -2.8pp, Sharpe -0.06, max DD -38% (base -41%), return/DD 0.31 (base 0.35) — noise (inside the primary cell's CI).
   - trail 3×ATR on closes → ann -2.2pp, Sharpe -0.06, max DD -42% (base -41%), return/DD 0.29 (base 0.35) — noise (inside the primary cell's CI).
   Removing the stop *raises* return and barely moves the drawdown, so 3×ATR is a behavioural / tail-risk control (it caps the single-name loss the owner has to sit through), not an edge. Keep it at 3×ATR; do not tighten it — 2×ATR is the worst of the four and cuts into the drift the model is trying to harvest.
7. **K = 10 names, $8,000 each, 21/5 overlapping weekly tranches, capital $336,000 — KEEP.** 5 names is more volatile for no more return; 20 dilutes the signal faster than it diversifies:
   - concentrate to 5 names → ann +1.4pp, Sharpe -0.01, max DD -47% (base -41%), return/DD 0.34 (base 0.35) — noise (inside the primary cell's CI).
   - widen to 20 names → ann -6.2pp, Sharpe -0.00, max DD -25% (base -41%), return/DD 0.33 (base 0.35) — noise (inside the primary cell's CI).
8. **Cost is not the binding constraint** at a 21-session horizon — the reason the horizon was lengthened in the first place:
   - double the round trip to 0.50% → ann -3.0pp, Sharpe -0.12, max DD -44% (base -41%), return/DD 0.27 (base 0.35) — noise (inside the primary cell's CI).
   - halve it to 0.10% → ann +1.8pp, Sharpe +0.07, max DD -40% (base -41%), return/DD 0.41 (base 0.35) — noise (inside the primary cell's CI).

**Do not re-pick the cell after seeing the grid.** 92% of the 5,184 cells sit inside the primary cell's own annual-return CI, and the 10 best cells are all the same corner (K=5, hold 10, no sector cap, ATR≤5%, $10M floor, cheapest cost) carrying 71% drawdowns. That corner is a sampling artefact of a 500-trade-a-year book, not a rule.

**The binding conclusion.** The book's excess over SPY is not distinguishable from zero at 95% on this sample, the Newey–West alpha t-stat is well inside the noise band, and the deflated Sharpe is below the 0.90 that S4 asks for. Per SPEC §0, when S1/S2 hold but S3 fails the honest deliverable is a validated *signal* for the owner's discretionary use — not a standalone book. The ranking carries information; the 10-name $8,000 implementation of it is dominated by idiosyncratic noise and market beta, and a plain 12-1 momentum/ATR rule ran ahead of it over the same decade.

---
*Written by LANE B2. Per-config JSON: `results/backtest_m022_<config>.json`; full grid: `results/b2_grid_<config>.csv`; engine `code/b2_book.py`, `code/b2_lib.py`.*
