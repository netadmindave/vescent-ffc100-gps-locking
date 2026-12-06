"""Query test for the SWS17101 (TUNICS): send read-only queries and record what the laser answers.

The catalog is the one from the bench notebook (sws17101_read_test.ipynb, "Test 4: full query catalog"), plus
FSC? and APC?. Only commands ending in "?" can be sent from here, so nothing on the laser changes. Each query
uses the driver's status-byte gated read (write → settle → wait for data-ready → one bounded read), exactly as
the notebook did.
"""
from __future__ import annotations

import threading
import time

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QLineEdit, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget

from vescentcomb.gui import widgets as W

DEFAULT_QUERIES = [
    "*IDN?", "L?", "P?", "F?",
    "STATE?", "STATUS?", "LIMIT?",
    "LMIN?", "LMAX?", "PMAX?", "PMIN?",
    "UNIT?", "VERSION?", "ID?", "TYPE?",
    "SCAN?", "SPEED?", "SCANB?", "SCANE?",
    "MOTOR?", "COHCTL?", "CTRL?",
    "FSC?", "APC?",
]
KEY = "ui.laser.sws_query"


class _Bridge(QObject):
    row = Signal(int, object)          # (row, (reply, ms))
    late = Signal(int, object)         # (row, [late replies that belonged to that row's query])
    done = Signal(str)


