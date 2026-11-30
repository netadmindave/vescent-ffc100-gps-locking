"""Entry point of the single-file executable.

    VescentComb.exe [--sim] [--settings FILE] …        the application
    VescentComb.exe cli [--sim] [--json] COMMAND …     the command-line tool (same as vescent-comb-cli)
"""
import sys


def _attach_console():
    """The exe is a windowed app; for "cli", print into the console it was started from (Windows)."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        if ctypes.windll.kernel32.AttachConsole(-1):
            sys.stdout = open("CONOUT$", "w", buffering=1)
            sys.stderr = open("CONOUT$", "w", buffering=1)
    except Exception:
        pass


def _report_startup_error(exc: BaseException):
    """The exe has no console: show the error and write VescentComb-error.log (next to the exe if it can,
    else in %LOCALAPPDATA%\\vescentcomb) instead of silently not appearing."""
    import os
    import traceback
    text = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
    places = [os.path.dirname(os.path.abspath(sys.executable)),
              os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "vescentcomb")]
    where = ""
    for d in places:
        try:
            os.makedirs(d, exist_ok=True)
            path = os.path.join(d, "VescentComb-error.log")
            with open(path, "a", encoding="utf-8") as fh:
                fh.write(text + "\n")
            where = path
            break
        except OSError:
            continue
    _close_splash()
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, f"VescentComb couldn't start:\n\n{exc}\n\nDetails: {where}",
                                             "VescentComb", 0x10)
        except Exception:
            pass
    else:
        sys.stderr.write(text)


def _close_splash():
    import os
    if "_PYI_SPLASH_IPC" not in os.environ:   # no splash in this build / run: don't import pyi_splash at all
        return
    try:
        import pyi_splash
        pyi_splash.close()
    except Exception:
        pass


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "cli":
        _close_splash()
        _attach_console()
        from vescentcomb.cli import main as cli_main
        return cli_main(sys.argv[2:])
    from vescentcomb.gui.app import main as gui_main
    return gui_main(sys.argv[1:])


if __name__ == "__main__":
    import multiprocessing
    multiprocessing.freeze_support()
    try:
        rc = main()
    except SystemExit:
        raise
    except BaseException as e:            # noqa: BLE001 — anything at start-up: report it, don't vanish
        _report_startup_error(e)
        rc = 1
    sys.exit(rc)
