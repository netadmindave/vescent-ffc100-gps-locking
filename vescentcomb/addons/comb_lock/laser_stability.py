"""Laser stability: the OPL #2 lock watchdog.

:class:`Opl2Watchdog` — every check (0.5 s) looks at the latest OPL #2 reading: locked = servo on and
|error| < the OPL's lock range. While the invert-hop controller is in the middle of a hop it is left alone
(it relocks by itself within a few seconds); a lock that stays out of range longer than ``act_after_s``
(and isn't being handled by a hop) gets a relock: servo off 5 s, lock again finding the polarity.
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional


# ---- OPL #2 watchdog ------------------------------------------------------------------------------------------
@dataclass
class WatchdogParams:
    enabled: bool = False
    check_s: float = 0.5               # how often the lock is checked
    act_after_s: float = 5.0           # out of the lock range this long (and not mid-hop) → relock
    hop_grace_s: float = 20.0          # a hop that hasn't relocked after this long is treated as an unlock too
    relock: bool = True                # False: only watch and log
    max_per_hour: int = 6
    stale_s: float = 3.0               # no OPL #2 reading for this long → "no data"


class Opl2Watchdog:
    """Pure logic; the page calls :meth:`check` every ``check_s`` with the latest poll and the hop phase."""

    def __init__(self, params: Optional[WatchdogParams] = None, clock: Callable[[], float] = time.monotonic):
        self.p = params or WatchdogParams()
        self.clock = clock
        self.state = "off"
        self.out_since: Optional[float] = None
        self.relocks: List[float] = []
        self.n = {"checks": 0, "out": 0, "unlocks": 0, "relocks": 0, "skipped": 0}
        self.last_detail = ""
        self._was_locked: Optional[bool] = None

    def check(self, d: Optional[Dict[str, Any]], t_data: Optional[float], hop_phase: str = "locked",
              relocking: bool = False) -> Optional[str]:
        """One check. Returns "relock" when the page should relock, else None. ``state`` / ``last_detail``
        describe the result for the display."""
        now = self.clock()
        if not self.p.enabled:
            self.state, self.out_since, self.last_detail = "off", None, "watchdog off"
            return None
        self.n["checks"] += 1
        if relocking:
            self.state, self.out_since, self.last_detail = "relocking", None, "relock in progress"
            return None
        if d is None or t_data is None or now - t_data > self.p.stale_s:
            self.state, self.last_detail = "no data", "no OPL #2 reading"
            return None
        err, rng = d.get("error_v"), d.get("lock_range")
        if not d.get("servo_on"):
            self.state, self.out_since, self.last_detail = "servo off", None, "servo off: nothing to watch"
            self._was_locked = None
            return None
        if not isinstance(err, (int, float)) or not isinstance(rng, (int, float)) or rng <= 0:
            self.state, self.last_detail = "no data", "error / lock range not read"
            return None
        locked = abs(err) < rng
        self.last_detail = f"|error| {abs(err):.3f} V {'<' if locked else '≥'} lock range {rng:.3f} V"
        if locked:
            self.state, self.out_since, self._was_locked = "locked", None, True
            return None
        self.n["out"] += 1
        self.out_since = self.out_since or now
        out_for = now - self.out_since
        if hop_phase == "hopping" and out_for < self.p.hop_grace_s:
            self.state = "hopping"                    # a planned hop, not an unlock (yet)
            return None
        if self._was_locked:
            self.n["unlocks"] += 1
        self._was_locked = False
        self.state = "unlocked"
        if out_for < self.p.act_after_s or not self.p.relock:
            return None
        self.relocks = [t for t in self.relocks if now - t < 3600]
        if len(self.relocks) >= self.p.max_per_hour:
            self.state = "unlocked · relock limit"
            self.n["skipped"] += 1
            return None
        self.relocks.append(now)
        self.n["relocks"] += 1
        self.out_since = None
        return "relock"
