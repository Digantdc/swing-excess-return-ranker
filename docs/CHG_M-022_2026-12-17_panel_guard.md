# Change memo — M-022 price-panel input: the >40% jump guard (2026-12-17)

**Materiality.** Input-data fix, no model change: the champion, features, rule and thresholds are untouched. The
panel `data/panel.parquet` (the M-001 repaired deep panel extended nightly from the cockpit's TradingView bar store)
now keeps every US name current instead of freezing the ones that moved more than 40% in a session.

## 1. The defect
`refresh_panel.py` skipped a symbol when its first new bar was more than 40% from the panel's last close, and never
moved that reference. One skip froze the name for good, and the log printed only the first 20 names.
On 2026-12-17, **51 of 3,351 US names** were frozen, with last panel dates from 09-25 to 12-15 (1,224 bars missing):
- **46 genuine moves.** The store agreed with the panel exactly (ratio 1.000 over the last 10 common dates). For 43 of
  them, TradingView's split-adjusted history (checked once on 12-17) shows the same jump: KOD +178%, LQDA −57%,
  OTLY +109%, CAPR −75% and others. Two have no TradingView history any more (ARI, PCRX, both delisted in November).
  One, CTVA, is the store's own error (below).
- **5 split re-seeds.** The store had since been re-seeded on the new scale, so the store equals the panel divided by
  a constant k: AMTD (k = 1/60), LU (1/10), EMBJ (4), SENEA (5), SNDK (8). TradingView agrees with the re-seeded store.
- **CTVA.** The store's 2026-10-01 spin-off gap (77.65 → 12.57, −83.8%) is not adjusted. TradingView's history is
  adjusted (store/TV ratio 6.665 before the gap; TV's own move that day was +7.9%). The store repair waits for the
  owner's OK (cockpit `pipeline/bar_repair.py`).

Effect on outputs: the 51 names were out of the scored cross-section, and out of settled outcomes, for 2 to 12
weeks. That set is, by construction, the market's biggest movers. Only one was a pick in that window, SENEA (09-23 and
10-07), and both entries settled before it froze on 11-12, so no pick outcome was lost.

## 2. The fix (`code/refresh_panel.py`, run by `code/run_daily_m022.sh`)
When the guard trips, the script now compares the panel with the store over their last 10 common dates up to the
panel's last bar. This is the same test (and the same tolerances) that the cockpit's `bar_repair.py` uses against
TradingView:

| class | test | action |
|---|---|---|
| same | median panel/store within 2% | append: the store confirms the move |
| rescaled | store = panel / k, k constant | divide the symbol's panel prices by k, scale volume to the store's (× k for a split), append |
| mismatch | ratio not constant, or fewer than 3 agreeing dates | skip, logged with the reason |

A `same` trip is **held** (skipped and logged, never appended) when the symbol is waiting for a store repair: either
the cockpit's `data/run_state/bar_repair_plan.json` lists it with a pending action or as a mismatch, or
`code/panel_holds.json` names it (CTVA). A hold releases itself once the store is repaired, because the trip then
reads `rescaled`. If either hold source cannot be read, every `same` trip is held for that run. The panel is written
atomically, beside the real file behind the symlink, and is never written when nothing changed. Every run writes
`results/monitoring/panel_refresh.json`, which lists the trips, what was appended or rescaled, and what was held and why.
The daily job used to run the retired M-021 copy in swing-odds-model, which has the same defect. It now runs this
repo's own copy.

## 3. Evidence (scratch copies of the live panel; the live file is untouched until the 07:50 SGT job)
- Old code on copy A: 51 names skipped, 0 bars appended, and the panel rewritten anyway.
  New code on copy B: 51 trips → 45 appended, 5 rescaled, 1 held (CTVA). That is 1,224 bars for 50 names, and frozen
  names fall from **51 to 1**.
- The five rescaled names now match the store: close ratio 1.000000 over the last 10 common dates. Over the full
  history, 100% of common dates agree within 0.5% (SNDK 98.5%: its July part-day bars, left unrepaired in the store by
  the owner's choice). The volume ratio is 1.00000.
- A second run on copy B writes nothing ("panel already current"). Peak memory footprint is 8.21 GB, against 8.15 GB for the old code.
- `tests/test_refresh_panel.py`: 21 tests (judge, holds, plan, rescale, idempotence, symlink-safe write, end to end).

## 4. Left open
- **CTVA:** the store repair needs the owner's OK. The panel then rescales CTVA by itself.
- **Store-confirmed moves are trusted.** A distribution that TradingView adjusts only later (as with CTVA) is caught
  only by the hold list. ARI's −64% on 10-30 (1.3× volume, delisted 11-06) could not be checked on TradingView. It
  looks like a cash distribution, which a split-adjusted price panel never adjusts anyway, so it was appended.
- **Store holes filled later never reach the panel** (only bars after the panel's last date are appended): 11 bars
  across 9 names since August (11-02, 11-03, 11-13).
