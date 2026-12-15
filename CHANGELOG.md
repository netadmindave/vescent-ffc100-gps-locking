# Changelog

## 0.1.0 + patch 26
* A device that is disconnected, reconnecting or not answering no longer shows its last state: the lock-chain
  boxes, Overview cards, the 10 MHz reference table and the device's page say unknown / not connected (readouts —)
  until it answers again. A poll that finished after a disconnect no longer puts the old values back (this was why
  OPL #2 still said LOCKED after it was disconnected). `hub.last()` is empty while a device isn't available, so
  nothing decides on old values; the status file gives null for locks it can't know.
* Data collection is much faster on the SLICE-OPLs: a reply is taken as soon as its line has arrived instead of
  after a 50 ms quiet wait per query (about 5 ms instead of 55 ms a query), the lock range is read every 10 s
  instead of every sample, and while an OPL is sampled every 2 s or faster its display polls drop to one every
  5 s and the samples update the screen and the watchdog instead.
* Data collection: each instrument can have its **own sample rate**; still one start, one stop and one sample
  period; one CSV per rate when the rates differ (`…_2p5Hz.csv`); the status table shows actual / set rate.

## 0.1.0 + patch 25
* Start-up splash (exe): "Vescent Lock Management" (it said "Vescent FFC-100 GPS locking").
* HP 8563E spectrum analyzer and Rigol MHO5104 oscilloscope back, for Data collection only (roles "sa" and
  "scope" in Devices; no page, card, pill, reference or other feature uses them). Analyzer: marker peak
  frequency / level, marker-counter frequency, −3 dB width, center / span / RBW / reference level / external
  reference; option a new sweep per sample, counter resolution. Scope: 10 measurements on each of CH1–CH4.
* Data collection cards: checkbox options.

## 0.1.0 + patch 24
* Data collection is one **linked** collection: one sample rate, one sample period, one start and one stop for
  every instrument; samples on the same slot clock; one CSV (a row per slot, every instrument's values and read
  times) and one settings JSON. **All or none**: if any instrument can't run (not connected, nothing chosen,
  chosen twice, its settings can't be read) none start and no file is written; if one fails while running
  (5 failed reads in a row or disconnected) the whole collection stops. Test read gives the fastest common rate.

## 0.1.0 + patch 23
* **Data collection** page (sidebar, DATA): save folder and name; one card per instrument (Add instrument), each
  switching to that instrument's quantities and options when chosen; sample rate, sample period (or until stopped),
  readings averaged; Test read (fastest rate, allowing for the display polls); several instruments recording at
  once. While running / afterwards the cards show the settings used and status; a Status panel with progress per
  instrument and overall. CSV per instrument + a settings JSON (settings used, instrument settings at the start,
  result).

## 0.1.0 + patch 22
* HP 8563E spectrum analyzer removed from the app completely (driver, simulator, role, analyzer beat plot, GPS
  reference hook, linewidth code). The laser lock is judged from the OPL #2 alone.
* Laser stability: only the OPL #2 plots (laser drift, lock-point jumps), always the last hour (the span choice is
  gone); the drift history in memory is one hour. The daily CSV files still keep everything.
* Freeze recorder: if the window doesn't respond for 10 s, every thread's call stack goes to
  `freeze_YYYYMMDD_HHMMSS.txt` in the log folder (repeated each minute while it lasts, ≤ 5 files); the log says how
  long it hung. Help → Diagnostics shows window pauses ≥ 1 s and the freezes recorded.

## 0.1.0 + patch 21
* **Laser stability** page (LASER LOCK section): lock state, drift, jumps, laser and analyzer readouts; the drift
  and jumps plots (moved from OPL #2) and the notebook's analyzer beat plot (beat − center, Hz, by group) on one time
  axis, all on screen together; **Clear data** (with an optional note → log and `stability_marks.csv`).
* HP 8563E (optional, checkbox): the notebook's beat check — external 10 MHz (GPS) switched on and confirmed (FREF?
  = EXT) or no measurement; 1 kHz span, RBW 10 Hz, POS detector, marker counter 10 Hz; `sa_beat_YYYYMMDD.csv`.
  On connect the analyzer is always switched to the GPS 10 MHz and checked.
