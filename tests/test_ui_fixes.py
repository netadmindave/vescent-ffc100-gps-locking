"""Typing in boxes that live updates refresh, the Devices window size, Reconnect buttons."""
import os
import time

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets")

from vescentcomb import discovery  # noqa: E402
from vescentcomb.settings import Settings  # noqa: E402


@pytest.fixture(scope="module")
def app():
    from vescentcomb.gui import theme
    a = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    a.setStyleSheet(theme.QSS)
    return a


def _pump(app, sec, until=lambda: False):
    t = time.time()
    while time.time() - t < sec and not until():
        app.processEvents()
        time.sleep(0.01)


@pytest.mark.parametrize("kind", ["eng", "num", "dspin", "ispin"])
def test_live_update_does_not_overwrite_what_is_being_typed(app, kind):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from vescentcomb.gui import widgets as W
    box = {"eng": lambda: W.EngEdit(100e6, "Hz"), "num": lambda: W.NumEdit(-55.0, "dB"),
           "dspin": lambda: W.dspin(5.0, 0, 100), "ispin": lambda: W.ispin(5, 0, 100)}[kind]()
    win = QtWidgets.QWidget()
    lay = QtWidgets.QVBoxLayout(win)
    lay.addWidget(box)
    lay.addWidget(QtWidgets.QLineEdit())                   # somewhere for the focus to go afterwards
    win.show()
    win.activateWindow()
    box.setFocus()
    _pump(app, 0.2)
    le = box if isinstance(box, QtWidgets.QLineEdit) else box.lineEdit()
    le.selectAll()
    QTest.keyClicks(le, "42")
    typed = le.text()
    box.setValue(7)                                         # a poll arrives while typing
    assert le.text() == typed
    QTest.keyClick(le, Qt.Key_Return)                       # entered
    _pump(app, 0.1)
    assert abs(box.value() - 42) < 1e-9
    box.setValue(8)                                         # live updates resume
    assert abs(box.value() - 8) < 1e-9 and "8" in le.text()
    box.setFocus()
    _pump(app, 0.05)
    box.setValue(9)                                         # focused but nothing typed or selected: updates
    assert abs(box.value() - 9) < 1e-9
    win.close()


def test_devices_window_fits_a_1080p_screen_with_taskbar(app, world, all_addons, tmp_path):
    from vescentcomb.gui.connections import ConnectionsDialog
    s = Settings(tmp_path / "s.json", autosave=False)
    dlg = ConnectionsDialog(None, s, simulated=True)
    assert dlg.minimumSizeHint().height() <= 1000           # 1080 minus taskbar and title bar
    assert dlg.minimumSizeHint().width() <= 1880
    avail = app.primaryScreen().availableGeometry()
    assert dlg.height() <= max(avail.height(), dlg.minimumHeight())
    dlg.close()


def test_every_device_page_has_reconnect_and_it_reopens_the_device(app, world, tmp_path, monkeypatch):
    from vescentcomb.gui import widgets as W
    from vescentcomb.gui.main_window import MainWindow
    monkeypatch.setattr(W, "confirm", lambda *a, **k: True)
    s = Settings(tmp_path / "settings.json", autosave_delay=0.05)
    s.set("ui.data_dir", str(tmp_path))
    win = MainWindow(s, simulated=True)
    win.show()
    res = discovery.assign_roles(discovery.scan_all(), s.get("roles", {}))
    win.connect_found(res.assignments, res)
    _pump(app, 8, lambda: all(win.hub.has(r) for r in ("ffc", "opl1", "opl2", "laser", "fpga")))
    for key in ("ffc", "fpga", "opl1", "opl2", "laser"):
        assert hasattr(win.pages[key], "b_reconnect"), key
    old = win.hub.workers["opl2"]
    win.pages["opl2"].b_reconnect.click()
    _pump(app, 10, lambda: win.hub.workers.get("opl2") not in (None, old) and win.hub.has("opl2"))
    assert win.hub.workers["opl2"] is not old and win.hub.has("opl2")
    _pump(app, 2, lambda: bool(win.hub.last("opl2")))
    assert win.hub.last("opl2")                             # polling again
    win.close()


def test_a_device_that_drops_out_shows_unknown_not_its_last_state(app, world, tmp_path, monkeypatch):
    """Patch 26: OPL #2 disconnected but the lock chain, the Overview card and the reference table still said
    LOCKED / on GPS. Now everything that needs a device says unknown / not connected the moment it drops out,
    while it reconnects and after a failed poll — and a poll that finishes after the disconnect is ignored."""
    from vescentcomb.gui import widgets as W
    from vescentcomb.gui.main_window import MainWindow
    from vescentcomb_addons.comb_lock.overview import OPL2Card
    monkeypatch.setattr(W, "confirm", lambda *a, **k: True)
    s = Settings(tmp_path / "settings.json", autosave_delay=0.05)
    s.set("ui.data_dir", str(tmp_path))
    win = MainWindow(s, simulated=True)
    win.show()
    res = discovery.assign_roles(discovery.scan_all(), s.get("roles", {}))
    win.connect_found({r: res.assignments[r] for r in ("opl1", "opl2")}, res)
    _pump(app, 8, lambda: all(win.hub.has(r) for r in ("opl1", "opl2")))
    _pump(app, 3, lambda: "UNKNOWN" not in win.chain["laser"].val.text() and bool(win.hub.last("opl2")))
    card = next(p for p in win.pages["overview"].panels if isinstance(p, OPL2Card))
    _pump(app, 3, lambda: "NOT CONNECTED" not in card.pill.text())
    assert "UNKNOWN" not in win.chain["laser"].val.text() and "NOT CONNECTED" not in card.pill.text()
    old = win.hub.workers["opl2"]
    good = dict(old.last)

    # reconnecting: unknown at once, and hub.last gives nothing to decide on
    old._next_try = time.time() + 600                       # (no real reconnect attempt during the test)
    old.reconnecting = True
    old.state.emit("opl2", "reconnecting", "lost contact")
    _pump(app, 0.3)
    assert "UNKNOWN" in win.chain["laser"].val.text() and "RECONNECTING" in win.chain["laser"].val.text()
    assert "UNKNOWN" in card.pill.text() and win.hub.last("opl2") == {}
    assert win.chain_state["laser"]["state"] == "unknown"
    old.reconnecting = False

    # disconnected: not connected everywhere, and a late poll from the old worker changes nothing
    win.disconnect_role("opl2")
    _pump(app, 0.5)
    assert "UNKNOWN" in win.chain["laser"].val.text() and "NOT CONNECTED" in win.chain["laser"].val.text()
    assert "NOT CONNECTED" in card.pill.text() and all(r.val.text() == "—" for r, _ in card.reads.values())
    old.polled.emit("opl2", good)                             # the poll that was in flight
    _pump(app, 0.5)
    assert "LOCKED" not in card.pill.text().replace("NOT ", "") and "UNKNOWN" in win.chain["laser"].val.text()
    from vescentcomb.gui.reference_panel import ReferencePanel, reference_state
    panel = win.findChildren(ReferencePanel)[0]
    assert "1/1 ON GPS" in panel.pill.text() and reference_state(win.hub)["opl2"]["in_use"] is None
    row = panel.rows["opl2"]
    assert panel.t.item(row, 2).text() == "not connected"
    win.close()
    _pump(app, 0.3)
