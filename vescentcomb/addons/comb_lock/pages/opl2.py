"""SLICE-OPL #2 — the laser locked to the comb through the Brimrose AOM.

The same page as OPL #1 (every OPL feature), plus:

* **Invert hops** (from the bench notebook): while locked, when the PLL output comes within the margin of a rail,
  toggle PLL Invert so the loop catches the next lock point 50 MHz away; retry, mark lost, track the group.
* **Lock (find polarity)**: servo on; if the PLL output stays railed 2 s, invert and try again (the beat can be
  above or below the comb tooth).
* **Plots**: laser drift over the last 24 h (group + AOM position, per segment) and the lock-point jumps with
  the unlocked spans — the analysis plots of the notebook, live.
* **Beat monitor · HP 8563E** (optional, off by default): the analyzer as a monitor of the beat — live spectrum,
  FWHM and the linewidth procedure. It never decides anything about the lock.
"""
from __future__ import annotations

import csv
import os
import time

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtWidgets import QCheckBox, QComboBox, QTableWidgetItem, QVBoxLayout, QWidget

from vescentcomb.gui import theme as T
from vescentcomb.gui import widgets as W
from vescentcomb.gui.plots import BenchPlot

from ..opl2_drift import DriftHistory
from ..opl_hop import HopController, HopParams, gname
from .opl import OPLPage

KEY = "ui.opl2.hop"


class _HopBridge(QObject):
    done = Signal(str)


