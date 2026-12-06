#!/usr/bin/env python3
"""Local checks for the M-022 close-job gate (no cockpit, no holdings, no network)."""
from __future__ import annotations

import sys
import threading
import time
import unittest
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
import wait_for_close as w  # noqa: E402


def _now():
    # A Wednesday 08:00 ET — well before the 09:30 open, after a Tuesday close.
    return datetime(2026, 12, 9, 8, 0, tzinfo=w.ET)


class WaitForCloseTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(self.id().replace(".", "_"))
        # use a unique dir under the system tmp via this test's unique name
        import tempfile
        self.td = tempfile.TemporaryDirectory()
        self.run_state = Path(self.td.name)
        self.session = "2026-12-08"
        self.marker = self.run_state / f"close_session_{self.session}.done"
        self.now = _now()
        self.deadline = self.now + timedelta(hours=14)  # ~ next US open

    def tearDown(self):
        self.td.cleanup()

    def run_gate(self, **extra):
        argv = [
            "--marker-dir", str(self.run_state),
            "--session", self.session,
            "--now", self.now.isoformat(),
            "--deadline", self.deadline.isoformat(),
            "--poll-seconds", "0.05",
        ]
        for k, v in extra.items():
            if v is True:
                argv.append(f"--{k.replace('_', '-')}")
            else:
                argv.extend([f"--{k.replace('_', '-')}", str(v)])
        return w.main(argv)

    def test_a_close_done_runs(self):
        self.marker.write_text("settled-close refresh completed for the 2026-12-08 US close\n")
        rc = self.run_gate(once=True)
        self.assertEqual(rc, 0)

    def test_b_close_still_running_waits_then_runs(self):
        def appear():
            time.sleep(0.2)
            self.marker.write_text("done\n")

        threading.Thread(target=appear, daemon=True).start()
        rc = self.run_gate()
        self.assertEqual(rc, 0)
        self.assertTrue(self.marker.is_file())

    def test_c_deadline_passed_skips(self):
        rc = self.run_gate(once=True)
        self.assertEqual(rc, 2)

    def test_c_deadline_in_the_past_skips_without_once(self):
        self.deadline = self.now - timedelta(minutes=1)
        rc = self.run_gate()
        self.assertEqual(rc, 2)

    def test_dry_run_wait_verdict(self):
        rc = self.run_gate(dry_run=True)
        self.assertEqual(rc, 0)  # dry-run does not itself skip; prints verdict=wait

    def test_skip_env_bypass(self):
        import os
        os.environ["SKIP_CLOSE_GATE"] = "1"
        try:
            rc = self.run_gate(once=True)
            self.assertEqual(rc, 0)
        finally:
            del os.environ["SKIP_CLOSE_GATE"]

    def test_next_us_open_is_0930_et_same_weekday(self):
        now = datetime(2026, 12, 9, 8, 0, tzinfo=w.ET)  # Wed
        deadline = w.next_us_open(now, lambda d: d.weekday() < 5)
        self.assertEqual(deadline.date().isoformat(), "2026-12-09")
        self.assertEqual(deadline.hour, 9)
        self.assertEqual(deadline.minute, 30)


if __name__ == "__main__":
    unittest.main()
