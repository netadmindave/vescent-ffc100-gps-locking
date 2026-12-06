"""Watchdog starts once FFC + OPL #1 connect (the box is restored before they do); its settings apply live;
table cells are centred."""
import time


def _pump(app, sec, until=lambda: False):
    t = time.time()
    while time.time() - t < sec and not until():
        app.processEvents()
        time.sleep(0.02)


def test_watchdog_waits_then_starts_and_settings_apply(world, tmp_path):
    from PySide6.QtWidgets import QApplication
    from vescentcomb import discovery
    from vescentcomb.gui.main_window import MainWindow
    from vescentcomb.settings import Settings
    app = QApplication.instance() or QApplication([])
    s = Settings(tmp_path / "s.json", autosave=False)
    s.set("addons.dirs", [])
    s.set("ui.lock.watchdog", True)                     # ticked last time: NOT restored any more
    win = MainWindow(s, simulated=True)
    page = next(p for p in win.pages.values() if hasattr(p, "_wd_sync"))
    assert not page.ck_wd.isChecked() and page.wd is None
    assert win.wd_box.val.text() == "OFF"                # top-bar box
    page.ck_wd.setChecked(True)                          # you tick it before the instruments connect
    assert page.wd is None and "waiting" in page.pill_wd.text().lower()
    res = discovery.assign_roles(discovery.scan_all(), {})
    win.connect_found({r: res.assignments[r] for r in ("ffc", "opl1")}, res)
    _pump(app, 8, lambda: page.wd is not None)
    assert page.wd is not None and page.wd.thread.is_alive()   # started once they connected
    page.wd_period.setValue(2.0)
    page.wd_slow.setChecked(False)
    page.wd_dac0.setChecked(False)
    assert page.wd.period_s == 2.0 and page.wd.watch["slow"] is False and page.wd.dac0_immediate is False
    assert page.wd._want()["slow"] is False
    win.hub.detach("opl1")
    _pump(app, 5, lambda: page.wd is None)
    assert page.wd is None and "waiting" in page.pill_wd.text().lower()
    win.close()
    _pump(app, 0.3)


def test_tables_are_centred(all_addons):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication, QStyleOptionViewItem
    from vescentcomb.gui import widgets as W
    app = QApplication.instance() or QApplication([])
    t = W.table(["Stage", "Actual", "Error"])
    W.set_row(t, 0, ["Oscillator", "25.0000", "-0.6553"])
    opt = QStyleOptionViewItem()
    t.itemDelegate().initStyleOption(opt, t.model().index(0, 1))
    assert opt.displayAlignment == Qt.AlignCenter


def test_history_keeps_one_hour_and_session_extremes(all_addons, monkeypatch):
    from vescentcomb.gui import widgets as W
    clock = [1000.0]
    monkeypatch.setattr(W.time, "time", lambda: clock[0])
    h = W.History()
    for i in range(7200):                      # two hours at 1 Hz
        clock[0] += 1.0
        h.add(x=float(i))
    t, y = h.series("x")
    assert len(t) <= 3601 and t.min() >= -60.0 and y.min() >= 3599     # only the last hour is kept
    assert h.extremes("x") == (0.0, 7199.0)                             # min / max since the session started



def test_time_axis_grows_and_freshness(all_addons):
    import numpy as np
    from PySide6.QtWidgets import QApplication
    from vescentcomb.gui import widgets as W
    app = QApplication.instance() or QApplication([])
    p = W.time_plot(W.plot(200))
    c = p.plot()
    c.setData(np.linspace(-5, 0, 50), np.ones(50))
    W.fit_time(p)
    assert abs(p.getPlotItem().viewRange()[0][0] + 5) < 0.01          # 5 min of data → 5 min shown
    c.setData(np.linspace(-90, 0, 50), np.ones(50))
    W.fit_time(p)
    assert abs(p.getPlotItem().viewRange()[0][0] + 60) < 0.01         # never more than an hour
    f = W.Freshness(p)
    assert f.text() == "not updated yet"
    f.mark()
    assert f.text() == "updated 0 s ago"
    assert W.Freshness.ago(125) == "2 min ago" and W.Freshness.ago(7300) == "2.0 h ago"



def test_hour_and_day_extremes(all_addons, monkeypatch):
    from vescentcomb.gui import widgets as W
    clock = [100000.0]
    monkeypatch.setattr(W.time, "time", lambda: clock[0])
    h = W.History()
    for i in range(7200):                       # two hours at 1 Hz, rising
        clock[0] += 1.0
        h.add(x=float(i))
    assert h.extremes_hour("x")[0] >= 3599 and h.extremes_hour("x")[1] == 7199.0
    assert h.extremes_day("x") == (0.0, 7199.0) and h.day_label() == "session 2.0 h"


