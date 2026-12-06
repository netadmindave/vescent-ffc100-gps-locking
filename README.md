# Vescent Lock Management

Locks a **Vescent FFC-100** fiber frequency comb to GPS — f_rep through a **SLICE-OPL** (OPL #1) referenced to a
GPS-disciplined 10 MHz, f_ceo with a **SLICE-FPGA-II** — and locks a tunable **HP 8168D** laser to the comb through
a second SLICE-OPL (OPL #2), with a watchdog that keeps the comb locks. (The laser lock used to be the separate
Tunable Laser Stabilization app; it is now part of this one.)

Part of a two-application bench for comb-referenced heterodyne measurements (CREOL, UCF):

| Repository | Application |
|---|---|
| **Vescent Lock Management** (this) | comb, its locks and the laser lock (`vescent-comb`) |
| Lab Tools Management | the other bench instruments (`lab-tools`) |

## Features

* One-button comb lock: brings the FFC-100 laser up if it is off → f_ceo lock (pushes the FPGA config if the box is
  blank) → cavity walk → OPL #1 and slow servo.
* Every step re-checks every lock made so far; faults are recovered and the sequence retried.
* Watchdog (switched on by your own lock run) relocks after a lasting fault or a railed DAC0, attempts 30 s apart,
  at most 6 per hour; its state is shown in the top bar.
* Daily drift recalibration of OPL #1 (default 06:00) and a button for it.
* Pages for the FFC-100, SLICE-FPGA-II (status: lock, input spectrum with DDC filter, IQ, phase noise; settings:
  profile vs box, loop parameters, clock, config) and OPL #1 (including servo auto-tune). Trends show the last hour
  with min / max insets.
* Watchdog also checks that the FFC slow servo is still on (turns it back on by itself when every lock is fine),
  that the OPL #1 error is inside its lock range and its PLL output isn't railed / near a rail, and that the OSC MOD
  (DAC0) isn't railed or close to a rail.
* **Laser lock** section: **Laser stability** (lock state, laser drift and lock-point jumps from the OPL #2 over
  the last hour, on one time axis; Clear data to mark a start), OPL #2
  (same pages and features as OPL #1) with automatic PLL **invert hops** when the output nears a rail and a lock
  watchdog checking every 0.5 s, and the HP 8168D laser page (0.1 nm steps, ≤ 577 µW).
* **Data collection**: one linked collection from several instruments — all start, sample on one clock and stop
  together (if one can't run, none do), into one CSV with the settings used beside it; live status and progress.
* Help → Manual (these docs), Help → About (version and patch) and Help → Diagnostics (memory, threads, GDI handles,
  poll times — for slow-down reports); if the window ever hangs, a freeze_*.txt file records what it was doing.
* Portable Windows program: `build_exe.bat` → "Vescent Lock Management.exe" (no Python needed on the PC).
* Command-line tool and Python API; a full simulator for trying everything without hardware.

## Quick start

```bat
python -m pip install -e .
vescent-comb            (or: vescent-comb --sim)
vescent-comb-cli status
```

## Documentation

* [Installation](docs/installation.md) · [User guide](docs/user-guide.md) · [Configuration](docs/configuration.md)
* [Command-line tool](docs/cli.md) · [Python API guide](docs/api.md) · [API reference](docs/api-reference.md)
* [Instruments](docs/instruments.md) · [Architecture](docs/architecture.md) · [Troubleshooting](docs/troubleshooting.md)
* [Development](docs/development.md) · [Changelog](CHANGELOG.md)

## License

BSD 3-Clause — see [LICENSE](LICENSE) and [NOTICE](NOTICE.md) (third-party names; SLICE-FPGA-II code origin).
