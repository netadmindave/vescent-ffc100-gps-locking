"""OPL #2 laser drift over the last 24 h, as in the analysis cell of Combined_with_hops.ipynb.

While the beat is locked (and not in the middle of a hop) the laser's offset from the start of its segment is

    drift = group + k × (PLL out − PLL out at the first locked sample of the segment),   k = hop spacing / ΔV50

(k from the measured ΔV50 once two good hops are seen, else AOM range / rail span). A segment ends when the hop
controller starts a new one (long unlock) or is reset (Lock / relock button); drift across that gap is unknown, so
each segment starts again at 0 and is drawn in its own colour.

One sample per ``every_s`` (default 1 s) is kept for ``keep_s`` (24 h) in compact arrays, and appended to a daily
CSV ``opl2_drift_YYYYMMDD.csv`` in the data folder, so the plot survives a restart of the app.
"""
from __future__ import annotations

import csv
import math
import os
import time
from array import array
from typing import Callable, Dict, List, Optional, Tuple

import numpy as np

COLUMNS = ["timestamp", "t_unix", "segment", "group_mhz", "locked", "phase", "pll_out_v", "drift_mhz"]
PHASES = ["starting", "locked", "hopping", "unlocked", "lost", "servo off"]
NAN = float("nan")


class DriftHistory:
    def __init__(self, folder: Optional[str] = None, keep_s: float = 86400.0, every_s: float = 1.0,
                 flush_s: float = 30.0, clock: Callable[[], float] = time.time, since: float = 0.0):
        self.folder, self.keep_s, self.every_s, self.flush_s, self.clock = folder, keep_s, every_s, flush_s, clock
        self.since = since              # Clear data: nothing older than this is shown or read back
        self.cols: Dict[str, array] = {k: array("d") for k in ("t", "seg", "group", "locked", "phase", "out", "drift")}
        self.seg = 0                    # this history's own segment number (continues across app restarts)
        self._ctrl_seg = None           # the hop controller's segment when last seen
        self._v0: Optional[float] = None
        self._seg_used = False          # the current segment has a drift sample
        self._t_last = -math.inf
        self._pending: List[Dict] = []
        self._t_flush = clock()
        if folder:
            self.load()

    # ---- recording -------------------------------------------------------------------------------------------
    def new_segment(self):
        """The hop controller was reset (Lock / relock): group bookkeeping restarts, so does the drift."""
        self._ctrl_seg = None

    def add(self, hop, d: Dict) -> bool:
        """One OPL #2 poll (``d``) with the hop controller's state after it. Returns True if a sample was kept."""
        t = self.clock()
        if t - self._t_last < self.every_s:
            return False
        out, err, rng = d.get("pll_out_v"), d.get("error_v"), d.get("lock_range")
        if not all(isinstance(x, (int, float)) for x in (out, err, rng)):
            return False
        self._t_last = t
        if getattr(self, "_ctrl_seg_reuse", False):        # right after Clear: the new segment is already counted
            self._ctrl_seg_reuse = False
            self._ctrl_seg = hop.seg
        if hop.seg != self._ctrl_seg:
            if self._seg_used or self.seg == 0:          # a segment that never locked is reused, not skipped
                self.seg += 1
            self._ctrl_seg, self._v0, self._seg_used = hop.seg, None, False
        locked = bool(d.get("servo_on")) and abs(err) < rng
        drift = NAN
        if locked and hop.phase == "locked":           # mid-hop the group isn't updated yet
            lo, hi = hop.rails(d.get("pll_min"), d.get("pll_max"))
            k = hop.p.hop_mhz / hop.dv50(lo, hi)
            if self._v0 is None:
                self._v0 = float(out)
            self._seg_used = True
            drift = hop.group + k * (float(out) - self._v0)
        self._append(t, self.seg, hop.group, locked, hop.phase, float(out), drift)
        self._pending.append({"timestamp": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t)),
                              "t_unix": f"{t:.1f}", "segment": self.seg, "group_mhz": f"{hop.group:g}",
                              "locked": int(locked), "phase": hop.phase, "pll_out_v": f"{out:.4f}",
                              "drift_mhz": "" if math.isnan(drift) else f"{drift:.3f}"})
        if t - self._t_flush >= self.flush_s:
            self.flush()
        return True

    def _append(self, t, seg, group, locked, phase, out, drift):
        c = self.cols
        for k, v in (("t", t), ("seg", seg), ("group", group), ("locked", float(locked)),
                     ("phase", float(PHASES.index(phase) if phase in PHASES else -1)), ("out", out), ("drift", drift)):
            c[k].append(v)
        n = len(c["t"])
        if n and c["t"][0] < t - self.keep_s * 1.05:            # prune in chunks, not every sample
            cut = int(np.searchsorted(np.frombuffer(c["t"], dtype=float), t - self.keep_s))
            for a in c.values():
                del a[:cut]

    def clear(self, since: float) -> None:
        """Clear data (a mark: the start of a run or a change): the plots start again from now. The CSV files
        keep everything; only what is shown and read back starts at ``since``."""
        self.flush()
        self.since = since
        for a in self.cols.values():
            del a[:]
        self.seg += 1
        self._ctrl_seg, self._v0, self._seg_used = None, None, False
        self._ctrl_seg_reuse = True

    # ---- daily CSV -------------------------------------------------------------------------------------------
    def _path(self, t: float) -> str:
        return os.path.join(self.folder, time.strftime("opl2_drift_%Y%m%d.csv", time.localtime(t)))

    def flush(self):
        self._t_flush = self.clock()
        rows, self._pending = self._pending, []
        if not self.folder or not rows:
            return
        try:
            os.makedirs(self.folder, exist_ok=True)
            by_file: Dict[str, List[Dict]] = {}
            for r in rows:
                by_file.setdefault(self._path(float(r["t_unix"])), []).append(r)
            for path, rs in by_file.items():
                new = not os.path.exists(path)
                with open(path, "a", newline="", encoding="utf-8") as fh:
                    w = csv.DictWriter(fh, fieldnames=COLUMNS)
                    if new:
                        w.writeheader()
                    w.writerows(rs)
        except OSError:
            pass

    def load(self):
        """The last ``keep_s`` from yesterday's and today's files."""
        now = self.clock()
        t_min = max(now - self.keep_s, self.since)
        rows = []
        for day in sorted({self._path(now - self.keep_s), self._path(now)}):
            try:
                with open(day, newline="", encoding="utf-8") as fh:
                    for r in csv.DictReader(fh):
                        try:
                            t = float(r["t_unix"])
                            if t >= t_min:
                                rows.append((t, int(r["segment"]), float(r["group_mhz"]), int(r["locked"]),
                                             r.get("phase", ""), float(r["pll_out_v"]),
                                             float(r["drift_mhz"]) if r.get("drift_mhz") else NAN))
                        except (KeyError, ValueError, TypeError):
                            continue
            except OSError:
                continue
        rows.sort()
        for r in rows:
            self._append(*r)
        if rows:
            self.seg = max(r[1] for r in rows)           # a new run of the app starts the next segment
            self._seg_used = True

    # ---- plot data -------------------------------------------------------------------------------------------
    def arrays(self) -> Dict[str, np.ndarray]:
        return {k: np.frombuffer(a, dtype=float).copy() for k, a in self.cols.items()}

    def drift_series(self, gap_s: Optional[float] = None) -> List[Tuple[int, np.ndarray, np.ndarray]]:
        """[(segment, t, drift_mhz)] — NaN between samples more than ``gap_s`` apart (unlocks, app closed)."""
        a = self.arrays()
        gap_s = gap_s or 5 * self.every_s
        out = []
        for s in np.unique(a["seg"]):
            m = a["seg"] == s
            t, y = a["t"][m], a["drift"][m]
            ok = np.isfinite(y)
            if not ok.any():
                continue
            t, y = t[ok], y[ok]
            br = np.nonzero(np.diff(t) > gap_s)[0]
            if len(br):
                t = np.insert(t, br + 1, t[br] + gap_s / 2)
                y = np.insert(y, br + 1, NAN)
            out.append((int(s), t, y))
        return out

    def group_steps(self) -> Tuple[np.ndarray, np.ndarray]:
        """Group (MHz) as a step line: only the change points, each held until the next."""
        a = self.arrays()
        t, g, s = a["t"], a["group"], a["seg"]
        if not len(t):
            return np.array([]), np.array([])
        ch = np.r_[0, np.nonzero((np.diff(g) != 0) | (np.diff(s) != 0))[0] + 1]
        tc, gc = t[ch], g[ch]
        x = np.r_[np.repeat(tc, 2)[1:], t[-1]]
        y = np.repeat(gc, 2)
        return x, y

    def unlocked_spans(self, merge_s: Optional[float] = None) -> List[Tuple[float, float]]:
        """[(t_start, t_end)] while not locked; spans closer than ``merge_s`` are merged."""
        a = self.arrays()
        t, lk = a["t"], a["locked"] > 0.5
        if not len(t):
            return []
        merge_s = merge_s if merge_s is not None else 2 * self.every_s
        spans: List[Tuple[float, float]] = []
        edges = np.diff(np.r_[0, (~lk).astype(int), 0])
        starts, ends = np.nonzero(edges == 1)[0], np.nonzero(edges == -1)[0]    # ends: first locked sample after
        for i0, i1 in zip(starts, ends):
            t0 = t[i0]
            t1 = t[i1] if i1 < len(t) else t[-1] + self.every_s
            if spans and t0 - spans[-1][1] <= merge_s:
                spans[-1] = (spans[-1][0], t1)
            else:
                spans.append((t0, t1))
        return spans