def test_counter_offset_learned_while_locked_for_display(all_addons, tmp_path):
    from vescentcomb.settings import Settings
    from vescentcomb_addons.comb_lock.counter_offset import CounterOffsetLearner
    s = Settings(tmp_path / "s.json", autosave=False)
    L = CounterOffsetLearner(s, min_locked_s=60)
    locked = lambda b: {"servo_on": True, "beatnote": b, "target_beatnote": 100.0, "pll_out_v": 5.0,
                        "pll_min": 0.0, "pll_max": 10.0}
    # counter reads 13 Hz low while locked (the bench case); before learning the configured 31 Hz is used
    assert abs(L.error_hz(locked(100.0 - 13e-6)) - (13 - 31)) < 1e-6
    for i in range(70):
        L.update(locked(100.0 - 13e-6), now=1000.0 + i)
    assert abs(L.offset_hz - 13.0) < 0.01 and abs(L.error_hz(locked(100.0 - 13e-6))) < 1e-6   # 0 Hz while locked
    railed = dict(locked(100.0 - 50e-6), pll_out_v=9.99)
    L.update(railed, now=2000.0)                     # railed: not locked, nothing learned from it
    assert abs(L.offset_hz - 13.0) < 0.01
    assert s.get("ui.lock.counter_offset_hz", 31.0) == 31.0          # the lock's own offset is untouched


def test_inset_hour_and_day_extremes(all_addons, monkeypatch):
    from PySide6.QtWidgets import QApplication
    from vescentcomb.gui import widgets as W
    app = QApplication.instance() or QApplication([])
    clock = [100000.0]
    monkeypatch.setattr(W.time, "time", lambda: clock[0])
    h = W.History()
    for i in range(3 * 3600):                     # 3 h: a spike in the first hour, small values since
        clock[0] += 1
        h.add(x=50.0 if i == 100 else (i % 7) - 3.0)
    assert h.extremes_hour("x") == (-3.0, 3.0) and h.extremes_day("x") == (-3.0, 50.0)
    p = W.plot(200)
    ins = W.Inset(p, "{:+.1f}", "Hz")
    ins.show_from(h, "x", "counter offset +13.00 Hz (learned while locked)")
    lines = ins.text().splitlines()
    assert lines[0].startswith("last hour") and "+3.0" in lines[0]
    assert lines[1].startswith("session 3.0 h") and "+50.0" in lines[1] and "learned" in lines[2]



def test_watchdog_on_after_your_lock_run_and_tabs(world, tmp_path):
    from PySide6.QtWidgets import QApplication
    from vescentcomb import discovery
    from vescentcomb.gui.main_window import MainWindow
    from vescentcomb.settings import Settings
    app = QApplication.instance() or QApplication([])
    s = Settings(tmp_path / "s.json", autosave=False)
    s.set("addons.dirs", [])
    win = MainWindow(s, simulated=True)
    page = next(p for p in win.pages.values() if hasattr(p, "_wd_sync"))
    assert [page.tabs.tabText(i) for i in range(page.tabs.count())] == ["Sequence", "Settings"]
    res = discovery.assign_roles(discovery.scan_all(), {})
    win.connect_found(res.assignments, res)
    _pump(app, 8, lambda: all(win.hub.has(r) for r in ("ffc", "opl1", "fpga")))
    assert not page.ck_wd.isChecked()                    # already connected/locked: not switched on by itself
    page._manual_run = True                              # what start() sets for a real (not dry) run
    page.seq = type("S", (), {"n_steps": 3, "thread_alive": lambda self: False})()
    page._on_finished(True)
    assert page.ck_wd.isChecked()                        # you ran the lock: watchdog on
    _pump(app, 3, lambda: win.wd_box.val.text().startswith("ON"))
    assert win.wd_box.val.text().startswith("ON")
    page.ck_wd.setChecked(False)
    win.close()
    _pump(app, 0.3)


def test_about_and_manual(all_addons):
    from PySide6.QtWidgets import QApplication, QTextBrowser
    from vescentcomb import _build
    from vescentcomb.gui.help import AboutDialog, ManualDialog, about_text
    app = QApplication.instance() or QApplication([])
    assert _build.info()["patch"] == _build.PATCH and "patch" in _build.summary()
    t = about_text()
    assert "Version" in t and f">{_build.PATCH}<" in t
    m = ManualDialog()
    texts = [b.toPlainText() for b in m.findChildren(QTextBrowser)]
    assert len(texts) >= 3 and any("Watchdog settings" in t for t in texts)   # the user guide, rendered
    AboutDialog().close()
    m.close()