class QueryTest(QWidget):
    ROLE = "laser"

    def __init__(self, hub, settings):
        super().__init__()
        self.hub, self.settings = hub, settings
        self.br = _Bridge()
        self.br.row.connect(self._row)
        self.br.late.connect(self._late)
        self.br.done.connect(self._done)
        self._stop = threading.Event()
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 8, 0, 0)
        v.addWidget(W.label("Sends read-only queries (ending in \"?\") to the SWS17101 and shows what it answers. "
                            "Nothing on the laser changes. Same status-byte read as your notebook: settle, wait for "
                            "data-ready, one bounded read.", "hint", wrap=True))
        self.b_run = W.button("Run all", "primary", lambda: self.run(all_rows=True))
        self.b_sel = W.button("Run selected", slot=lambda: self.run(all_rows=False))
        self.e_settle = W.bind(settings, f"{KEY}.settle_s", W.dspin(0.3, 0.0, 5.0, 2, 0.1, "s"), 0.3)
        self.e_ready = W.bind(settings, f"{KEY}.ready_v2_s", W.dspin(3.0, 0.2, 20.0, 1, 0.5, "s"), 3.0)
        v.addLayout(W.hbox(self.b_run, self.b_sel, W.button("Stop", slot=self._stop.set),
                           W.field("Settle", self.e_settle), W.field("Wait for data-ready", self.e_ready),
                           W.button("Copy results", slot=self.copy), None))
        self.e_add = QLineEdit()
        self.e_add.setPlaceholderText("add a query, e.g. LMIN?   (must end in ?)")
        self.e_add.returnPressed.connect(self.add)
        v.addLayout(W.hbox(self.e_add, W.button("Add", slot=self.add), W.button("Remove selected", slot=self.remove),
                           W.button("Reset list", slot=self.reset)))
        self.t = QTableWidget(0, 4)
        self.t.setHorizontalHeaderLabels(["Query", "Reply", "Time", "Result"])
        self.t.horizontalHeader().setStretchLastSection(True)
        self.t.setColumnWidth(0, 120)
        self.t.setColumnWidth(1, 360)
        self.t.setMinimumHeight(380)
        v.addWidget(self.t, 1)
        self.l_sum = W.label("", "mono")
        v.addWidget(self.l_sum)
        self._fill(self.settings.get(f"{KEY}.queries") or DEFAULT_QUERIES)

    # ---- list --------------------------------------------------------------------------------------
    def queries(self):
        return [self.t.item(r, 0).text() for r in range(self.t.rowCount())]

    def _fill(self, qs):
        self.t.setRowCount(0)
        for q in qs:
            r = self.t.rowCount()
            self.t.insertRow(r)
            for c, text in enumerate((q, "", "", "")):
                self.t.setItem(r, c, QTableWidgetItem(text))

    def _save_list(self):
        self.settings.set(f"{KEY}.queries", self.queries())

    def add(self):
        q = self.e_add.text().strip().upper()
        if not q.endswith("?") or " " in q or len(q) > 24:
            self.l_sum.setText("a query must be one word ending in ? (this tab never sends settings)")
            return
        if q not in self.queries():
            self._fill(self.queries() + [q])
            self._save_list()
        self.e_add.clear()

    def remove(self):
        rows = sorted({i.row() for i in self.t.selectedIndexes()}, reverse=True)
        for r in rows:
            self.t.removeRow(r)
        self._save_list()

    def reset(self):
        self._fill(DEFAULT_QUERIES)
        self._save_list()

    # ---- run ---------------------------------------------------------------------------------------
    def run(self, all_rows=True):
        if not self.hub.has(self.ROLE):
            self.l_sum.setText("connect the laser first")
            return
        if type(self.hub.device(self.ROLE)).__name__ != "SWS17101":
            self.l_sum.setText("the connected laser isn't the SWS17101")
            return
        rows = list(range(self.t.rowCount())) if all_rows else sorted({i.row() for i in self.t.selectedIndexes()})
        jobs = [(r, self.t.item(r, 0).text()) for r in rows if self.t.item(r, 0).text().endswith("?")]
        if not jobs:
            self.l_sum.setText("nothing to run")
            return
        for r, _q in jobs:
            for c in (1, 2, 3):
                self.t.setItem(r, c, QTableWidgetItem("…" if c == 3 else ""))
        self._stop.clear()
        self.b_run.setEnabled(False)
        self.b_sel.setEnabled(False)
        settle, ready, br, stop = self.e_settle.value(), self.e_ready.value(), self.br, self._stop

        def work(d):
            n, prev = 0, None
            for r, q in jobs:
                if stop.is_set():
                    break
                t0 = time.time()
                try:
                    reply = d.query(q, settle=settle, ready_timeout=ready)
                except Exception as e:
                    reply = f"error: {e}"
                late = list(getattr(d, "drained", []) or [])
                if late and prev is not None:
                    br.late.emit(prev, late)              # waiting before this query = the previous one's answer
                br.row.emit(r, (reply, (time.time() - t0) * 1e3))
                prev, n = r, n + 1
            if prev is not None:                          # a late answer to the last query
                time.sleep(ready)
                with d.io.lock:
                    tail = d._drain()
                if tail:
                    br.late.emit(prev, tail)
            return n
        self.hub.call(self.ROLE, work, lambda n: br.done.emit(f"{n} queries sent"),
                      on_error=lambda e: br.done.emit(f"stopped: {e}"))

    def _row(self, r, res):
        reply, ms = res
        ok = isinstance(reply, str) and reply.strip() != "" and not reply.startswith("error:")
        self.t.setItem(r, 1, QTableWidgetItem("" if reply is None else str(reply)))
        self.t.setItem(r, 2, QTableWidgetItem(f"{ms:.0f} ms"))
        self.t.setItem(r, 3, QTableWidgetItem("answered" if ok else ("error" if reply else "no reply")))

    def _late(self, r, replies):
        txt = " | ".join(x.split("=", 1)[1].strip() if "=" in x else x for x in replies)
        cur = self.t.item(r, 1).text() if self.t.item(r, 1) else ""
        self.t.setItem(r, 1, QTableWidgetItem((cur + "  " if cur else "") + f"[late] {txt}"))
        self.t.setItem(r, 3, QTableWidgetItem("late" if not cur else "answered + late"))

    def _done(self, text):
        self.b_run.setEnabled(True)
        self.b_sel.setEnabled(True)
        answered = [self.t.item(r, 0).text() for r in range(self.t.rowCount())
                    if self.t.item(r, 3) and self.t.item(r, 3).text() in ("answered", "late", "answered + late")]
        self.l_sum.setText(f"{text} · answered: {', '.join(answered) or 'none'}")
        self.hub.emit_log("LASER", "query test — " + "; ".join(
            f"{self.t.item(r, 0).text()} → {self.t.item(r, 1).text() or '(no reply)'}" for r in range(self.t.rowCount())
            if self.t.item(r, 3) and self.t.item(r, 3).text() in ("answered", "no reply", "error", "late",
                                                                   "answered + late")))

    def text(self) -> str:
        """The table as plain text, one query per line (for pasting into a message)."""
        lines = []
        for r in range(self.t.rowCount()):
            q, rep_, ms, res = [(self.t.item(r, c).text() if self.t.item(r, c) else "") for c in range(4)]
            lines.append(f"{q:<10} {res or '-':<10} {ms:>7}  {rep_}")
        return "\n".join(lines)

    def copy(self):
        from PySide6.QtWidgets import QApplication
        QApplication.clipboard().setText(self.text())
        self.l_sum.setText("results copied to the clipboard")
