"""Comb lock module: drivers, FPGA package, comb lock sequence, OPL auto-tune (simulated bench)."""
import os
import subprocess
import sys
import time

import numpy as np
import pytest

from vescentcomb import SafetyError

HERE = os.path.dirname(os.path.abspath(__file__))
PROFILE = {"ceo.kp": -64.9, "ceo.fd": 1.15e5, "clock.source": "external"}


def _fast(**kw):
    from vescentcomb_addons.comb_lock import LockParams
    return LockParams(poll_s=0.05, confirm_dwell_s=0.2, post_servo_wait_s=0.2, **kw)


# ---- drivers -------------------------------------------------------------------------------------
def test_ffc_reads_and_guards(bench):
    assert bench.ffc.mode_locked()
    assert "cav_setpoint" in bench.ffc.snapshot()
    with pytest.raises((SafetyError, ValueError)):
        bench.ffc.set_cav_setpoint(80.0)          # outside 15–45 °C


def test_opl_limits_identity_and_restore(bench):
    o = bench.opl1
    assert o.identify().serial == "OPL-0001"
    o.set_pll_limits(-12.0, 12.0, 0.0)
    with pytest.raises((SafetyError, ValueError)):
        o.set_pll_limits(-13.0, 12.0, 0.0)
    o.set_servo(False)
    o.restore(dict(o.snapshot(), servo_on=True))
    assert not o.servo_on()


# ---- FPGA ----------------------------------------------------------------------------------------
def test_fpga_package_matches_vescent_gui_register_for_register():
    r = subprocess.run([sys.executable, os.path.join(HERE, "fpga", "verify_against_gui.py"),
                        os.path.join(HERE, "fpga", "rec_gui_ucf.json")], capture_output=True, text=True, timeout=300)
    assert "RESULT: MATCH" in r.stdout, r.stdout + r.stderr


def test_fpga_attach_reads_box_in_gui_units(bench):
    s = bench.fpga.attach()
    assert s["clock.source"] == "external" and s["clock.fs_hz"] == 125e6
    assert s["ceo.kp"] == -64.9 and s["ceo.fi"] == 4e4 and s["ceo.fd"] == 1.15e5
    assert s["ceo.ref_freq_hz"] == 21.4e6 and s["ceo.locked"]


def test_fpga_profile_diff_and_write(bench):
    f = bench.fpga
    prof = dict(f.attach(), **{"ceo.kp": -62.0, "ceo.ref_freq_hz": 21.6e6})
    rows = f.compare(prof)
    assert {r["key"] for r in rows} == {"ceo.kp", "ceo.ref_freq_hz"}
    with pytest.raises(SafetyError):
        f.set_value("ceo.ref_freq_hz", 21.6e6)    # lock-affecting while locked
    assert set(f.apply_differences(rows, allow_unlock=True).values()) == {"ok"}
    s = f.settings()
    assert s["ceo.kp"] == -62.0 and s["ceo.fi"] == 4e4 and s["ceo.locked"]
    assert f.compare(prof) == []


def test_fpga_spectrum_band_and_phase(bench):
    f = bench.fpga
    f.attach()
    lo, fc, hi = f.filter_band("ceo")
    assert lo < fc < hi and abs(fc - 21.4e6) < 1
    fr, p = f.spectrum(0, 16384, 2)
    assert abs(fr[np.argmax(p[5:]) + 5] - 21.4e6) < 50e3
    ok, ph = f.lock_and_verify("ceo", settle_s=0.05)
    assert ok and ph < 1.0


# ---- sequences -----------------------------------------------------------------------------------
def test_comb_lock_sequence_locks_opl1(bench):
    from vescentcomb_addons.comb_lock import LockSequence
    seq = LockSequence(bench.devices, _fast(), fpga_profile=PROFILE, ask=lambda q, rows=None: True)
    assert seq.run()
    assert bench.opl1.servo_on() and bench.ffc.slow_servo_on()
    assert abs(bench.opl1.beat_error_hz(31e-6)) < 8


