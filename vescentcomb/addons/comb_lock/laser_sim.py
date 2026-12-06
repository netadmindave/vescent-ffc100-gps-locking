"""Simulator for the laser side: HP 8168D on GPIB2::2, SLICE-OPL #2 on COM11; for data collection only the
HP 8563E on GPIB0::18 and the Rigol MHO5104 on USB.

OPL #2 behaves like the bench notebook's simulated laser + AOM PLL: lock points every 50 MHz with alternating PLL
polarity, the PLL output sitting at ``center + (50 MHz × m − ν) / k`` (k = AOM range / rail span). The laser's offset
ν follows its wavelength plus an optional slow drift (``world.opl2.drift_mhz``, ``drift_period_s``), so the PLL
walks toward a rail and the invert hops can be exercised. There is a beat only while the laser output is on.
"""
from __future__ import annotations

import math
import random
import time
from typing import Optional

from vescentcomb.core.serialio import PortInfo
from vescentcomb.sim.base import OptionStore, SCPIModel, num as _num

from .sim import OPLModel, RNG

C = 299792458.0
LOCK_WL_NM = 1550.100          # the laser sits on a lock point at this wavelength
AOM_MHZ, HOP_MHZ = 100.0, 50.0


class HP8168Model(SCPIModel):
    def __init__(self, model="HP8168D", serial="3610G00108"):
        self.idn = f"HEWLETT-PACKARD,{model},{serial},5.00"
        self.wl, self.p, self.out = 1550.1e-9, 200e-6, False
        self.am_src, self.am_state, self.am_f = 2, False, 80000.0
        e = "8168E" in model
        self.wl_lim = (1475e-9, 1575e-9) if e else (1480e-9, 1570e-9)
        self.opt = OptionStore({":WAVELENGTH:REFERENCE": "1.540000000000E-06", ":WAVELENGTH:FREQUENCY": "0",
                                ":POWER:UNIT": "+0", ":POWER:ATTENUATION:AUTO": "+1", ":POWER:ATTENUATION": "0",
                                ":POWER:ATTENUATION:DARK": "+0", ":SOURCE:MODOUT": "+0",
                                ":STATUS:QUESTIONABLE:CONDITION": "+0", ":LOCK": "+0", ":DISPLAY:ENABLE": "+1",
                                ":SYSTEM:DATE": "26/10/14", ":SYSTEM:TIME": "09:30:00"})

    def handle(self, c):
        u = c.upper()
        if u == "*IDN?": return self.idn
        if u == "*OPT?": return "PASSIVE COMPONENT TEST,0,0,COHERENCE CONTROL"
        if u == ":SYSTEM:ERROR?": return '+0,"No error"'
        if u in ("*CLS", "*GTL", "*RST"): return None
        if u == ":WAVELENGTH?": return f"{self.wl:.12E}"
        if u == ":WAVELENGTH? MIN": return f"{self.wl_lim[0]:.12E}"
        if u == ":WAVELENGTH? MAX": return f"{self.wl_lim[1]:.12E}"
        if u.startswith(":WAVELENGTH "): self.wl = _num(u.split()[1]); return None
        if u == ":WAVELENGTH:REFERENCE:DISPLAY": self.opt.set(":WAVELENGTH:REFERENCE", f"{self.wl:.12E}"); return None
        if u == ":POWER?": return f"{self.p:.6E}"
        if u == ":POWER? MAX": return "5.77E-04"
        if u.startswith(":POWER "): self.p = _num(u.split()[1]); return None
        if u == ":OUTPUT?": return "+1" if self.out else "+0"
        if u.startswith(":OUTPUT "): self.out = u.endswith("ON"); return None
        if u == ":SOURCE:AM:SOURCE?": return f"+{self.am_src}"
        if u.startswith(":SOURCE:AM:SOURCE "): self.am_src = int(_num(u)); return None
        if u == ":SOURCE:AM:STATE?": return "+1" if self.am_state else "+0"
        if u.startswith(":SOURCE:AM:STATE "): self.am_state = u.endswith("ON"); return None
        if u == ":SOURCE:AM:INTERNAL:FREQUENCY?": return f"{self.am_f:.1f}"
        if u.startswith(":SOURCE:AM:INTERNAL:FREQUENCY "): self.am_f = _num(u.split()[1]); return None
        if u in ("*STB?", "*ESR?", ":STATUS:OPERATION:CONDITION?"): return "+0"
        return self.opt.handle(c)


