"""OPL #2 lock watchdog logic, Clear data, the HP 8168D limits, sticky tabs, analyzer / scope only in\nData collection, freeze recorder."""
import os
import time

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def _wd(**kw):
    from vescentcomb_addons.comb_lock.laser_stability import Opl2Watchdog, WatchdogParams
    t = [0.0]
    w = Opl2Watchdog(WatchdogParams(enabled=True, **kw), clock=lambda: t[0])
    return w, t


LOCKED = {"servo_on": True, "error_v": 0.05, "lock_range": 1.0}
OUT = {"servo_on": True, "error_v": 2.3, "lock_range": 1.0}


def test_watchdog_relocks_only_after_the_lock_stays_out_of_range(all_addons):
    w, t = _wd(act_after_s=5.0, max_per_hour=2)
    assert w.check(LOCKED, 0.0) is None and w.state == "locked"
    acts = []
    for i in range(1, 50):                       # 0.5 s checks, out of range from t = 0.5 s
        t[0] = i * 0.5
        acts.append(w.check(OUT, t[0], hop_phase="unlocked"))
    assert acts.index("relock") == 10            # 5 s after it went out (t = 5.5 s)
    assert w.n["unlocks"] == 1 and acts.count("relock") == 2 and w.state.endswith("relock limit")


def test_watchdog_leaves_a_hop_alone_then_steps_in(all_addons):
    w, t = _wd(act_after_s=2.0, hop_grace_s=10.0)
    w.check(LOCKED, 0.0)
    acts = []
    for i in range(1, 30):
        t[0] = i * 0.5
        acts.append(w.check(OUT, t[0], hop_phase="hopping"))
    assert "relock" not in acts[:19]             # within the 10 s grace: the hop controller's job
    assert "relock" in acts[19:]


def test_watchdog_off_servo_off_stale_and_relocking(all_addons):
    from vescentcomb_addons.comb_lock.laser_stability import Opl2Watchdog
    w = Opl2Watchdog()
    assert w.check(OUT, 0.0) is None and w.state == "off"
    w, t = _wd(act_after_s=0.5)
    assert w.check({"servo_on": False, "error_v": 3.0, "lock_range": 1.0}, 0.0) is None and w.state == "servo off"
    t[0] = 10.0
    assert w.check(OUT, 5.0) is None and w.state == "no data"          # reading 5 s old
    assert w.check(OUT, 10.0, relocking=True) is None and w.state == "relocking"


def test_clear_data_restarts_the_plots_but_keeps_the_files(tmp_path, all_addons):
    from types import SimpleNamespace
    from vescentcomb_addons.comb_lock.opl2_drift import DriftHistory
    t = [1.8e9]
    h = DriftHistory(str(tmp_path), clock=lambda: t[0])
    hop = SimpleNamespace(seg=1, group=0.0, phase="locked", p=SimpleNamespace(hop_mhz=50.0),
                          rails=lambda a, b: (1.57, 8.44), dv50=lambda lo, hi: 3.435)
    for i in range(20):
        t[0] += 1
        h.add(hop, {"servo_on": True, "error_v": 0.0, "lock_range": 1.0, "pll_out_v": 5.0 + 0.01 * i})
    seg0 = h.seg
    t_clear = t[0] + 0.5
    h.clear(t_clear)
    assert len(h.cols["t"]) == 0 and h.seg == seg0 + 1
    t[0] += 1
    h.add(hop, {"servo_on": True, "error_v": 0.0, "lock_range": 1.0, "pll_out_v": 6.0})
    assert h.seg == seg0 + 1 and h.cols["drift"][-1] == 0.0           # starts again at 0, one new segment
    h.flush()
    assert len(DriftHistory(str(tmp_path), clock=lambda: t[0], since=t_clear).cols["t"]) == 1
    assert len(DriftHistory(str(tmp_path), clock=lambda: t[0]).cols["t"]) == 21    # the CSV kept everything


def test_hp8168d_577_uw_and_0_1_nm_steps(world, all_addons):
    from vescentcomb import discovery
    from vescentcomb.core.base import SafetyError
    res = discovery.assign_roles(discovery.scan_all(), {})
    d = discovery.open_found(res.assignments["laser"])
    d.grid_nm = 0.001                                         # an old finer setting can't make it move finer
    assert abs(d.set_wavelength_nm(1550.137) - 1550.1) < 1e-6
    assert abs(d.set_power_w(577e-6) - 577e-6) < 1e-9
    with pytest.raises(SafetyError):
        d.set_power_w(600e-6)
    # no attenuator (option 003) in *OPT?: its three settings aren't offered (they never reply)
    keys = [o.key for o in d.options()]
    assert "att_db" not in keys and "power_w" in keys
    vals = d.read_options()
    assert all(v is not None for k, v in vals.items() if k != "_errors"), [k for k, v in vals.items() if v is None]
    d.close()


def test_laser_page_limits_and_no_comb_tooth(world, tmp_path, all_addons):
    from PySide6.QtWidgets import QApplication
    from vescentcomb.gui.main_window import MainWindow
    from vescentcomb.settings import Settings
    app = QApplication.instance() or QApplication([])
    s = Settings(tmp_path / "s.json", autosave=False)
    win = MainWindow(s, simulated=True)
    lp = win.pages["laser"]
    assert not hasattr(lp, "pill_tooth")
    assert lp.e_dbm.maximum() <= -2.38 and lp.e_wl.singleStep() == 0.1 and lp.s_step.minimum() == 0.1
    assert lp.grid_nm == 0.1 and not lp.f_grid.isVisibleTo(lp)
    hits = []
    win.show_page = lambda key: hits.append(key)
    for b in lp.findChildren(__import__("PySide6.QtWidgets", fromlist=["QPushButton"]).QPushButton):
        if b.text() == "Laser stability":
            b.click()
    assert hits == ["stability"]
    win.close()


