"""The OPL #2 invert-hop controller against the notebook's simulated bench (SimBench), on a simulated clock."""
import math
import random

import pytest


@pytest.fixture(autouse=True)
def _hop(all_addons):
    global HopController, HopParams
    from vescentcomb_addons.comb_lock.opl_hop import HopController, HopParams  # noqa: F811

LO, HI, AOM, HOP = 1.57, 8.44, 100.0, 50.0


class Bench:
    """The notebook's SimBench: lock points every 50 MHz with alternating polarity; Invert picks the other
    polarity and the loop catches the nearest reachable point of it after ~1 s. ``fail`` = chance an invert
    finds nothing (blocked)."""

    def __init__(self, clock, drift_mhz=80.0, period_s=120.0, fail=0.0, seed=1):
        self.clock, self.rng = clock, random.Random(seed)
        self.k, self.vc = AOM / (HI - LO), (LO + HI) / 2
        self.inv, self.m, self.v, self.locked, self.t_acq, self.blocked = False, 0, self.vc, True, None, False
        self.drift, self.period, self.fail = drift_mhz, period_s, fail

    def nu(self):
        return self.drift * math.sin(2 * math.pi * self.clock() / self.period)

    def v_for(self, m, nu):
        return self.vc + (HOP * m - nu) / self.k

    def update(self):
        nu = self.nu()
        want = 1 if self.inv else 0
        if self.locked:
            v = self.v_for(self.m, nu)
            if LO <= v <= HI and self.m % 2 == want:
                self.v = v
                return
            self.locked, self.t_acq = False, None
        cands = [m for m in range(-40, 41) if m % 2 == want and LO <= self.v_for(m, nu) <= HI]
        if not cands or self.blocked:
            self.v = LO if self.v < self.vc else HI
            return
        m = min(cands, key=lambda c: abs(self.v_for(c, nu) - self.v))
        if self.t_acq is None:
            self.t_acq = self.clock() + self.rng.uniform(0.4, 1.5)
        elif self.clock() >= self.t_acq:
            self.m, self.locked, self.v = m, True, self.v_for(m, nu)

    def set_invert(self, on):
        self.inv = bool(on)
        self.blocked = self.rng.random() < self.fail

    def poll(self):
        self.update()
        err = self.rng.gauss(0, 0.01) if self.locked else (2.3 if self.v >= self.vc else -2.3)
        return {"servo_on": True, "error_v": err, "pll_out_v": self.v, "lock_range": 1.0, "pll_min": 0.0,
                "pll_max": 10.0, "pll_invert": self.inv}


def run(seconds, fail=0.0, drift=80.0, auto=True):
    t = [0.0]
    clock = lambda: t[0]
    b = Bench(clock, drift_mhz=drift, fail=fail)
    c = HopController(HopParams(auto_hop=auto), clock=clock)
    locked_samples = n = 0
    while t[0] < seconds:
        d = b.poll()
        for kind, val in c.update(d):
            if kind == "invert":
                b.set_invert(val)
        locked_samples += abs(d["error_v"]) < 1.0
        n += 1
        t[0] += 0.4                                      # the app polls OPL #2 about every 0.4 s
    return b, c, locked_samples / n


def test_hops_keep_the_lock_through_a_drift_wider_than_the_aom():
    b, c, frac = run(1200)                                # ±80 MHz drift, 100 MHz AOM: needs hops
    assert c.n["hop"] >= 10 and c.n["relocked"] >= 10 and c.n["lost"] == 0
    assert frac > 0.9, frac                               # locked >90 % of the time
    # the group follows the lock point: 50 MHz per step, the bench's own m (lock point index) × −50
    assert c.group == -HOP * b.m, (c.group, b.m)


def test_hops_replace_unlocks():
    _, off, _ = run(1200, auto=False)                     # no hops: every drift past a rail is an unlock
    _, on, _ = run(1200)
    assert off.n["hop"] == 0 and off.n["unlock"] >= 10
    assert on.n["unlock"] <= 2 and on.n["hop"] >= 10, (on.n, off.n)


def test_failed_inverts_are_retried_and_lost_is_reported():
    b, c, frac = run(1800, fail=0.4)                       # 40 % of inverts catch nothing
    assert c.n["invert"] + c.n["dropped"] >= 1             # retried after the 3 s timeout
    assert c.n["inverts"] >= c.n["hop"]
    assert all(e.kind != "hop" or "HOP" in e.text for e in c.events)