def test_dry_run_changes_nothing(bench):
    from vescentcomb_addons.comb_lock import LockSequence
    t0 = bench.ffc.cav_setpoint()
    LockSequence(bench.devices, _fast(dry_run=True), fpga_profile=PROFILE).run()
    assert not bench.opl1.servo_on() and bench.ffc.cav_setpoint() == t0


def test_dac0_off_center_recenters_and_relocks(bench):
    """DAC0 beyond the limit -> f_ceo + OPL #1 unlocked, DAC0 to 0 V, sequence runs again."""
    from vescentcomb_addons.comb_lock import LockSequence
    from vescentcomb_addons.comb_lock.gps_lock import lock_problems
    seq = LockSequence(bench.devices, _fast(relock_wait_s=0.1), fpga_profile=PROFILE)
    assert seq.run()
    f = bench.fpga
    p = _fast(dac0_max_frac=-1.0)                     # any DAC0 position now counts as off center
    probs = lock_problems(bench.devices, p, {"fceo": True, "opl1": True, "slow": True})
    assert any(k == "dac0" for k, _ in probs)
    seq2 = LockSequence(bench.devices, _fast(dac0_max_frac=0.15, relock_wait_s=0.1), fpga_profile=PROFILE)
    from vescentcomb_addons.comb_lock.gps_lock import recover
    recover(bench.devices, seq2.p, {"dac0"}, print)
    assert not f.is_locked("ceo") and not bench.opl1.servo_on()
    assert abs(f.dac_position(0)["v"]) < 0.05
    assert seq2.run() and f.is_locked("ceo") and bench.opl1.servo_on()


def test_blank_fpga_gets_the_config_pushed(bench, monkeypatch):
    """After a power-up the f_ceo loop reads zeros: the sequence pushes the XML (from disk) and carries on."""
    from vescentcomb_addons.comb_lock import LockSequence
    fpga = bench.devices["fpga"]
    states = iter(["reference 0 Hz and gains P, I, D all 0", ""])
    monkeypatch.setattr(fpga, "unconfigured", lambda loop="ceo": next(states))
    pushed, asked = [], []
    monkeypatch.setattr(fpga, "push_config_file", lambda path=None, clock=("external", 20e6): pushed.append(path))
    seq = LockSequence(bench.devices, _fast(), fpga_profile=PROFILE,
                       ask=lambda q, rows=None: asked.append(q) or True)
    told = []
    seq.on_fpga_pushed = lambda: told.append(1)                               # the FPGA page re-reads on this
    assert seq.run(), {k: (s.status, s.detail) for k, s in seq.steps.items()}
    assert pushed == [None] and any("reads zeros" in q for q in asked)       # asked first (ask_before_fpga_write)
    assert told == [1]
    assert "pushed UCF_FFC-100_Parameters.xml" in seq.steps["fpga_attach"].detail


def test_blank_fpga_push_declined_stops(bench, monkeypatch):
    from vescentcomb_addons.comb_lock import LockSequence
    fpga = bench.devices["fpga"]
    monkeypatch.setattr(fpga, "unconfigured", lambda loop="ceo": "reference 0 Hz")
    pushed = []
    monkeypatch.setattr(fpga, "push_config_file", lambda *a, **k: pushed.append(1))
    seq = LockSequence(bench.devices, _fast(), fpga_profile=PROFILE, ask=lambda q, rows=None: False)
    assert not seq.run() and not pushed
    assert seq.steps["fpga_attach"].status == "fail" and "declined" in seq.steps["fpga_attach"].detail


def test_pzt_off_is_set_to_full_range_before_locking(bench):
    from vescentcomb_addons.comb_lock import LockSequence
    ffc = bench.devices["ffc"]
    ffc.set_pzt_mode(0)
    assert ffc.pzt_mode()[0] == 0
    seq = LockSequence(bench.devices, _fast(), fpga_profile=PROFILE, ask=lambda q, rows=None: True)
    assert seq.run()
    assert ffc.pzt_mode()[0] == 2 and "PZT off → full range ×10" in seq.steps["pre"].detail


