# User guide

## Main window

The left bar lists the pages; the chain pills at the top show GPS → FFC → f_ceo → f_rep at a glance. **Devices…**
assigns instruments; **Logs…** shows the log; **Settings** holds application options ("Ask before actions"
brings back confirmation dialogs; by default there are none). On every page with tabs the tab bar stays pinned at
the top while you scroll down the page.

## Overview

One compact row of cards (FFC-100, SLICE-FPGA-II, OPL #1, OPL #2, laser) with each instrument's state and key
readings, then the 10 MHz reference panel and the event log. Buttons go to the comb lock sequence, OPL #2 and Laser
stability. (The comb lock trend plots were removed; the OPL #1 counter offset is still learned in the background.)

## Comb lock sequence

The **Run** button performs, in order:

1. **Pre-checks** — comb mode-locked (`MODELOK?` ON *and* laser state LASER ON) and GPS 10 MHz present at OPL #1.
2. **Attach the FPGA read-only.**
3. **Fix profile differences** — only settings that differ from your saved profile are written.
4. **Lock f_ceo** — locked when the integrated phase is below the limit (1.5 rad by default).
5. **Check OPL #1.**
6. **Cavity walk** — steps the cavity setpoint until the f_rep beat error is inside the window.
7. **Confirm** — the error stays inside the window for the dwell time.
8. **OPL #1 servo on**, then **9. FFC slow servo on**.

After every step and every cavity move, all locks made so far are re-checked (mode lock; f_ceo lock, phase and
DAC0 within 15 % of its range from 0 V; OPL #1 servo; slow servo). On a fault the sequence recovers and retries
(3 tries, 10 s apart). DAC0 too far from center unlocks f_ceo and OPL #1, sets DAC0 to 0 V and restarts.

**Pause / Stop** act between actions; every wait has a timeout; **Dry run** checks without writing.

**Watchdog** (checkbox): every 5 s; acts on a problem lasting 10 s (DAC0 at once); at most 6 relocks per hour;
holds off while you run the sequence.

## Lock sequence: blank FPGA and PZT

* **FPGA after a power-up:** if the f_ceo loop reads zeros (DDC reference 0 Hz, or P/I/D gains all 0), the box has
  no configuration. The sequence reloads the XML chosen on the FPGA page (default `UCF_FFC-100_Parameters.xml`)
  from disk, pushes it (external 20 MHz clock), re-attaches and checks again. With "Ask before writing any FPGA
  setting" ticked it asks first; a dry run only reports it.
* **FFC-100 PZT:** if the PZT is off at the start, it is set to full range ×1 (lock parameter `pzt_mode_lock`: 2 =
  ×10) and read back; a PZT already at ×1 or ×10 is left as it is.

## Beat error display and the counter offset

OPL #1's counter reads the beat with an offset of its own. While OPL #1 is locked the beat *is* the target, so
the app learns that offset (median over up to 10 min of continuous lock, after the first minute; railed readings
don't count) and the OPL #1 beat-error plot and readouts show the beat relative to it: 0 Hz while locked. Until an offset
has been learned they use the configured counter offset (31 Hz). The lock sequence always uses the configured
offset (lock parameters); the learned one is for display only. The plot's inset shows which is in use.

Plot insets show min / max over the last hour and over the last 24 h or the session, whichever is shorter.

## Drift recalibration (Comb lock page)

The OPL sets its target in 8 Hz steps, so up to 8 Hz of drift builds up before it registers. **Recalibrate drift
now** re-programs OPL #1's target: +8 Hz, wait 3 s, back to the target (the lock stays on). With **Daily at 06:00**
ticked it does the same once a day while the app runs (within an hour after the set time; if a lock sequence is
running it retries every 5 minutes). The last run is shown beside the button and in the log. The OPL #1 page has
the same action ("Recalibrate drift (+8 Hz, 3 s, back)"), and every lock / relock does it too.

## Watchdog settings (Comb lock page)

Check every (s), act when a problem lasts (s), at most N relocks per hour, and what to watch: f_ceo lock (phase,
DAC0), OPL #1 servo, FFC slow servo, and whether an off-centre DAC0 acts at once. Changes apply immediately, also
to a running watchdog; the line under them shows its state and the relocks this hour. The watchdog starts as soon
as the FFC-100 and OPL #1 are connected and pauses while they're disconnected. It is **not** switched on at
start-up (a comb that is already locked but that you didn't lock isn't watched): it turns on when your own lock
sequence finishes successfully, or when you tick it. The **Watchdog** box in the top bar shows whether it is on.

The lock page has two tabs: **Sequence** (drift recalibration, steps, walk plot) and **Settings** (watchdog
settings, parameters, step size table, sequence log). The first step checks the FFC-100 laser. If it is OFF or in STANDBY the sequence brings it up: cavity setpoint :=
actual cavity temperature, STANDBY, wait 20 s (`standby_wait_s`), LASER ON, then wait for mode-lock (up to 3 min,
`modelock_timeout_s`). The FFC slow servo is always re-engaged (OFF, then ON) at the end: its enable flag survives a
power cycle, so it can read ON without the servo running. When the sequence pushes a config to a blank FPGA, the
FPGA page re-reads the box at once.

## FFC-100 page

Laser state, mode lock, temperatures, PZT mode **Off / ×1 / ×10** (`PZTMOMD 0/1/2`, read back beside the buttons),
slow servo, cavity setpoint.

## SLICE-FPGA-II page

* **⬇ Write profile → box (ticked rows)** sends your profile values to the FPGA; **⬆ Save box → profile** copies
  what the box runs into the profile on this PC (nothing is sent).
* **Input spectrum** and **baseband IQ** plots, each with Refresh and "Auto-refresh every 5 s".
* **Monitor**: DAC0 distance from center as % of range.

## SLICE-OPL #1 page

Target, dividers, servo, filter, limits, AUX servo and sweep; **Identify** flashes the backlight (the two OPLs
look alike). **Auto-tune** optimises the servo filter for the lowest Allan deviation of the counter.

## Devices dialog

Roles on the left, scan results on the right; **Rescan** probes every port. Vescent USB-serial ports are probed
with `*IDN?` (CR for the OPL, CR LF for the FFC-100); FTDI ports are left alone (WB-SG2).


### Watchdog checks (patch 18)

With the watchdog on, each check also looks at:

* **FFC slow servo** — if it is off while every lock checks out fine (the FFC drops it after a momentary lock loss),
  the watchdog turns it back on and reads it back, without a relock (at most 12 times per hour; after that it does a
  full relock). The log says "slow servo was off with every lock fine → turned it back on".
* **OPL #1 error in the lock range** — |error| (READVOLT 1) must be inside the OPL's LOCKRNG ("OPL #1 error inside its
  lock range").
* **OPL #1 PLL output** — railed, or within the rail margin (default 5 % of PLLMAX − PLLMIN) of PLLMIN / PLLMAX.
* **OSC MOD (DAC0)** — railed (beyond the DAC0 limit), or close to a rail (default 80 % of the way from center).

Any of these lasting longer than "act when a problem lasts" starts the usual recovery and relock.

## Laser lock (OPL #2, HP 8168D)

The **LASER LOCK** section in the sidebar has three pages: **Laser stability**, **SLICE-OPL #2** and the
**HP 8168D**. The Overview has an OPL #2 card and a laser card, and the top bar a "Laser → comb" pill.

### Laser stability

Everything about the laser lock on one screen, all from the OPL #2:

* **Now · and over the last hour** — OPL #2 lock (|error| vs lock range), lock point (group), PLL output and
  rails, hops and lost, the laser's wavelength / power / output, drift now and its range, jumps, unlocked time.
* **Two plots on one time axis, always the last hour** (zoom one, both follow):
  * *Laser drift* — the laser's offset from the start of its segment, as in the notebook's analysis:
    group + k × (PLL out − PLL out when the segment locked), with k = 50 MHz / ΔV50 (measured after two good hops,
    else AOM range / rail span). Only while locked and not in the middle of a hop. A long unlock, a relock, Clear data
    or an app restart starts a new segment (its own colour) at 0, since the drift during the gap is unknown.
  * *Lock-point jumps* — the group (MHz) as steps, with the unlocked time shaded.
* **Clear data** marks a start or a change: the plots and readouts start again from that moment. Type a note
  beside it first if you like; it goes into the log and into `stability_marks.csv`. The CSV files in the data folder
  (`opl2_drift_YYYYMMDD.csv`, `opl2_hops_YYYYMMDD.csv`) keep everything, beyond the hour shown.

### SLICE-OPL #2

The same tabs as OPL #1 (status, settings, servo auto-tune), plus:

* **Invert hops.** The AOM / comb beat has a lock point every 50 MHz with alternating polarity. As the laser drifts
  the PLL output walks toward a rail; when it comes within the *rail margin* (default 0.5 V of the rails
  1.57 / 8.44 V, or the OPL's PLLMIN / PLLMAX with "Rails = PLLMIN / PLLMAX") the PLL polarity is inverted (PLLINVT) and the
  lock lands on the neighbouring lock point. The hop is confirmed when the error is back inside LOCKRNG (blanking
  0.3 s, timeout 3 s, up to 5 tries, cooldown 3 s). The readouts show phase, segment and group (offset in multiples
  of 50 MHz), and every event goes to the table and to `opl2_hops_YYYYMMDD.csv` in the data folder.
  *Lock (find polarity)* turns the servo on and tries both polarities.
* **Lock watchdog.** Tick *Watch the OPL #2 lock every 0.5 s*: each check takes the latest OPL #2 reading
  (servo, error and PLL output are read twice a second; the other settings every 4th poll) and calls it locked when
  the servo is on and |error| < the lock range. A planned hop isn't an unlock: while the hop controller is in the
  middle of a hop the watchdog waits (up to the grace time, 20 s). Out of range longer than *Relock when unlocked
  for* (5 s) → servo off 5 s and lock again (find polarity), at most *Relocks per hour* (6). Unlocks and relocks go
  to the log; the state also shows on the Laser stability page. (This replaces the old "When lost: relock" option;
  if you had that on, the watchdog starts on.)

### HP 8168D

Wavelength in 0.1 nm steps (the 8168D can't move finer: entries, ± 1 step and the scan all use 0.1 nm), power up
to 577 µW (−2.39 dBm), output on/off and a stepped scan. **All instrument options** reads every GPIB setting;
settings that get no reply are named in the log and marked "no reply (not supported or not fitted on this
unit)". The optical attenuator settings (option 003) are only offered when *OPT? lists the attenuator.

Choose the OPL #2 and laser in **Devices** once; settings from the old Laser Lock app aren't carried over.

## Data collection

**Data collection** (sidebar, DATA) records chosen quantities from several instruments as **one linked
collection**: they all start at the same moment, sample on the same clock and stop together, into one file.

1. **Collection** — the folder (Browse…; Open shows it), a name, the **sample rate** (Hz; the time between samples
   is shown) and the **sample period** — how long to record (h, min, s) or *until stopped*. The sample period, the
   start and the stop are the same for every instrument; the rate is too unless a card has its own.
2. **Instruments** — one card per instrument (**Add instrument** for more). Choosing the instrument switches the
   card to what it can record, grouped, with the usual ones ticked (All / None), and its own options:
   * SLICE-OPL #1 / #2 — beat counter (READBN?), reference, the READVOLT voltages (error, error ×8, integrator,
     PLL output, AUX, VGA in/out), servo on, locked (servo on and |error| < lock range), PLL invert.
   * FFC-100 — cavity temperature / error / setpoint, PZT output, oscillator and amplifier temperatures, errors
     and currents, mode-locked, slow servo on.
   * SLICE-FPGA-II — the f_ceo and optical frequency counters (and whether the reading is new), lock states, DAC0–2,
     external clock, Zynq temperature, f_ceo integrated phase (option: up to which frequency; slow).
   * HP 8168D — wavelength, power (W and dBm), output on.
   * HP 8563E spectrum analyzer — peak frequency and level (marker), peak frequency from the marker counter
     (MKFC; option: counter resolution), the peak's −3 dB width from the trace, and its center, span, RBW,
     reference level and whether it is on the external 10 MHz. Option: a new single sweep for each sample. It uses
     the analyzer as set on its front panel and stays in single-sweep mode afterwards.
   * Rigol MHO5104 oscilloscope — for CH1–CH4: peak-to-peak, amplitude, max, min, mean, RMS, frequency, period,
     duty cycle, rise time (the scope's own measurements, on its current settings).
   The HP 8563E and the Rigol are only for Data collection: connect them in **Devices** ("Spectrum analyzer ·
   HP 8563E (data collection)", "Oscilloscope · Rigol MHO5104 (data collection)"); no other page uses them.
   Each card also has *readings averaged per sample*, **Own sample rate** (tick it and set a rate to sample that
   instrument faster or slower than the collection — e.g. OPL #2 at 2.5 Hz while the laser is read at 0.2 Hz) and
   **Test read**: one sample now, timed, with the fastest rate that instrument can keep. The Collection panel warns
   when an instrument's rate is faster than it can read.
   While a SLICE-OPL is sampled every 2 s or faster, its own display polls drop to one full poll every 5 s and each
   sample updates the screen instead (servo, error, PLL out: the lock-chain box, the Overview card, the OPL #2
   watchdog), so the two don't queue behind each other on the serial line. Its lock range is read every 10 s
   rather than with every sample. The polls go back to normal when the collection ends.
3. **Start** — all or none. Every card is checked first (an instrument chosen, connected, at least one quantity,
   not chosen twice) and every instrument's own settings are read; if any of that fails **none of the instruments
   start** and no file is written — the reasons are shown in red. **Stop** stops the whole collection.

While running (and afterwards) the page shows **the settings used** and the status instead of the forms: progress,
start and finish, the slot reached and rows written, and per instrument samples, missed, actual rate, how long a
sample takes and the last values. If one instrument fails while running (5 failed reads in a row, or it
disconnects) the **whole collection stops** and says which one. **New collection** brings the forms back with the
same settings.

Files, in the chosen folder: `<name>_<start>.csv` — one row per slot: slot number and time, then for each instrument
the time it was actually read and its quantities (with units in the column names; blank = that instrument missed
the slot) — and `<name>_<start>_settings.json` (the settings used, every instrument's own settings at the start,
and the result). With instruments at different rates there is one CSV per rate — `<name>_<start>_2p5Hz.csv`,
`<name>_<start>_0p2Hz.csv` … (p = decimal point) — each with the instruments at that rate; every file's slot clock
starts at the same moment, so `slot_t_unix` lines them up. A sample may be read late within its slot (the instrument was busy with a display poll); a slot
that passes entirely unread is *missed*. Closing the app stops the collection and closes the file.

## When a device drops out

A value that needs an instrument is shown only while that instrument is connected and answering. When it is
disconnected, is reconnecting or its last poll got no reply, every lock-chain box, Overview card, reference row and
the device's own page says **unknown · not connected / reconnecting / no reply** (readouts show —), never the last
good value, until the next good poll. The status file and data-file headers record such locks as unknown (null).

## Typing in live boxes

Boxes that show the instrument's current value (beat target, PLL gain, setpoints …) are refreshed by every poll —
except while you're typing in one: once you've typed, the box keeps your text until you press Enter (sends it) or
click elsewhere. Then it shows the instrument's value again.

## Reconnect

Every device page has a **Reconnect** button next to its other buttons.
It closes the connection and opens it again at the same address, without changing the instrument — use it when a
device stops answering, or after power-cycling it. If the device isn't connected yet it connects the saved one;
with nothing saved the Devices window opens.

## Help menu

**Help → Diagnostics** shows uptime, memory, threads, Windows GDI / USER handles, widget count and, per instrument,
poll time, last poll, queue length and state, refreshed every 2 s. If the app gets slow after running for days,
open it then and use **Copy** to send the numbers. It also shows how often the window paused for a second or more,
and any freezes recorded.

**If the window stops responding** for 10 s or more, the app writes what every part of it was doing at that moment
to `freeze_YYYYMMDD_HHMMSS.txt` in the log folder (next to `vescentcomb.log`; again every minute while it lasts,
at most 5 files). Once the window responds again the log says how long it hung. If it never comes back, the files
are there anyway: close the app and send the newest one.

**Help → Manual** shows these documents (user guide, troubleshooting, installation, configuration) inside the app,
also in the portable exe. **Help → About** shows the version and the patch the program is at; a portable exe also
shows when it was built and from which git commit (when built from a clone).

## FPGA page

**Status** tab: the f_ceo lock (integrated phase noise, counter error, Lock / Unlock), DAC0 monitor, input spectrum
with the DDC filter, baseband IQ (f_ceo, refreshed every second while the page is shown), phase noise and the counter
trend. **Settings** tab: box vs profile, loop parameters, clock, optical loop, config file and firmware.

f_ceo lock attempts are 30 s apart (`fceo_retry_wait_s`), and so are the watchdog's relocks. The FPGA firmware has
no "stop when railed" setting: after a lost lock its integrator runs DAC0 to a rail (±100 % on the FFC's OSC MOD) and
stays there. The watchdog checks DAC0 whether or not f_ceo reports locked; a railed DAC0 makes it unlock f_ceo,
recentre DAC0 and relock.
