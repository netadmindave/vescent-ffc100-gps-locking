"""Data collection: one linked collection — all instruments start, sample on one clock and stop together;
if one can't run none run."""
import csv
import json
import os
import time

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


class FakeOPL:
    def __init__(self, t, query_s=0.05):
        self.t, self.calls, self.q = t, 0, query_s
        self.fail = False

    def read_beatnote(self):
        if self.fail:
            raise IOError("no reply")
        self.calls += 1
        self.t[0] += self.q
        return 100.0 + 0.001 * self.calls

    def read_voltage(self, name):
        if self.fail:
            raise IOError("no reply")
        self.t[0] += self.q
        return {"error": 0.01, "pll_out": 5.2}.get(name, 0.0)

    def servo_on(self):
        return True

    def get_lock_range(self):
        return 0.1


def _run(col, devs, t, step=0.005, until=None):
    """Each instrument reads on its own thread: a read takes its time without holding up the others."""
    done = col.__dict__.setdefault("_test_reads", {})     # instrument → (finish time, result or exception)
    while col.status == "running" and (until is None or t[0] < until):
        col.check_time()
        for i, (t_done, res) in list(done.items()):
            if t[0] >= t_done:
                del done[i]
                col.failed(i, res) if isinstance(res, Exception) else col.taken(i, res)
        for i, d in enumerate(devs):
            if col.status == "running" and col.due(i):
                col.runs[i].busy = True
                t0 = t[0]
                try:
                    res = col.runs[i].sample(d)
                except Exception as e:
                    res = e
                t_done, t[0] = t[0], t0                    # the read ran in parallel: put the clock back
                done[i] = (t_done, res)
        t[0] += step


def _cfgs():
    from vescentcomb_addons.comb_lock.collect import CollectConfig
    return [("OPL #1", CollectConfig("opl1", "sliceopl", ["beat_mhz", "error_v", "locked"])),
            ("OPL #2", CollectConfig("opl2", "sliceopl", ["beat_mhz", "pll_out_v"], average_n=2))]


def test_linked_collection_one_clock_one_file(tmp_path, all_addons):
    from vescentcomb_addons.comb_lock.collect import Collection
    t = [1.8e9]
    col = Collection(_cfgs(), str(tmp_path), "night run", interval_s=0.5, duration_s=5.0, clock=lambda: t[0])
    col.start({"opl1": {"BNTGT": 100.0}, "opl2": {"BNTGT": 30.0}})
    _run(col, [FakeOPL(t), FakeOPL(t)], t)
    assert col.status == "done" and col.planned_slots() == 11
    for r in col.runs:
        assert r.n + r.missed == 11 and r.missed == 0
    rows = list(csv.reader(open(col.path, encoding="utf-8")))
    head = rows[0]
    assert head[:3] == ["slot", "slot_time", "slot_t_unix"]
    assert "opl1.beat_mhz (MHz)" in head and "opl2.pll_out_v (V)" in head and "opl2.t_read" in head
    assert [int(r[0]) for r in rows[1:]] == list(range(11))                  # one row per slot, both instruments
    assert all(r[head.index("opl1.beat_mhz (MHz)")] and r[head.index("opl2.beat_mhz (MHz)")] for r in rows[1:])
    doc = json.load(open(col.settings_path, encoding="utf-8"))
    assert doc["settings_used"]["linked"] is True and len(doc["settings_used"]["instruments"]) == 2
    assert doc["instrument_settings_at_start"]["opl2"] == {"BNTGT": 30.0} and doc["result"]["status"] == "done"
    assert os.path.basename(col.path).startswith("night_run_") and len(os.listdir(tmp_path)) == 2


def test_slow_instrument_leaves_blanks_the_other_keeps_its_rate(tmp_path, all_addons):
    from vescentcomb_addons.comb_lock.collect import Collection
    t = [1.8e9]
    col = Collection(_cfgs(), str(tmp_path), interval_s=0.1, duration_s=3.0, clock=lambda: t[0])
    col.start()
    _run(col, [FakeOPL(t, 0.08), FakeOPL(t, 0.001)], t)    # OPL #1: 160 ms a sample > 100 ms slots
    a, b = col.runs
    assert col.status == "done" and a.missed > 0 and b.missed < 3
    assert a.n + a.missed == b.n + b.missed == col.planned_slots()
    rows = list(csv.reader(open(col.path, encoding="utf-8")))
    i1, i2 = rows[0].index("opl1.beat_mhz (MHz)"), rows[0].index("opl2.beat_mhz (MHz)")
    assert any(r[i1] == "" and r[i2] for r in rows[1:])     # a missed slot is blank for that instrument only


def test_one_failing_instrument_stops_the_whole_collection(tmp_path, all_addons):
    from vescentcomb_addons.comb_lock.collect import Collection
    t = [1.8e9]
    col = Collection(_cfgs(), str(tmp_path), interval_s=0.2, duration_s=0, clock=lambda: t[0])
    col.start()
    d1, d2 = FakeOPL(t), FakeOPL(t)
    _run(col, [d1, d2], t, until=t[0] + 2)
    assert col.status == "running" and col.progress() is None              # until stopped
    d2.fail = True
    _run(col, [d1, d2], t, until=t[0] + 5)
    assert col.status == "error" and "OPL #2" in col.detail and "stopped" in col.detail
    assert json.load(open(col.settings_path, encoding="utf-8"))["result"]["status"] == "error"


