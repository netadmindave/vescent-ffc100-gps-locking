"""Base class for main-window pages."""
from __future__ import annotations

import csv
import os
import time
from typing import Any, Dict, Optional

from PySide6.QtCore import QPoint, QTimer
from PySide6.QtWidgets import QFileDialog, QHBoxLayout, QTabBar, QTabWidget, QVBoxLayout, QWidget

from . import theme as T
from . import widgets as W


class Page(QWidget):
    """A scrollable page bound to one or more roles. Subclasses build ``self.content``."""
    TITLE = ""
    ROLE: Optional[str] = None

    def __init__(self, hub, settings, main=None):
        super().__init__()
        self.hub, self.settings, self.main = hub, settings, main
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        inner = QWidget()
        inner.setObjectName("root")
        self.v = QVBoxLayout(inner)
        self.v.setContentsMargins(22, 18, 22, 22)
        self.v.setSpacing(14)
        self.scroll_area = W.scroll(inner)
        self._inner = inner
        outer.addWidget(self.scroll_area)
        self._sticky: Optional[QTabBar] = None
        self._sticky_for: Optional[QTabWidget] = None
        self.scroll_area.verticalScrollBar().valueChanged.connect(lambda *_: self._update_sticky())
        hub.polled.connect(self._polled)
        hub.lost.connect(self.on_role_lost)
        hub.devices_changed.connect(self.on_devices_changed)

    # sticky tabs: the page's tab bar stays at the top while the page scrolls ---------------------------
    def _main_tabs(self) -> Optional[QTabWidget]:
        """The page's own tab widget (the outermost one), if it has one."""
        t = getattr(self, "tabs", None)
        if isinstance(t, QTabWidget):
            return t
        for w in self._inner.findChildren(QTabWidget):
            p = w.parentWidget()
            while p is not None and p is not self._inner and not isinstance(p, QTabWidget):
                p = p.parentWidget()
            if p is self._inner:
                return w
        return None

    def _make_sticky(self, tabs: QTabWidget) -> QTabBar:
        box = QWidget(self)                       # full-width strip over the top of the page
        box.setObjectName("stickyTabs")
        box.setStyleSheet(f"QWidget#stickyTabs {{ background: {T.BG}; border-bottom: 1px solid {T.LINE}; }}")
        box.setAutoFillBackground(True)
        lay = QHBoxLayout(box)
        lay.setContentsMargins(0, 0, 0, 1)
        bar = QTabBar()
        bar.setDrawBase(False)
        bar.setExpanding(False)
        bar.setUsesScrollButtons(False)
        lay.addWidget(bar)
        lay.addStretch(1)
        self._sticky_box = box
        bar.currentChanged.connect(lambda i: tabs.setCurrentIndex(i) if 0 <= i < tabs.count() else None)
        tabs.currentChanged.connect(lambda i: self._sync_sticky())
        box.hide()
        self._sticky, self._sticky_for = bar, tabs
        return bar

    def _sync_sticky(self):
        bar, tabs = self._sticky, self._sticky_for
        if bar is None or tabs is None:
            return
        names = [tabs.tabText(i) for i in range(tabs.count())]
        if [bar.tabText(i) for i in range(bar.count())] != names:
            bar.blockSignals(True)
            while bar.count():
                bar.removeTab(0)
            for i, n in enumerate(names):
                bar.addTab(n)
                bar.setTabVisible(i, tabs.isTabVisible(i))
            bar.blockSignals(False)
            bar.setFixedWidth(max(bar.sizeHint().width(), tabs.tabBar().width()))
        if bar.currentIndex() != tabs.currentIndex():
            bar.blockSignals(True)
            bar.setCurrentIndex(tabs.currentIndex())
            bar.blockSignals(False)

    def _update_sticky(self):
        tabs = self._main_tabs()
        if tabs is None or not tabs.isVisible():
            if self._sticky is not None:
                self._sticky_box.hide()
            return
        if self._sticky is None or self._sticky_for is not tabs:
            if self._sticky is not None:
                self._sticky_box.deleteLater()
            self._make_sticky(tabs)
        real = tabs.tabBar()
        vp = self.scroll_area.viewport()
        top = real.mapTo(vp, QPoint(0, 0)).y()
        below = tabs.mapTo(vp, QPoint(0, tabs.height())).y()
        box = self._sticky_box
        if top < 0 and below > real.height() * 2:          # the real bar scrolled away, its tabs still in view
            self._sync_sticky()
            x = real.mapTo(self, QPoint(0, 0)).x()
            box.layout().setContentsMargins(x, 0, 0, 1)
            box.setGeometry(0, 0, vp.width(), real.sizeHint().height() + 1)
            box.show()
            box.raise_()
        else:
            box.hide()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        QTimer.singleShot(0, self._update_sticky)

    def showEvent(self, e):
        super().showEvent(e)
        QTimer.singleShot(0, self._update_sticky)

    # header helper --------------------------------------------------------------------------
    def header(self, title: str, sub: str = "", pills=(), buttons=()):
        # title + pills on the first line; connection details + buttons on the second, so the buttons never
        # make the page wider than the window
        left = QVBoxLayout()
        left.setSpacing(6)
        row = QHBoxLayout()
        row.setSpacing(10)
        row.addWidget(W.label(title, "h1"))
        for p in pills:
            row.addWidget(p)
        row.addStretch(1)
        left.addLayout(row)
        row2 = QHBoxLayout()
        row2.setSpacing(8)
        self.sub = W.label(sub, "mono")
        self.sub.setWordWrap(True)
        row2.addWidget(self.sub, 1)
        for b in buttons:
            row2.addWidget(b)
        if self.ROLE and hasattr(self.main, "reconnect_role"):
            self.b_reconnect = self.reconnect_button(self.ROLE)
            row2.addWidget(self.b_reconnect)
        left.addLayout(row2)
        self.v.addLayout(left)

    def reconnect_button(self, role: str):
        """Close this device's connection and open it again (the instrument's settings aren't changed)."""
        return W.button("Reconnect", slot=lambda: self.main.reconnect_role(role),
                        tip="Close the connection to this device and open it again at the same address. The "
                            "instrument itself is not changed. Not connected yet: connects the saved device.")

    # hooks ----------------------------------------------------------------------------------------
    def _polled(self, role: str, data: dict):
        self.on_poll(role, data)

    def on_poll(self, role: str, data: dict):
        pass

    def on_role_lost(self, role: str, why: str):
        """``role`` dropped out (not connected / reconnecting / no reply). On its own page every readout shows —
        and every status pill says unknown until the next good poll — never the last good value."""
        if role != self.ROLE:
            return
        for r in self.findChildren(W.Readout):
            r.set(None)
        for p in self.findChildren(W.Pill):
            if not p.property("keep_on_lost"):
                p.set("not connected" if why == "not connected" else f"unknown · {why}", "idle")

    def on_devices_changed(self):
        pass

    def call(self, fn, on_done=None, log=None, role=None):
        return self.hub.call(role or self.ROLE, fn, on_done, log=log)

    @property
    def connected(self) -> bool:
        return self.ROLE is not None and self.hub.has(self.ROLE)

    # snapshot / restore ----------------------------------------------------------------------------
    def save_snapshot_csv(self, role: Optional[str] = None):
        role = role or self.ROLE

        def done(snap):
            path, _ = QFileDialog.getSaveFileName(self, "Save snapshot",
                                                  f"{role}_snapshot_{time.strftime('%Y%m%d_%H%M%S')}.csv",
                                                  "CSV (*.csv)")
            if not path:
                return
            from ..datafile import write_csv
            write_csv(path, ["setting", "value"], rows=list(snap.items()), kind=f"snapshot · {role}")
            self.hub.emit_log(role.upper(), f"snapshot → {path}")
        self.hub.call(role, lambda d: d.snapshot(), done)

    def remember_state(self, role: Optional[str] = None):
        """Read the device snapshot and store it as 'last session' in the settings file."""
        role = role or self.ROLE
        self.hub.call(role, lambda d: d.snapshot(),
                      lambda snap: self.settings.save_device_state(role, _plain(snap)))

    def restore_last_session(self, role: Optional[str] = None):
        role = role or self.ROLE
        saved = self.settings.device_state(role)
        if not saved:
            self.hub.emit_log(role.upper(), "no saved session for this device yet")
            return

        def got_diff(d):
            if not d:
                self.hub.emit_log(role.upper(), "device already matches the last session")
                return
            rows = [(k, live, sv) for k, (live, sv) in d.items()]
            dlg = W.DiffDialog(self, "Restore last session",
                               "These settings differ from the last session. Outputs, emission and "
                               "servo states are never restored.", [(k, a, b, "") for k, a, b in rows])
            if dlg.exec():
                keys = dlg.selected()
                self.hub.call(role, lambda dev: dev.restore(saved, keys),
                              lambda res: self.hub.emit_log(role.upper(), f"restored: {res}"))
        self.hub.call(role, lambda dev: dev.diff(saved), got_diff)


def _plain(d: Dict[str, Any]) -> Dict[str, Any]:
    out = {}
    for k, v in d.items():
        if isinstance(v, (int, float, str, bool)) or v is None:
            out[k] = v
        elif isinstance(v, (list, tuple)):
            out[k] = list(v)
        elif isinstance(v, dict):
            out[k] = _plain(v)
        else:
            out[k] = str(v)
    return out
