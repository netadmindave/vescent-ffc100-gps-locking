"""Vescent Lock Management — FFC-100 comb locked to GPS (OPL #1 f_rep, SLICE-FPGA-II f_ceo) and the HP 8168D laser
locked to the comb (OPL #2 → Brimrose AOM). The HP 8563E and the Rigol MHO5104 are
there for Data collection only.

Scripting::

    import vescentcomb
    comb = vescentcomb.addon("comb_lock")
    with comb.FFC100.find() as ffc:
        print(ffc.cav_temp())
"""
from __future__ import annotations

import re

from .ffc100 import FFC100
from .sliceopl import SliceOPL
from .slicefpga import SliceFPGA, discover as discover_fpga
from .gps_lock import LockParams, LockSequence
from .autotune import AutoTuner, TuneConfig
from .hp8168 import HP8168
from .hp8563e import HP8563E
from .rigol_mho5104 import RigolMHO5104

SECTION = "COMB LOCK"
SECTION_LASER = "LASER LOCK"
ENABLED_LASERS = ("hp8168",)          # the laser page and identification follow these (the bench: HP 8168D)
LASER_MODELS = ("hp8168d",)


# ---- discovery ---------------------------------------------------------------------------------
def _vescent_port(info) -> bool:
    """Any USB-serial port except FTDI (the WB-SG2 owns those). The Vescent boxes enumerate differently
    on different PCs, so the VID is not relied on."""
    return info.usb_family != "ftdi"


def _classify(reply: str):
    u = reply.upper()
    if "OPL" in u:
        return "sliceopl"
    if "FFC" in u or "COMB" in u:
        return "ffc100"
    return None


def _probe_vescent(info, opts):
    """*IDN? with CR (SLICE-OPL), then CR LF (FFC-100).

    Like the original ffc100.py: open, wait for the box to settle (opening the port can reset its
    MCU), flush, then ask with a 1.5 s reply window."""
    import time
    from vescentcomb.discovery import Found, split_idn, with_serial
    from vescentcomb.core.serialio import SerialLine
    timeout = max(opts.serial_timeout, 1.5)

    def ask(ser, eol):
        time.sleep(0.3)
        ser.reset_input_buffer()
        return SerialLine(ser=ser, eol=eol, quiet=0.05).query("*IDN?", timeout=timeout)

    for eol, how in (("\r", "*IDN? (CR)"), ("\r\n", "*IDN? (CR LF)")):
        reply = with_serial(info.device, 115200, timeout, lambda s, e=eol: ask(s, e)) or ""
        kind = _classify(reply)
        if kind is None and "VESCENT" in reply.upper():
            kind = "sliceopl" if eol == "\r" else "ffc100"
        if kind:
            p = split_idn(reply)
            return Found(kind, info.device, "USB serial", model=p[1] if len(p) > 1 else kind,
                         serial=p[2] if len(p) > 2 else info.serial_number,
                         firmware=" / ".join(p[3:5]) if len(p) > 3 else "", how=how, raw=reply,
                         extra={"usb_serial": info.serial_number})
    return None


def _scan_fpga(opts):
    from vescentcomb.discovery import HOOKS, Found
    found = HOOKS.get("slicefpga.discover", discover_fpga)() or []
    return [Found("slicefpga", u["host"], "Ethernet", model="SLICE-FPGA-II", serial=u.get("mac", ""),
                  how="UDP 1952 → 1953") for u in found]


def _open_fpga(found):
    from vescentcomb.discovery import HOOKS
    factory = HOOKS.get("slicefpga.impl_factory")
    return SliceFPGA(found.address, impl=factory(found.address) if factory else None, mac=found.serial)


# ---- lock-chain pills (pure Python, called with each poll) ---------------------------------------
def _beat_err(d, settings):
    b, t = d.get("beatnote"), d.get("target_beatnote")
    off = settings.get("ui.lock.counter_offset_hz", 31.0)
    return (t - off / 1e6 - b) * 1e6 if isinstance(b, float) and isinstance(t, float) and b > 1 else None


def _pill_gps(d, settings):
    ref = d.get("reference")
    ok = isinstance(ref, float) and abs(ref - 10.0) < 0.01
    return ("ref OK", "ok") if ok else ("no ref", "bad")