* OPL #2 **Lock watchdog** tab: checks |error| < lock range every 0.5 s, leaves planned hops alone, relocks a lock
  that stays out of range (≤ N per hour). Replaces "When lost: relock". OPL #2 polls servo / error / PLL out twice
  a second (the rest every 4th poll).
* OPL #2 Beat monitor tab (and the linewidth panel) removed.
* Pinned tabs: the tab bar of every page stays at the top while the page scrolls.
* Overview: compact (cards in one row), comb lock trend plots removed (the counter offset is still learned), a
  Laser stability button; the OPL #2 card's Open goes to OPL #2 (it went to the overview).
* HP 8168D: at most 577 µW (−2.39 dBm), 0.1 nm steps everywhere (no finer grid), comb tooth panel removed; the
  laser page's "Laser lock page" button (went to the overview) is now "Laser stability".
* Read all settings: settings that get no reply are named in the log and on the pill's tooltip; the HP 8168D's
  attenuator settings (option 003) are offered only when *OPT? lists it (they were the 3 "no reply").
* Simulator: the analyzer sees the OPL #2 beat; marker counter; MKFCR with a unit.

## 0.1.0 + patch 20
* Typing in a box that live updates refresh (beat target, gains, setpoints …) is no longer overwritten by the next
  poll: a box holding typed, not yet entered text keeps it until Enter or until focus leaves.
* Devices window fits the screen (1920 × 1080 with the taskbar): opens at most the free screen area, scrolls,
  devices two per row, buttons always visible at the bottom.
* **Reconnect** button on every device page (FFC-100, SLICE-FPGA-II, OPL #1, OPL #2, laser) and for the HP 8563E on
  the Beat monitor tab: closes the connection and opens it again at the same address, instrument unchanged.
  Page headers put their buttons on the second line, so they never widen the page.
* Beat-note linewidth: RBW 1 Hz … 1 MHz (1-3-10). Below 100 kHz the span is narrowed to ≤ 300 × RBW, the beat is
  found again in steps on the way in, and the analyzer's own sweep time is used (shown with the total time before
  the sweeps start); the Measure button becomes Stop while it runs. Results in Hz / kHz / MHz as fits.
* HP 8563E: frequencies (CF, SP, FA, FB, RB, VB, MKF) sent with full resolution — before, 7 digits meant 100 Hz
  steps at 100 MHz.

## 0.1.0 + patch 19
* OPL #2 page: **Plots** tab — laser drift over the last 1 / 6 / 24 h (group + k × PLL output, per segment, as in
  the notebook's analysis) and the lock-point jumps (group steps) with the unlocked spans shaded; linked time axes.
  One sample per second, kept 24 h and written to `opl2_drift_YYYYMMDD.csv`, so the plot survives a restart.
* Pages can write buffered data when the app closes.

## 0.1.0 + patch 18 — Vescent Lock Management
* Renamed **Vescent Lock Management** (window, exe "Vescent Lock Management.exe", taskbar). Package, command and
  settings are unchanged (`vescentcomb`, `vescent-comb`), so settings carry over.
* Laser Lock merged in: **LASER LOCK** section with SLICE-OPL #2 (all OPL #1 features) and the HP 8168D laser;
  optional HP 8563E beat monitor (off by default; read-only — it never changes analyzer settings). The beat check
  (SA-driven verify) is not included. Laser → comb pill in the top bar.
* OPL #2 **invert hops** (from `Combined_with_hops.ipynb`): when the PLL output comes within the margin of a rail the
  PLL polarity is inverted, the lock jumps to the neighbouring comb lock point 50 MHz away; relock confirm, blanking,
  timeout, tries, cooldown and segment / group bookkeeping as in the notebook. "Lock (find polarity)" button, event
  table and a daily CSV (`opl2_hops_YYYYMMDD.csv`). Optional: when lost, servo off 5 s and lock again.
