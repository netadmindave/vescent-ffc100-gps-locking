"""Comb-lock cards and trends for the Overview page."""
from __future__ import annotations

import numpy as np
import pyqtgraph as pg
from PySide6.QtWidgets import QHBoxLayout, QWidget

from vescentcomb.gui import theme as T
from vescentcomb.gui import widgets as W
from vescentcomb.gui.cards import OverviewPanel, RoleCard


class FFCCard(RoleCard):
    ROLE, TITLE = "ffc", "FFC-100 comb"
    FIELDS = [("state", "State", "{}"), ("slow_servo_on", "Slow servo", "{}"),
              ("cav_temp", "Cavity temp (°C)", "{:.4f}"), ("cav_setpoint", "Setpoint (°C)", "{:.4f}"),
              ("cav_err", "Cavity error", "si:K:1e-3:3"), ("pzt_output", "PZT output", "si:V:1:4")]

    def transform(self, d):
        ml = d.get("mode_locked")
        if isinstance(d.get("cav_temp"), float) and isinstance(d.get("cav_setpoint"), float):
            d["cav_err"] = (d["cav_temp"] - d["cav_setpoint"]) * 1e3
        d["slow_servo_on"] = "ON" if d.get("slow_servo_on") else "off"
        return d, ("Mode-locked" if ml else "Not mode-locked"), ("ok" if ml else "bad")


class FPGACard(RoleCard):
    ROLE, TITLE = "fpga", "SLICE-FPGA-II"
    FIELDS = [("clock_source", "Clock", "{}"), ("ceo_ref", "f_ceo reference", "si:Hz:1e6:7"),
              ("ceo_phase_rad", "Integrated phase (rad)", "{:.2f}"), ("optical_locked", "Optical loop", "{}")]

    def transform(self, d):
        ceo = d.get("ceo_locked")
        ref = d.get("ceo_ref_hz")
        d["ceo_ref"] = abs(ref) / 1e6 if isinstance(ref, (int, float)) else None
        d["optical_locked"] = "locked" if d.get("optical_locked") else "open"
        d["clock_source"] = str(d.get("clock_source") or "—").upper()
        return d, ("f_ceo locked" if ceo else "f_ceo open"), ("ok" if ceo else "warn")


class OPL1Card(RoleCard):
    ROLE, TITLE = "opl1", "SLICE-OPL #1 · f_rep → GPS"
    FIELDS = [("target_beatnote", "Target beat", "si:Hz:1e6:9"), ("err_hz", "Beat error", "si:Hz:1:4"),
              ("error_v", "Error voltage", "si:V:1:4"), ("pll_out_v", "PLL out", "si:V:1:4"),
              ("reference", "Reference", "si:Hz:1e6:9"), ("hold", "Integrator hold", "{}")]

    def transform(self, d):
        servo = d.get("servo_on")
        b, t = d.get("beatnote"), d.get("target_beatnote")
        off = self.settings.get("ui.lock.counter_offset_hz", 31.0)
        if isinstance(b, float) and isinstance(t, float) and b > 1:
            d["err_hz"] = (t - off / 1e6 - b) * 1e6
        d["hold"] = "ON" if d.get("hold") else "off"
        return d, ("Servo on" if servo else "Servo off"), ("ok" if servo else "idle")


