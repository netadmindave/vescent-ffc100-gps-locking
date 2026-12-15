"""Data collection: record chosen quantities from several instruments together, as one linked collection.

* :data:`CATALOG` — for each instrument kind, the quantities it can record (each read straight from the
  instrument, not from the display polls) and its own options.
* :class:`CollectConfig` — one instrument in the collection: which quantities, readings averaged, options.
* :class:`Collection` — runs them linked: one start time, one sample rate, one sample period, one stop. Slot k is
  at t0 + k × interval for every instrument (so the rate doesn't drift and the instruments line up); each
  instrument reads its quantities for that slot on its own thread, and one CSV row per slot holds every
  instrument's values with the time each was actually read. A sample may be read late within its slot (the
  instrument was busy, e.g. with a display poll); a slot that passes entirely unread is that instrument's *missed*
  slot (blank in the row). Linked: if any instrument fails (5 failed reads in a row) the whole collection stops.

Qt-free: the Data collection page drives it, one job per sample on each instrument's own worker thread.
"""
from __future__ import annotations

import csv
import json
import math
import os
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np

NAN = float("nan")


@dataclass
class Channel:
    key: str
    label: str
    unit: str
    read: Callable[[Any, Dict[str, Any], Dict[str, Any]], Any]     # (device, per-sample cache, options) → value
    group: str = ""
    default: bool = False


def _cached(cache, name, fn):
    if name not in cache:
        cache[name] = fn()
    return cache[name]


def _num(v):
    if isinstance(v, bool):
        return 1.0 if v else 0.0
    if isinstance(v, (int, float)):
        return float(v)
    return v if v is not None else NAN


# ---- SLICE-OPL ------------------------------------------------------------------------------------------------
def _opl_volt(name):
    return lambda d, c, o: d.read_voltage(name)


def _lock_range(d):
    """LOCKRNG? at most every 10 s during a collection (it only changes when someone sets it): one query less
    per sample."""
    v, t = getattr(d, "_collect_lockrng", (None, 0.0))
    if v is None or time.time() - t > 10.0:
        v = d.get_lock_range()
        d._collect_lockrng = (v, time.time())
    return v


def _opl_locked(d, c, o):
    rng = _cached(c, "lockrng", lambda: _lock_range(d))
    err = _cached(c, "err", lambda: d.read_voltage("error"))
    servo = _cached(c, "servo", d.servo_on)
    return bool(servo and isinstance(err, float) and isinstance(rng, float) and abs(err) < rng)


OPL = [
    Channel("beat_mhz", "Beat note (counter, READBN?)", "MHz", lambda d, c, o: d.read_beatnote(), "Frequency", True),
    Channel("ref_mhz", "Reference (READREF?)", "MHz", lambda d, c, o: d.read_reference(), "Frequency"),
    Channel("error_v", "Error signal", "V", lambda d, c, o: _cached(c, "err", lambda: d.read_voltage("error")),
            "Voltages (READVOLT)", True),
    Channel("error_8x_v", "Error ×8", "V", _opl_volt("error_8x"), "Voltages (READVOLT)"),
    Channel("integrator_v", "Integrator", "V", _opl_volt("integrator"), "Voltages (READVOLT)"),
    Channel("pll_out_v", "PLL output", "V", lambda d, c, o: _cached(c, "pll_out", lambda: d.read_voltage("pll_out")),
            "Voltages (READVOLT)", True),
    Channel("aux_out_v", "AUX output", "V", _opl_volt("aux_out"), "Voltages (READVOLT)"),
    Channel("vga_in_v", "VGA in", "V", _opl_volt("vga_in"), "Voltages (READVOLT)"),
    Channel("vga_out_v", "VGA out", "V", _opl_volt("vga_out"), "Voltages (READVOLT)"),
    Channel("servo_on", "Servo on", "0/1", lambda d, c, o: _cached(c, "servo", d.servo_on), "Lock", True),
    Channel("locked", "Locked (servo on, |error| < lock range)", "0/1", _opl_locked, "Lock", True),
    Channel("pll_invert", "PLL invert", "0/1", lambda d, c, o: d._on(d.get_pll_invert()), "Lock"),
]