* Watchdog: FFC **slow servo off** with every lock fine → turned back on (no relock; ≤ 12 per hour); OPL #1 error
  outside its lock range (LOCKRNG) and PLL output railed / within 5 % of a rail count as problems; OSC MOD (DAC0)
  railed or ≥ 80 % toward a rail is reported. New settings on the Comb lock → Settings tab.
* Instruments in use by another app (e.g. Lab Tools) are shown as "in use by …" and not opened twice.
* Help → **Diagnostics**: uptime, memory, threads, Windows GDI / USER handles, widgets, per-instrument poll time and
  queue — refreshes every 2 s, Copy button (for the slow-after-days report).
* pyvisa is now a requirement (GPIB instruments).

## 0.1.0 + patches 4–17
* Patch 4: documentation and the `vescent-comb-cli` command-line tool.
* Patch 5: daily drift recalibration (OPL #1 target +8 Hz, wait, back; default 06:00) and a button for it;
  portable single-file exe build (`build_exe.bat`, GitHub workflow).
* Patch 6: watchdog starts when FFC-100 + OPL #1 connect; watchdog settings section; centred table text.
* Patch 7: FFC temperatures as setpoint / actual / error (m°C); PZT plots; overview trends fixed (one history per
  instrument) with legends; FPGA input spectrum shows the DDC filter response; refresh-interval choices.
* Patch 8: app icon; lean portable build (scipy replaced by numpy routines that give identical results), one-file or
  one-folder, start-up splash and error report.
* Patch 9: `build_exe.bat` builds in a clean environment from python.org Python or Anaconda (pip wheels, no MKL).
* Patch 10: trend plots show the last hour with session min / max insets; overview laid out for 1920×1080; FPGA
  plots refresh on page open and at least every 10 min.
* Patch 11: trend axes grow up to one hour; "updated … ago" on refreshed plots.
* Patch 12: lock sequence pushes the FPGA config when the f_ceo loop reads zeros (blank box after power-up); FFC PZT
  set to full range before locking.
* Patch 13: beat error shown with the counter offset learned while OPL #1 is locked (the lock still uses the
  configured offset); insets show last hour and last 24 h / session; PZT full range ×10.
* Patch 14: lock page tabs (Sequence / Settings); watchdog switched on by your own lock run, not at start-up;
  watchdog box in the top bar; laser state checked; 10 MHz panel trimmed.
* Patch 15: lock sequence brings the laser up from OFF / STANDBY (setpoint := cavity temperature, STANDBY, 20 s,
  LASER ON, wait for mode-lock); FFC slow servo always re-engaged; FPGA page re-reads after a config push; spectrum
  and IQ side by side; exe named "Vescent Comb-GPS Locking.exe".
* Patch 16: Help → Manual and Help → About (version, patch, build); FPGA page Status / Settings tabs; IQ every 1 s;
  f_ceo lock attempts and watchdog relocks 30 s apart; DAC0 rail recovery.
* Patch 17: repository clean-up — scipy dropped from the add-on manifest; API reference regenerated
  (`tools/gen_api_reference.py`, no machine-specific paths); `.gitattributes` keeps `.bat` files CRLF; docs updated.

## 0.1.0 + patches 1–3
* Split from the original modular bench application (benchctl 0.4.0) as a stand-alone installation.
* Patch 1: comb lock sequence checks every lock after every step and cavity move; recover-and-retry; watchdog.
* Patch 2: Devices dialog — one row per role, no overlapping buttons.
* Patch 3: Devices dialog — VISA listing in the background (a hung USB instrument can't freeze the window).
* Command-line tool `vescent-comb-cli` (roles, scan, info, options, get, set, do, poll, status, params, lock).
