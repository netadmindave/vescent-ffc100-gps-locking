"""Data collection — one linked collection from several instruments: all start, sample and stop together.

* **Collection** — folder, name, **sample rate** and **sample period** (how long, or until stopped): the same for
  every instrument. Slot k is at start + k / rate for all of them, and the file has one row per slot with every
  instrument's values.
* **Instruments** — one card per instrument (**Add instrument** for more). Choosing the instrument switches the card
  to that instrument's quantities and options; readings averaged per sample; **Test read** times one sample.
* **Start** checks every card first: if any instrument can't run (not connected, nothing chosen, chosen twice, or
  its settings can't be read) none start and nothing is written — the reasons are shown. While running, if one
  instrument fails (5 failed reads in a row) the whole collection stops. **Stop** stops them all.
* While running and afterwards the page shows the settings used and the status instead of the forms; **New
  collection** brings the forms back with the same settings.
"""
from __future__ import annotations

import html
import os
import time
from typing import Any, Dict, List, Optional

from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtWidgets import (QCheckBox, QFileDialog, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QProgressBar,
                               QVBoxLayout, QWidget)

from vescentcomb.addonkit import REGISTRY
from vescentcomb.core.units import eng
from vescentcomb.gui import widgets as W
from vescentcomb.gui.page_base import Page

from ..collect import (CATALOG, LIVE, CollectConfig, Collection, channels_for, check_ready, options_for,
                       read_sample)

KEY = "ui.collect"


def _hms(s: float) -> str:
    s = int(round(s))
    return f"{s // 3600:d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def _clock(t: Optional[float]) -> str:
    return time.strftime("%H:%M:%S", time.localtime(t)) if t else "—"


def _clear_layout(lay):
    while lay.count():
        it = lay.takeAt(0)
        w = it.widget()
        if w is not None:
            w.hide()                                 # gone now, not at the next event-loop pass
            w.deleteLater()
        elif it.layout() is not None:
            _clear_layout(it.layout())


class _Bridge(QObject):
    sampled = Signal(int, object)             # instrument index, result
    failed = Signal(int, object)              # instrument index, exception
    snapshot = Signal(str, object, bool)      # role, instrument settings or exception, ok
    tested = Signal(object, object)           # card, result / exception


