# Changelog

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
