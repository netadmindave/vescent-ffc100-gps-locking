"""SLICE-OPL #2 — the laser locked to the comb through the Brimrose AOM.

The same page as OPL #1 (every OPL feature), plus:

* **Invert hops** (from the bench notebook): while locked, when the PLL output comes within the margin of a rail,
  toggle PLL Invert so the loop catches the next lock point 50 MHz away; retry, mark lost, track the group.
* **Lock (find polarity)**: servo on; if the PLL output stays railed 2 s, invert and try again (the beat can be
  above or below the comb tooth).
* **Lock watchdog**: every 0.5 s, locked = servo on and |error| < the lock range. Out of range longer than a few
  seconds (and not in the middle of a hop) → servo off 5 s and lock again, at most N times per hour.

The drift / jumps plots are on the **Laser stability** page; the drift history and the
hop controller live here, because every OPL #2 poll feeds them.
"""
from __future__ import annotations

import csv
import os
import time

import numpy as np
from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtWidgets import QCheckBox, QTableWidgetItem, QVBoxLayout, QWidget

from vescentcomb.gui import widgets as W

from ..laser_stability import Opl2Watchdog, WatchdogParams
from ..opl2_drift import DriftHistory
from ..opl_hop import HopController, HopParams, gname
from .opl import OPLPage