# ---- FFC-100 --------------------------------------------------------------------------------------------------
FFC = [
    Channel("cav_temp_c", "Cavity temperature", "°C", lambda d, c, o: d.cav_temp(), "Cavity", True),
    Channel("cav_temp_err_c", "Cavity temperature error", "°C", lambda d, c, o: d.cav_temp_error(), "Cavity", True),
    Channel("cav_setpoint_c", "Cavity setpoint", "°C", lambda d, c, o: d.cav_setpoint(), "Cavity"),
    Channel("pzt_v", "PZT output", "V", lambda d, c, o: d.pzt_output_voltage(), "Cavity", True),
    Channel("osc_temp_c", "Oscillator temperature", "°C", lambda d, c, o: d.osc_temp(), "Oscillator / amplifier"),
    Channel("osc_temp_err_c", "Oscillator temperature error", "°C", lambda d, c, o: d.osc_temp_error(),
            "Oscillator / amplifier"),
    Channel("osc_current_ma", "Oscillator current", "mA", lambda d, c, o: d.osc_current(), "Oscillator / amplifier"),
    Channel("amp_temp_c", "Amplifier temperature", "°C", lambda d, c, o: d.amp_temp(), "Oscillator / amplifier"),
    Channel("amp_temp_err_c", "Amplifier temperature error", "°C", lambda d, c, o: d.amp_temp_error(),
            "Oscillator / amplifier"),
    Channel("amp_current_ma", "Amplifier current", "mA", lambda d, c, o: d.amp_current(), "Oscillator / amplifier"),
    Channel("mode_locked", "Mode-locked", "0/1", lambda d, c, o: d.mode_locked(), "State", True),
    Channel("slow_servo_on", "Slow servo on", "0/1", lambda d, c, o: d.slow_servo_on(), "State"),
]


# ---- SLICE-FPGA-II --------------------------------------------------------------------------------------------
def _fst(key, scale=1.0):
    def read(d, c, o):
        v = _cached(c, "status", d.status).get(key)
        return v * scale if isinstance(v, (int, float)) and not isinstance(v, bool) else v
    return read


def _fctr(key):
    return lambda d, c, o: _cached(c, "ctr", d.read_counters).get(key)


FPGA = [
    Channel("ceo_err_hz", "f_ceo frequency error (counter)", "Hz", _fctr("ceo_err_Hz"), "Counters", True),
    Channel("opt_err_hz", "Optical frequency error (counter)", "Hz", _fctr("opt_err_Hz"), "Counters"),
    Channel("counter_new", "Counter reading is new", "0/1", _fctr("new"), "Counters"),
    Channel("ceo_locked", "f_ceo locked", "0/1", _fst("ceo_locked"), "Status", True),
    Channel("optical_locked", "Optical loop locked", "0/1", _fst("optical_locked"), "Status"),
    Channel("dac0_v", "DAC0 (OSC MOD)", "V", _fst("dac0_now_V"), "DACs", True),
    Channel("dac1_v", "DAC1", "V", _fst("dac1_now_V"), "DACs"),
    Channel("dac2_v", "DAC2", "V", _fst("dac2_now_V"), "DACs"),
    Channel("ext_clk_hz", "External clock (measured)", "Hz", _fst("ext_clk_measured_MHz", 1e6), "Clock"),
    Channel("zynq_temp_c", "Zynq temperature", "°C", _fst("zynq_temp_C"), "Clock"),
    Channel("ceo_phase_rad", "f_ceo integrated phase (slow: a spectrum per sample)", "rad",
            lambda d, c, o: d.integrated_phase("ceo", f_max=o.get("phase_fmax_hz") or None), "Phase"),
]

# ---- HP 8168D -------------------------------------------------------------------------------------------------
LASER = [
    Channel("wavelength_nm", "Wavelength", "nm", lambda d, c, o: d.get_wavelength_nm(), "Laser", True),
    Channel("power_w", "Power", "W", lambda d, c, o: _cached(c, "p", d.get_power_w), "Laser", True),
    Channel("power_dbm", "Power", "dBm", lambda d, c, o: (10 * math.log10(_cached(c, "p", d.get_power_w) / 1e-3)
                                                          if (_cached(c, "p", d.get_power_w) or 0) > 0 else NAN),
            "Laser"),
    Channel("output_on", "Output on", "0/1", lambda d, c, o: d.output_is_on(), "Laser", True),
]