class InstrumentCard(W.Panel):
    """One instrument in the collection: its quantities, options and averaging."""

    def __init__(self, page: "CollectPage", n: int, saved: Optional[Dict[str, Any]] = None):
        self.pill = W.Pill("—", "idle")
        super().__init__(f"Instrument {n}", self.pill)
        self.page, self.hub = page, page.hub
        self.saved = dict(saved or {})
        self.read_s: Optional[float] = None
        self._checks: Dict[str, QCheckBox] = {}
        self._opts: Dict[str, Any] = {}

        self.form = QWidget()
        f = QVBoxLayout(self.form)
        f.setContentsMargins(0, 0, 0, 0)
        f.setSpacing(10)
        self.c_inst = W.combo([])
        self.c_inst.setMinimumWidth(320)
        self.c_inst.currentIndexChanged.connect(lambda *_: self._instrument_changed())
        self.e_avg = W.ispin(int(self.saved.get("average_n", 1)), 1, 1000)
        self.e_avg.valueChanged.connect(lambda *_: self._changed())
        self.b_test = W.button("Test read", slot=self.test_read,
                               tip="Read one sample now and time it (sets the fastest rate the collection can use)")
        self.b_remove = W.button("Remove", slot=lambda: page.remove_card(self))
        own = float(self.saved.get("rate_hz") or 0.0)
        self.ck_rate = QCheckBox("Own sample rate")
        self.ck_rate.setChecked(own > 0)
        self.ck_rate.setToolTip("Sample this instrument at its own rate instead of the collection's. It still starts "
                                "and stops with the others; instruments at the same rate share a file.")
        self.e_rate = W.dspin(own if own > 0 else 1.0, 0.0001, 1000, 4, 0.5, "Hz")
        self.e_rate.setMinimumWidth(130)
        self.e_rate.setEnabled(own > 0)
        self.ck_rate.toggled.connect(lambda on: (self.e_rate.setEnabled(on), self._changed()))
        self.e_rate.valueChanged.connect(lambda *_: self._changed())
        rate_box = QWidget()
        rate_box.setLayout(W.hbox(self.ck_rate, self.e_rate, spacing=8))
        f.addLayout(W.hbox(W.field("Instrument", self.c_inst), W.field("Readings averaged per sample", self.e_avg),
                           W.field("Sample rate", rate_box), None, self.b_test, self.b_remove, spacing=12))
        self.l_test = W.label("", "lbl", wrap=True)
        f.addWidget(self.l_test)
        self.dyn = QWidget()                              # rebuilt for each instrument
        self.dyn_l = QVBoxLayout(self.dyn)
        self.dyn_l.setContentsMargins(0, 0, 0, 0)
        f.addWidget(self.dyn)
        self.add(self.form)

        self.l_used = QLabel()                            # while running / afterwards
        self.l_used.setWordWrap(True)
        self.l_used.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.l_status = W.label("", "lbl", wrap=True)
        self.l_last = W.label("", "mono", wrap=True)
        self.run = QWidget()
        r = QVBoxLayout(self.run)
        r.setContentsMargins(0, 0, 0, 0)
        r.setSpacing(6)
        for w_ in (self.l_used, self.l_status, self.l_last):
            r.addWidget(w_)
        self.add(self.run)
        self.run.hide()
        self.fill_instruments()

    # ---- instrument list and the dynamic part ----------------------------------------------------------------
    def fill_instruments(self):
        cur = self.c_inst.currentData() or self.saved.get("role")
        self.c_inst.blockSignals(True)
        self.c_inst.clear()
        self.c_inst.addItem("— choose an instrument —", None)
        for role in self.page.collectable_roles():
            f = self.hub.found.get(role)
            tag = "" if self.hub.has(role) else " — not connected"
            self.c_inst.addItem(f"{REGISTRY.role_label(role)}{(' · ' + f.address) if f else ''}{tag}", role)
        W.set_combo_data(self.c_inst, cur)
        self.c_inst.blockSignals(False)
        if self.c_inst.currentData() != getattr(self, "_built_for", object()):
            self._instrument_changed()
        self.show_state()

    def role(self) -> Optional[str]:
        return self.c_inst.currentData()

    def kind(self) -> str:
        return self.page.kind_of(self.role()) if self.role() else ""

    def label(self) -> str:
        return self.c_inst.currentText().split(" — ")[0] if self.role() else ""

    def _instrument_changed(self):
        role, kind = self.role(), self.kind()
        self._built_for = role
        _clear_layout(self.dyn_l)
        self._checks, self._opts = {}, {}
        self.read_s = None
        self.l_test.setText("")
        if not role:
            self.dyn_l.addWidget(W.label("Choose an instrument to see what it can record.", "hint"))
            self._changed()
            return
        same = self.saved.get("role") == role
        chosen = set(self.saved.get("channels") or []) if same else None
        groups: Dict[str, List] = {}
        for ch in channels_for(kind):
            groups.setdefault(ch.group, []).append(ch)
        box = QWidget()
        g = QGridLayout(box)
        g.setContentsMargins(0, 0, 0, 0)
        g.setHorizontalSpacing(24)
        g.setVerticalSpacing(4)
        col = 0
        for gname, chans in groups.items():
            v = QVBoxLayout()
            v.setSpacing(4)
            v.addWidget(W.label(gname, "lbl"))
            for ch in chans:
                cb = QCheckBox(f"{ch.label} ({ch.unit})")
                cb.setChecked(ch.key in chosen if chosen is not None else ch.default)
                cb.toggled.connect(lambda *_: self._changed())
                self._checks[ch.key] = cb
                v.addWidget(cb)
            v.addStretch(1)
            g.addLayout(v, 0, col)
            col += 1
        g.setColumnStretch(col, 1)
        self.dyn_l.addWidget(W.label("WHAT TO RECORD", "panelTitle"))
        self.dyn_l.addWidget(box)
        sel = QHBoxLayout()
        sel.addWidget(W.button("All", slot=lambda: [c.setChecked(True) for c in self._checks.values()]))
        sel.addWidget(W.button("None", slot=lambda: [c.setChecked(False) for c in self._checks.values()]))
        sel.addStretch(1)
        self.dyn_l.addLayout(sel)
        opts = options_for(kind)
        if opts:
            items = []
            for key, label, default, typ, _extra in opts:
                val = (self.saved.get("options") or {}).get(key, default) if same else default
                if typ == "bool":
                    w = QCheckBox(label)
                    w.setChecked(bool(val))
                    w.value = (lambda cb=w: 1.0 if cb.isChecked() else 0.0)      # read like the other options
                    w.toggled.connect(lambda *_: self._changed())
                    self._opts[key] = w
                    items.append(w)
                    continue
                if typ == "hz":
                    w = W.EngEdit(float(val), "Hz")
                    w.editingFinished.connect(self._changed)
                else:
                    w = W.dspin(float(val), -1e12, 1e12, 4, 1)
                    w.valueChanged.connect(lambda *_: self._changed())
                self._opts[key] = w
                items.append(W.field(label, w))
            self.dyn_l.addWidget(W.label("INSTRUMENT OPTIONS", "panelTitle"))
            self.dyn_l.addLayout(W.grid(items, 3))
        hint = {"sliceopl": "Each quantity is one serial query (about 50 ms on the bench). The beat counter updates "
                            "once per its gate.",
                "ffc100": "Each quantity is one serial query (about 50 ms).",
                "slicefpga": "Counters are zero-dead-time with the box's own gate: sampling faster than the gate "
                             "repeats readings ('Counter reading is new' shows which are fresh). Integrated phase "
                             "computes a spectrum each sample (slow).",
                "hp8168": "GPIB: a few ms per quantity.",
                "hp8563e": "Uses the analyzer as it is set on its front panel (center, span, RBW …); only the "
                           "marker and, for the counter, MKFC are set. With 'a new sweep for each sample' every "
                           "sample is a fresh single sweep (the analyzer stays in single-sweep mode afterwards); "
                           "the marker counter takes one more sweep.",
                "rigol_mho5104": "The scope's own automatic measurements (:MEASure:ITEM?) on its current "
                                 "settings; a channel that is off or has no signal gives a blank."}.get(kind, "")
        if hint:
            self.dyn_l.addWidget(W.label(hint, "hint", wrap=True))
        self._changed()

    def config(self) -> CollectConfig:
        return CollectConfig(role=self.role() or "", kind=self.kind(),
                             channels=[k for k, c in self._checks.items() if c.isChecked()],
                             average_n=int(self.e_avg.value()),
                             options={k: float(w.value()) for k, w in self._opts.items()},
                             interval_s=(1.0 / self.e_rate.value()) if self.ck_rate.isChecked() else 0.0)

    def rate_hz(self) -> float:
        """This instrument's sample rate (its own, or the collection's)."""
        return self.e_rate.value() if self.ck_rate.isChecked() else self.page.e_rate.value()

    def _changed(self):
        c = self.config()
        self.saved = {"role": c.role, "channels": c.channels, "average_n": c.average_n, "options": c.options,
                      "rate_hz": self.e_rate.value() if self.ck_rate.isChecked() else 0.0}
        self.page.save_cards()
        self.page.update_plan()

    def fastest_hz(self) -> Optional[float]:
        """The fastest rate this instrument can keep, allowing for its display polls (after a Test read)."""
        if not self.read_s:
            return None
        w = self.hub.workers.get(self.role() or "")
        load = 0.0
        if self.kind() in LIVE:            # its display polls give way to the collection (see LIVE): no load
            w = None
        if w is not None and getattr(w, "poll_ms", 0) and getattr(w, "poll_s", 0):
            load = max(0.0, min(0.9, (w.poll_ms / 1e3) / (w.poll_s + w.poll_ms / 1e3)))
        return (1.0 - load) / (self.read_s * self.config().average_n)

    # ---- test read ---------------------------------------------------------------------------------------------
    def test_read(self):
        role = self.role()
        if not role or not self.hub.has(role):
            self.l_test.setText("connect the instrument first (Devices…)")
            return
        c = self.config()
        chans = [ch for ch in channels_for(c.kind) if ch.key in c.channels]
        if not chans:
            self.l_test.setText("choose at least one quantity")
            return
        self.l_test.setText("reading…")
        br = self.page.br
        self.hub.call(role, lambda dev: read_sample(dev, chans, c.average_n, c.options),
                      lambda r, s=self: br.tested.emit(s, r), on_error=lambda e, s=self: br.tested.emit(s, e))

    def tested(self, r):
        if isinstance(r, Exception):
            self.l_test.setText(f"read failed: {r}")
            return
        self.read_s = r["read_s"] / max(1, self.config().average_n)
        vals = ", ".join(f"{k} {W.fmt_num(v, '{:.6g}')}" for k, v in list(r["values"].items())[:6])
        fastest = self.fastest_hz()
        self.l_test.setText(f"one sample: {r['read_s'] * 1e3:.0f} ms → fastest ≈ {fastest:.3g} Hz · {vals}")
        self.page.update_plan()

    # ---- running view ----------------------------------------------------------------------------------------
    def show_state(self, i: Optional[int] = None):
        col = self.page.coll
        if col is None or col.status == "ready" or i is None:
            self.form.show()
            self.run.hide()
            self.pill.set("connected" if self.role() and self.hub.has(self.role()) else
                          ("not connected" if self.role() else "—"),
                          "ok" if self.role() and self.hub.has(self.role()) else "idle")
            return
        r = col.runs[i]
        self.form.hide()
        self.run.show()
        names = html.escape(", ".join(f"{ch.label} ({ch.unit})" for ch in r.chans))
        used = {"phase_fmax_hz": "ceo_phase_rad", "counter_res_hz": "counter_hz"}   # shown only with its quantity
        opts = "".join(f" · {html.escape(k)} {v:g}" for k, v in r.cfg.options.items()
                       if used.get(k) is None or used[k] in r.cfg.channels)
        self.l_used.setText(f"<b>Settings used</b> — {html.escape(r.label)} · {1 / r.interval_s:.4g} Hz"
                            + (" (own rate)" if r.cfg.interval_s else "")
                            + f" → {html.escape(os.path.basename(col.files[r.group].path))}<br>Recording: {names}"
                            + (f"<br>{r.cfg.average_n} readings averaged per sample" if r.cfg.average_n > 1 else "")
                            + opts)
        rate = col.actual_rate_hz(i)
        self.l_status.setText(f"{r.n:,} samples · {r.missed} missed"
                              + (f" · {rate:.3g} Hz actual" if rate == rate else "")
                              + (f" · one sample {r.last_read_s * 1e3:.0f} ms" if r.last_read_s else "")
                              + (f" · {r.detail}" if r.detail and r.errors_in_row else ""))
        if r.last:
            self.l_last.setText("last: " + " · ".join(f"{k} {W.fmt_num(v, '{:.6g}')}" for k, v in r.last.items()))
        kind = {"running": "ok", "done": "ok", "stopped": "idle", "error": "bad", "starting": "warn"}
        st = "failed" if (col.status == "error" and r.errors_in_row >= col.ERRORS_IN_ROW_STOP) else col.status
        self.pill.set(st, "bad" if st == "failed" else kind.get(col.status, "idle"))


