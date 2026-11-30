# User guide

## Main window

The left bar lists the pages; the chain pills at the top show GPS → FFC → f_ceo → f_rep at a glance. **Devices…**
assigns instruments; **Logs…** shows the log; **Settings** holds application options ("Ask before actions"
brings back confirmation dialogs; by default there are none).

## Overview

Each instrument's connection and key readings, and the 10 MHz reference panel.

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
don't count) and the beat-error plots and readouts show the beat relative to it: 0 Hz while locked. Until an offset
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
