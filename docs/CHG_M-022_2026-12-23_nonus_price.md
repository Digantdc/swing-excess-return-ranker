# Change memo: M-022 lists outside the US, the share price that carried the future (registered 2026-12-23, in force 2026-12-25)

**What changed.** The fit that ranks 21 markets outside the US no longer reads the share-price level (`G_pooled`, 86 inputs → `G_pooled_noP`, 85). The price was split-adjusted, so an old
value already contained every later split. The US memo of the same day explains the fault (`CHG_M-022_2026-12-23_clean_inputs.md`). Learner, rows, folds, horizon and list rule are unchanged. The
correction and its reading rules were registered before the run (cockpit `docs/prereg/VAR1/ADDENDUM-10.md`, run 5). The owner approved the retrain on 2026-12-23.

**Result.** India and Korea lose their list. Lists shown, in shadow: none. No market can gain a list from this change.

## Size of the fault
Both fits were run on 24 December on the same dataset (2026-12-20), 2019 to August 2025. Difference = without the price minus with it; 90% interval from whole months.

- Rank correlation, all non-US markets: +0.0410 [+0.0233, +0.0583] without, +0.0481 with. Difference −0.0070 [−0.0114, −0.0030].
- Top-10 list, points per 21-session entry, average market: difference −0.08 [−0.15, −0.02]; since September 2025 −0.10 [−0.16, −0.03].

| Market | List, with price | List, without [95%] | Difference [90%] | Since Sep 2025 | Status |
|---|---|---|---|---|---|
| Hong Kong | +0.95 | +1.10 [+0.25, +1.98] | +0.15 [−0.20, +0.51] | +0.64 | COVERED → NOT FIT |
| Korea | +1.14 | +0.68 [−0.04, +1.45] | −0.46 [−0.91, −0.02] | −1.33 | COVERED → SIGNAL-ONLY |
| India | +0.89 | +0.66 [+0.17, +1.22] | −0.23 [−0.64, +0.15] | +2.09 | COVERED → SIGNAL-ONLY |
| France | +0.54 | +0.34 [−0.13, +0.81] | −0.20 [−0.45, +0.05] | +0.49 | SIGNAL-ONLY → SIGNAL-ONLY |
| Japan | +0.70 | +0.34 [−0.18, +0.83] | −0.36 [−0.71, −0.01] | −0.18 | SIGNAL-ONLY → NOT FIT |
| Canada | +0.52 | +0.32 [−0.17, +0.88] | −0.21 [−0.46, +0.05] | −0.34 | SIGNAL-ONLY → SIGNAL-ONLY |
| Australia | +0.38 | +0.30 [−0.11, +0.68] | −0.08 [−0.31, +0.15] | −0.54 | SIGNAL-ONLY → SIGNAL-ONLY |
| Germany | +0.39 | +0.21 [−0.27, +0.77] | −0.18 [−0.39, +0.03] | +0.22 | SIGNAL-ONLY → NOT FIT |
| Spain | −0.12 | +0.12 [−0.16, +0.43] | +0.24 [+0.08, +0.39] | −0.34 | NOT FIT → NOT FIT |
| Switzerland | +0.17 | +0.08 [−0.28, +0.46] | −0.09 [−0.26, +0.08] | +0.02 | SIGNAL-ONLY → SIGNAL-ONLY |
| Taiwan | −0.51 | +0.06 [−0.71, +0.80] | +0.57 [+0.19, +0.93] | −0.41 | SIGNAL-ONLY → SIGNAL-ONLY |
| Sweden | −0.09 | +0.04 [−0.38, +0.46] | +0.12 [−0.10, +0.34] | +0.34 | NOT FIT → NOT FIT |
| Italy | +0.02 | +0.03 [−0.36, +0.42] | +0.02 [−0.14, +0.16] | +1.54 | SIGNAL-ONLY → SIGNAL-ONLY |
| UK | +0.47 | −0.00 [−0.64, +0.61] | −0.47 [−0.80, −0.15] | −0.07 | SIGNAL-ONLY → NOT FIT |
| Singapore | +0.11 | −0.02 [−0.35, +0.30] | −0.13 [−0.28, +0.01] | −0.32 | NOT FIT → NOT FIT |
| China | +0.22 | −0.05 [−0.94, +0.81] | −0.27 [−0.74, +0.15] | +0.65 | SIGNAL-ONLY → SIGNAL-ONLY |
| Netherlands | −0.23 | −0.21 [−0.63, +0.22] | +0.02 [−0.17, +0.21] | +0.96 | NOT FIT → NOT FIT |

### Is it luck of one fit?
No. The clean fit was repeated with two more random seeds. The list needs +0.80 per entry; no seed gives it for India or Korea.

| Seed | Rank correlation, all markets | India list | Korea list | Hong Kong list |
|---|---|---|---|---|
| 7 (the registered run) | +0.0410 | +0.66 | +0.68 | +1.10, rank correlation +0.021 |
| 11 | +0.0420 | +0.58 | +0.54 | +1.13, rank correlation +0.023 |
| 23 | +0.0406 | +0.77 | +0.74 | +0.99, rank correlation +0.023 |
| mean of the three | +0.0418 | +0.68 | +0.69 | +1.09, rank correlation +0.022 |

## Reading
- **India and Korea passed only with the price input.** Without it their lists make +0.66 and +0.68 points per entry against the +0.80 the gate needs, so both become rankings without a list.
  Korea's drop is measurable (−0.46 [−0.91, −0.02]); India's alone is within noise (−0.23 [−0.64, +0.15]). The gate is applied as registered in both cases.
- **It is a near miss, and the yardstick matters.** The registered gate compares a list with the average of every stock in the market. Against the average of only the liquid stocks a list can hold, India makes +0.80 and
  Korea +0.79, right at the bar. The registered yardstick decides: it is the one both passed on in September. Separately written code reproduces +0.66 and +0.68 exactly. Since September 2025 the two differ: India's list is ahead, Korea's is behind.
- **Their order is as good as before** (rank correlation 0.036 and 0.070, no measurable change). What the price input added sat in the top ten names, not in the order as a whole.
- **Korea's list was also behind since September 2025** (−1.33 per entry), so condition U2-4 would have ended it on 31 December 2026. That condition is closed: its second branch, ranking only, applies.
- **Hong Kong** keeps a high list figure, but its rank correlation is no longer clearly above zero (0.021 [−0.010, +0.054]), and the validation had already barred its list.
- **Germany, Japan and the UK** fail the first gate now. None of them had a list. Japan is borderline: it passes on the mean of three seeds.
- **To get a list back** a market has to pass the same gates in a new registered test. The weekly refit does not change a status.

## Rule for the champion
A configuration that reads a look-ahead input stays on the record but can no longer be chosen (`code/pick_champion_global.py`). Every earlier candidate read the price, so `G_pooled_noP` is the only eligible one.

## Two notes on the data
- Three stocks had a split the price store had not adjusted when the dataset was built (ZIP.AX, 348340.KS, 3714.TW). 48 test windows across those splits showed false returns, up to +465%. They are dropped for both fits.
  No published status depended on them. The store itself was repaired the same evening, and the Sunday refit rebuilds the dataset from it.
- These markets have no record of companies that failed, so every figure per entry is an upper bound (validation F-V3-01, still open).

## Roll back
Set `champion` in `results/global/champion.json` back to `G_pooled` and run `code/score_global.py --refit`. That brings the fault back.
