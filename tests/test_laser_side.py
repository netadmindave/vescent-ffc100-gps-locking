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
    page._draw_plots(force=True)                            # Plots tab: drift per segment + jumps + unlocked
    assert page._drift_items and all(len(it.xData) > 10 for it in page._drift_items.values())
    x, g = page.c_group.xData, page.c_group.yData
    assert len(x) >= 4 and len(set(g)) >= 2
    page.on_app_close()                                     # the drift history is written on close
    assert any(f.startswith("opl2_drift_") for f in __import__("os").listdir(tmp_path))
    win.hub.call("opl2", lambda d: d.set_servo(False))
    win.hub.call("laser", lambda d: d.output_off())
    _pump(app, 0.5)
    win.close()
    _pump(app, 0.3)


def test_sa_monitor_is_off_unless_enabled(world, tmp_path):
    from PySide6.QtWidgets import QApplication
    from vescentcomb import discovery
    from vescentcomb.gui.main_window import MainWindow
    from vescentcomb.settings import Settings
    app = QApplication.instance() or QApplication([])
    s = Settings(tmp_path / "s.json", autosave=False)
    s.set("addons.dirs", [])
    win = MainWindow(s, simulated=True)
    win.show()
    res = discovery.assign_roles(discovery.scan_all(), {})
    win.connect_found({r: res.assignments[r] for r in ("opl2", "sa")}, res)
    _pump(app, 6, lambda: win.hub.has("sa"))
    sa_model = world.visa_models["GPIB0::18::INSTR"]
    seen = []
    orig = sa_model.handle
    sa_model.handle = lambda c: (seen.append(c), orig(c))[1]
    page = win.pages["opl2"]
    win.show_page("opl2")
    page.tabs.setCurrentIndex([page.tabs.tabText(i) for i in range(page.tabs.count())].index(
        "Beat monitor · HP 8563E"))                          # Beat monitor tab, visible
    _pump(app, 3)
    # off: only the normal read-only poll (queries); no trace reads, no settings written
    assert not any(c.upper().startswith("TRA") or not c.strip().endswith("?") for c in seen), seen[:8]
    n0 = len(seen)
    page.ck_sa.setChecked(True)
    _pump(app, 4, lambda: any(c.upper().startswith("TRA") for c in seen))
    after = seen[n0:]
    assert any(not c.strip().endswith("?") or "TRA" in c.upper() for c in after), (after[:20], page.mon.pill.text())
    sa_model.handle = orig
    win.close()
    _pump(app, 0.3)
