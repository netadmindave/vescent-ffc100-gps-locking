"""Laser stability — the laser locked to the comb (OPL #2), at a glance and over the last hour.

* State of the lock: OPL #2 locked / unlocked (|error| vs lock range), lock point (group), PLL output, hops,
  the OPL #2 lock watchdog, the laser's wavelength and power.
* Two plots from the OPL #2 on one time axis, always the last hour: the laser drift (group + AOM position, per
  segment) and the lock-point jumps with the unlocked time shaded.
* **Clear data** marks a start (or a change): the plots start again from that moment. The daily CSV files in the
  data folder keep everything; a note typed next to the button goes into the log and into ``stability_marks.csv``.
"""
from __future__ import annotations

import csv
import os
import time

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QLineEdit

from vescentcomb.core.units import eng
from vescentcomb.gui import theme as T
from vescentcomb.gui import widgets as W
from vescentcomb.gui.page_base import Page
from vescentcomb.gui.plots import BenchPlot

from ..opl_hop import gname

WINDOW_S = 3600.0                    # the plots show the last hour
SEG_COLORS = ("#5A8CFF", "#62E3AE", "#F4D23C", "#E35FD0", "#3FD5E8", "#FFC266", "#FF8F94", "#B3BCC7")


class StabilityPage(Page):
    TITLE = "Laser stability"

    def __init__(self, hub, settings, main=None):
        super().__init__(hub, settings, main)
        self.pill_lock = W.Pill("—")
        self.pill_wd = W.Pill("watchdog —")
        self.e_note = QLineEdit()
        self.e_note.setPlaceholderText("note for the mark (optional), e.g. 'new fiber', 'AOM retuned'")
        self.e_note.setMinimumWidth(320)
        self.header("Laser stability", "laser → comb lock (OPL #2): drift and lock-point jumps, last hour",
                    [self.pill_lock, self.pill_wd],
                    [self.e_note,
                     W.button("Clear data", "danger", self.clear_data,
                              tip="Start the plots again from now (a mark: start of a run or a change). "
                                  "The CSV files keep everything.")])

        # ---- state readouts (compact, one block) -------------------------------------------------------------
        self.r = {}
        names = [("lock", "OPL #2 lock"), ("group", "Lock point"), ("pll", "PLL out / rails"),
                 ("hops", "Hops · lost"), ("laser", "Laser"), ("drift", "Drift now"), ("drange", "Drift range"),
                 ("jumps", "Jumps"), ("unl", "Unlocked")]
        for k, lab in names:
            self.r[k] = W.Readout(lab)
        p = W.Panel("Now · and over the last hour")
        p.add(W.grid([self.r[k] for k, _ in names], 5, 6))
        self.v.addWidget(p)

        # ---- plots (OPL #2 only) ------------------------------------------------------------------------------------
        p = W.Panel("Laser drift · lock-point jumps · last hour")
        self.p_drift = self._time_plot("drift (MHz)", "laser drift", 260, labels=False)
        self.p_drift.addLegend(offset=(-10, 6))
        self.p_group = self._time_plot("group (MHz)", "lock point jumps", 170)
        self.p_group.addLegend(offset=(-10, 6))
        self.p_group.setXLink(self.p_drift)
        self.c_group = self.p_group.plot([], [], pen=pg.mkPen(T.BLUE, width=1.6), name="group (MHz)")
        self.c_unl = pg.PlotDataItem([], [], pen=None, fillLevel=0, brush=pg.mkBrush(255, 95, 100, 70),
                                     name="unlocked")
        self.p_group.addItem(self.c_unl)
        p.add(self.p_drift)
        p.add(self.p_group)
        self.v.addWidget(p)
        self.v.addWidget(W.label(
            "Drift = group + k × (PLL out − PLL out when the segment locked), while locked and not mid-hop; a new "
            "segment (long unlock, relock, Clear data, app restart) starts at 0. Jumps: the lock point (group) as "
            "steps, unlocked time shaded. Both from the OPL #2, sharing the time axis (zoom one, both follow). One "
            "sample per second; the plots keep the last hour, opl2_drift_<date>.csv in the data folder keeps it all.",
            "hint", wrap=True))
        self.v.addStretch(1)
        self._drift_items = {}

        from vescentcomb.settings import default_data_dir
        self.folder = settings.get("ui.data_dir") or str(default_data_dir())
        self._draw_timer = QTimer(self)
        self._draw_timer.timeout.connect(self.draw)
        self._draw_timer.start(3000)
        self._laser = {}

    # ---- helpers --------------------------------------------------------------------------------------------------
    def opl2(self):
        return (getattr(self.main, "pages", {}) or {}).get("opl2") if self.main else None

    @staticmethod
    def _time_plot(ylabel, name, height, labels=True):
        pl = BenchPlot(height, ylabel=ylabel, title=name)
        ax = pg.DateAxisItem(orientation="bottom")
        ax.setPen(pg.mkPen(T.LINE))
        ax.setTextPen(pg.mkPen(T.MUTED))
        pl.getPlotItem().setAxisItems({"bottom": ax})
        if not labels:                                   # same time axis as the plot below: no repeated labels
            ax.setStyle(showValues=False)
            ax.setHeight(6)
        pl.getPlotItem().getAxis("left").setWidth(62)    # the plots line up
        pl.getPlotItem().setClipToView(True)
        pl.setMinimumHeight(height)
        pl.setMaximumHeight(height + 40)
        return pl

    def t_min(self) -> float:
        return max(time.time() - WINDOW_S, float(self.settings.get("ui.stability.cleared_at") or 0.0))

    # ---- Clear data --------------------------------------------------------------------------------------------
    def clear_data(self):
        now = time.time()
        note = self.e_note.text().strip()
        self.settings.set("ui.stability.cleared_at", now)
        o = self.opl2()
        if o is not None:
            o.drift.clear(now)
        self.hub.emit_log("STABILITY", "data cleared — mark" + (f": {note}" if note else ""))
        try:
            os.makedirs(self.folder, exist_ok=True)
            path = os.path.join(self.folder, "stability_marks.csv")
            new = not os.path.exists(path)
            with open(path, "a", newline="", encoding="utf-8") as fh:
                w = csv.writer(fh)
                if new:
                    w.writerow(["timestamp", "t_unix", "note"])
                w.writerow([time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now)), f"{now:.1f}", note])
        except OSError:
            pass
        self.e_note.clear()
        self.draw(force=True)

    # ---- polls ------------------------------------------------------------------------------------------------
    def on_poll(self, role, d):
        if role == "laser":
            self._laser = d

    def on_role_lost(self, role, why):
        if role == "laser":                      # wavelength / power unknown now, not the last values
            self._laser = {}
        if role in ("laser", "opl2"):
            self.draw(force=True)

    # ---- drawing ---------------------------------------------------------------------------------------------------
    def draw(self, force: bool = False):
        if not (force or self.isVisible()):
            return
        o = self.opl2()
        self._draw_state(o)
        if o is not None:
            self._draw_drift(o, self.t_min())

    def _draw_state(self, o):
        d = self.hub.last("opl2") or {}
        err, rng = d.get("error_v"), d.get("lock_range")
        if not d:
            self.pill_lock.set("OPL #2 not connected", "idle")
            self.r["lock"].set("—")
        elif not d.get("servo_on"):
            self.pill_lock.set("servo off", "idle")
            self.r["lock"].set("servo off")
        elif isinstance(err, (int, float)) and isinstance(rng, (int, float)):
            ok = abs(err) < rng
            self.pill_lock.set("locked" if ok else "UNLOCKED", "ok" if ok else "bad")
            self.r["lock"].set(f"{'locked' if ok else 'unlocked'} · |err| {abs(err):.3f} / {rng:.3f} V")
        if o is not None:
            h = o.hop
            self.r["group"].set(f"{gname(h.seg, h.group)} MHz · {h.phase}")
            lo, hi = h.rails(d.get("pll_min"), d.get("pll_max"))
            out = d.get("pll_out_v")
            self.r["pll"].set(f"{out:.2f} V in {lo:.2f} … {hi:.2f}" if isinstance(out, float) else "—")
            self.r["hops"].set(f"{h.n['hop']} · {h.n['lost']}")
            w = o.wd
            self.pill_wd.set(f"watchdog {w.state}", {"locked": "ok", "off": "idle", "servo off": "idle",
                                                      "hopping": "warn", "relocking": "warn"}.get(w.state, "bad"))
        wl, pw = self._laser.get("wavelength_nm"), self._laser.get("power_w")
        self.r["laser"].set((f"{wl:.1f} nm" if isinstance(wl, (int, float)) else "—")
                            + (f" · {eng(pw, 'W', 3)}" if isinstance(pw, (int, float)) else "")
                            + (" · output on" if self._laser.get("output_on") else
                               (" · output off" if self._laser else "")))

    def _draw_drift(self, o, t_min):
        series = [(s, t[t >= t_min], y[t >= t_min]) for s, t, y in o.drift.drift_series()]
        series = [x for x in series if len(x[1])]
        seen = set()
        for s, t, y in series[-len(SEG_COLORS):]:
            it = self._drift_items.get(s)
            if it is None:
                it = self.p_drift.plot([], [], pen=pg.mkPen(SEG_COLORS[(s - 1) % len(SEG_COLORS)], width=1.2),
                                       name=f"segment {s}", connect="finite")
                self._drift_items[s] = it
            it.setData(t, y, connect="finite")
            seen.add(s)
        self._drop(self.p_drift, self._drift_items, seen)
        ys = np.concatenate([y[np.isfinite(y)] for _, _, y in series]) if series else np.array([])
        cur = series[-1][2] if series else np.array([])
        cur = cur[np.isfinite(cur)]
        self.r["drift"].set(f"{cur[-1]:+.1f} MHz" if len(cur) else "—")
        self.r["drange"].set(f"{np.ptp(ys):.1f} MHz" if len(ys) else "—")
        x, g = o.drift.group_steps()
        m = x >= t_min
        if len(x) and not m.all() and m.any():
            m[max(int(np.argmax(m)) - 1, 0)] = True
        self.c_group.setData(x[m], g[m])
        a = o.drift.arrays()
        jumps = 0
        if len(a["t"]):
            w = a["t"] >= t_min
            jumps = int(np.sum((np.diff(a["group"][w]) != 0) & (np.diff(a["seg"][w]) == 0)))
        self.r["jumps"].set(str(jumps))
        spans = [(max(t0, t_min), t1) for t0, t1 in o.drift.unlocked_spans() if t1 >= t_min]
        gm = g[m] if len(x) else np.array([0.0])
        hop = o.hop.p.hop_mhz
        lo, hi = (float(gm.min()) - hop / 2, float(gm.max()) + hop / 2) if len(gm) else (-hop / 2, hop / 2)
        if spans:
            self.c_unl.setData(np.repeat(np.array(spans).ravel(), 2), np.tile([lo, hi, hi, lo], len(spans)))
        else:
            self.c_unl.setData([], [])
        self.c_unl.setFillLevel(lo)
        total = sum(t1 - t0 for t0, t1 in spans)
        self.r["unl"].set(f"{total / 60:.1f} min · {len(spans)}×" if spans else "0")

    @staticmethod
    def _drop(plot, items, keep):
        for k in [k for k in items if k not in keep]:
            it = items.pop(k)
            plot.removeItem(it)
            leg = plot.getPlotItem().legend
            if leg is not None:
                leg.removeItem(it)