class CombTrends(OverviewPanel):
    """f_rep beat error with the lock window, cavity temperature against setpoint, and the PZT output."""

    def __init__(self, hub, settings, main=None):
        super().__init__(hub, settings, main, "Comb lock trends")
        row = QHBoxLayout()
        row.setSpacing(14)

        def column(title, plot):
            box = QWidget(); lv = W.vbox(margins=(0, 0, 0, 0)); box.setLayout(lv)
            lv.addWidget(W.label(title, "lbl"))
            plot.setMaximumHeight(240)
            lv.addWidget(plot)
            row.addWidget(box)

        self.p_beat = W.time_plot(W.plot(200, "Hz", "minutes"), 60, (-30, 30))     # ±30 Hz, last hour
        W.legend(self.p_beat)
        self.i_beat = W.Inset(self.p_beat, "{:+.1f}", "Hz")
        self.win = pg.LinearRegionItem(values=(-8, 8), orientation="horizontal", movable=False,
                                       brush=pg.mkBrush(24, 57, 46, 140), pen=pg.mkPen(T.OK))
        self.p_beat.addItem(self.win, ignoreBounds=True)
        self.c_beat = self.p_beat.plot(pen=W.pen(T.PLOT1), name="beat error (OPL #1)")
        self.p_beat.plot(pen=pg.mkPen(T.OK), name="lock window ±")         # legend entry for the band
        column("f_rep beat error vs GPS (Hz)", self.p_beat)

        self.p_cav = W.time_plot(W.plot(200, "°C", "minutes"))
        W.legend(self.p_cav)
        self.i_cav = W.Inset(self.p_cav, "{:.4f}", "°C")
        self.c_cav = self.p_cav.plot(pen=W.pen(T.PLOT2, 1.6), name="cavity temperature")
        self.c_set = self.p_cav.plot(pen=W.pen(T.MUTED, 1.2, True), name="setpoint")
        column("Cavity temperature (°C)", self.p_cav)

        self.p_pzt = W.time_plot(W.plot(200, "V", "minutes"))
        W.legend(self.p_pzt)
        self.i_pzt = W.Inset(self.p_pzt, "{:.3f}", "V")
        self.c_pzt = self.p_pzt.plot(pen=W.pen(T.PLOT3 if hasattr(T, "PLOT3") else T.PLOT1, 1.6), name="PZT output")
        column("FFC-100 PZT output (V)", self.p_pzt)
        self.add(row)
        # one history per instrument: they poll at different moments, and a shared one would leave every other
        # point empty (the beat-error line then had no two neighbours to draw between)
        self.h_ffc, self.h_opl = W.History(), W.History()
        from .counter_offset import CounterOffsetLearner
        self.learner = CounterOffsetLearner(settings)

    @staticmethod
    def _xy(hist, key):
        t, y = hist.series(key)
        ok = np.isfinite(y)
        return t[ok], y[ok]

    def _draw_ffc(self):
        self.c_cav.setData(*self._xy(self.h_ffc, "cav"))
        self.c_set.setData(*self._xy(self.h_ffc, "set"))
        self.c_pzt.setData(*self._xy(self.h_ffc, "pzt"))
        self.i_cav.show_from(self.h_ffc, "cav")
        self.i_pzt.show_from(self.h_ffc, "pzt")
        W.fit_time(self.p_cav)
        W.fit_time(self.p_pzt)

    def _draw_opl(self):
        self.c_beat.setData(*self._xy(self.h_opl, "err"))
        off = self.learner.offset_hz
        note = (f"counter offset {off:+.2f} Hz (learned while locked)" if off is not None else
                f"counter offset {self.settings.get('ui.lock.counter_offset_hz', 31.0):+.1f} Hz (not learned yet)")
        self.i_beat.show_from(self.h_opl, "err", note)
        W.fit_time(self.p_beat)

    def showEvent(self, ev):
        super().showEvent(ev)
        self._draw_ffc()
        self._draw_opl()

    def on_poll(self, role, d):
        # data is always recorded; plots are only redrawn while on screen (saves most of the drawing work)
        if role == "ffc":
            self.h_ffc.add(cav=d.get("cav_temp"), set=d.get("cav_setpoint"), pzt=d.get("pzt_output"))
            if self.isVisible():
                self._draw_ffc()
        elif role == "opl1":
            self.learner.update(d)                       # learns the counter offset while OPL #1 is locked
            self.h_opl.add(err=self.learner.error_hz(d))
            if self.isVisible():
                self._draw_opl()
            w = self.settings.get("ui.lock.window_hz", 8.0)
            self.win.setRegion((-w, w))


class OPL2Card(RoleCard):
    ROLE, TITLE, OPEN_PAGE = "opl2", "SLICE-OPL #2 · laser → comb", "vescentcomb"
    FIELDS = [("servo_on", "Servo", "{}"), ("beatnote", "Counter", "si:Hz:1e6:9"),
              ("target_beatnote", "Target", "si:Hz:1e6:7"), ("pll_out_v", "PLL out", "si:V:1:4")]

    def transform(self, d):
        b = d.get("beatnote")
        has = isinstance(b, float) and b > 1
        servo = d.get("servo_on")
        d["servo_on"] = "ON" if servo else "off"
        if not has:
            d["beatnote"] = "no beat"
        err, rng = d.get("error_v"), d.get("lock_range")
        locked = bool(servo) and isinstance(err, float) and isinstance(rng, float) and abs(err) < rng
        text = "locked" if locked else ("servo off" if not servo else "not locked")
        return d, text, ("ok" if locked else "warn")


class LaserCard(RoleCard):
    ROLE, TITLE = "laser", "Tunable laser"
    FIELDS = [("wavelength_nm", "Wavelength", "{:.3f} nm"), ("frequency_thz", "Frequency", "si:Hz:1e12:8"),
              ("power_disp", "Power", "{}"), ("output_on", "Output", "{}")]

    def transform(self, d):
        on = d.get("output_on")
        if isinstance(d.get("power_w"), float):
            from vescentcomb.core.units import eng, w_to_dbm
            d["power_disp"] = f"{eng(d['power_w'], 'W', 4)} · {w_to_dbm(d['power_w']):.2f} dBm" if d["power_w"] > 0 \
                else "0 W"
        elif isinstance(d.get("power"), float):
            d["power_disp"] = f"{d['power']:.2f} dBm"
        d["output_on"] = "ON" if on else "off"
        return d, ("Output on" if on else "Output off"), ("warn" if on else "idle")