# ---- HP 8563E spectrum analyzer (data collection only) -------------------------------------------------------
def _sa_sweep(d, c, o):
    """One sweep per sample (option), shared by every quantity of the sample."""
    def go():
        if o.get("sweep_each", 1.0):
            if not d.single_sweep():
                raise RuntimeError("sweep timed out")
        return True
    return _cached(c, "sweep", go)


def _sa_peak(d, c, o):
    _sa_sweep(d, c, o)
    return _cached(c, "peak", d.peak_search)


def _sa_counter(d, c, o):
    """Marker counter at the peak: MKFC on with the chosen resolution, one more sweep, then MKF?."""
    _sa_peak(d, c, o)
    res = float(o.get("counter_res_hz") or 10.0)
    d.write_option("counter_on", True, readback=False)
    d.write_option("counter_res_hz", res, readback=False)
    if not d.single_sweep():
        raise RuntimeError("counter sweep timed out")
    return d.qf("MKF?")


def _sa_fwhm(d, c, o):
    """−3 dB width of the highest peak in the trace (linear interpolation between points)."""
    _sa_sweep(d, c, o)
    f, a = _cached(c, "trace", d.fetch_trace)
    if not len(a):
        return NAN
    if d.amplitude_unit().upper() != "DBM" and (a > 0).all():   # linear volts → dBm (50 Ω)
        a = 10 * np.log10(a ** 2 / 50 / 1e-3)
    i = int(a.argmax())
    half = a[i] - 3.0

    def edge(rng):
        prev = i
        for j in rng:
            if a[j] < half:
                return f[prev] + (f[j] - f[prev]) * (a[prev] - half) / (a[prev] - a[j])
            prev = j
        return None
    lo, hi = edge(range(i - 1, -1, -1)), edge(range(i + 1, len(a)))
    return (hi - lo) if lo is not None and hi is not None else NAN


def _sa_set(key):
    return lambda d, c, o: _cached(c, "settings", d.settings).get(key)


SA = [
    Channel("peak_hz", "Peak frequency (marker)", "Hz", lambda d, c, o: _sa_peak(d, c, o)[0], "Peak", True),
    Channel("peak_dbm", "Peak level (marker)", "dBm", lambda d, c, o: _sa_peak(d, c, o)[1], "Peak", True),
    Channel("counter_hz", "Peak frequency (marker counter, MKFC)", "Hz", _sa_counter, "Counter"),
    Channel("fwhm_hz", "Peak −3 dB width (from the trace)", "Hz", _sa_fwhm, "Trace"),
    Channel("center_hz", "Center frequency", "Hz", _sa_set("center_hz"), "Analyzer settings"),
    Channel("span_hz", "Span", "Hz", _sa_set("span_hz"), "Analyzer settings"),
    Channel("rbw_hz", "RBW", "Hz", _sa_set("rbw_hz"), "Analyzer settings"),
    Channel("ref_dbm", "Reference level", "dBm", _sa_set("ref_dbm"), "Analyzer settings"),
    Channel("ext_ref", "External 10 MHz reference (FREF EXT)", "0/1", lambda d, c, o: d.ext_ref(),
            "Analyzer settings"),
]


# ---- Rigol MHO5104 oscilloscope (data collection only) ---------------------------------------------------------
SCOPE_ITEMS = [("vpp", "VPP", "Peak-to-peak", "V"), ("vamp", "vamp", "Amplitude", "V"), ("vmax", "vmax", "Max", "V"),
               ("vmin", "vmin", "Min", "V"), ("vavg", "vavg", "Mean", "V"), ("vrms", "vrms", "RMS", "V"),
               ("freq", "frequency", "Frequency", "Hz"), ("period", "period", "Period", "s"),
               ("duty", "pos_duty", "Duty cycle", "%"), ("rise", "rise_time", "Rise time", "s")]


def _scope_meas(item, ch):
    return lambda d, c, o: d.measure(item, ch)


SCOPE = [Channel(f"ch{ch}_{key}", f"CH{ch} {label}", unit, _scope_meas(item, ch), f"CH{ch}",
                 ch == 1 and key in ("vpp", "freq"))
         for ch in range(1, 5) for key, item, label, unit in SCOPE_ITEMS]

