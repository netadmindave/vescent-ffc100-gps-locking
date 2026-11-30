"""Daily OPL #1 drift recalibration: target +8 Hz, wait 3 s, back to the target.

Bench: over days of continuous lock OPL #1's frequency drifts; re-programming the target (100 MHz →
100.000008 MHz → 100 MHz) removes it. The OPL sets the target in 8 Hz steps, so up to 8 Hz of drift builds up
before it registers; doing this once a day (default 06:00) keeps that in check. The lock stays on.
"""
from __future__ import annotations

import datetime as dt
from typing import Optional

NUDGE_HZ = 8.0                  # the OPL's target resolution
WAIT_S = 3.0                    # between +8 Hz and back
WINDOW_S = 3600                 # runs within an hour after the set time (no surprise run when started later)


def due(now: dt.datetime, last_date: Optional[str], hhmm: str = "06:00") -> bool:
    """True when the daily recalibration should run now: at/after the set time, inside the window, and not
    already done today (last_date = ISO date of the last run)."""
    h, m = (int(x) for x in hhmm.split(":"))
    start = now.replace(hour=h, minute=m, second=0, microsecond=0)
    if not start <= now < start + dt.timedelta(seconds=WINDOW_S):
        return False
    return last_date != now.date().isoformat()


def next_run(now: dt.datetime, last_date: Optional[str], hhmm: str = "06:00") -> dt.datetime:
    if due(now, last_date, hhmm):
        return now
    h, m = (int(x) for x in hhmm.split(":"))
    t = now.replace(hour=h, minute=m, second=0, microsecond=0)
    if now < t and last_date != now.date().isoformat():
        return t
    return t + dt.timedelta(days=1)


def recalibrate(opl1, nudge_hz: float = NUDGE_HZ, wait_s: float = WAIT_S) -> float:
    """+nudge, wait, back to the target (checked); returns the target in MHz."""
    return opl1.refresh_target(nudge_hz, wait_s)
