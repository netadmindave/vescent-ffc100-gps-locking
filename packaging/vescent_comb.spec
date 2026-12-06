# PyInstaller spec: Vescent FFC-100 GPS locking as a portable Windows program (all libraries inside).
#
#   pyinstaller --clean --noconfirm packaging/vescent_comb.spec          → dist/Vescent Lock Management.exe  (one file)
#   set VC_ONEDIR=1 & pyinstaller --clean --noconfirm packaging/vescent_comb.spec
#                                                                        → dist/Vescent Lock Management/  (one folder)
#
# One file unpacks itself into %TEMP% on every start (slow where antivirus scans each file), so the bundle is
# kept lean: only what the app imports. The one-folder build starts almost instantly.
# Build with numpy from pip wheels, never Anaconda's numpy/scipy (Intel MKL: hundreds of MB, DLLs found only on
# the build PC). build_exe.bat uses a python.org Python, or else a clean Anaconda environment with pip wheels.
import os
import sys
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

sys.path.insert(0, SPECPATH)
import build_check  # noqa: E402

_why = build_check.problem()
if _why and not os.environ.get("VC_ALLOW_CONDA"):
    raise SystemExit("Not building: " + _why)

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))
PKG = os.path.join(ROOT, "vescentcomb")
ONEDIR = bool(os.environ.get("VC_ONEDIR"))

# The comb module is loaded at run time from <package>/addons, so its files go in as data — and it is also
# analysed as code, so everything it imports is bundled.
datas = []
for d, dirs, files in os.walk(os.path.join(PKG, "addons")):
    dirs[:] = [x for x in dirs if x not in ("tests", "__pycache__")]
    for f in files:
        if not f.endswith((".pyc", ".pyo")):
            datas.append((os.path.join(d, f), os.path.relpath(d, ROOT)))
datas += collect_data_files("pyqtgraph", excludes=["**/examples/**", "**/opengl/**"])
datas.append((os.path.join(PKG, "gui", "icons"), "vescentcomb/gui/icons"))      # window / taskbar icon
# build stamp for Help → About: patch (from vescentcomb/_build.py), date, and the git commit if built from a clone
import datetime as _dt, json as _json, re as _re, subprocess as _sp, tempfile as _tf
_patch = int(_re.search(r"PATCH = (\d+)", open(os.path.join(PKG, "_build.py")).read()).group(1))
try:
    _git = _sp.run(["git", "-C", ROOT, "describe", "--always", "--dirty"], capture_output=True, text=True,
                   timeout=10).stdout.strip() or None
except Exception:
    _git = None
_stamp_dir = _tf.mkdtemp(prefix="vc-build-")
with open(os.path.join(_stamp_dir, "build.json"), "w", encoding="utf-8") as _fh:
    _json.dump({"patch": _patch, "built": _dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "git": _git}, _fh)
datas.append((os.path.join(_stamp_dir, "build.json"), "vescentcomb"))
for _f in ("user-guide.md", "troubleshooting.md", "installation.md", "configuration.md"):     # Help → Manual
    if os.path.exists(os.path.join(ROOT, "docs", _f)):
        datas.append((os.path.join(ROOT, "docs", _f), "docs"))
ICON = os.path.join(SPECPATH, "vescentcomb.ico")                                  # the exe file's icon
EXE_NAME = "Vescent Lock Management"                                             # → "Vescent Lock Management.exe"

PG_SKIP = ("examples", "opengl", "jupyter", "canvas", "flowchart", "console", "multiprocess", "exporters.Matplotlib")
hidden = (collect_submodules("vescentcomb", filter=lambda m: ".tests" not in m)
          + collect_submodules("vescentcomb.addons.comb_lock", filter=lambda m: ".tests" not in m)
          + collect_submodules("pyqtgraph", filter=lambda m: not any(x in m for x in PG_SKIP))
          + collect_submodules("pyvisa") + ["serial.tools.list_ports"])     # GPIB via the PC's VISA driver

# not used by the app (pulled in only as optional extras of other libraries)
EXCLUDE = ["scipy", "tkinter", "matplotlib", "IPython", "pytest", "PyQt5", "PyQt6", "PySide2", "pandas", "PIL", "lxml", "yaml",
           "chardet", "charset_normalizer", "sqlite3", "pyqtgraph.examples", "pyqtgraph.opengl", "OpenGL"]
EXCLUDE += ["PySide6." + m for m in (
    "QtQuick", "QtQuickWidgets", "QtQuick3D", "QtQml", "QtQmlModels", "QtPdf", "QtPdfWidgets", "QtWebEngineCore", "QtWebEngineWidgets", "QtWebChannel", "QtWebSockets", "Qt3DCore",
    "Qt3DRender", "QtMultimedia", "QtMultimediaWidgets", "QtCharts", "QtDataVisualization", "QtGraphs",
    "QtBluetooth", "QtPositioning", "QtSensors", "QtSql", "QtTest", "QtDesigner", "QtUiTools", "QtHelp",
    "QtRemoteObjects", "QtScxml", "QtSerialBus", "QtSerialPort", "QtSpatialAudio", "QtTextToSpeech", "QtLocation",
    "QtNfc", "QtHttpServer", "QtStateMachine", "QtConcurrent", "QtDBus")]

a = Analysis([os.path.join(SPECPATH, "entry.py")], pathex=[ROOT], datas=datas, hiddenimports=hidden,
             excludes=EXCLUDE, noarchive=False)

# Qt files the widgets app never loads: translations, Qt Quick / QML / PDF / Wayland libraries, and on Windows
# the software OpenGL renderer and the Direct3D shader compiler (both only for Qt Quick)
DROP = ("translations", "opengl32sw", "d3dcompiler", "Qt6Quick", "Qt6Qml", "Qt6Pdf", "Qt6VirtualKeyboard",
        "libQt6Quick", "libQt6Qml", "libQt6Pdf", "libQt6Wayland", "wayland", "egldeviceintegrations",
        "qml/", "qml\\")             # (QtOpenGL stays: pyqtgraph's plot code always imports it)
keep = lambda entry: not any(x in entry[0].replace("\\", "/") or x in str(entry[1]) for x in DROP)
a.binaries = [b for b in a.binaries if keep(b)]
a.datas = [d for d in a.datas if keep(d)]

pyz = PYZ(a.pure)

# a "Starting…" splash while the one-file exe unpacks (needs Tcl/Tk in the build Python; python.org has it)
splash = None
if not ONEDIR:
    try:
        import tkinter  # noqa: F401
        splash = Splash(os.path.join(SPECPATH, "splash.png"), binaries=a.binaries, datas=a.datas,
                        text_pos=(18, 112), text_size=10, text_color="#9AA4B2", minify_script=True)
    except Exception:
        splash = None

if ONEDIR:
    exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name=EXE_NAME, console=False, upx=False,
              icon=ICON)
    coll = COLLECT(exe, a.binaries, a.datas, name=EXE_NAME, upx=False)
else:
    extra = [splash, splash.binaries] if splash else []
    exe = EXE(pyz, a.scripts, *extra, a.binaries, a.datas, [], name=EXE_NAME, console=False, upx=False,
              runtime_tmpdir=None, debug=False, strip=False, icon=ICON)