#: instrument kind → (quantities, its own options: [(key, label, default, kind, extra)])
CATALOG: Dict[str, Tuple[List[Channel], List[Tuple[str, str, Any, str, Any]]]] = {
    "sliceopl": (OPL, []),
    "ffc100": (FFC, []),
    "slicefpga": (FPGA, [("phase_fmax_hz", "Integrated phase up to", 5e6, "hz", None)]),
    "hp8168": (LASER, []),
    "hp8563e": (SA, [("sweep_each", "A new sweep for each sample", 1.0, "bool", None),
                     ("counter_res_hz", "Counter resolution", 10.0, "hz", None)]),
    "rigol_mho5104": (SCOPE, []),
}


#: kind → the quick values its display poll reads [(poll key, fn(dev, cache))], shared with the quantities'
#: cache. While a fast collection runs on such an instrument its own polls slow down (one full poll every
#: few seconds) and each sample carries these values to the screen, so the two don't queue behind each other.
LIVE: Dict[str, List[Tuple[str, Callable]]] = {
    "sliceopl": [("servo_on", lambda d, c: _cached(c, "servo", d.servo_on)),
                 ("error_v", lambda d, c: _cached(c, "err", lambda: d.read_voltage("error"))),
                 ("pll_out_v", lambda d, c: _cached(c, "pll_out", lambda: d.read_voltage("pll_out")))],
}


def channels_for(kind: str) -> List[Channel]:
    return CATALOG.get(kind, ([], []))[0]


def options_for(kind: str):
    return CATALOG.get(kind, ([], []))[1]


# ---- one instrument in the collection -------------------------------------------------------------------------
@dataclass
class CollectConfig:
    role: str = ""
    kind: str = ""
    channels: List[str] = field(default_factory=list)
    average_n: int = 1                # readings averaged into one sample
    options: Dict[str, Any] = field(default_factory=dict)
    interval_s: float = 0.0           # this instrument's own sample interval; 0 = the collection's rate


class InstrumentRun:
    """One instrument's part of a running collection."""

    def __init__(self, cfg: CollectConfig, label: str = ""):
        self.cfg, self.label = cfg, label or cfg.role
        self.chans = [c for c in channels_for(cfg.kind) if c.key in cfg.channels]
        self.k = 0                     # next slot to read
        self.busy = False
        self.n = 0
        self.missed = 0
        self.errors = 0
        self.errors_in_row = 0
        self.last: Dict[str, Any] = {}
        self.last_read_s: Optional[float] = None
        self.detail = ""
        self.interval_s = 0.0          # set by the collection (own rate or the collection's)
        self.group = 0                 # which file (instruments at the same rate share one)
        self.live: Dict[str, Any] = {}  # values for the displays, read with each sample (see LIVE)

    def sample(self, dev) -> Dict[str, Any]:
        """Read the chosen quantities (averaged); runs on the instrument's worker thread. For an instrument
        whose display polls are paused during a fast collection, the poll's quick values are read too (shared
        with the quantities: no extra query when they are recorded) so the screen and watchdogs stay live."""
        live = LIVE.get(self.cfg.kind) if self.feeds_display else None
        res = read_sample(dev, self.chans, self.cfg.average_n, self.cfg.options, live=live)
        return res

    feeds_display = False


def read_sample(dev, chans: List[Channel], average_n: int = 1, options: Optional[Dict[str, Any]] = None,
                clock: Callable[[], float] = time.time, live=None) -> Dict[str, Any]:
    n = max(1, int(average_n))
    sums: Dict[str, List[Any]] = {c.key: [] for c in chans}
    t0 = clock()
    shown: Dict[str, Any] = {}
    for _ in range(n):
        cache: Dict[str, Any] = {}
        for c in chans:
            try:
                v = _num(c.read(dev, cache, options or {}))
            except Exception:                            # one quantity failing doesn't lose the others
                v = NAN
            sums[c.key].append(v)
    if live:                                             # the display's quick values (last reading's cache)
        for key, fn in live:
            try:
                shown[key] = fn(dev, cache)
            except Exception:
                pass
    t1 = clock()
    vals = {}
    for k, xs in sums.items():
        fx = [x for x in xs if isinstance(x, float) and math.isfinite(x)]
        vals[k] = (sum(fx) / len(fx)) if fx else NAN
    if chans and all(not (isinstance(v, float) and math.isfinite(v)) for v in vals.values()):
        raise RuntimeError("no quantity could be read")
    return {"t": (t0 + t1) / 2, "read_s": t1 - t0, "values": vals, "live": shown}


