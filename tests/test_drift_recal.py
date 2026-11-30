"""Daily OPL #1 drift recalibration (target +8 Hz, 3 s, back) and the manual button."""
import datetime as dt
import time


def test_schedule_rule(all_addons):
    from vescentcomb_addons.comb_lock.drift_recal import due, next_run
    d = dt.datetime(2026, 11, 6, 6, 0, 30)
    assert due(d, None) and due(d, "2026-11-05")                       # 06:00:30, not done today
    assert not due(d, "2026-11-06")                                     # already done today
    assert not due(dt.datetime(2026, 11, 6, 5, 59), None)              # before
    assert not due(dt.datetime(2026, 11, 6, 9, 0), None)               # started later: no surprise run
    assert next_run(dt.datetime(2026, 11, 6, 9, 0), None) == dt.datetime(2026, 11, 7, 6, 0)
    assert next_run(dt.datetime(2026, 11, 6, 4, 0), None) == dt.datetime(2026, 11, 6, 6, 0)
    assert due(dt.datetime(2026, 11, 6, 14, 5), None, "14:00")         # any time of day


def test_manual_and_daily_recalibration(world, tmp_path):
    from PySide6.QtWidgets import QApplication
    from vescentcomb import discovery
    from vescentcomb.gui.main_window import MainWindow
    from vescentcomb.settings import Settings
    app = QApplication.instance() or QApplication([])

    def pump(sec, until=lambda: False):
        t = time.time()
        while time.time() - t < sec and not until():
            app.processEvents()
            time.sleep(0.02)
    s = Settings(tmp_path / "s.json", autosave=False)
    s.set("addons.dirs", [])
    win = MainWindow(s, simulated=True)
    res = discovery.assign_roles(discovery.scan_all(), {})
    win.connect_found({"opl1": res.assignments["opl1"]}, res)
    pump(6, lambda: win.hub.has("opl1"))
    page = next(p for p in win.pages.values() if hasattr(p, "recalibrate_drift"))
    model = world.models.get("opl1") or next(m for m in world.models.values() if hasattr(m, "p") and "BNTGT" in m.p)
    sent = []
    orig = model.handle
    model.handle = lambda c: ((sent.append((round(time.time(), 1), c)) if c.startswith("BNTGT ") else None), orig(c))[1]
    page.recalibrate_drift("manual")
    pump(12, lambda: not page._drift_busy and s.get("ui.drift.last"))
    cmds = [c for _t, c in sent]
    t0 = win.hub.device("opl1").get_target_beatnote()
    assert cmds == [f"BNTGT {t0 + 8e-6}", f"BNTGT {t0}"], cmds
    assert sent[1][0] - sent[0][0] >= 2.9                              # 3 s between +8 Hz and back
    # daily: due now → runs once, then not again today
    sent.clear()
    s.set("ui.drift.last", None)
    s.set("ui.drift.time", (dt.datetime.now() - dt.timedelta(minutes=1)).strftime("%H:%M"))
    page.ck_drift.setChecked(True)
    page._drift_tick()
    pump(12, lambda: not page._drift_busy and len(sent) == 2)
    assert len(sent) == 2 and s.get("ui.drift.last")[:10] == dt.date.today().isoformat()
    page._drift_tick()
    pump(1)
    assert len(sent) == 2                                              # once per day
    model.handle = orig
    win.close()
    pump(0.3)


def test_app_icon_files():
    """Window/taskbar icon (PNG) and the exe's multi-size .ico exist and load."""
    import os
    from PySide6.QtGui import QImageReader
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    png = os.path.join(root, "vescentcomb", "gui", "icons", "vescentcomb.png")
    ico = os.path.join(root, "packaging", "vescentcomb.ico")
    assert QImageReader(png).size().width() == 256
    assert QImageReader(ico).imageCount() >= 8
