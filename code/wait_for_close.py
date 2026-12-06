#!/usr/bin/env python3
"""Hard gate: do not start M-022 until the cockpit close job has finished this session.

The close job writes data/run_state/close_session_<YYYY-MM-DD>.done at the end of a
successful run (run_close_refresh.sh). serial_job used to start M-022 anyway after
120 minutes, which let it refresh the panel while the close job was still writing it.

Exit codes:
  0  marker is present (or appeared while waiting) — caller may score
  2  deadline reached with no marker — caller must skip (do not score a partial panel)
  3  usage / misconfiguration

Deadline defaults to the next US cash open (09:30 America/New_York). FORCE_RUN=1 does
not bypass this gate. Set SKIP_CLOSE_GATE=1 only for a deliberate emergency rerun.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from datetime import datetime, time as dtime, timedelta, timezone
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
    ET = ZoneInfo("America/New_York")
    SGT = ZoneInfo("Asia/Singapore")
except Exception:  # pragma: no cover
    ET = timezone(timedelta(hours=-5))
    SGT = timezone(timedelta(hours=8))

US_OPEN = dtime(9, 30)
EXIT_OK = 0
EXIT_SKIP = 2
EXIT_USAGE = 3


def log(msg: str) -> None:
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"{ts} {msg}", flush=True)


def parse_now(value: str | None) -> datetime:
    if not value:
        return datetime.now(tz=ET)
    raw = datetime.fromisoformat(value)
    if raw.tzinfo is None:
        return raw.replace(tzinfo=ET)
    return raw.astimezone(ET)


def load_calendar(cockpit: Path | None):
    """Return is_us_session(date_or_ts) -> bool, last_settled(now) -> date. Optional cockpit."""
    is_session = None
    last_settled = None
    if cockpit is not None:
        pipeline = cockpit / "pipeline"
        if (pipeline / "market_calendar.py").is_file():
            sys.path.insert(0, str(pipeline))
            try:
                import market_calendar as mc  # type: ignore

                def is_session(d):
                    return bool(mc.is_us_session(d))

                def last_settled(now):
                    return mc.last_settled_us_session(now).date()
            except Exception as exc:
                log(f"WARN: could not import cockpit market_calendar ({exc}); using weekday fallback")
    if is_session is None:
        def is_session(d):
            dt = d if hasattr(d, "dayofweek") else datetime.combine(d, dtime(12), tzinfo=ET)
            if hasattr(dt, "dayofweek"):
                return int(dt.dayofweek) < 5
            return dt.weekday() < 5

        def last_settled(now):
            # Mirror last_settled_us_session enough for tests / missing cockpit:
            # if before 17:00 ET (16:00 close + 60 min grace), yesterday is the candidate.
            ny = now.astimezone(ET)
            ref = ny.date()
            if (ny.hour * 60 + ny.minute) < (16 * 60 + 60):
                ref = ref - timedelta(days=1)
            while ref.weekday() >= 5:
                ref = ref - timedelta(days=1)
            return ref

    return is_session, last_settled


def next_us_open(now: datetime, is_session) -> datetime:
    ny = now.astimezone(ET)
    day = ny.date()
    for _ in range(15):
        try:
            ok = bool(is_session(day))
        except Exception:
            ok = day.weekday() < 5
        if ok:
            candidate = datetime.combine(day, US_OPEN, tzinfo=ET)
            if ny < candidate:
                return candidate
        day = day + timedelta(days=1)
    raise RuntimeError("could not find a US open in the next 15 days")


def marker_path(run_state: Path, session) -> Path:
    return run_state / f"close_session_{session}.done"


def notify_skip(cockpit: Path | None, session, deadline: datetime, marker: Path) -> None:
    if cockpit is None or os.environ.get("NOTIFY", "on") == "off":
        return
    title = "M-022 skipped: close job not finished"
    deadline_s = deadline.astimezone(SGT).strftime("%Y-%m-%d %H:%M SGT")
    msg = (
        f"M-022 did not score session {session}: {marker.name} was not written "
        f"before the deadline ({deadline_s}, next US open). Not scoring a partial panel."
    )
    exe = cockpit / "bin" / "cockpit"
    argv = None
    if exe.is_file():
        argv = [str(exe), "notify", "send", "--title", title, "--msg", msg,
                "--priority", "high", "--tags", "warning",
                "--key", f"m022_close_gate_{session}", "--dedupe", "720"]
    else:
        argv = [sys.executable, "-m", "cockpit.notify", "send",
                "--title", title, "--msg", msg, "--priority", "high",
                "--key", f"m022_close_gate_{session}", "--dedupe", "720"]
    try:
        subprocess.run(argv, cwd=str(cockpit), check=False, timeout=30,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def wait(marker: Path, deadline: datetime, now_fn, poll: float, once: bool) -> int:
    while True:
        if marker.is_file():
            text = ""
            try:
                text = marker.read_text(encoding="utf-8", errors="replace").strip()
            except Exception:
                text = "(unreadable)"
            log(f"close gate: {marker} is present — {text or 'ok'}")
            return EXIT_OK
        now = now_fn()
        if once or now >= deadline:
            deadline_s = deadline.astimezone(SGT).strftime("%Y-%m-%d %H:%M SGT")
            log(
                f"SKIP: close job has not finished writing the panel "
                f"(missing {marker.name}) before the deadline {deadline_s} "
                f"(next US open). Not scoring a partial panel."
            )
            return EXIT_SKIP
        remaining = (deadline - now).total_seconds()
        time.sleep(max(0.0, min(poll, remaining)))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cockpit-dir", default=os.environ.get("COCKPIT_DIR", ""),
                    help="Cockpit checkout (sp500-dashboard / trading-cockpit)")
    ap.add_argument("--marker-dir", default="",
                    help="Override run_state directory (tests)")
    ap.add_argument("--session", default="",
                    help="Override last-settled US session YYYY-MM-DD (tests)")
    ap.add_argument("--deadline", default="",
                    help="ISO datetime override; default is next US cash open")
    ap.add_argument("--now", default="",
                    help="ISO datetime for 'now' (tests)")
    ap.add_argument("--poll-seconds", type=float, default=30.0)
    ap.add_argument("--once", action="store_true",
                    help="Check once and exit; do not wait")
    ap.add_argument("--dry-run", action="store_true",
                    help="Print session, marker, deadline, and current verdict; do not wait")
    args = ap.parse_args(argv)

    if os.environ.get("SKIP_CLOSE_GATE") == "1":
        log("close gate: SKIP_CLOSE_GATE=1 — bypassing (emergency only)")
        return EXIT_OK

    cockpit = Path(args.cockpit_dir).expanduser() if args.cockpit_dir else None
    if cockpit is not None and not cockpit.is_dir():
        log(f"ERROR: cockpit dir does not exist: {cockpit}")
        return EXIT_USAGE

    now_fixed = parse_now(args.now) if args.now else None

    def now_fn():
        return now_fixed if now_fixed is not None else datetime.now(tz=ET)

    is_session, last_settled = load_calendar(cockpit)
    session = args.session or str(last_settled(now_fn()))
    run_state = Path(args.marker_dir).expanduser() if args.marker_dir else None
    if run_state is None:
        if cockpit is None:
            log("ERROR: --cockpit-dir or --marker-dir is required")
            return EXIT_USAGE
        run_state = cockpit / "data" / "run_state"
    marker = marker_path(run_state, session)

    if args.deadline:
        deadline = parse_now(args.deadline)
    else:
        deadline = next_us_open(now_fn(), is_session)

    if args.dry_run:
        present = "yes" if marker.is_file() else "no"
        verdict = "run" if marker.is_file() else (
            "skip" if args.once or now_fn() >= deadline else "wait"
        )
        print(f"session={session}")
        print(f"marker={marker} present={present}")
        print(f"deadline={deadline.astimezone(SGT).isoformat()}")
        print(f"verdict={verdict}")
        return EXIT_OK if verdict == "run" else (EXIT_SKIP if verdict == "skip" else EXIT_OK)

    rc = wait(marker, deadline, now_fn, max(0.05, args.poll_seconds), args.once)
    if rc == EXIT_SKIP:
        notify_skip(cockpit, session, deadline, marker)
    return rc


if __name__ == "__main__":
    sys.exit(main())