def test_check_ready_all_or_none(all_addons):
    from vescentcomb_addons.comb_lock.collect import CollectConfig, check_ready
    ok = [("A", CollectConfig("opl1", "sliceopl", ["beat_mhz"])), ("B", CollectConfig("laser", "hp8168",
                                                                                         ["power_w"]))]
    assert check_ready(ok, lambda r: True) == []
    why = check_ready(ok, lambda r: r != "laser")
    assert why == ["Instrument 2 (B): not connected"]
    bad = ok + [("", CollectConfig("", "", [])), ("C", CollectConfig("opl1", "sliceopl", []))]
    why = check_ready(bad, lambda r: True)
    assert "Instrument 3: choose an instrument" in why and any("no quantity" in w for w in why)
    assert any("chosen twice" in w for w in why)
    assert check_ready([], lambda r: True) == ["add at least one instrument"]


def _pump(app, sec, until=lambda: False):
    t = time.time()
    while time.time() - t < sec and not until():
        app.processEvents()
        time.sleep(0.01)


def test_page_all_or_none_then_linked_run(world, tmp_path):
    from PySide6.QtWidgets import QApplication
    from vescentcomb import discovery
    from vescentcomb.gui import widgets as W
    from vescentcomb.gui.main_window import MainWindow
    from vescentcomb.settings import Settings
    app = QApplication.instance() or QApplication([])
    s = Settings(tmp_path / "s.json", autosave=False)
    s.set("ui.data_dir", str(tmp_path))
    win = MainWindow(s, simulated=True)
    win.show()
    res = discovery.assign_roles(discovery.scan_all(), {})
    win.connect_found({r: res.assignments[r] for r in ("laser", "fpga")}, res)      # OPL #1 not connected
    _pump(app, 8, lambda: all(win.hub.has(r) for r in ("laser", "fpga")))
    page = win.pages["collect"]
    win.show_page("collect")
    c1 = page.cards[0]
    W.set_combo_data(c1.c_inst, "laser")
    _pump(app, 0.2)
    assert "wavelength_nm" in c1._checks and "beat_mhz" not in c1._checks      # the form follows the instrument
    c2 = page.add_card()
    W.set_combo_data(c2.c_inst, "fpga")
    _pump(app, 0.2)
    assert "phase_fmax_hz" in c2._opts
    c3 = page.add_card()
    W.set_combo_data(c3.c_inst, "opl1")                                       # not connected
    page.e_rate.setValue(4.0)
    page.e_m.setValue(0)
    page.e_s.setValue(3)
    page.e_name.setText("linked")
    page.start()
    _pump(app, 1)
    assert page.coll is None and "not connected" in page.l_why.text() and "None of the instruments" in \
        page.l_why.text()
    assert not os.path.exists(tmp_path / "collections") or not os.listdir(tmp_path / "collections")
    page.remove_card(c3)
    page.start()
    _pump(app, 3, lambda: page.coll is not None and page.coll.status == "running")
    col = page.coll
    assert col.status == "running" and not c1.form.isVisible() and "Settings used" in c1.l_used.text()
    assert not page.b_start.isEnabled() and not page.b_add.isEnabled()
    _pump(app, 8, lambda: col.status != "running")
    assert col.status == "done", (col.status, col.detail)
    assert all(r.n >= 10 for r in col.runs) and page.t.rowCount() == 2
    files = sorted(os.listdir(tmp_path / "collections"))
    assert len(files) == 2 and files[0].startswith("linked_") and files[0].endswith(".csv")
    rows = list(csv.reader(open(tmp_path / "collections" / files[0], encoding="utf-8")))
    assert any(h.startswith("laser.") for h in rows[0]) and any(h.startswith("fpga.") for h in rows[0])
    page.new_collection()
    assert c1.form.isVisible() and c1.role() == "laser" and page.e_rate.value() == 4.0   # settings kept
    win.close()
    _pump(app, 0.3)


def test_analyzer_and_scope_in_a_linked_collection(world, tmp_path):
    from vescentcomb import discovery
    from vescentcomb_addons.comb_lock.collect import CATALOG, Collection, CollectConfig
    res = discovery.assign_roles(discovery.scan_all(), {})
    sa = discovery.open_found(res.assignments["sa"])
    scope = discovery.open_found(res.assignments["scope"])
    world.laser_beat_hz = lambda: 30e6 + 2.0
    items = [("HP 8563E", CollectConfig("sa", "hp8563e", ["peak_hz", "peak_dbm", "counter_hz", "fwhm_hz", "ext_ref"],
                                        options={"sweep_each": 1.0, "counter_res_hz": 10.0})),
             ("Rigol", CollectConfig("scope", "rigol_mho5104", ["ch1_vpp", "ch1_freq", "ch2_vrms"]))]
    assert {c.key for c in CATALOG["hp8563e"][0]} >= {"peak_hz", "counter_hz", "fwhm_hz", "center_hz", "rbw_hz"}
    assert len(CATALOG["rigol_mho5104"][0]) == 40                       # 10 measurements × 4 channels
    col = Collection(items, str(tmp_path), "sa scope", interval_s=0.5, duration_s=2.0)
    col.start()
    while col.status == "running":
        col.check_time()
        for i, d in enumerate((sa, scope)):
            if col.status == "running" and col.due(i):
                col.runs[i].busy = True
                col.taken(i, col.runs[i].sample(d))
        time.sleep(0.01)
    assert col.status == "done" and all(r.n >= 4 for r in col.runs)
    a, b = col.runs
    assert abs(a.last["counter_hz"] - 30e6) < 20 and a.last["peak_dbm"] > -90 and b.last["ch1_vpp"] > 0
    rows = list(csv.reader(open(col.path, encoding="utf-8")))
    assert "sa.counter_hz (Hz)" in rows[0] and "scope.ch1_vpp (V)" in rows[0] and len(rows) >= 5
    sa.close()
    scope.close()
