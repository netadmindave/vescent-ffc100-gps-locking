"""The laser side merged from Laser Lock: OPL #2 invert hops through the app, the HP 8168D, the optional HP 8563E."""
import time


def _pump(app, sec, until=lambda: False):
    t = time.time()
    while time.time() - t < sec and not until():
        app.processEvents()
        time.sleep(0.01)


def test_opl2_hops_keep_the_laser_locked_through_drift(world, tmp_path):
    from PySide6.QtWidgets import QApplication
    from vescentcomb import discovery
    from vescentcomb.gui.main_window import MainWindow
    from vescentcomb.settings import Settings
    app = QApplication.instance() or QApplication([])
    s = Settings(tmp_path / "s.json", autosave=False)
    s.set("addons.dirs", [])
    s.set("ui.data_dir", str(tmp_path))
    win = MainWindow(s, simulated=True)
    res = discovery.assign_roles(discovery.scan_all(), {})
    win.connect_found({r: res.assignments[r] for r in ("opl2", "laser")}, res)
    _pump(app, 8, lambda: win.hub.has("opl2") and win.hub.has("laser"))
    win.hub.call("laser", lambda d: d.output_on(confirm=True))
    opl = world.opl2
    opl.p["PLLINVT"] = "ON"                               # wrong polarity at the start: Lock must find it
    opl.drift_mhz, opl.drift_period_s = 80.0, 60.0          # ±80 MHz: wider than the 100 MHz AOM range
    page = win.pages["opl2"]
    page.hop.p.hop_cooldown_s = page.hop.p.try_reset_s = 1.0
    _pump(app, 1)
    page.lock_laser()
    _pump(app, 15, lambda: not page._relocking)
    _pump(app, 5, lambda: opl.locked)
    assert opl.p["SERVO"] == "ON" and opl.locked, ("Lock (find polarity) didn't lock", page.hop.phase, opl.v)
    locked = n = 0
    t_end = time.time() + 45                               # most of a drift period
    while time.time() < t_end:
        _pump(app, 0.2)
        locked += opl.locked
        n += 1
    h = page.hop
    assert h.n["hop"] >= 2 and h.n["relocked"] >= 2, dict(h.n)
    assert locked / n > 0.8, (locked / n, dict(h.n))
    assert page.t_ev.rowCount() >= 2                        # events listed
    assert any(f.startswith("opl2_hops_") for f in __import__("os").listdir(tmp_path))   # and written to CSV
    stab = win.pages["stability"]                           # Laser stability: drift per segment + jumps + unlocked
    stab.draw(force=True)
    assert stab._drift_items and all(len(it.xData) > 10 for it in stab._drift_items.values())
    x, g = stab.c_group.xData, stab.c_group.yData
    assert len(x) >= 4 and len(set(g)) >= 2
    assert "locked" in stab.r["lock"].val.text()
    stab.e_note.setText("test mark")                        # Clear data: plots start again, CSVs keep everything
    stab.clear_data()
    assert len(page.drift.cols["t"]) == 0 and s.get("ui.stability.cleared_at")
    assert "test mark" in open(tmp_path / "stability_marks.csv", encoding="utf-8").read()
    page.on_app_close()                                     # the drift history is written on close
    assert any(f.startswith("opl2_drift_") for f in __import__("os").listdir(tmp_path))
    win.hub.call("opl2", lambda d: d.set_servo(False))
    win.hub.call("laser", lambda d: d.output_off())
    _pump(app, 0.5)
    win.close()
    _pump(app, 0.3)


def _win_with(world, tmp_path, roles):
    from PySide6.QtWidgets import QApplication
    from vescentcomb import discovery
    from vescentcomb.gui.main_window import MainWindow
    from vescentcomb.settings import Settings
    app = QApplication.instance() or QApplication([])
    s = Settings(tmp_path / "s.json", autosave=False)
    s.set("addons.dirs", [])
    s.set("ui.data_dir", str(tmp_path))
    win = MainWindow(s, simulated=True)
    win.show()
    res = discovery.assign_roles(discovery.scan_all(), {})
    win.connect_found({r: res.assignments[r] for r in roles}, res)
    _pump(app, 8, lambda: all(win.hub.has(r) for r in roles))
    return app, s, win


def test_opl2_watchdog_relocks_a_lost_lock(world, tmp_path):
    app, s, win = _win_with(world, tmp_path, ("opl2", "laser"))
    assert win.hub.has("opl2") and win.hub.has("laser"), list(win.hub.workers)
    win.hub.call("laser", lambda d: d.output_on(confirm=True))
    opl, page = world.opl2, win.pages["opl2"]
    _pump(app, 1)
    page.lock_laser()
    _pump(app, 15, lambda: not page._relocking and opl.locked)
    assert opl.locked
    page.e_wd_after.setValue(1.0)
    page.e_wd_grace.setValue(2.0)                           # if the drop looks like a hop, don't wait 20 s
    page.ck_wd.setChecked(True)
    _pump(app, 8, lambda: page.wd.state == "locked" and page.wd.n["checks"] >= 2)   # fresh polls after the lock job
    assert page.wd.state == "locked" and page.wd.n["checks"] >= 2      # checked every 0.5 s
    opl.blocked, opl.locked = True, False                   # the lock drops and can't come back by itself
    _pump(app, 12, lambda: page.wd.n["relocks"] >= 1)          # generous: the full suite loads the machine
    opl.blocked = False
    assert page.wd.n["unlocks"] >= 1 and page.wd.n["relocks"] >= 1, (page.wd.state, dict(page.wd.n))
    _pump(app, 20, lambda: not page._relocking and opl.locked)
    assert opl.locked
    win.hub.call("laser", lambda d: d.output_off())
    _pump(app, 0.5)
    win.close()
    _pump(app, 0.3)
