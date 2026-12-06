# Installation

Vescent FFC-100 GPS locking is a Windows desktop application (PySide6 / Qt) written in Python. It also runs on Linux and macOS
for development and with the simulator, but the instrument drivers are tested on Windows.

## Requirements

* Windows 10 or 11
* Python 3.11 or newer (developed on 3.14) — Anaconda or a plain python.org install both work
* A VISA library for GPIB / USB-TMC instruments: Keysight IO Libraries Suite (IVI VISA) or NI-VISA
* Ethernet to the SLICE-FPGA-II (static 192.168.0.x address on the PC)
* USB to the FFC-100 and SLICE-OPL #1 (Vescent USB-serial)

The Python dependencies (numpy, PySide6, pyqtgraph, pyserial) are installed automatically. scipy is no longer
needed (only the test suite uses it, to check the app's own signal processing against it).

## Install

```bat
git clone https://github.com/netadmindave/vescent-ffc100-gps-locking.git
cd vescent-ffc100-gps-locking
python -m pip install -e .
```

`-e` (editable) means updates you pull or unzip into the folder take effect without reinstalling.
For the test suite: `python -m pip install -e .[test]`.

## Portable program (Windows 10 / 11, 64-bit)

The whole application with Python and every library inside — nothing to install on the PC that runs it.
Settings are shared with the installed app (`%LOCALAPPDATA%\vescentcomb\settings.json`).

* **One file:** `build_exe.bat` → `dist\Vescent Lock Management.exe` (about 75 MB). It unpacks itself on every start (a
  "Starting…" window shows meanwhile), so it opens a few seconds slower, more where antivirus scans it.
* **One folder:** `build_exe.bat folder` → `dist\Vescent Lock Management\`. Copy the whole folder; run `Vescent Lock Management.exe` in
  it. Nothing is unpacked, so it starts almost instantly.
* `build_exe.bat` makes its own clean build environment: from a python.org Python 3.11–3.13 if there is one,
  otherwise from Anaconda / Miniconda (a private environment in `%LOCALAPPDATA%\vescentcomb-build\conda`; your own
  environments aren't touched). Either way numpy etc. come from pip wheels: Anaconda's numpy adds Intel MKL
  (hundreds of MB) and DLLs that exist only on the build PC, and the build refuses those.
* **Or let GitHub build both:** Actions → "Build portable exe" → Run workflow; download `VescentLockManagement-windows`
  (the exe and `VescentComb-folder.zip`). A tag like `v0.1.2` attaches them to that release.
* If it can't start, it says why in a message box and writes `VescentComb-error.log`.
* `"Vescent Lock Management.exe" --sim` runs it without hardware; `"Vescent Lock Management.exe" cli status` is the command-line tool.

## Launch

```bat
vescent-comb                 the application
vescent-comb --sim           against the built-in simulator (no hardware)
vescent-comb-cli -h              the command-line tool (see docs/cli.md)
```

`python -m vescentcomb.gui.app` works too.

### Windows launcher (Anaconda)

`launch_apps.bat` (in the folder above the three application folders) activates your conda environment and
offers a menu for all three applications, without console windows. Set `CONDA_ENV` at the top of the file to the
environment you installed into. Its option **4** runs `pip install -e .` in each application folder; **D**
starts an application with a console window, to see why it won't start.

## Check the install

```bat
python -m pytest            (needs the [test] extra; everything runs against the simulator)
vescent-comb --sim
```
