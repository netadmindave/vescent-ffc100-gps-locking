"""Serial helpers: an ASCII line transport and a port lister."""
from __future__ import annotations

import time
import threading
from dataclasses import dataclass
from typing import List, Optional

try:
    import serial
    import serial.tools.list_ports
except ImportError:  # pragma: no cover - pyserial is a hard dependency
    serial = None


@dataclass
class PortInfo:
    device: str
    description: str = ""
    hwid: str = ""
    vid: Optional[int] = None
    pid: Optional[int] = None
    serial_number: str = ""
    manufacturer: str = ""

    @property
    def is_bluetooth(self) -> bool:
        d = (self.description or "").lower()
        h = (self.hwid or "").upper()
        return "bluetooth" in d or h.startswith("BTHENUM") or "RFCOMM" in self.device.upper()

    @property
    def usb_family(self) -> str:
        """Rough chip family from the USB vendor ID."""
        return {0x10C4: "cp210x", 0x0403: "ftdi", 0x067B: "prolific",
                0x1A86: "ch34x", 0x0483: "stm32"}.get(self.vid or -1, "cdc" if self.vid else "")


def list_serial_ports() -> List[PortInfo]:
    if serial is None:
        return []
    out = []
    for p in serial.tools.list_ports.comports():
        out.append(PortInfo(device=p.device, description=p.description or "",
                            hwid=p.hwid or "", vid=p.vid, pid=p.pid,
                            serial_number=p.serial_number or "",
                            manufacturer=p.manufacturer or ""))
    return out


def _has_reply_line(data: bytes, echo: str) -> bool:
    """True when ``data`` ends with a line end and holds a line other than the command's echo."""
    if not data or data[-1:] not in (b"\r", b"\n"):
        return False
    text = data.decode("ascii", errors="replace")
    for line in text.replace("\r", "\n").split("\n"):
        t = "".join(line.split()).lower()
        if t and t != echo:
            return True
    return False


class SerialLine:
    """Thread-safe ASCII command/response transport.

    ``eol`` is appended to every command ("\\r" for the SLICE-OPL,
    "\\r\\n" for the FFC-100). Replies are read until the line goes quiet,
    which copes with devices that echo and send multi-line responses.
    """

    def __init__(self, port: Optional[str] = None, baudrate: int = 115200,
                 timeout: float = 1.0, eol: str = "\r", quiet: float = 0.05,
                 ser=None):
        if ser is None:
            if serial is None:
                raise ImportError("pyserial is required: pip install pyserial")
            ser = serial.Serial(port=port, baudrate=baudrate,
                                bytesize=serial.EIGHTBITS, parity=serial.PARITY_NONE,
                                stopbits=serial.STOPBITS_ONE, timeout=timeout,
                                xonxoff=False, rtscts=False, dsrdtr=False)
            time.sleep(0.1)
        self.ser = ser
        self.port = port or getattr(ser, "port", "") or ""
        self.eol = eol
        self.quiet = quiet
        self.lock = threading.RLock()
        try:
            self.ser.reset_input_buffer()
        except Exception:
            pass

    @property
    def timeout(self) -> float:
        return getattr(self.ser, "timeout", None) or 1.0

    def write(self, cmd: str) -> None:
        with self.lock:
            self.ser.reset_input_buffer()
            self.ser.write((cmd.strip() + self.eol).encode("ascii"))
            self.ser.flush()

    def read(self, timeout: Optional[float] = None) -> str:
        """Wait for the reply to begin, then drain until the line goes quiet."""
        with self.lock:
            deadline = time.time() + (timeout if timeout is not None else self.timeout)
            while self.ser.in_waiting == 0 and time.time() < deadline:
                time.sleep(0.005)
            data = b""
            while True:
                n = self.ser.in_waiting
                if n:
                    data += self.ser.read(n)
                    time.sleep(self.quiet)
                else:
                    break
            return data.decode("ascii", errors="replace").strip()

    def query(self, cmd: str, timeout: Optional[float] = None) -> str:
        with self.lock:
            self.write(cmd)
            return self.read(timeout)

    def query_line(self, cmd: str, timeout: Optional[float] = None, settle: float = 0.002) -> str:
        """Like ``query`` but returns as soon as a reply line has arrived — a line ending in CR or LF that is not
        just the echo of ``cmd`` — instead of waiting for the line to stay quiet for ``quiet`` seconds after every
        piece. For one-value replies (``READVOLT 1`` → ``0.0123``) this saves the 50 ms quiet wait per query.
        A reply that doesn't look like that (no line end, only the echo, a prompt) falls back to the quiet rule."""
        with self.lock:
            self.write(cmd)
            deadline = time.time() + (timeout if timeout is not None else self.timeout)
            data = b""
            echo = "".join(cmd.split()).lower()
            last_rx = None
            while True:
                n = self.ser.in_waiting
                if n:
                    data += self.ser.read(n)
                    last_rx = time.time()
                    if _has_reply_line(data, echo):
                        time.sleep(settle)                   # the LF of a CR LF pair, if one is still coming
                        n = self.ser.in_waiting
                        if n:
                            data += self.ser.read(n)
                        break
                    continue
                now = time.time()
                if last_rx is not None and now - last_rx >= self.quiet:
                    break                                    # quiet rule (no reply line seen)
                if last_rx is None and now >= deadline:
                    break
                time.sleep(0.001)
            return data.decode("ascii", errors="replace").strip()

    def close(self) -> None:
        try:
            if self.ser.is_open:
                self.ser.close()
        except Exception:
            pass

    @property
    def is_open(self) -> bool:
        return bool(getattr(self.ser, "is_open", False))