class OPL2Page(OPLPage):
    ROLE = "opl2"
    TITLE_TEXT = "SLICE-OPL #2 · laser → comb (Brimrose AOM)"
    LOCK_HINT = ("OPL #2 drives the Brimrose AOM: the PLL output range (PLLMIN … PLLMAX) is the AOM's tuning range. "
                 "Invert hops (tab) keep the lock when the laser drifts further than the AOM can follow.")

    def __init__(self, hub, settings, main=None, role: str = None):
        self.hop = HopController(self._params_from(settings), on_event=self._on_hop_event)
        self.hbr = _HopBridge()
        self._relocks = []
        self._lost_since = None
        self._relocking = False
        self.drift = DriftHistory(self._data_folder(settings))
        super().__init__(hub, settings, main, role)
        self.hbr.done.connect(self._relock_done)
        self._plot_timer = QTimer(self)
        self._plot_timer.timeout.connect(self._draw_plots)
        self._plot_timer.start(5000)

    @staticmethod
    def _data_folder(settings) -> str:
        from vescentcomb.settings import default_data_dir
        return settings.get("ui.data_dir") or str(default_data_dir())

    def on_app_close(self):
        self.drift.flush()

    # ---- tabs ------------------------------------------------------------------------------------------------
    def extra_tabs(self):
        return [(self._hop_tab(), "Invert hops"), (self._plots_tab(), "Plots"),
                (self._beat_tab(), "Beat monitor · HP 8563E")]

    @staticmethod
    def _params_from(settings) -> HopParams:
        p = HopParams()
        for k, v in vars(p).items():
            got = settings.get(f"{KEY}.{k}")
            if got is not None:
                setattr(p, k, type(v)(got))
        return p

    def _hop_tab(self):
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 10, 0, 0)
        v.setSpacing(14)
        self.pill_hop = W.Pill("—")
        p = W.Panel("Invert hops · keep the lock through drift wider than the AOM", self.pill_hop)
        self.ck_hop = W.bind(self.settings, f"{KEY}.auto_hop", QCheckBox(
            "Auto invert near the rails (only while the servo is on and the beat is locked)"), True)
        self.b_lock = W.button("Lock (find polarity)", "primary", self.lock_laser,
                               tip="Servo on; if the PLL output stays railed 2 s, invert and try again")
        p.add(W.hbox(self.ck_hop, None, self.b_lock))
        self.r_phase = W.Readout("State", big=True)
        self.r_group = W.Readout("Lock point (group)", big=True)
        self.r_pll = W.Readout("PLL out / rails")
        self.r_counts = W.Readout("Hops · inverts · lost")
        p.add(W.hbox(self.r_phase, self.r_group, self.r_pll, self.r_counts, None))
        d = HopParams()
        f = {}

        def num(k, lo, hi, dec, step, unit):
            f[k] = W.bind(self.settings, f"{KEY}.{k}", W.dspin(getattr(d, k), lo, hi, dec, step, unit), getattr(d, k))
            return f[k]

        self.ck_pll_lim = W.bind(self.settings, f"{KEY}.use_pll_limits",
                                 QCheckBox("Rails = PLLMIN / PLLMAX (else the effective rails)"), d.use_pll_limits)
        p.add(W.grid([W.field("Effective lower rail", num("rail_lo_v", -12, 12, 2, 0.05, "V")),
                      W.field("Effective upper rail", num("rail_hi_v", -12, 12, 2, 0.05, "V")),
                      W.field("Invert within", num("hop_margin_v", 0.05, 5, 2, 0.05, "V")),
                      W.field("AOM range across the rails", num("aom_range_mhz", 1, 1000, 1, 5, "MHz")),
                      W.field("Lock-point spacing", num("hop_mhz", 1, 1000, 1, 5, "MHz")),
                      W.field("Relock timeout", num("relock_timeout_s", 0.5, 60, 1, 0.5, "s")),
                      W.field("Ignore after invert", num("hop_blank_s", 0, 10, 2, 0.1, "s")),
                      W.field("Held after", num("try_reset_s", 0.5, 120, 1, 0.5, "s")),
                      W.field("No new hop for", num("hop_cooldown_s", 0, 120, 1, 0.5, "s")),
                      W.field("New segment after unlock of", num("new_segment_after_s", 1, 3600, 0, 5, "s"))], 5))
        self.e_tries = W.bind(self.settings, f"{KEY}.max_invert_tries", W.ispin(d.max_invert_tries, 1, 50),
                              d.max_invert_tries)
        self.e_confirm = W.bind(self.settings, f"{KEY}.relock_confirm", W.ispin(d.relock_confirm, 1, 20),
                                d.relock_confirm)
        self.ck_relock_lost = W.bind(self.settings, f"{KEY}.relock_when_lost", QCheckBox(
            "When lost: servo off 5 s and lock again (find polarity)"), False)
        self.e_lost_wait = W.bind(self.settings, f"{KEY}.lost_wait_s", W.dspin(30, 5, 3600, 0, 5, "s"), 30.0)
        self.e_relock_max = W.bind(self.settings, f"{KEY}.relock_max_per_hour", W.ispin(6, 1, 60), 6)
        p.add(W.hbox(self.ck_pll_lim, W.field("Inverts per attempt", self.e_tries),
                     W.field("Locked samples to confirm", self.e_confirm), None))
        p.add(W.hbox(self.ck_relock_lost, W.field("after lost for", self.e_lost_wait),
                     W.field("at most per hour", self.e_relock_max), None))
        p.add(W.label("Locked = |error| < the OPL's lock range. Only PLLINVT is written by the hops. Group names are "
                      "distances from the start in lock points (0, −50, +50 … MHz); a long unlock starts a new "
                      "segment (S2 …) because the drift during the gap is unknown. Events are also written to "
                      "opl2_hops_<date>.csv in the data folder.", "hint", wrap=True))
        for e in list(f.values()) + [self.e_tries, self.e_confirm]:
            e.valueChanged.connect(lambda *_: self._apply_params())
        for c in (self.ck_hop, self.ck_pll_lim):
            c.toggled.connect(lambda *_: self._apply_params())
        v.addWidget(p)
        p = W.Panel("Hop events")
        self.t_ev = W.table(["Time", "Event", "Group", "Detail"], 0)
        self.t_ev.setMinimumHeight(240)
        p.add(self.t_ev)
        v.addWidget(p)
        v.addStretch(1)
        return w

    def _apply_params(self):
        p = self.hop.p
        p.auto_hop, p.use_pll_limits = self.ck_hop.isChecked(), self.ck_pll_lim.isChecked()
        p.max_invert_tries, p.relock_confirm = self.e_tries.value(), self.e_confirm.value()
        for k in ("rail_lo_v", "rail_hi_v", "hop_margin_v", "aom_range_mhz", "hop_mhz", "relock_timeout_s",
                  "hop_blank_s", "try_reset_s", "hop_cooldown_s", "new_segment_after_s"):
            v = self.settings.get(f"{KEY}.{k}")
            if v is not None:
                setattr(p, k, float(v))

    # ---- plots: laser drift and lock-point jumps ---------------------------------------------------------------
    SPANS_H = (("last 1 h", 1), ("last 6 h", 6), ("last 24 h", 24))

    def _plots_tab(self):
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 10, 0, 0)
        v.setSpacing(14)
        self.c_span = QComboBox()
        for text, h in self.SPANS_H:
            self.c_span.addItem(text, h)
        i = self.c_span.findData(int(self.settings.get("ui.opl2.plot_span_h") or 24))
        self.c_span.setCurrentIndex(i if i >= 0 else 2)
        self.c_span.currentIndexChanged.connect(lambda *_: (
            self.settings.set("ui.opl2.plot_span_h", self.c_span.currentData()), self._draw_plots(force=True)))
        self.r_drift = W.Readout("Drift now (from segment start)")
        self.r_drift_pp = W.Readout("Drift range in view")
        self.r_jumps = W.Readout("Jumps in view")
        self.r_unl = W.Readout("Unlocked in view")
        p = W.Panel("Laser drift · from the OPL #2 lock (group + AOM position)")
        p.add(W.hbox(W.field("Show", self.c_span), self.r_drift, self.r_drift_pp, self.r_jumps, self.r_unl, None))
        self.p_drift = self._time_plot("laser offset from start (MHz)", "OPL2 laser drift", 300)
        self.p_drift.addLegend(offset=(-10, 10))
        p.add(self.p_drift)
        p.add(W.label("Drift = group + k × (PLL out − PLL out when the segment locked), k = 50 MHz / ΔV50 (measured "
                      "after two good hops, else AOM range / rail span), while locked and not mid-hop. A new segment "
                      "(long unlock, Lock / relock button, app restart) starts again at 0: the drift during the gap "
                      "is unknown. One sample per second, kept 24 h and written to opl2_drift_<date>.csv in the data "
                      "folder.", "hint", wrap=True))
        v.addWidget(p)
        p = W.Panel("Lock-point jumps (group) · shaded = unlocked")
        self.p_group = self._time_plot("group (MHz)", "OPL2 lock point jumps", 190)
        self.p_group.addLegend(offset=(-10, 10))
        self.p_group.setXLink(self.p_drift)
        self.c_group = self.p_group.plot([], [], pen=pg.mkPen(T.BLUE, width=1.6), name="group (MHz)")
        self.c_unl = pg.PlotDataItem([], [], pen=None, fillLevel=0, brush=pg.mkBrush(255, 95, 100, 70),
                                     name="unlocked")
        self.p_group.addItem(self.c_unl)
        p.add(self.p_group)
        v.addWidget(p)
        v.addStretch(1)
        self._drift_items = {}
        self._plots_tab_w = w
        return w

    def _time_plot(self, ylabel, name, height):
        pl = BenchPlot(height, ylabel=ylabel, title=name)
        ax = pg.DateAxisItem(orientation="bottom")
        ax.setPen(pg.mkPen(T.LINE))
        ax.setTextPen(pg.mkPen(T.MUTED))
        pl.getPlotItem().setAxisItems({"bottom": ax})
        pl.getPlotItem().setClipToView(True)
        return pl

    SEG_COLORS = ("#5A8CFF", "#62E3AE", "#F4D23C", "#E35FD0", "#3FD5E8", "#FFC266", "#FF8F94", "#B3BCC7")

    def _draw_plots(self, force: bool = False):
        if not hasattr(self, "p_drift") or not (force or self._plots_tab_w.isVisible()):
            return
        now = time.time()
        t_min = now - 3600 * float(self.c_span.currentData() or 24)
        series = [(s, t[t >= t_min], y[t >= t_min]) for s, t, y in self.drift.drift_series()]
        series = [x for x in series if len(x[1])]
        seen = set()
        for i, (s, t, y) in enumerate(series[-len(self.SEG_COLORS):]):
            it = self._drift_items.get(s)
            if it is None:
                col = self.SEG_COLORS[(s - 1) % len(self.SEG_COLORS)]
                it = self.p_drift.plot([], [], pen=pg.mkPen(col, width=1.2), name=f"segment {s}",
                                       connect="finite")
                it.setDownsampling(auto=True, method="peak")
                self._drift_items[s] = it
            it.setData(t, y, connect="finite")
            seen.add(s)
        for s in [k for k in self._drift_items if k not in seen]:
            it = self._drift_items.pop(s)
            self.p_drift.removeItem(it)
            leg = self.p_drift.getPlotItem().legend
            if leg is not None:
                leg.removeItem(it)
        ys = np.concatenate([y[np.isfinite(y)] for _, _, y in series]) if series else np.array([])
        cur = series[-1][2] if series else np.array([])
        cur = cur[np.isfinite(cur)]
        self.r_drift.set(f"{cur[-1]:+.1f} MHz" if len(cur) else "—")
        self.r_drift_pp.set(f"{np.ptp(ys):.1f} MHz" if len(ys) else "—")
        # jumps
        x, g = self.drift.group_steps()
        m = x >= t_min
        if len(x) and not m.all() and m.any():               # keep the step that was in force at the window start
            i0 = max(int(np.argmax(m)) - 1, 0)
            m[i0] = True
        self.c_group.setData(x[m], g[m])
        a = self.drift.arrays()
        jumps = 0
        if len(a["t"]):
            w = a["t"] >= t_min
            gw, sw = a["group"][w], a["seg"][w]
            jumps = int(np.sum((np.diff(gw) != 0) & (np.diff(sw) == 0)))
        self.r_jumps.set(str(jumps))
        spans = [(max(t0, t_min), t1) for t0, t1 in self.drift.unlocked_spans() if t1 >= t_min]
        gm = g[m] if len(x) else np.array([0.0])
        hop = self.hop.p.hop_mhz
        lo, hi = (float(gm.min()) - hop / 2, float(gm.max()) + hop / 2) if len(gm) else (-hop / 2, hop / 2)
        if spans:
            xs = np.repeat(np.array(spans).ravel(), 2)
            ys_ = np.tile([lo, hi, hi, lo], len(spans))
            self.c_unl.setData(xs, ys_)
        else:
            self.c_unl.setData([], [])
        self.c_unl.setFillLevel(lo)
        total = sum(t1 - t0 for t0, t1 in spans)
        self.r_unl.set(f"{total / 60:.1f} min · {len(spans)}×" if spans else "0")

    def _beat_tab(self):
        from .beat_monitor import BeatMonitor
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 10, 0, 0)
        self.ck_sa = W.bind(self.settings, "ui.sa.enabled", QCheckBox(
            "Use the HP 8563E as a beat monitor (connect it as 'Spectrum analyzer' in Devices…)"), False)
        v.addWidget(self.ck_sa)
        v.addWidget(W.label("A monitor only: it shows the beat (spectrum, FWHM, linewidth) and never changes the "
                            "lock.", "hint", wrap=True))
        self.mon = BeatMonitor(self.hub, self.settings, self, title="Beat monitor · HP 8563E")
        self.mon.setEnabled(self.ck_sa.isChecked())
        self.ck_sa.toggled.connect(self.mon.setEnabled)
        v.addWidget(self.mon)
        v.addStretch(1)
        return w

    # ---- polls → hops ----------------------------------------------------------------------------------------
    def on_poll(self, role, d):
        super().on_poll(role, d)
        if role != self.ROLE:
            return
        if self._relocking:
            return
        for kind, val in self.hop.update(d):
            if kind == "invert":
                self.hub.call(self.ROLE, lambda dev, v=val: dev.set_pll_invert(v),
                              on_error=lambda e: self.hub.emit_log("OPL2", f"invert failed: {e}"))
        self.drift.add(self.hop, d)
        self._show_hop(d)
        self._lost_relock(d)

    def _show_hop(self, d):
        h = self.hop
        kind = {"locked": "ok", "hopping": "warn", "unlocked": "warn", "lost": "bad"}.get(h.phase, "idle")
        self.pill_hop.set(f"{h.phase} · {gname(h.seg, h.group)}" + ("" if h.p.auto_hop else " · hops off"), kind)
        self.r_phase.set(h.phase)
        self.r_group.set(f"{gname(h.seg, h.group)} MHz")
        lo, hi = h.rails(d.get("pll_min"), d.get("pll_max"))
        out = d.get("pll_out_v")
        self.r_pll.set(f"{out:.2f} V in {lo:.2f} … {hi:.2f}" if isinstance(out, float) else "—")
        self.r_counts.set(f"{h.n['hop']} · {h.n['inverts']} · {h.n['lost']}")

    def _on_hop_event(self, e):
        self.hub.emit_log("OPL2", e.text)
        if hasattr(self, "t_ev"):
            t = self.t_ev
            t.insertRow(0)
            for c, txt in enumerate((time.strftime("%H:%M:%S", time.localtime(e.t)), e.kind,
                                     gname(e.segment, e.group), e.text)):
                t.setItem(0, c, QTableWidgetItem(txt))
            while t.rowCount() > 300:
                t.removeRow(t.rowCount() - 1)
        try:
            from vescentcomb.settings import default_data_dir
            folder = self.settings.get("ui.data_dir") or str(default_data_dir())
            os.makedirs(folder, exist_ok=True)
            path = os.path.join(folder, time.strftime("opl2_hops_%Y%m%d.csv"))
            row = e.row()
            new = not os.path.exists(path)
            with open(path, "a", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, fieldnames=["timestamp", "event", "segment", "group_mhz", "text"],
                                   extrasaction="ignore")
                if new:
                    w.writeheader()
                w.writerow(row)
        except OSError:
            pass

    # ---- lock / relock ---------------------------------------------------------------------------------------
    def lock_laser(self):
        """Servo on; invert if the PLL output rails for 2 s (beat on the other side of the tooth)."""
        if not self.hub.has(self.ROLE) or self._relocking:
            return
        from ..rail_relock import engage
        self._run_lock(lambda dev, log: engage(dev, log), "lock")

    def _run_lock(self, fn, what):
        self._relocking = True
        self.b_lock.setEnabled(False)
        self.pill_hop.set(f"{what}…", "warn")
        log = lambda m: self.hub.emit_log("OPL2", m)

        def work(dev):
            ok = fn(dev, log)
            return "locked (off the rails)" if ok else "still railed with both polarities"
        self.hub.call(self.ROLE, work, lambda r: self.hbr.done.emit(f"{what}: {r}"),
                      on_error=lambda e: self.hbr.done.emit(f"{what} failed: {e}"))

    def _relock_done(self, msg):
        self._relocking = False
        self.b_lock.setEnabled(True)
        self.hop.reset(None)                       # its idea of Invert / the lock point is stale now
        self.drift.new_segment()
        self.hub.emit_log("OPL2", msg)

    def _lost_relock(self, d):
        if self.hop.phase != "lost" or not d.get("servo_on"):
            self._lost_since = None
            return
        now = time.time()
        self._lost_since = self._lost_since or now
        if not self.ck_relock_lost.isChecked() or now - self._lost_since < self.e_lost_wait.value():
            return
        self._relocks = [t for t in self._relocks if now - t < 3600]
        if len(self._relocks) >= self.e_relock_max.value():
            return
        self._relocks.append(now)
        self._lost_since = None
        from ..rail_relock import relock
        self._run_lock(lambda dev, log: relock(dev, log), "relock after lost")