class OPL2Model(OPLModel):
    """SLICE-OPL #2 on the laser beat, with drift and invert hops (see the module docstring)."""

    def __init__(self, world, laser):
        super().__init__(world, "OPL-0002", 30.0, has_beat=True, pll=(1.57, 8.44, 5.0))
        self.p["LOCKRNG"] = 1.0
        self.laser, self.m, self.v, self.t_acq = laser, 0, 5.0, None
        self.drift_mhz, self.drift_period_s, self.t0 = 0.0, 600.0, time.monotonic()
        self.acq_s = (0.2, 0.6)                      # catch time after an invert / servo on
        self.blocked = False

    def k(self):
        return AOM_MHZ / (self.p["PLLMAX"] - self.p["PLLMIN"])

    def vc(self):
        return (self.p["PLLMIN"] + self.p["PLLMAX"]) / 2

    def nu(self) -> Optional[float]:
        if not getattr(self.laser, "out", False):
            return None
        det = (C / self.laser.wl - C / (LOCK_WL_NM * 1e-9)) / 1e6
        return det + self.drift_mhz * math.sin(2 * math.pi * (time.monotonic() - self.t0) / self.drift_period_s)

    def v_for(self, m, nu):
        return self.vc() + (HOP_MHZ * m - nu) / self.k()

    def update_lock(self):
        lo, hi = self.p["PLLMIN"], self.p["PLLMAX"]
        nu = self.nu()
        if self.p["SERVO"] != "ON" or nu is None:
            self.locked, self.t_acq, self.v = False, None, self.p["PLLBIAS"]
            return
        want = 1 if self.p["PLLINVT"] == "ON" else 0
        if self.locked:
            v = self.v_for(self.m, nu)
            if lo <= v <= hi and self.m % 2 == want:
                self.v = v
                return
            self.locked, self.t_acq = False, None
        cands = [m for m in range(-60, 61) if m % 2 == want and lo <= self.v_for(m, nu) <= hi]
        if not cands or self.blocked:
            self.v = lo if self.v < self.vc() else hi
            return
        m = min(cands, key=lambda c: abs(self.v_for(c, nu) - self.v))
        if self.t_acq is None:
            self.t_acq = time.monotonic() + random.uniform(*self.acq_s)
        elif time.monotonic() >= self.t_acq:
            self.m, self.locked, self.v = m, True, self.v_for(m, nu)

    def handle(self, cmd: str):
        tok = cmd.split()[0].upper() if cmd.split() else ""
        if tok == "READVOLT":
            self.update_lock()
            ch = int(_num(cmd.split()[1])) if len(cmd.split()) > 1 else 1
            if self.locked:
                err = RNG.normal(0, 0.01)
            elif self.p["SERVO"] == "ON" and self.nu() is not None:
                err = 2.3 if self.v >= self.vc() else -2.3
            else:
                err = RNG.normal(0, 0.3)
            vals = {1: err, 2: err * 8, 3: self.v - self.p["PLLBIAS"], 4: self.v, 5: 0.0, 6: 0.3, 7: 0.9, 8: 0.0}
            return f"READVOLT {vals.get(ch, 0.0):.4f}"
        if tok == "READBN?":
            self.update_lock()
            tgt = self.p["BNTGT"] * 1e6
            if self.nu() is None:
                return "READBN 0.000000"
            b = tgt - self.COUNTER_LOW_HZ + RNG.normal(0, 2.0) if self.locked else tgt + RNG.uniform(-20e6, 20e6)
            return f"READBN {b / 1e6:.6f}"
        r = super().handle(cmd)
        if tok == "PLLINVT":
            self.t_acq = None
        return r


def install(world) -> None:
    hp = HP8168Model("HP8168D", "3610G00108")
    world.laser_hp = hp
    world.opl2 = OPL2Model(world, hp)
    world.models.update(laser_hp=hp, opl2=world.opl2)
    world.add_visa("GPIB2::2::INSTR", hp)
    world.add_serial(PortInfo("COM11", "USB Serial Device (COM11)", "USB VID:PID=1FC9:0084 SER=OPL0002",
                              0x1FC9, 0x0084, "OPL0002"), world.opl2, b"\r")
    world.add_rf_line(lambda: [(world.opl2.p["BNTGT"] * 1e6, -30.0)] if world.opl2.locked else
                      ([(world.opl2.p["BNTGT"] * 1e6 + RNG.uniform(-20e6, 20e6), -45.0)]
                       if world.opl2.nu() is not None else []))

    def laser_beat_hz():                                  # the RF beat the analyzer / scope see (None: laser off)
        o = world.opl2
        if o.nu() is None:
            return None
        return o.p["BNTGT"] * 1e6 + (RNG.normal(0, 3.0) if o.locked else RNG.uniform(-20e6, 20e6))
    world.laser_beat_hz = laser_beat_hz
    # data-collection-only instruments
    from .hp8563e_sim import install as _install_sa      # HP 8563E on GPIB0::18
    _install_sa(world)
    from .scope_sim import install as _install_scope     # Rigol MHO5104 on USB
    _install_scope(world)