def _pill_frep(d, settings):
    err = _beat_err(d, settings)
    win = settings.get("ui.lock.window_hz", 8.0)
    if d.get("servo_on") and err is not None and abs(err) < 10 * win:
        return "locked", "ok"
    return ("servo on · off target", "warn") if d.get("servo_on") else ("servo off", "idle")


def _pill_ffc(d, settings):
    return ("mode-locked", "ok") if d.get("mode_locked") else ("not mode-locked", "bad")


def _pill_ceo(d, settings):
    return ("locked", "ok") if d.get("ceo_locked") else ("open", "warn")


# ---- registration --------------------------------------------------------------------------------
def register(api):
    api.add_device("ffc100", FFC100, "Vescent FFC-100")
    api.add_device("sliceopl", SliceOPL, "Vescent SLICE-OPL")
    api.add_device("slicefpga", SliceFPGA, "Vescent SLICE-FPGA-II")

    api.add_role("ffc", "FFC-100 comb", ["ffc100"], order=10)
    api.add_role("fpga", "SLICE-FPGA-II", ["slicefpga"], order=11)
    api.add_role("opl1", "OPL #1 · f_rep → GPS", ["sliceopl"], capabilities=("opl",), order=12)

    api.add_serial_probe("Vescent *IDN?", _vescent_port, _probe_vescent, priority=60)
    api.add_scanner("slicefpga", "SLICE-FPGA-II UDP discovery (port 1952)", _scan_fpga)
    api.add_opener("ffc100", api.serial_opener(FFC100, 115200, 2.0))
    api.add_opener("sliceopl", api.serial_opener(SliceOPL, 115200, 1.0))
    api.add_opener("slicefpga", _open_fpga)

    api.add_page("combseq", "Comb lock sequence", "pages.lock_sequence:LockSequencePage", section=SECTION, order=10)
    api.add_page("ffc", "FFC-100 comb", "pages.ffc:FFCPage", role="ffc", section=SECTION, order=11)
    api.add_page("fpga", "SLICE-FPGA-II", "pages.fpga:FPGAPage", role="fpga", section=SECTION, order=12)
    api.add_page("opl1", "SLICE-OPL #1 · GPS", "pages.opl:OPLPage", role="opl1", section=SECTION, order=13)

    api.add_overview_panel("ffc", "overview:FFCCard", order=10)
    api.add_overview_panel("fpga", "overview:FPGACard", order=11)
    api.add_overview_panel("opl1", "overview:OPL1Card", order=12)
    api.add_overview_panel("counter_offset", "overview:CounterOffset", span="wide", order=50)  # no plot

    api.add_chain_pill("gps", "GPS 10 MHz", "opl1", _pill_gps, order=10)
    api.add_chain_pill("ffc", "FFC-100", "ffc", _pill_ffc, order=11)
    api.add_chain_pill("ceo", "f_ceo · FPGA", "fpga", _pill_ceo, order=12)
    api.add_chain_pill("frep", "f_rep → GPS · OPL #1", "opl1", _pill_frep, order=13)

    api.add_reference("opl1", "REF IN (GPS 10 MHz)", "always", status=_ref_ok,
                      detail=lambda d: f"READREF? {_ref_text(d)}", note="reference measured by the OPL")
    api.add_reference("fpga", "external clock (20 MHz from GPS)", "status",
                      status=lambda d: (d.get("clock_source") == "external") if d.get("clock_source") else None,
                      detail=lambda d: f"clock {str(d.get('clock_source') or '?')}"
                                       + (f" · {d['ext_clk_hz'] / 1e6:.6f} MHz" if isinstance(d.get("ext_clk_hz"),
                                                                                             (int, float)) else ""))
    # ---- laser side: OPL #2 (second SLICE-OPL), HP 8168D ---------------------------------------------
    api.add_device("hp8168", HP8168, "HP 8168D tunable laser")
    api.add_role("opl2", "OPL #2 · laser → comb (Brimrose)", ["sliceopl"], capabilities=("opl",), poll_s=0.25,
                 order=20)                     # fast: the invert hops act on every poll (notebook: 0.25 s)
    api.add_role("laser", "Tunable laser · HP 8168D", ["hp8168"], capabilities=("tunable_laser",), order=21)
    api.add_visa_classifier(_classify_visa)
    # data collection only: no page, card, pill or reference — connect them in Devices, use them in Data collection
    api.add_device("hp8563e", HP8563E, "HP 8563E spectrum analyzer")
    api.add_device("rigol_mho5104", RigolMHO5104, "Rigol MHO5104 oscilloscope")
    api.add_role("sa", "Spectrum analyzer · HP 8563E (data collection)", ["hp8563e"], capabilities=(),
                 poll_s=5.0, order=40)               # no capability: nothing but Data collection offers it
    api.add_role("scope", "Oscilloscope · Rigol MHO5104 (data collection)", ["rigol_mho5104"],
                 capabilities=(), poll_s=5.0, order=41)
    api.add_visa_probe("HP 85xx ID?/SER?", _sa_probe, priority=40)
    api.add_page("stability", "Laser stability", "pages.stability:StabilityPage", section=SECTION_LASER,
                 order=19)
    api.add_page("opl2", "SLICE-OPL #2 · laser", "pages.opl2:OPL2Page", role="opl2", section=SECTION_LASER,
                 order=20)
    api.add_page("laser", "Tunable laser · HP 8168D", "pages.laser:LaserPage", role="laser",
                 section=SECTION_LASER, order=21)
    api.add_page("collect", "Data collection", "pages.collect:CollectPage", section="DATA", order=40)
    api.add_overview_panel("opl2", "overview:OPL2Card", order=20)
    api.add_overview_panel("laser", "overview:LaserCard", order=21)
    api.add_chain_pill("laser", "Laser → comb · OPL #2", "opl2", _pill_laser, order=20)
    api.add_reference("opl2", "REF IN (GPS 10 MHz)", "always", status=_ref_ok,
                      detail=lambda d: f"READREF? {_ref_text(d)}", note="reference measured by the OPL")
    api.on_connect("hp8168", _apply_grid)
    api.add_sim("sim:install")


