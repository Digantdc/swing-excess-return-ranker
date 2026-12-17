#!/usr/bin/env python3
"""Checks for code/refresh_panel.py's jump guard on synthetic bars (no cockpit, no network, no real panel).

The 2026-12-17 defect: a first new bar >40% from the panel's last close skipped the symbol and never moved that
reference, so a genuine move or a split re-seed of the store froze the symbol for good (51 US names)."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
import refresh_panel as rp  # noqa: E402

D = pd.bdate_range("2026-09-01", periods=40)
OLD, NEW = D[:30], D[30:]


def bars(sym, dates, close, volume=1e6):
    c = np.broadcast_to(np.asarray(close, float), (len(dates),)).copy()
    v = np.broadcast_to(np.asarray(volume, float), (len(dates),)).copy()
    return pd.DataFrame({"symbol": sym, "date": pd.DatetimeIndex(dates), "open": c, "high": c * 1.01,
                         "low": c * 0.99, "close": c, "volume": v})


def frames(*pairs):
    """pairs of (panel rows, store rows) -> (panel, store) frames in rp.COLS order."""
    p = pd.concat([a for a, _ in pairs], ignore_index=True)[rp.COLS]
    s = pd.concat([b for _, b in pairs], ignore_index=True)[rp.COLS]
    return p, s


def genuine(sym="KOD"):        # store == panel, then a real +178% move
    return bars(sym, OLD, 32.35), pd.concat([bars(sym, OLD, 32.35), bars(sym, NEW, 89.92)])


def split4(sym="EMBJ"):        # store re-seeded for a 4:1 split: history / 4, volume x 4
    return bars(sym, OLD, 79.48, 1e6), pd.concat([bars(sym, OLD, 79.48 / 4, 4e6), bars(sym, NEW, 19.68, 4e6)])


def reverse60(sym="AMTD"):     # store re-seeded for a 1:60 reverse split, then a real +50% move
    return bars(sym, OLD, 0.383, 6e6), pd.concat([bars(sym, OLD, 0.383 * 60, 1e5), bars(sym, NEW, 0.383 * 60 * 1.5, 1e5)])


def spinoff(sym="CTVA", repaired=False):   # the store's own unadjusted spin-off gap (or the store after its repair)
    hist = 77.65 / 6.665 if repaired else 77.65
    return bars(sym, OLD, 77.65), pd.concat([bars(sym, OLD, hist), bars(sym, NEW, 12.57)])


def normal(sym="MSFT"):        # an ordinary +3% night: never a trip
    return bars(sym, OLD, 400.0), pd.concat([bars(sym, OLD, 400.0), bars(sym, NEW, 412.0)])


def other_listing(sym="MAP"):  # the store carries a different listing: the ratio is not constant
    rng = np.random.default_rng(7)
    return bars(sym, OLD, 10.0), pd.concat([bars(sym, OLD, 10 + rng.normal(0, 1, len(OLD)).cumsum()), bars(sym, NEW, 20.0)])


def last_date(df, sym):
    return df.loc[df.symbol == sym, "date"].max()


class JudgeTests(unittest.TestCase):
    def test_store_equal_is_same(self):
        p, s = genuine()
        cls, k, vf, n, bad = rp.judge(p, s, OLD[-1])
        self.assertEqual((cls, n, bad), ("same", rp.OVERLAP, 0))
        self.assertAlmostEqual(k, 1.0)

    def test_split_reseed_is_rescaled_with_volume_factor(self):
        p, s = split4()
        cls, k, vf, n, _ = rp.judge(p, s, OLD[-1])
        self.assertEqual(cls, "rescaled")
        self.assertAlmostEqual(k, 4.0)
        self.assertAlmostEqual(vf, 4.0)

    def test_price_only_adjustment_keeps_volume(self):
        p, s = spinoff(repaired=True)
        cls, k, vf, _, _ = rp.judge(p, s, OLD[-1])
        self.assertEqual(cls, "rescaled")
        self.assertAlmostEqual(k, 6.665, places=6)
        self.assertEqual(vf, 1.0)

    def test_unstable_ratio_is_mismatch(self):
        p, s = other_listing()
        self.assertEqual(rp.judge(p, s, OLD[-1])[0], "mismatch")

    def test_no_common_dates_is_mismatch(self):
        p, _ = genuine()
        s = bars("KOD", NEW, 89.92)
        self.assertEqual(rp.judge(p, s, OLD[-1])[:2], ("mismatch", None))

    def test_a_few_bad_prints_are_tolerated(self):
        p, s = genuine()
        s = s.copy()
        s.loc[s.date == OLD[-2], "close"] *= 0.9   # one partial bar in the store
        self.assertEqual(rp.judge(p, s, OLD[-1])[:1], ("same",))


class RefreshTests(unittest.TestCase):
    def run_refresh(self, holds=None, *pairs):
        p, s = frames(*pairs)
        out, rec = rp.refresh(p, s, holds or {})
        return p, s, out, rec

    def test_genuine_move_is_appended_not_frozen(self):
        p, s, out, rec = self.run_refresh({}, genuine(), normal())
        self.assertEqual(rec["trips"], 1)
        self.assertEqual([i["symbol"] for i in rec["same"]], ["KOD"])
        self.assertEqual(rec["held"], [])
        self.assertEqual(last_date(out, "KOD"), NEW[-1])
        self.assertEqual(last_date(out, "MSFT"), NEW[-1])
        self.assertEqual(rec["new_bars"], 2 * len(NEW))

    def test_split_reseed_rescales_history_then_appends(self):
        p, s, out, rec = self.run_refresh({}, split4())
        self.assertEqual([i["symbol"] for i in rec["rescaled"]], ["EMBJ"])
        o = out[out.symbol == "EMBJ"].set_index("date")
        st = s[s.symbol == "EMBJ"].set_index("date")
        self.assertEqual(last_date(out, "EMBJ"), NEW[-1])
        for c in rp.PX + ["volume"]:   # the whole series now matches the re-seeded store
            np.testing.assert_allclose(o[c].to_numpy(), st.loc[o.index, c].to_numpy(), rtol=1e-12)

    def test_reverse_split_with_real_move_after_rescale(self):
        p, s, out, rec = self.run_refresh({}, reverse60())
        (r,) = rec["rescaled"]
        self.assertAlmostEqual(r["k"], 1 / 60, places=6)
        self.assertAlmostEqual(r["vol_factor"], 1 / 60, places=6)
        self.assertAlmostEqual(r["jump_after"], 0.5, places=6)
        o = out[out.symbol == "AMTD"].set_index("date")
        self.assertAlmostEqual(o.close[OLD[-1]], 0.383 * 60)
        self.assertAlmostEqual(o.volume[OLD[-1]], 1e5)

    def test_hold_list_keeps_store_error_out(self):
        p, s, out, rec = self.run_refresh({"CTVA": "spin-off unadjusted in the store"}, spinoff(), genuine())
        self.assertEqual([(i["symbol"], i["reason"]) for i in rec["held"]], [("CTVA", "spin-off unadjusted in the store")])
        self.assertEqual(last_date(out, "CTVA"), OLD[-1])      # not appended
        self.assertEqual(last_date(out, "KOD"), NEW[-1])       # the others still are
        self.assertTrue((out.loc[out.symbol == "CTVA", "close"] == 77.65).all())

    def test_hold_releases_itself_once_the_store_is_repaired(self):
        p, s, out, rec = self.run_refresh({"CTVA": "spin-off"}, spinoff(repaired=True))
        self.assertEqual([i["symbol"] for i in rec["rescaled"]], ["CTVA"])
        self.assertEqual(rec["held"], [])
        o = out[out.symbol == "CTVA"].set_index("date")
        self.assertAlmostEqual(o.close[OLD[-1]], 77.65 / 6.665)
        self.assertEqual(o.volume[OLD[-1]], 1e6)                # a price-only adjustment leaves volume alone

    def test_mismatch_is_held_with_reason(self):
        p, s, out, rec = self.run_refresh({}, other_listing(), normal())
        (h,) = rec["held"]
        self.assertEqual(h["class"], "mismatch")
        self.assertIn("disagree", h["reason"])
        self.assertEqual(last_date(out, "MAP"), OLD[-1])

    def test_unreadable_hold_source_holds_every_same_trip(self):
        p, s, out, rec = self.run_refresh({rp.ALL: "hold list unreadable"}, genuine(), split4(), normal())
        self.assertEqual([i["symbol"] for i in rec["held"]], ["KOD"])
        self.assertEqual([i["symbol"] for i in rec["rescaled"]], ["EMBJ"])   # self-verifying: still applied
        self.assertEqual(last_date(out, "MSFT"), NEW[-1])

    def test_second_run_is_idempotent_and_the_next_night_appends(self):
        p, s, out, rec = self.run_refresh({"CTVA": "spin-off"}, genuine(), split4(), spinoff())
        out2, rec2 = rp.refresh(out.copy(), s, {"CTVA": "spin-off"})
        self.assertIsNone(out2)                                  # nothing new; the held name still logs
        self.assertEqual([i["symbol"] for i in rec2["held"]], ["CTVA"])
        nxt = pd.Timestamp(NEW[-1]) + pd.offsets.BDay(1)
        s3 = pd.concat([s, bars("KOD", [nxt], 90.5), bars("EMBJ", [nxt], 19.9, 4e6)], ignore_index=True)[rp.COLS]
        out3, rec3 = rp.refresh(out.copy(), s3, {"CTVA": "spin-off"})
        self.assertEqual(rec3["trips"], 1)                       # only CTVA, still held
        self.assertEqual(last_date(out3, "KOD"), nxt)
        self.assertEqual(last_date(out3, "EMBJ"), nxt)

    def test_nothing_new_returns_none(self):
        p, _ = genuine()
        out, rec = rp.refresh(p.copy(), p.copy(), {})
        self.assertIsNone(out)
        self.assertEqual(rec["trips"], 0)


class HoldSourceTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.dir = Path(self.td.name)
        self.holds = self.dir / "panel_holds.json"
        self.holds.write_text(json.dumps({"holds": {"CTVA": {"reason": "spin-off"}, "XYZ": "plain string"}}))
        self.plan = self.dir / "bar_repair_plan.json"

    def tearDown(self):
        self.td.cleanup()

    def write_plan(self, mode="dry-run"):
        self.plan.write_text(json.dumps({"generated_at": "2026-12-17T22:00:20", "mode": mode, "symbols": {
            "SITM": {"class": "rescaled", "action": "reseed", "ratio": 3.0},
            "IPFX": {"class": "delisted", "action": "none", "ratio": None},
            "NFEGP": {"class": "mismatch", "action": "none", "ratio": 1.0},
            "0853.HK": {"class": "consistent", "action": "none", "ratio": 1.0}}}))

    def test_manual_list_and_pending_plan_actions(self):
        self.write_plan()
        h = rp.load_holds(str(self.holds), str(self.plan))
        self.assertEqual(sorted(h), ["CTVA", "NFEGP", "SITM", "XYZ"])
        self.assertIn("bar_repair plan 2026-12-17: reseed", h["SITM"])
        self.assertEqual(h["CTVA"], "spin-off")

    def test_applied_plan_holds_nothing(self):
        self.write_plan(mode="apply")
        self.assertEqual(sorted(rp.load_holds(str(self.holds), str(self.plan))), ["CTVA", "XYZ"])

    def test_missing_plan_is_fine_but_unreadable_sources_hold_everything(self):
        self.assertNotIn(rp.ALL, rp.load_holds(str(self.holds), str(self.dir / "absent.json")))
        self.plan.write_text("{not json")
        self.assertIn(rp.ALL, rp.load_holds(str(self.holds), str(self.plan)))
        self.assertIn(rp.ALL, rp.load_holds(str(self.dir / "absent_holds.json"), str(self.dir / "absent.json")))

    def test_plan_pending_symbol_with_store_equal_trip_is_held(self):
        self.write_plan()
        p, s = frames(genuine("SITM"))
        out, rec = rp.refresh(p, s, rp.load_holds(str(self.holds), str(self.plan)))
        self.assertIsNone(out)
        self.assertIn("bar_repair plan", rec["held"][0]["reason"])


class FileTests(unittest.TestCase):
    """main() end to end on parquet files, the panel reached through a symlink as data/panel.parquet is."""

    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        d = Path(self.td.name)
        (d / "odds").mkdir(); (d / "ranker").mkdir()
        p, s = frames(genuine(), split4(), spinoff(), normal())
        self.real = d / "odds" / "panel.parquet"
        p.to_parquet(self.real, index=False)
        self.link = d / "ranker" / "panel.parquet"
        os.symlink(self.real, self.link)
        self.store = d / "store.parquet"; s.to_parquet(self.store, index=False)
        self.holds = d / "holds.json"; self.holds.write_text(json.dumps({"holds": {"CTVA": "spin-off"}}))
        self.status = d / "status.json"
        self.argv = ["--panel", str(self.link), "--store", str(self.store), "--holds", str(self.holds),
                     "--plan", str(d / "no_plan.json"), "--status", str(self.status)]

    def tearDown(self):
        self.td.cleanup()

    def test_dry_run_writes_only_the_status(self):
        before = self.real.read_bytes()
        self.assertEqual(rp.main(self.argv + ["--dry-run"]), 0)
        self.assertEqual(self.real.read_bytes(), before)
        st = json.loads(self.status.read_text())
        self.assertTrue(st["dry_run"])
        self.assertEqual((len(st["same"]), len(st["rescaled"]), len(st["held"])), (1, 1, 1))

    def test_run_extends_through_the_symlink_and_keeps_it(self):
        self.assertEqual(rp.main(self.argv), 0)
        self.assertTrue(self.link.is_symlink())
        self.assertFalse(Path(str(self.real) + ".tmp").exists())
        out = pd.read_parquet(self.real)
        last = out.groupby("symbol").date.max()
        self.assertEqual(last["KOD"], NEW[-1]); self.assertEqual(last["EMBJ"], NEW[-1])
        self.assertEqual(last["MSFT"], NEW[-1]); self.assertEqual(last["CTVA"], OLD[-1])
        st = json.loads(self.status.read_text())
        self.assertEqual(st["held"][0]["symbol"], "CTVA")
        self.assertEqual(st["panel_end"], str(NEW[-1].date()))
        mtime = self.real.stat().st_mtime_ns
        self.assertEqual(rp.main(self.argv), 0)                   # second run: nothing to write
        self.assertEqual(self.real.stat().st_mtime_ns, mtime)


if __name__ == "__main__":
    unittest.main()
