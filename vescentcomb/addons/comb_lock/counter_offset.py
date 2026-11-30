"""Learn OPL #1's counter offset from the lock itself.

When OPL #1 is phase-locked the beat equals the target exactly, so whatever the counter reads beyond the target
is the counter's own offset (bench: ~13 Hz, not the 31 Hz assumed). After ``min_locked_s`` of continuous lock the
learned offset is the median of (target − reading) over the last ``window_s`` of locked time. Plots then show the
beat relative to it: 0 Hz while locked, real movement otherwise.
"""
from __future__ import annotations

import collections
import statistics
import time
from typing import Optional


class CounterOffsetLearner:
    def __init__(self, settings, min_locked_s: float = 60.0, window_s: float = 600.0):
        self.settings = settings
        self.min_locked_s, self.window_s = min_locked_s, window_s
        self.locked_since: Optional[float] = None
        self.samples: collections.deque = collections.deque()          # (t, target − reading in Hz)

    @property
    def offset_hz(self) -> Optional[float]:
        v = self.settings.get("ui.lock.counter_offset_learned_hz")
        return float(v) if isinstance(v, (int, float)) else None

    @staticmethod
    def is_locked(d) -> bool:
        b, out, lo, hi = d.get("beatnote"), d.get("pll_out_v"), d.get("pll_min"), d.get("pll_max")
        if not (d.get("servo_on") and isinstance(b, float) and b > 1):
            return False
        if all(isinstance(x, (int, float)) for x in (out, lo, hi)) and hi > lo:
            m = 0.02 * (hi - lo)
            if out <= lo + m or out >= hi - m:                  # railed: not locked
                return False
        return True

    def raw_hz(self, d) -> Optional[float]:
        b, t = d.get("beatnote"), d.get("target_beatnote")
        if isinstance(b, float) and isinstance(t, float) and b > 1:
            return (t - b) * 1e6
        return None

    def update(self, d, now: Optional[float] = None) -> Optional[float]:
        """Feed one OPL #1 poll; returns the learned offset (Hz) or None."""
        now = now or time.time()
        raw = self.raw_hz(d)
        if raw is None or not self.is_locked(d):
            self.locked_since = None
            self.samples.clear()
            return self.offset_hz
        if self.locked_since is None:
            self.locked_since = now
        self.samples.append((now, raw))
        while self.samples and now - self.samples[0][0] > self.window_s:
            self.samples.popleft()
        if now - self.locked_since >= self.min_locked_s and len(self.samples) >= 10:
            off = round(statistics.median(v for _, v in self.samples), 2)
            if off != self.offset_hz:
                self.settings.set("ui.lock.counter_offset_learned_hz", off)
                self.settings.set("ui.lock.counter_offset_learned_at", time.strftime("%Y-%m-%d %H:%M"))
        return self.offset_hz

    def error_hz(self, d) -> Optional[float]:
        """Beat error vs GPS with the counter offset removed: learned if known, else the configured one."""
        raw = self.raw_hz(d)
        if raw is None:
            return None
        off = self.offset_hz
        if off is None:
            off = float(self.settings.get("ui.lock.counter_offset_hz", 31.0))
        return raw - off