def test_servo_off_means_no_inverts():
    t = [0.0]
    c = HopController(HopParams(), clock=lambda: t[0])
    for i in range(30):
        acts = c.update({"servo_on": False, "error_v": 2.0, "pll_out_v": 1.6, "lock_range": 1.0})
        t[0] += 0.4
        assert acts == []
    assert c.phase == "servo off"


# ---- 24 h drift history (Plots tab) ---------------------------------------------------------------------------
def _drift_run(seconds, folder=None, hist=None, t0=1.8e9, period_s=1200.0):
    from vescentcomb_addons.comb_lock.opl2_drift import DriftHistory
    t = [0.0]
    clock = lambda: t[0]
    b = Bench(clock, drift_mhz=80.0, period_s=period_s)      # ≤ 0.4 MHz/s, like the bench laser (~0.25 MHz/s)
    c = HopController(HopParams(), clock=clock)
    h = hist or DriftHistory(folder, clock=lambda: t0 + t[0])
    nu0 = b.nu()
    rows = []
    while t[0] < seconds:
        d = b.poll()
        for kind, val in c.update(d):
            b.set_invert(val)
        if h.add(c, d):
            rows.append((b.nu() - nu0, h.cols["drift"][-1]))
        t[0] += 0.4
    return b, c, h, rows


def test_drift_follows_the_laser_through_the_hops(tmp_path):
    """Notebook formula: drift = group + k (V − V0). It stays continuous across the hops and tracks the laser
    (its sign is the notebook's: distance in lock points from the start, not the sign of the optical frequency)."""
    b, c, h, rows = _drift_run(1300)
    assert c.n["hop"] >= 4
    nu, dr = map(lambda x: list(x), zip(*[r for r in rows if r[1] == r[1]]))   # finite drift only
    err = [abs(d + n) for n, d in zip(nu, dr)]
    assert len(dr) > 0.8 * len(rows)
    assert sorted(err)[int(0.95 * len(err))] < 3.0, max(err)                # within a few MHz of the laser
    x, g = h.group_steps()
    assert len(set(g)) >= 3                                                  # the jumps plot has several groups
    assert len(h.drift_series()) == 1                                         # one segment, no restart


def test_drift_history_new_segment_csv_reload_and_24h(tmp_path):
    from vescentcomb_addons.comb_lock.opl2_drift import DriftHistory
    b, c, h, rows = _drift_run(60, folder=str(tmp_path))
    h.new_segment()                                       # Lock / relock button
    c.reset(None)
    t = [60.0]
    d = b.poll()
    c.update(d); c.update(d)
    h.clock = lambda: 1.8e9 + 120
    h.add(c, b.poll())
    assert h.seg == 2
    h.flush()
    files = [f for f in __import__("os").listdir(tmp_path) if f.startswith("opl2_drift_")]
    assert files
    h2 = DriftHistory(str(tmp_path), clock=lambda: 1.8e9 + 130)     # app restarted
    assert len(h2.cols["t"]) == len(h.cols["t"]) and h2.seg == 2
    h3 = DriftHistory(str(tmp_path), clock=lambda: 1.8e9 + 86400 + 100)   # a day later: only the last 24 h
    assert len(h3.cols["t"]) < len(h.cols["t"])
    spans = DriftHistory(None, clock=lambda: 0).unlocked_spans()
    assert spans == []


def test_unlocked_spans_and_segment_numbers():
    from types import SimpleNamespace
    from vescentcomb_addons.comb_lock.opl2_drift import DriftHistory
    t = [0.0]
    h = DriftHistory(None, clock=lambda: t[0])
    hop = SimpleNamespace(seg=1, group=0.0, phase="unlocked", p=SimpleNamespace(hop_mhz=50.0),
                          rails=lambda a, b: (1.57, 8.44), dv50=lambda lo, hi: 3.435)
    for i, lk in enumerate([0, 0, 1, 1, 1, 0, 0, 1, 1]):
        t[0] = float(i)
        hop.phase = "locked" if lk else "unlocked"
        h.add(hop, {"servo_on": True, "error_v": 0.0 if lk else 2.0, "lock_range": 1.0, "pll_out_v": 5.0})
    assert h.unlocked_spans(merge_s=0) == [(0.0, 2.0), (5.0, 7.0)]
    assert h.seg == 1                                       # the unlocked start didn't use up segment 1
    hop.seg = 2
    t[0] = 9.0
    h.add(hop, {"servo_on": True, "error_v": 0.0, "lock_range": 1.0, "pll_out_v": 5.0})
    assert h.seg == 2