class CollectPage(Page):
    TITLE = "Data collection"

    def __init__(self, hub, settings, main=None):
        super().__init__(hub, settings, main)
        self.coll: Optional[Collection] = None
        self._starting: Optional[Dict[str, Any]] = None
        self.br = _Bridge()
        self.br.sampled.connect(self._sampled)
        self.br.failed.connect(self._failed)
        self.br.snapshot.connect(self._snapshot)
        self.br.tested.connect(lambda card, r: card.tested(r))
        self.pill = W.Pill("idle", "idle")
        self.b_add = W.button("Add instrument", slot=lambda: self.add_card())
        self.b_start = W.button("Start", "primary", self.start)
        self.b_stop = W.button("Stop", "danger", self.stop)
        self.b_new = W.button("New collection", slot=self.new_collection)
        self.header("Data collection", "one linked collection: every instrument starts, samples and stops together",
                    [self.pill], [self.b_add, self.b_start, self.b_stop, self.b_new])

        # ---- the collection (shared by every instrument) ---------------------------------------------------------
        from vescentcomb.settings import default_data_dir
        p = W.Panel("Collection")
        self.form = QWidget()
        f = QVBoxLayout(self.form)
        f.setContentsMargins(0, 0, 0, 0)
        f.setSpacing(10)
        self.e_folder = QLineEdit(self.settings.get(f"{KEY}.folder") or
                                  os.path.join(self.settings.get("ui.data_dir") or str(default_data_dir()),
                                               "collections"))
        self.e_folder.setMinimumWidth(460)
        self.e_folder.editingFinished.connect(lambda: self.settings.set(f"{KEY}.folder", self.e_folder.text()))
        self.e_name = W.bind(self.settings, f"{KEY}.name", QLineEdit(), "run")
        self.e_name.setPlaceholderText("name, e.g. 'overnight drift'")
        f.addLayout(W.hbox(W.field("Save to folder", self.e_folder), W.button("Browse…", slot=self.browse),
                           W.button("Open", slot=self.open_folder), W.field("Collection name", self.e_name), None))
        self.e_rate = W.bind(self.settings, f"{KEY}.rate_hz", W.dspin(1.0, 0.0001, 1000, 4, 0.5, "Hz"), 1.0)
        self.e_rate.setMinimumWidth(150)
        self.l_interval = W.label("", "lbl")
        self.e_h = W.bind(self.settings, f"{KEY}.h", W.ispin(0, 0, 9999, " h"), 0)
        self.e_m = W.bind(self.settings, f"{KEY}.m", W.ispin(10, 0, 59, " min"), 10)
        self.e_s = W.bind(self.settings, f"{KEY}.s", W.ispin(0, 0, 59, " s"), 0)
        self.ck_until = W.bind(self.settings, f"{KEY}.until_stopped", QCheckBox("until stopped"), False)
        dur = QWidget()
        dur.setLayout(W.hbox(self.e_h, self.e_m, self.e_s, self.ck_until, spacing=6))
        f.addLayout(W.hbox(W.field("Sample rate (all instruments)", self.e_rate), self.l_interval,
                           W.field("Sample period (how long)", dur), None, spacing=14))
        self.l_plan = W.label("", "lbl", wrap=True)
        f.addWidget(self.l_plan)
        for w_ in (self.e_rate, self.e_h, self.e_m, self.e_s):
            w_.valueChanged.connect(lambda *_: self.update_plan())
        self.ck_until.toggled.connect(lambda *_: self.update_plan())
        p.add(self.form)
        self.l_used = QLabel()
        self.l_used.setWordWrap(True)
        self.l_used.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.l_used.hide()
        p.add(self.l_used)
        self.l_why = W.label("", "lbl", wrap=True)
        self.l_why.setStyleSheet("color: #FF8F94;")
        p.add(self.l_why)
        p.add(W.label("One file for the whole collection: <name>_<start>.csv, one row per slot (slot time, then for "
                      "each instrument the time it was read and its quantities; blank = missed), and "
                      "<name>_<start>_settings.json (the settings used, every instrument's own settings at the "
                      "start, and the result).", "hint", wrap=True))
        self.v.addWidget(p)

        # ---- status ---------------------------------------------------------------------------------------------
        p = W.Panel("Status")
        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        self.bar.setTextVisible(False)
        self.l_status = W.label("ready", "lbl", wrap=True)
        self.t = W.table(["Instrument", "Samples", "Missed", "Rate (actual / set)", "Last read", "State"], 0)
        p.add(W.hbox(W.label("Progress", "lbl"), self.bar))
        p.add(self.l_status)
        p.add(self.t)
        self.v.addWidget(p)

        # ---- instruments ----------------------------------------------------------------------------------------
        self.cards_box = QVBoxLayout()
        self.cards_box.setSpacing(14)
        self.v.addLayout(self.cards_box)
        self.cards: List[InstrumentCard] = []
        self._restoring = True
        for saved in (self.settings.get(f"{KEY}.items") or [{}]):
            self.add_card(saved)
        self._restoring = False
        self.v.addStretch(1)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(20)
        self._status_timer = QTimer(self)
        self._status_timer.timeout.connect(self.refresh_status)
        self._status_timer.start(500)
        self.update_plan()
        self.refresh_status()

    # ---- instruments ----------------------------------------------------------------------------------------------
    def collectable_roles(self) -> List[str]:
        return [r for r, s in sorted(REGISTRY.roles.items(), key=lambda x: x[1].order)
                if any(k in CATALOG for k in s.kinds)]

    def kind_of(self, role: str) -> str:
        f = self.hub.found.get(role)
        if f is not None and f.kind in CATALOG:
            return f.kind
        spec = REGISTRY.roles.get(role)
        return next((k for k in (spec.kinds if spec else []) if k in CATALOG), "")

    def running(self) -> bool:
        return self._starting is not None or (self.coll is not None and self.coll.status == "running")

    def add_card(self, saved: Optional[Dict[str, Any]] = None):
        if self.running():
            return None
        card = InstrumentCard(self, len(self.cards) + 1, saved)
        self.cards.append(card)
        self.cards_box.addWidget(card)
        self._renumber()
        self.save_cards()
        self.update_plan()
        return card

    def remove_card(self, card: InstrumentCard):
        if self.running():
            return
        self.cards.remove(card)
        card.setParent(None)
        card.deleteLater()
        if not self.cards:
            self.add_card()
        self._renumber()
        self.save_cards()
        self.update_plan()

    def _renumber(self):
        for i, c in enumerate(self.cards, 1):
            c.set_title(f"INSTRUMENT {i}")
            c.b_remove.setEnabled(len(self.cards) > 1)

    def save_cards(self):
        if getattr(self, "_restoring", True) or not hasattr(self, "cards"):
            return
        self.settings.set(f"{KEY}.items", [c.saved for c in self.cards])

    def on_devices_changed(self):
        super().on_devices_changed()
        for c in getattr(self, "cards", []):
            c.fill_instruments()
        self.update_plan()

    # ---- plan --------------------------------------------------------------------------------------------------
    def interval_s(self) -> float:
        return 1.0 / max(self.e_rate.value(), 1e-6)

    def duration_s(self) -> float:
        return 0.0 if self.ck_until.isChecked() else self.e_h.value() * 3600 + self.e_m.value() * 60 + self.e_s.value()

    def items(self):
        return [(c.label(), c.config()) for c in self.cards]

    def update_plan(self):
        if not hasattr(self, "l_plan") or not hasattr(self, "cards"):
            return
        for w_ in (self.e_h, self.e_m, self.e_s):
            w_.setEnabled(not self.ck_until.isChecked())
        iv, dur = self.interval_s(), self.duration_s()
        self.l_interval.setText(f"one sample every {eng(iv, 's', 4)}")
        planned = int(dur / iv + 1e-9) + 1 if dur > 0 else None
        n = sum(1 for c in self.cards if c.role())
        own = [c for c in self.cards if c.role() and c.ck_rate.isChecked()]
        bits = [f"{n} instrument{'s' if n != 1 else ''}",
                (f"{planned:,} samples each at the collection rate over {_hms(dur)}" if own else
                 f"{planned:,} samples each over {_hms(dur)}") if planned else "until stopped"]
        if own:
            rates = {round(c.rate_hz(), 9) for c in self.cards if c.role()}
            bits.append(", ".join(f"{c.label()} at {c.rate_hz():.4g} Hz" for c in own)
                        + (f" — {len(rates)} files, one per rate" if len(rates) > 1 else ""))
        for c in self.cards:
            fz = c.fastest_hz()
            if fz and c.rate_hz() > fz:
                bits.append(f"⚠ {c.rate_hz():.3g} Hz is faster than {c.label()} can read (≈ {fz:.3g} Hz): "
                            "it will miss samples")
        fast = [(c.fastest_hz(), c.label()) for c in self.cards if c.fastest_hz()]
        if fast and not own:
            f, who = min(fast)
            bits.append(f"fastest common rate ≈ {f:.3g} Hz (set by {who})")
        untested = [c.label() for c in self.cards if c.role() and not c.read_s]
        if untested:
            bits.append("Test read to see the fastest rate")
        self.l_plan.setText(" · ".join(bits))
        if not self.running():
            why = check_ready(self.items(), self.hub.has)
            self.l_why.setText("" if not why else "Can't start yet — " + "; ".join(why))

    # ---- folder ---------------------------------------------------------------------------------------------
    def browse(self):
        d = QFileDialog.getExistingDirectory(self, "Save collections to", self.e_folder.text())
        if d:
            self.e_folder.setText(d)
            self.settings.set(f"{KEY}.folder", d)

    def open_folder(self):
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        d = self.e_folder.text()
        os.makedirs(d, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(d))

    # ---- run ------------------------------------------------------------------------------------------------
    def start(self):
        """All or none: every instrument must be ready, and every instrument's settings must be readable."""
        if self.running():
            return
        items = self.items()
        why = check_ready(items, self.hub.has)
        if why:
            self.l_why.setText("Not started — " + "; ".join(why) + ". None of the instruments started.")
            self.hub.emit_log("COLLECT", "not started: " + "; ".join(why))
            return
        folder = self.e_folder.text().strip()
        self.settings.set(f"{KEY}.folder", folder)
        self.coll = Collection(items, folder, self.e_name.text(), self.interval_s(), self.duration_s())
        self._starting = {"snaps": {}, "failed": [], "waiting": {c.role for _, c in items}}
        self.l_why.setText("")
        for _, c in items:
            def snap(dev):
                fn = getattr(dev, "snapshot", None) or getattr(dev, "poll", None)
                return fn() if fn else {}
            self.hub.call(c.role, snap, lambda s, role=c.role: self.br.snapshot.emit(role, s, True),
                          on_error=lambda e, role=c.role: self.br.snapshot.emit(role, e, False))
        self.refresh_status()

    def _snapshot(self, role, s, ok):
        st = self._starting
        if st is None:
            return
        st["waiting"].discard(role)
        if ok:
            st["snaps"][role] = s
        else:
            st["failed"].append(f"{REGISTRY.role_label(role)}: can't read its settings ({s})")
        if st["waiting"]:
            return
        self._starting = None
        if st["failed"] or st.get("cancelled"):
            why = st["failed"] or ["stopped before it started"]
            self.coll = None
            self.l_why.setText("Not started — " + "; ".join(why) + ". None of the instruments started.")
            self.hub.emit_log("COLLECT", "not started: " + "; ".join(why))
            self.refresh_status()
            return
        try:
            self.coll.start(st["snaps"], t0=time.time() + 0.2)          # one start time for every instrument
        except Exception as e:
            self.l_why.setText(f"Not started — {e}. None of the instruments started.")
            self.coll = None
            self.refresh_status()
            return
        c = self.coll
        self._feed_start(c)
        self.hub.emit_log("COLLECT", f"collection '{c.name}' started: {len(c.runs)} instruments linked, "
                                     + ", ".join(f"{r.label} {1 / r.interval_s:.4g} Hz" for r in c.runs) + ", "
                                     f"{_hms(c.duration_s) if c.duration_s else 'until stopped'} → "
                                     + ", ".join(c.paths))
        self.refresh_status()

    # ---- the instruments' own display polls during a fast collection -----------------------------------------
    FEED_BELOW_S = 2.0          # sampled at least this often → its display polls give way to the collection
    SLOW_POLL_S = 5.0           # … and run only every 5 s (a full poll: lock range, beat, reference …)

    def _feed_start(self, c):
        """A fast collection and the display polls would queue behind each other on the same instrument (each
        waiting for the other's queries). For an instrument in LIVE sampled faster than FEED_BELOW_S, the polls
        slow down to one full poll every SLOW_POLL_S, and every sample brings the poll's quick values (servo,
        error, PLL out) to the screen and the watchdogs instead."""
        self._fed = {}
        for r in c.runs:
            w = self.hub.workers.get(r.cfg.role)
            if w is None or r.cfg.kind not in LIVE or r.interval_s > self.FEED_BELOW_S:
                continue
            r.feeds_display = True
            dev = w.device
            self._fed[r.cfg.role] = (w, w.poll_s, getattr(dev, "poll_full_every", None))
            w.poll_s = max(w.poll_s, self.SLOW_POLL_S)
            if hasattr(dev, "poll_full_every"):
                self.hub.call(r.cfg.role, lambda d: setattr(d, "poll_full_every", 1))
            self.hub.emit_log("COLLECT", f"{r.label}: display polls every {w.poll_s:g} s while the collection "
                                         "samples it (its samples update the screen)")

    def _feed_end(self):
        for role, (w, poll_s, full_every) in getattr(self, "_fed", {}).items():
            if self.hub.workers.get(role) is not w:
                continue                                    # reconnected / replaced meanwhile: it has its own
            w.poll_s = poll_s
            if full_every is not None:
                self.hub.call(role, lambda d, n=full_every: setattr(d, "poll_full_every", n))
        self._fed = {}

    def _feed(self, r):
        """A sample's quick values → the role's latest poll and every display that shows it."""
        w = self.hub.workers.get(r.cfg.role)
        if w is None or not r.live or not self.hub.available(r.cfg.role):
            return
        d = dict(w.last)
        d.update(r.live)
        w.last, w.last_ok = d, time.time()
        self.hub._on_poll(r.cfg.role, d)

    def stop(self):
        if self._starting is not None:
            self._starting["cancelled"] = True
        if self.coll is not None and self.coll.status == "running":
            self.coll.finish("stopped", "stopped by you")
            self._feed_end()
            self.hub.emit_log("COLLECT", f"collection '{self.coll.name}' stopped · {self.coll.rows} rows")
        self.refresh_status()

    def new_collection(self):
        if self.running():
            return
        self.coll = None
        self.refresh_status()

    def on_app_close(self):
        self.stop()

    def _tick(self):
        c = self.coll
        if c is None or c.status != "running":
            return
        now = time.time()
        c.check_time(now)
        for i, r in enumerate(c.runs):
            if c.status != "running":
                break
            if not c.due(i, now):
                continue
            if not self.hub.has(r.cfg.role):
                r.busy = True
                self._failed(i, RuntimeError("instrument disconnected"))
                continue
            r.busy = True
            self.hub.call(r.cfg.role, r.sample, lambda res, i=i: self.br.sampled.emit(i, res),
                          on_error=lambda e, i=i: self.br.failed.emit(i, e))
        if c.status != "running":
            self._ended()

    def _sampled(self, i, res):
        c = self.coll
        if c is None:
            return
        c.taken(i, res)
        if c.runs[i].feeds_display:
            self._feed(c.runs[i])
        if c.status != "running":
            self._ended()

    def _failed(self, i, e):
        c = self.coll
        if c is None:
            return
        c.failed(i, e)
        if c.status != "running":
            self._ended()

    def _ended(self):
        c = self.coll
        if c is None or getattr(c, "_logged", False):
            return
        c._logged = True
        self._feed_end()
        self.hub.emit_log("COLLECT", f"collection '{c.name}' {c.status}" + (f": {c.detail}" if c.detail else "")
                          + f" · {c.rows} rows · " + ", ".join(c.paths))
        self.refresh_status()

    def refresh_status(self):
        c = self.coll
        running = self.running()
        editing = c is None
        self.form.setVisible(editing)
        self.l_used.setVisible(not editing)
        self.b_add.setEnabled(editing)
        self.b_start.setEnabled(editing)
        self.b_stop.setEnabled(running)
        self.b_new.setVisible(not editing and not running)
        for i, card in enumerate(self.cards):
            card.b_remove.setEnabled(editing and len(self.cards) > 1)
            card.show_state(None if editing or c.status == "ready" else i)
        if self._starting is not None:
            self.pill.set("starting", "warn")
            self.l_status.setText("reading every instrument's settings before the start…")
            return
        if c is None or c.status == "ready":
            self.pill.set("idle", "idle")
            self.bar.setValue(0)
            self.l_status.setText("ready — Start begins every instrument together")
            self.t.setRowCount(0)
            self.t.setMaximumHeight(64)
            return
        dur = _hms(c.duration_s) if c.duration_s > 0 else "until stopped"
        self.l_used.setText(f"<b>Settings used</b> — {html.escape(c.name or '(no name)')}: "
                            f"{len(c.runs)} instruments linked · sample rate {1 / c.interval_s:.4g} Hz "
                            f"(every {eng(c.interval_s, 's', 4)})"
                            + "".join(f" · {html.escape(r.label)} {1 / r.interval_s:.4g} Hz" for r in c.runs
                                      if r.cfg.interval_s)
                            + f" · sample period {dur}<br>"
                            + ("File: " if len(c.files) == 1 else "Files (one per rate): ")
                            + html.escape(", ".join(c.paths)))
        kind = {"running": "ok", "done": "ok", "stopped": "idle", "error": "bad"}.get(c.status, "idle")
        self.pill.set(c.status if c.status != "running" else f"recording · {len(c.runs)} linked", kind)
        p = c.progress()
        if p is None:
            self.bar.setRange(0, 0 if c.status == "running" else 1000)
            self.bar.setValue(1000)
        else:
            self.bar.setRange(0, 1000)
            self.bar.setValue(int(p * 1000))
        planned = c.planned_slots()
        slot = min(c.open_slot(c.t_end or time.time()) + 1, planned or 10 ** 12) if c.t_start else 0
        self.l_status.setText(
            f"{c.status} · started {_clock(c.t_start)} · "
            + (f"finishes {_clock(c.finishes_at())}" if c.status == "running" and c.finishes_at() else
               (f"finished {_clock(c.t_end)}" if c.t_end else "until stopped"))
            + f" · slot {slot:,}" + (f" / {planned:,}" if planned else "") + f" · {c.rows:,} rows written"
            + (f" · {c.detail}" if c.detail else ""))
        self.t.setRowCount(len(c.runs))
        h = 34 + 30 * max(1, len(c.runs))
        self.t.setMinimumHeight(h)
        self.t.setMaximumHeight(h)
        for i, r in enumerate(c.runs):
            rate = c.actual_rate_hz(i)
            state = ("failed" if r.errors_in_row >= c.ERRORS_IN_ROW_STOP else
                     ("read error" if r.errors_in_row else c.status))
            pl = c.planned_slots(i)
            W.set_row(self.t, i, [r.label, f"{r.n:,}" + (f" / {pl:,}" if pl else ""), str(r.missed),
                                  (f"{rate:.3g} / {1 / r.interval_s:.3g} Hz" if rate == rate
                                   else f"— / {1 / r.interval_s:.3g} Hz"),
                                  f"{r.last_read_s * 1e3:.0f} ms" if r.last_read_s else "—", state])