def test_unconfigured_detects_zeros(bench):
    fpga = bench.devices["fpga"]
    fpga.attach()
    assert fpga.unconfigured("ceo") == ""                      # simulator boots configured
    sl = fpga.impl.sl
    orig_ref, orig_pll = sl.get_ddc0_ref_freq_from_RAM, sl.pll[0].get_pll_settings
    sl.get_ddc0_ref_freq_from_RAM = lambda: 0.0                 # like a box just powered up
    sl.pll[0].get_pll_settings = lambda _sl: (0, 0, 0, 0, 0, False)
    try:
        why = fpga.unconfigured("ceo")
        assert "reference 0 Hz" in why and "gains P, I, D all 0" in why
    finally:
        sl.get_ddc0_ref_freq_from_RAM, sl.pll[0].get_pll_settings = orig_ref, orig_pll



def test_counter_offset_learned_while_locked(tmp_path):
    import random
    from vescentcomb.settings import Settings
    from vescentcomb_addons.comb_lock.counter_offset import CounterOffsetLearner
    s = Settings(tmp_path / "s.json", autosave=False)
    L = CounterOffsetLearner(s)
    rnd = random.Random(3)
    poll = lambda raw, **kw: dict(dict(servo_on=True, target_beatnote=100.0, beatnote=100.0 - raw / 1e6,
                                       pll_out_v=5.0, pll_min=3.0, pll_max=10.0), **kw)
    t = 1000.0
    for _ in range(70):                                   # 70 s locked, counter reads 13 Hz off, ±2 Hz jitter
        t += 1
        L.update(poll(13.0 + rnd.uniform(-2, 2)), now=t)
    assert abs(L.offset_hz - 13.0) < 0.6
    assert abs(L.error_hz(poll(13.0))) < 0.6              # shown as ~0 Hz while locked
    assert not L.is_locked(poll(13.0, pll_out_v=9.99))     # railed is not locked
    assert not L.is_locked(poll(13.0, servo_on=False))
    L.update(poll(13.0, servo_on=False), now=t + 1)
    assert L.locked_since is None and L.offset_hz is not None   # kept (saved) after an unlock



def test_sequence_brings_the_laser_up_from_off_or_standby(bench):
    """Laser OFF/STANDBY: setpoint := cavity temp, STANDBY, wait, LASER ON, wait for mode-lock, then lock."""
    from vescentcomb_addons.comb_lock import LockSequence
    ffc = bench.devices["ffc"]
    for start in (0, 1):
        if ffc.get_state() == 2:
            ffc.set_state(1)
        if start == 0:
            ffc.set_state(0)
        assert ffc.get_state() == start
        sent = []
        orig = ffc.set_cav_setpoint
        ffc.set_cav_setpoint = lambda v: (sent.append(v), orig(v))[1]
        seq = LockSequence(bench.devices, _fast(standby_wait_s=0.2, modelock_timeout_s=10), fpga_profile=PROFILE,
                           ask=lambda q, rows=None: True)
        before = ffc.cav_temp()
        ok = seq.run()
        ffc.set_cav_setpoint = orig
        assert ok, {k: (st.status, st.detail) for k, st in seq.steps.items()}
        assert ffc.get_state() == 2 and ffc.mode_locked()
        assert sent and abs(sent[0] - before) < 0.01                # first: setpoint := cavity temp (then the walk)
        assert "laser ON ✓" in seq.steps["pre"].detail


