# 2026-09-24 — global monitor RED "Japan: as_of lags the panel by 6 days": a false alarm, rule fixed

**Verdict.** Not a fetch bug and not stale Japan data. The 10:05 SGT run scored Japan on its last complete session, Fri 2026-09-18,
which was correct: Tokyo was closed Mon 09-21 (Respect for the Aged Day), Tue 09-22 (national holiday between two holidays) and
Wed 09-23 (Autumnal Equinox Day). The monitor compared that as_of with the panel's newest Japan date, 2026-09-24, which is an
**intraday bar**: the cockpit's `pipeline/fetch_today_tv.py` upserts each symbol's *current* bar, and the panel file was last written at
09:24 SGT (10:24 in Tokyo, during the session). `score_global.py` skips such a bar on purpose (a session counts as complete 30 minutes
after the local close). In calendar days that was 6 > 5, so the verdict went RED; counted in sessions it was 1.

Evidence (cockpit `data/ohlcv.parquet`, Japan names with a bar per date): 09-14 1,447 · 09-15 1,447 · 09-16 1,448 · 09-17 1,448 ·
09-18 1,448 · 09-21/22/23 none · 09-24 1,447, with a median volume of 0.33× each name's 20-session median, the signature of a partial bar.

## Fix — `code/monitor_global.py`

- Freshness is now counted in **panel sessions**: the dates on which at least 50% of the market's rolling-median name count has a
  bar, the same rule `build_dataset_mkt.py` uses. One session of lag is normal while today's partial bar sits in the panel; RED
  fires at 2 or more. Calendar days are still reported (`panel_lag_days`), for information only.
- New AMBER check: the median volume of the scored as_of bar against each name's 20-session median. Below 0.5 means the scored bar
  is probably one the cockpit captured mid-session and never completed.
- The panel is read from 150 days before the oldest logged vintage instead of the full 10-year history: less memory and a faster
  monitor.

## Check (offline, today's files, run in a scratch copy of `code/` + `results/` so the production monitoring log was not touched)

| rule | verdict | alerts | runtime · peak memory |
|---|---|---|---|
| old (calendar days > 5 from the panel's newest date) | RED | Japan: as_of lags the panel by 6 days | 319 s · 3.4 GB |
| new (panel sessions ≥ 2; as_of-bar volume < 0.5×) | AMBER | Australia: as_of bar volume 0.13× its 20-session median | 18 s · 1.2 GB |

New per-bloc lag in sessions (days): Japan 1 (6), Taiwan 1 (2), Singapore 1 (2), all others 0 (0). The Australian AMBER is a real
data-quality flag (next section), not a false alarm.

## Other markets near the old threshold

The old rule fires whenever an Asian market reopens after a closure of more than 5 calendar days and the morning panel already holds
the reopening day's partial bar. Reopenings after such closures, counted from the panel: 22 in 2023–2025 (China 9, Taiwan 4, Korea
4, Japan 3, Hong Kong 2). China's early-October National Day closure (8–11 days in each of those years) would have been the next
one. Korea, if it reopens on Mon 2026-09-28 after Chuseok, would sit exactly at the limit (5 days). The session rule does not fire
on any of these.

## Upstream data gaps found on the way (cockpit panel, not M-022 code)

Because the patcher only captures the current bar, a session is lost for good when no successful run falls between that market's
close and its next open. Sessions with fewer than half the usual names in September 2026: Japan, China, Hong Kong, Korea, Taiwan,
Singapore and India on 09-10; China, Hong Kong, Korea, Taiwan and Singapore on 09-21; Taiwan (25 of ~768 names) and Singapore on
09-23; Australia on 09-09, 09-11, 09-18 and 09-22. In June–August there were 0 or 1 such days per market per month, mostly real
holidays. The Australian 09-23 bar that was scored (340 names) has a median volume of 0.13×, so it looks like a partial bar that was
never completed. The builder drops thin dates, so for those markets the daily-era features and labels treat two trading days as one
session. Nothing needs to change in M-022; the fix belongs in the cockpit: after each regional close, backfill the last few bars per
symbol over the TradingView websocket (`tv_ws_history.pull_daily`, the route `seed_history.py` uses) rather than upserting only the
current bar. Australia, Singapore and Taiwan publish no list, and India and Korea, the two list markets, scored complete bars today
(median volume 0.88× and 0.91×).

## Also noted (not changed)

The weekly booster refit is keyed to Monday (`date +%u = 1` in `run_global_daily.sh`) and runs only if Monday's job scores. On
2026-09-21 the panel had not moved since 09-18 ("already scored"), so the refit was skipped and the boosters are still the
2026-09-17 fit. Suggested change for the owner: refit when `models/global_<champion>_meta.json` is 7 or more days old.
