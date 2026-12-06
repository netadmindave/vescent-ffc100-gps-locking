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