def _rate_tag(interval_s: float) -> str:
    """File-name tag for a rate: 2.5Hz, 10Hz, 0.2Hz → "2.5Hz" …"""
    hz = 1.0 / interval_s
    return (f"{hz:.4g}".replace(".", "p") if hz < 1000 else f"{hz / 1e3:.4g}k".replace(".", "p")) + "Hz"


def check_ready(items: List[Tuple[str, CollectConfig]], connected: Callable[[str], bool]) -> List[str]:
    """Why the linked collection can't start ([] = it can). Every instrument must be able to run."""
    why = []
    if not items:
        why.append("add at least one instrument")
    roles = [c.role for _, c in items]
    for i, (label, c) in enumerate(items, 1):
        name = f"Instrument {i}" + (f" ({label})" if label and c.role else "")
        if not c.role:
            why.append(f"{name}: choose an instrument")
            continue
        if roles.count(c.role) > 1:
            why.append(f"{name}: chosen twice — one card per instrument")
        if not connected(c.role):
            why.append(f"{name}: not connected")
        if not [ch for ch in channels_for(c.kind) if ch.key in c.channels]:
            why.append(f"{name}: no quantity chosen")
    return list(dict.fromkeys(why))


# ---- the linked collection ------------------------------------------------------------------------------------
class _File:
    """The instruments sampled at one rate: one CSV, one row per slot of that rate."""

    def __init__(self, interval_s: float, runs: List[int]):
        self.interval_s, self.runs = interval_s, runs
        self.path = ""
        self.fh = self.w = None
        self.pending: Dict[int, Dict[int, Dict[str, Any]]] = {}
        self.written_to = 0
        self.rows = 0


