"""Cards for the Overview page (comb and laser side)."""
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


class CounterOffset(OverviewPanel):
    """No plot: keeps learning the OPL #1 counter offset while it is locked (used by the lock sequence, the
    watchdog and the top-bar pill). The comb lock trend plots that used to be here were removed."""

    def __init__(self, hub, settings, main=None):
        super().__init__(hub, settings, main, "")
        from .counter_offset import CounterOffsetLearner
        self.learner = CounterOffsetLearner(settings)
        self.setVisible(False)
        self.setFixedHeight(0)

    def setVisible(self, visible):                     # never shown
        super().setVisible(False)

    def on_poll(self, role, d):
        if role == "opl1":
            self.learner.update(d)


class OPL2Card(RoleCard):
    ROLE, TITLE, OPEN_PAGE = "opl2", "SLICE-OPL #2 · laser → comb", "opl2"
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