def _ref_ok(d):
    r = d.get("reference")
    return None if not isinstance(r, (int, float)) else abs(r - 10.0) < 0.01


def _ref_text(d):
    from vescentcomb.core.units import eng
    r = d.get("reference")
    return eng(r * 1e6, "Hz", 9) if isinstance(r, (int, float)) else "—"


# ---- laser side helpers --------------------------------------------------------------------------------
def _classify_visa(idn: str):
    u = (idn or "").upper()
    if "8168" in u:
        return "hp8168"
    if "8563" in u:
        return "hp8563e"
    if "MHO5" in u or ("RIGOL" in u and "MHO" in u):
        return "rigol_mho5104"
    return None


def _sa_probe(inst, res, bus, opts):
    """The 8563E doesn't answer *IDN?; it answers ID? and SER?."""
    from vescentcomb.discovery import Found
    ident = inst.query("ID?").strip()
    if "85" not in ident:
        return None
    serial = ""
    try:
        serial = inst.query("SER?").strip()
    except Exception:
        try:
            inst.clear()
        except Exception:
            pass
    return Found("hp8563e", res, bus, model=ident, serial=serial, how="*IDN? timeout → ID?, SER?", raw=ident)


def _pill_laser(d, settings):
    """Locked = servo on and |error| inside the OPL's lock range, PLL output off its rails."""
    if not d.get("servo_on"):
        return "servo off", "idle"
    err, rng = d.get("error_v"), d.get("lock_range")
    lo, hi, out = d.get("pll_min"), d.get("pll_max"), d.get("pll_out_v")
    if isinstance(err, float) and isinstance(rng, float) and abs(err) >= rng:
        return "servo on · not locked", "warn"
    if all(isinstance(x, float) for x in (lo, hi, out)) and hi > lo:
        m = 0.05 * (hi - lo)
        if not lo + m < out < hi - m:
            return "PLL near a rail", "warn"
    return "locked", "ok"


def _apply_grid(dev, settings):
    """Tuning step chosen on the Laser page (8168E: 10 pm by default, 1 pm per the manual)."""
    key = "hp8168e" if getattr(dev, "model", "") == "8168E" else "hp8168d"
    g = settings.get(f"ui.laser.grid_nm.{key}") if settings is not None else None
    if g:
        dev.grid_nm = float(g)