class Collection:
    """Status: ready → running → done / stopped / error.

    Linked: every instrument starts on the same clock (t_start) and the collection stops together. Each instrument
    has its own sample interval (its own rate or the collection's); instruments at the same rate share one CSV with
    one row per slot (``<name>_<start>.csv`` when all share one rate, else ``<name>_<start>_<rate>.csv`` per rate)."""

    ERRORS_IN_ROW_STOP = 5

    def __init__(self, items: List[Tuple[str, CollectConfig]], folder: str, name: str = "",
                 interval_s: float = 1.0, duration_s: float = 600.0, clock: Callable[[], float] = time.time):
        self.runs = [InstrumentRun(c, label) for label, c in items]
        self.folder, self.name, self.clock = folder, name, clock
        self.interval_s, self.duration_s = float(interval_s), float(duration_s)
        for r in self.runs:
            r.interval_s = float(r.cfg.interval_s) if r.cfg.interval_s and r.cfg.interval_s > 0 else self.interval_s
        rates: List[float] = []
        for r in self.runs:
            match = next((i for i, x in enumerate(rates) if abs(x - r.interval_s) <= 1e-9 * max(x, 1e-9)), None)
            if match is None:
                rates.append(r.interval_s)
                match = len(rates) - 1
            r.group = match
        self.files = [_File(iv, [i for i, r in enumerate(self.runs) if r.group == g]) for g, iv in enumerate(rates)]
        self.status, self.detail = "ready", ""
        self.t_start: Optional[float] = None
        self.t_end: Optional[float] = None
        self.path = self.settings_path = ""
        self._t_flush = 0.0
        self._snapshots: Dict[str, Any] = {}

    @property
    def rows(self) -> int:
        return sum(f.rows for f in self.files)

    @property
    def paths(self) -> List[str]:
        return [f.path for f in self.files if f.path]

    def planned_slots(self, i: Optional[int] = None) -> Optional[int]:
        """Samples planned for instrument ``i`` (None = at the collection's rate); None = until stopped."""
        iv = self.runs[i].interval_s if i is not None else self.interval_s
        return int(math.floor(self.duration_s / iv + 1e-9)) + 1 if self.duration_s > 0 else None

    # ---- lifecycle ------------------------------------------------------------------------------------------
    def start(self, snapshots: Optional[Dict[str, Any]] = None, t0: Optional[float] = None) -> None:
        why = check_ready([(r.label, r.cfg) for r in self.runs], lambda role: True)
        if why:
            raise ValueError("; ".join(why))
        if self.interval_s <= 0 or any(r.interval_s <= 0 for r in self.runs):
            raise ValueError("the sample rate must be above 0")
        os.makedirs(self.folder, exist_ok=True)
        now = self.clock()
        self.t_start = now if t0 is None else t0
        stamp = time.strftime("%Y%m%d_%H%M%S", time.localtime(self.t_start))
        base = "_".join(x for x in (self.name.strip().replace(" ", "_"), stamp) if x)
        base = "".join(ch for ch in base if ch.isalnum() or ch in "._-") or "collection"
        self.settings_path = os.path.join(self.folder, base + "_settings.json")
        for f in self.files:
            tag = "" if len(self.files) == 1 else "_" + _rate_tag(f.interval_s)
            f.path = os.path.join(self.folder, base + tag + ".csv")
            f.fh = open(f.path, "w", newline="", encoding="utf-8")
            f.w = csv.writer(f.fh)
            head = ["slot", "slot_time", "slot_t_unix"]
            for i in f.runs:
                r = self.runs[i]
                head.append(f"{r.cfg.role}.t_read")
                head += [f"{r.cfg.role}.{c.key} ({c.unit})" for c in r.chans]
            f.w.writerow(head)
        self.path = self.files[0].path
        self._snapshots = snapshots or {}
        self.status, self.detail, self.t_end = "running", "", None
        self._t_flush = now
        self.write_settings()

    def settings_used(self) -> Dict[str, Any]:
        return {"collection": self.name, "linked": True,
                "sample_rate_hz": 1.0 / self.interval_s, "sample_period_between_samples_s": self.interval_s,
                "duration_s": self.duration_s or "until stopped", "planned_slots": self.planned_slots(),
                "started": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(self.t_start)) if self.t_start else None,
                "files": [{"file": os.path.basename(f.path), "sample_rate_hz": 1.0 / f.interval_s,
                           "instruments": [self.runs[i].cfg.role for i in f.runs]} for f in self.files],
                "file": os.path.basename(self.path),
                "instruments": [{"instrument": r.label, "role": r.cfg.role, "kind": r.cfg.kind,
                                 "sample_rate_hz": 1.0 / r.interval_s, "own_rate": bool(r.cfg.interval_s),
                                 "planned_samples": self.planned_slots(i),
                                 "quantities": [{"key": c.key, "label": c.label, "unit": c.unit} for c in r.chans],
                                 "average_n": r.cfg.average_n, "options": r.cfg.options}
                                for i, r in enumerate(self.runs)]}

    def write_settings(self):
        doc = {"settings_used": self.settings_used(), "instrument_settings_at_start": self._snapshots,
               "result": {"status": self.status, "detail": self.detail, "rows": self.rows,
                          "finished": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(self.t_end))
                          if self.t_end else None,
                          "instruments": {r.cfg.role: {"samples": r.n, "missed": r.missed, "errors": r.errors}
                                          for r in self.runs}}}
        try:
            with open(self.settings_path, "w", encoding="utf-8") as fh:
                json.dump(doc, fh, indent=2, default=str)
        except OSError:
            pass

    def finish(self, status: str = "done", detail: str = "") -> None:
        if self.status != "running":
            return
        self.status, self.detail, self.t_end = status, detail, self.clock()
        for f in self.files:
            self._write_rows(f, final=True)
            try:
                if f.fh:
                    f.fh.close()
            except OSError:
                pass
            f.fh = f.w = None
        self.write_settings()

    # ---- schedule -----------------------------------------------------------------------------------------------
    def open_slot(self, now: float, i: Optional[int] = None) -> int:
        iv = self.runs[i].interval_s if i is not None else self.interval_s
        return int(math.floor((now - self.t_start) / iv + 1e-9))

    def check_time(self, now: Optional[float] = None) -> None:
        """End of the sample period: the slots nobody read are missed; the collection is done."""
        if self.status != "running" or self.duration_s <= 0:
            return
        now = self.clock() if now is None else now
        if all(now - self.t_start > self.duration_s + r.interval_s * 0.5 for r in self.runs):
            for i, r in enumerate(self.runs):
                planned = self.planned_slots(i) or 0
                if r.k < planned:
                    r.missed += planned - r.k
                    r.k = planned
            self.finish("done")

    def due(self, i: int, now: Optional[float] = None) -> bool:
        r = self.runs[i]
        if self.status != "running" or r.busy:
            return False
        now = self.clock() if now is None else now
        planned = self.planned_slots(i)
        if planned is not None and r.k >= planned:
            return False
        return now >= self.t_start + r.k * r.interval_s

    def taken(self, i: int, res: Dict[str, Any]) -> None:
        r = self.runs[i]
        r.busy = False
        if self.status != "running":
            return
        r.errors_in_row = 0
        self.files[r.group].pending.setdefault(r.k, {})[i] = res
        r.last, r.last_read_s = res["values"], res.get("read_s")
        r.live = res.get("live") or {}
        r.n += 1
        self._advance(i)

    def failed(self, i: int, e: Exception) -> None:
        r = self.runs[i]
        r.busy = False
        if self.status != "running":
            return
        r.errors += 1
        r.errors_in_row += 1
        r.detail = f"read failed: {e}"
        r.missed += 1
        self._advance(i)
        if r.errors_in_row >= self.ERRORS_IN_ROW_STOP:
            self.finish("error", f"{r.label}: {self.ERRORS_IN_ROW_STOP} failed reads in a row ({e}) — "
                                 "the linked collection stopped")

    def _advance(self, i: int) -> None:
        r = self.runs[i]
        k_next = r.k + 1
        k_now = self.open_slot(self.clock(), i)            # the slot open right now (this instrument's rate)
        if k_now > k_next:                                 # only slots that passed unread are missed
            r.missed += k_now - k_next
            k_next = k_now
        planned = self.planned_slots(i)
        if planned is not None:
            k_next = min(k_next, planned)
        r.k = k_next
        self._write_rows(self.files[r.group])
        if self.duration_s > 0 and all(x.k >= (self.planned_slots(j) or 0) for j, x in enumerate(self.runs)):
            self.finish("done")

    def _write_rows(self, f: _File, final: bool = False) -> None:
        """Write every slot all of the file's instruments have moved past (or all, at the end)."""
        ks = [self.runs[i].k for i in f.runs]
        upto = max(ks, default=0) if final else min(ks, default=0)
        if f.w is None:
            return
        for k in range(f.written_to, upto):
            got = f.pending.pop(k, {})
            if not got and not final:
                continue
            ts = self.t_start + k * f.interval_s
            row = [k, time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts)) + f".{int((ts % 1) * 1000):03d}",
                   f"{ts:.3f}"]
            for i in f.runs:
                r = self.runs[i]
                res = got.get(i)
                if res is None:
                    row += [""] * (1 + len(r.chans))
                    continue
                row.append(f"{res['t']:.3f}")
                for c in r.chans:
                    v = res["values"].get(c.key, NAN)
                    row.append("" if not isinstance(v, float) or not math.isfinite(v) else f"{v:.10g}")
            try:
                f.w.writerow(row)
            except Exception as e:
                self.status, self.detail = "error", f"can't write the file: {e}"
                return
            f.rows += 1
        f.written_to = max(f.written_to, upto)
        now = self.clock()
        if now - self._t_flush > 2.0:
            self._t_flush = now
            for g in self.files:
                try:
                    g.fh and g.fh.flush()
                except Exception:
                    pass

    # ---- status --------------------------------------------------------------------------------------------------
    def progress(self, now: Optional[float] = None) -> Optional[float]:
        if self.duration_s <= 0 or self.t_start is None:
            return None
        if self.status == "done":
            return 1.0
        now = (self.t_end or self.clock()) if now is None else now
        return max(0.0, min(1.0, (now - self.t_start) / self.duration_s))

    def finishes_at(self) -> Optional[float]:
        return self.t_start + self.duration_s if (self.t_start and self.duration_s > 0) else None

    def actual_rate_hz(self, i: int) -> float:
        r = self.runs[i]
        if not self.t_start or r.n < 2:
            return NAN
        el = (self.t_end or self.clock()) - self.t_start
        return r.n / el if el > 0 else NAN