def test_sticky_tabs_follow_the_scroll(world, tmp_path, all_addons):
    from PySide6.QtWidgets import QApplication
    from vescentcomb.gui.main_window import MainWindow
    from vescentcomb.settings import Settings
    app = QApplication.instance() or QApplication([])
    s = Settings(tmp_path / "s.json", autosave=False)
    win = MainWindow(s, simulated=True)
    win.resize(1400, 700)
    win.show()
    win.show_page("opl1")
    page = win.pages["opl1"]
    for _ in range(20):
        app.processEvents()
        time.sleep(0.01)
    sb = page.scroll_area.verticalScrollBar()
    sb.setValue(0)
    page._update_sticky()
    assert page._sticky is None or not page._sticky_box.isVisible()
    real_y = page.tabs.tabBar().mapTo(page._inner, __import__("PySide6.QtCore", fromlist=["QPoint"]).QPoint(0, 0)).y()
    sb.setValue(real_y + 120)                                 # tabs scrolled out of view, their contents still shown
    app.processEvents()
    page._update_sticky()
    assert page._sticky_box.isVisible()
    assert [page._sticky.tabText(i) for i in range(page._sticky.count())] == \
        [page.tabs.tabText(i) for i in range(page.tabs.count())]
    page._sticky.setCurrentIndex(1)                           # clicking the pinned tab switches the page's tab
    assert page.tabs.currentIndex() == 1
    sb.setValue(0)
    app.processEvents()
    page._update_sticky()
    assert not page._sticky_box.isVisible()
    win.close()


def test_watchdog_does_not_count_a_hop_as_an_unlock(all_addons):
    w, t = _wd(act_after_s=5.0, hop_grace_s=10.0)
    w.check(LOCKED, 0.0)
    for i in range(1, 4):                        # 1.5 s mid-hop, then locked again
        t[0] = i * 0.5
        w.check(OUT, t[0], hop_phase="hopping")
    t[0] = 2.0
    w.check(LOCKED, t[0])
    assert w.n["unlocks"] == 0 and w.state == "locked"


def test_analyzer_and_scope_only_for_data_collection_and_one_hour_plots(world, tmp_path, all_addons):
    from vescentcomb.addonkit import REGISTRY
    from vescentcomb import discovery
    for role in ("sa", "scope"):                                         # connectable, offered by nothing else
        assert role in REGISTRY.roles and not tuple(REGISTRY.roles[role].capabilities)
        assert not REGISTRY.roles[role].bench_row
        assert not any(p.role == role for p in REGISTRY.pages)
        assert role not in REGISTRY.summaries
        assert not any(r.role == role for r in REGISTRY.references)
        assert not any(getattr(c, "role", None) == role for c in getattr(REGISTRY, "chain_pills", []))
    assert not REGISTRY.on_connect.get("hp8563e") and not REGISTRY.on_connect.get("rigol_mho5104")
    res = discovery.assign_roles(discovery.scan_all(), {})
    assert {"sa", "scope"} <= set(res.assignments)
    from PySide6.QtWidgets import QApplication
    from vescentcomb.gui.main_window import MainWindow
    from vescentcomb.settings import Settings
    app = QApplication.instance() or QApplication([])
    s = Settings(tmp_path / "s.json", autosave=False)
    s.set("ui.data_dir", str(tmp_path))
    win = MainWindow(s, simulated=True)
    st, o = win.pages["stability"], win.pages["opl2"]
    assert o.drift.keep_s == 3600 and not hasattr(st, "p_beat") and not hasattr(st, "ck_sa")
    assert abs(st.t_min() - (time.time() - 3600)) < 5                    # the plots show the last hour
    tabs = [o.tabs.tabText(i) for i in range(o.tabs.count())]
    assert not any("8563" in t or "Beat monitor" in t for t in tabs)
    assert {"sa", "scope"} <= set(win.pages["collect"].collectable_roles())
    win.close()


def test_freeze_recorder_saves_thread_stacks(tmp_path):
    from PySide6.QtWidgets import QApplication
    from vescentcomb.gui.stall_monitor import StallMonitor
    from vescentcomb.gui import log_window
    app = QApplication.instance() or QApplication([])
    m = StallMonitor(str(tmp_path), stall_s=1.5, repeat_s=60)
    for _ in range(4):
        app.processEvents()
        time.sleep(0.1)
    time.sleep(3.2)                                       # the GUI thread hangs
    for _ in range(20):
        app.processEvents()
        time.sleep(0.1)
    files = [f for f in os.listdir(tmp_path) if f.startswith("freeze_")]
    assert len(files) == 1
    txt = open(tmp_path / files[0], encoding="utf-8").read()
    assert "GUI thread" in txt and "test_freeze_recorder_saves_thread_stacks" in txt   # where it was stuck
    assert m.hiccups >= 1 and m.longest_s >= 2.5
    assert any("not responding" in line[3] for line in list(log_window.BUFFER.lines)[-20:])
    m.stop()