KEY = "ui.opl2.hop"
WD = "ui.opl2.wd"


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
        self._relocking = False
        self._last_d, self._t_last_d = None, None
        if settings.get(f"{WD}.enabled") is None and settings.get(f"{KEY}.relock_when_lost"):
            settings.set(f"{WD}.enabled", True)         # the old "when lost: relock" option → the watchdog
        self.wd = Opl2Watchdog(self._wd_params(settings))
        self.drift = DriftHistory(self._data_folder(settings), keep_s=3600.0,      # the plots show the last hour
                                  since=float(settings.get("ui.stability.cleared_at") or 0.0))
        super().__init__(hub, settings, main, role)
        self.hbr.done.connect(self._relock_done)
        self._wd_timer = QTimer(self)
        self._wd_timer.timeout.connect(self._wd_check)
        self._wd_timer.start(int(self.wd.p.check_s * 1000))

    @staticmethod
    def _data_folder(settings) -> str:
        from vescentcomb.settings import default_data_dir
        return settings.get("ui.data_dir") or str(default_data_dir())

    def on_app_close(self):
        self.drift.flush()

    # ---- tabs ------------------------------------------------------------------------------------------------
    def extra_tabs(self):
        return [(self._hop_tab(), "Invert hops"), (self._wd_tab(), "Lock watchdog")]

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
        p.add(W.hbox(self.ck_pll_lim, W.field("Inverts per attempt", self.e_tries),
                     W.field("Locked samples to confirm", self.e_confirm), None))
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

    def on_devices_changed(self):
        super().on_devices_changed()
        if self.hub.has(self.ROLE):                # fast polls: servo / error / PLL out each time (see SliceOPL.poll)
            self.hub.call(self.ROLE, lambda dev: setattr(dev, "poll_full_every", 4))

    # ---- lock watchdog ---------------------------------------------------------------------------------------------
    @staticmethod
    def _wd_params(settings) -> WatchdogParams:
        p = WatchdogParams()
        for k, v in vars(p).items():
            got = settings.get(f"{WD}.{k}")
            if got is not None:
                setattr(p, k, type(v)(got))
        return p

    def _wd_tab(self):
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 10, 0, 0)
        v.setSpacing(14)
        d = WatchdogParams()
        self.pill_wd = W.Pill("off")
        p = W.Panel("Lock watchdog · OPL #2", self.pill_wd)
        self.ck_wd = W.bind(self.settings, f"{WD}.enabled", QCheckBox(
            "Watch the OPL #2 lock every 0.5 s (locked = servo on and |error| < lock range)"), d.enabled)
        self.ck_wd_relock = W.bind(self.settings, f"{WD}.relock", QCheckBox(
            "Relock when it stays unlocked: servo off 5 s, lock again (find polarity)"), d.relock)
        self.e_wd_after = W.bind(self.settings, f"{WD}.act_after_s", W.dspin(d.act_after_s, 0.5, 600, 1, 0.5, "s"),
                                 d.act_after_s)
        self.e_wd_grace = W.bind(self.settings, f"{WD}.hop_grace_s", W.dspin(d.hop_grace_s, 1, 600, 0, 1, "s"),
                                 d.hop_grace_s)
        self.e_wd_max = W.bind(self.settings, f"{WD}.max_per_hour", W.ispin(d.max_per_hour, 1, 120), d.max_per_hour)
        p.add(self.ck_wd)
        p.add(W.hbox(self.ck_wd_relock, None))
        p.add(W.grid([W.field("Relock when unlocked for", self.e_wd_after),
                      W.field("Leave a hop alone for up to", self.e_wd_grace),
                      W.field("Relocks at most per hour", self.e_wd_max)], 3))
        self.r_wd_state = W.Readout("State", big=True)
        self.r_wd_err = W.Readout("Last check")
        self.r_wd_counts = W.Readout("Checks · out of range · unlocks")
        self.r_wd_relocks = W.Readout("Relocks (this hour / total)")
        p.add(W.hbox(self.r_wd_state, self.r_wd_err, self.r_wd_counts, self.r_wd_relocks, None))
        p.add(W.label("Checks the latest OPL #2 reading (polled every 0.25 s) every 0.5 s. While the invert-hop "
                      "controller is in the middle of a hop the watchdog waits (the hop relocks in a few seconds); "
                      "a lock out of range longer than the time above — or a hop that hasn't relocked within the "
                      "grace time — gets a relock. Every unlock and relock is in the log.", "hint", wrap=True))
        for e in (self.e_wd_after, self.e_wd_grace, self.e_wd_max):
            e.valueChanged.connect(lambda *_: self._wd_apply())
        for c in (self.ck_wd, self.ck_wd_relock):
            c.toggled.connect(lambda *_: self._wd_apply())
        self.ck_wd.toggled.connect(lambda on: self.hub.emit_log("OPL2", f"lock watchdog {'on' if on else 'off'}"))
        v.addWidget(p)
        v.addStretch(1)
        return w

    def _wd_apply(self):
        p = self.wd.p
        p.enabled, p.relock = self.ck_wd.isChecked(), self.ck_wd_relock.isChecked()
        p.act_after_s, p.hop_grace_s, p.max_per_hour = (self.e_wd_after.value(), self.e_wd_grace.value(),
                                                       int(self.e_wd_max.value()))

    def _wd_check(self):
        before = self.wd.state
        n_unl = self.wd.n["unlocks"]
        act = self.wd.check(self._last_d, self._t_last_d, self.hop.phase, self._relocking)
        st = self.wd.state
        if self.wd.n["unlocks"] > n_unl:
            self.hub.emit_log("OPL2", f"watchdog: lock lost ({self.wd.last_detail})")
        if st != before and st.startswith("unlocked · relock limit"):
            self.hub.emit_log("OPL2", f"watchdog: still unlocked, relock limit "
                                      f"({self.wd.p.max_per_hour} per hour) reached")
        if act == "relock" and self.hub.has(self.ROLE):
            self.hub.emit_log("OPL2", f"watchdog: unlocked for ≥ {self.wd.p.act_after_s:g} s → relock")
            from ..rail_relock import relock
            self._run_lock(lambda dev, log: relock(dev, log), "watchdog relock")
        self._show_wd()

    def _show_wd(self):
        if not hasattr(self, "pill_wd"):
            return
        w = self.wd
        kind = {"locked": "ok", "hopping": "warn", "relocking": "warn", "servo off": "idle", "off": "idle",
                "no data": "warn"}.get(w.state, "bad")
        self.pill_wd.set(w.state, kind)
        self.r_wd_state.set(w.state)
        self.r_wd_err.set(w.last_detail or "—")
        self.r_wd_counts.set(f"{w.n['checks']} · {w.n['out']} · {w.n['unlocks']}")
        now = time.monotonic()
        self.r_wd_relocks.set(f"{sum(1 for t in w.relocks if now - t < 3600)} / {w.n['relocks']}")

    def on_role_lost(self, role, why):
        super().on_role_lost(role, why)
        if role == self.ROLE:                    # the watchdog says "no data" at once, not after the stale time
            self._last_d, self._t_last_d = None, None

    # ---- polls → hops ----------------------------------------------------------------------------------------
    def on_poll(self, role, d):
        super().on_poll(role, d)
        if role != self.ROLE:
            return
        self._last_d, self._t_last_d = d, time.monotonic()
        if self._relocking:
            return
        for kind, val in self.hop.update(d):
            if kind == "invert":
                self.hub.call(self.ROLE, lambda dev, v=val: dev.set_pll_invert(v),
                              on_error=lambda e: self.hub.emit_log("OPL2", f"invert failed: {e}"))
        self.drift.add(self.hop, d)
        self._show_hop(d)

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
