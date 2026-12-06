"""Freeze recorder: when the window stops responding, save what every thread is doing.

A timer on the GUI thread stamps a heartbeat 4 times a second. A background thread checks it every second; when
the GUI hasn't answered for ``stall_s`` (10 s) it writes the call stack of every thread to
``freeze_YYYYMMDD_HHMMSS.txt`` next to vescentcomb.log, again every 60 s while the freeze lasts (at most 5 files
per freeze). When the GUI answers again the log says how long it hung and where the file is. Short hiccups
(≥ 1 s) are counted for Help → Diagnostics. Nothing here touches an instrument.
"""
from __future__ import annotations

import os
import sys
import threading
import time
import traceback
from typing import List, Optional

from PySide6.QtCore import QObject, QTimer

MONITOR: Optional["StallMonitor"] = None


class StallMonitor(QObject):
    def __init__(self, folder: str, stall_s: float = 10.0, repeat_s: float = 60.0, max_files: int = 5,
                 parent=None):
        super().__init__(parent)
        self.folder, self.stall_s, self.repeat_s, self.max_files = folder, stall_s, repeat_s, max_files
        self.beat = time.monotonic()
        self.hiccups = 0                 # GUI late by ≥ 1 s (Help → Diagnostics)
        self.longest_s = 0.0
        self.freezes: List[str] = []     # files written
        self._in_freeze = False
        self._files_this = 0
        self._last_dump = 0.0
        self._freeze_start = 0.0
        self._pending_note: Optional[str] = None
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(250)
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._watch, name="stall-monitor", daemon=True)
        self._thread.start()

    # GUI thread ----------------------------------------------------------------------------------------------
    def _tick(self):
        now = time.monotonic()
        late = now - self.beat - 0.25
        if late >= 1.0:
            self.hiccups += 1
            self.longest_s = max(self.longest_s, late)
        self.beat = now
        if self._pending_note:
            note, self._pending_note = self._pending_note, None
            from .log_window import BUFFER
            BUFFER.add("WARN", "app", note)

    # watcher thread ------------------------------------------------------------------------------------------
    def _watch(self):
        while not self._stop.wait(1.0):
            now = time.monotonic()
            gap = now - self.beat
            if gap >= self.stall_s:
                if not self._in_freeze:
                    self._in_freeze, self._files_this, self._freeze_start = True, 0, self.beat
                if (self._files_this < self.max_files
                        and (self._files_this == 0 or now - self._last_dump >= self.repeat_s)):
                    path = self.dump(gap)
                    self._files_this += 1
                    self._last_dump = now
                    if path:
                        self.freezes.append(path)
            elif self._in_freeze:
                self._in_freeze = False
                hung = now - self._freeze_start - gap
                files = ", ".join(os.path.basename(p) for p in self.freezes[-self._files_this:]) or "—"
                self._pending_note = (f"the window was not responding for {hung:.0f} s; what every thread was "
                                      f"doing is saved in {files} (in the log folder) — please send it")

    def dump(self, gap: float) -> Optional[str]:
        """Write every thread's stack to a file; returns its path."""
        try:
            os.makedirs(self.folder, exist_ok=True)
            path = os.path.join(self.folder, time.strftime("freeze_%Y%m%d_%H%M%S.txt"))
            names = {t.ident: t.name for t in threading.enumerate()}
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(f"Vescent Lock Management — window not responding for {gap:.0f} s at "
                         f"{time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                try:
                    from .. import _build
                    fh.write(f"version {_build.info()}\n")
                except Exception:
                    pass
                fh.write(f"threads: {len(names)}\n\n")
                for ident, frame in sys._current_frames().items():
                    fh.write(f"--- thread {names.get(ident, '?')} ({ident})"
                             f"{'  ← GUI thread' if ident == threading.main_thread().ident else ''}\n")
                    fh.write("".join(traceback.format_stack(frame)))
                    fh.write("\n")
            try:                                          # also note it in vescentcomb.log right away
                from .log_window import BUFFER
                if BUFFER.file is not None:
                    BUFFER.file.write(f"{time.strftime('%H:%M:%S')} WARN  app        window not responding for "
                                      f"{gap:.0f} s; thread stacks saved in {os.path.basename(path)}\n")
            except Exception:
                pass
            return path
        except Exception:
            return None

    def stop(self):
        self._stop.set()
        self._timer.stop()


def start(folder: str) -> StallMonitor:
    global MONITOR
    if MONITOR is None:
        MONITOR = StallMonitor(folder)
    return MONITOR