def test_laser_that_never_mode_locks_stops_the_sequence(bench):
    from vescentcomb_addons.comb_lock import LockSequence
    ffc = bench.devices["ffc"]
    ffc.set_state(1)
    orig = ffc.mode_locked
    ffc.mode_locked = lambda: False
    seq = LockSequence(bench.devices, _fast(standby_wait_s=0.1, modelock_timeout_s=1), fpga_profile=PROFILE,
                       ask=lambda q, rows=None: True)
    assert not seq.run()
    ffc.mode_locked = orig
    assert seq.steps["pre"].status == "fail" and "not mode-locked after 1 s" in seq.steps["pre"].detail


def test_slow_servo_is_re_engaged_when_the_flag_already_reads_on(bench):
    from vescentcomb_addons.comb_lock import LockSequence
    ffc = bench.devices["ffc"]
    if ffc.get_state() != 2:
        ffc.set_state(1) if ffc.get_state() == 0 else None
        ffc.set_state(2)
    ffc.set_slow_servo(True)                                       # flag ON from a previous session
    calls = []
    orig = ffc.set_slow_servo
    ffc.set_slow_servo = lambda on: (calls.append(bool(on)), orig(on))[1]
    seq = LockSequence(bench.devices, _fast(), fpga_profile=PROFILE, ask=lambda q, rows=None: True)
    assert seq.run(), {k: (st.status, st.detail) for k, st in seq.steps.items()}
    ffc.set_slow_servo = orig
    assert calls[-2:] == [False, True] and "re-engaged" in seq.steps["slow_servo"].detail


def test_watchdog_opl1_range_rail_and_osc_mod_checks(bench):
    from vescentcomb_addons.comb_lock import LockSequence
    from vescentcomb_addons.comb_lock.gps_lock import LockParams, lock_problems
    seq = LockSequence(bench.devices, _fast(), fpga_profile=PROFILE, ask=lambda q, rows=None: True)
    assert seq.run()
    want = {"fceo": True, "opl1": True, "slow": True}
    p = LockParams()
    assert lock_problems(bench.devices, p, want) == []                      # locked: nothing wrong
    opl1 = bench.devices["opl1"]
    model = bench.world.opl1 if hasattr(bench, "world") else None
    orig = opl1.read_voltage
    opl1.read_voltage = lambda ch: 9.8 if ch == "pll_out" else orig(ch)     # PLL near the upper rail (0–10 V)
    msgs = [m for _, m in lock_problems(bench.devices, p, want)]
    assert any("close to the upper rail" in m for m in msgs), msgs
    opl1.read_voltage = lambda ch: 0.5 if ch == "error" else orig(ch)        # error outside LOCKRNG 0.1 V
    msgs = [m for _, m in lock_problems(bench.devices, p, want)]
    assert any("outside the lock range" in m for m in msgs), msgs
    opl1.read_voltage = orig
    fpga = bench.devices["fpga"]
    o = fpga.dac_position
    fpga.dac_position = lambda ch=0: {"v": 8.5, "off_center": 0.85}
    assert any("OSC MOD (DAC0) close to a rail" in m for _, m in lock_problems(bench.devices, p, want))
    fpga.dac_position = o


def test_watchdog_turns_the_slow_servo_back_on_without_a_relock(bench):
    from vescentcomb_addons.comb_lock import LockSequence
    from vescentcomb_addons.comb_lock.gps_lock import LockWatchdog
    assert LockSequence(bench.devices, _fast(), fpga_profile=PROFILE, ask=lambda q, rows=None: True).run()
    ffc = bench.devices["ffc"]
    ffc.set_slow_servo(False)                                  # dropped overnight, everything else locked
    runs, logs = [], []
    wd = LockWatchdog(bench.devices, lambda: _fast(), lambda: runs.append(1) or True, on_log=logs.append,
                      period_s=0.2, lost_s=0.5)
    wd.start()
    t = time.time()
    while time.time() - t < 8 and not any("turned it back on" in m for m in logs):
        time.sleep(0.1)
    wd.stop()
    assert ffc.slow_servo_on() and runs == [], (logs, runs)   # back on, and no relock was run
    assert any("turned it back on" in m for m in logs), logs
