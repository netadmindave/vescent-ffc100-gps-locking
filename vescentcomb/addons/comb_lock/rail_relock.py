"""Engage and relock the OPL #2 servo when the beat may be above *or* below the comb tooth.

The sign of the error signal depends on which side of the tooth the laser sits, so a servo with the wrong PLL
polarity runs straight to a rail. Procedure (the user's bench rules):

* **engage**: servo ON; if the PLL output stays on a rail for more than ``rail_s`` (2 s), servo OFF, toggle
  PLLINVT, wait ``invert_wait_s`` (2 s), servo ON and watch again. Both polarities railing = not lockable now.
* **relock**: servo OFF, wait ``off_wait_s`` (5 s), then engage.

Used by the lock sequence, the "Monitor PLL output" option on the OPL #2 page and the auto-tune.
"""
from __future__ import annotations

import time
from typing import Callable, Optional

RAIL_MARGIN = 0.02            # within 2 % of PLLMIN / PLLMAX counts as "on the rail"
BUSY = {"sequence": False}    # the lock sequence handles rails itself: the PLL-output monitor stands aside


def rail_state(out, lo, hi, margin: float = RAIL_MARGIN) -> Optional[str]:
    """"low" / "high" when the PLL output sits on a rail, "" when off the rails, None if unreadable."""
    if not all(isinstance(x, (int, float)) for x in (out, lo, hi)) or hi <= lo:
        return None
    m = margin * (hi - lo)
    return "low" if out <= lo + m else "high" if out >= hi - m else ""


def read_rail(opl) -> Optional[str]:
    return rail_state(opl.read_voltage("pll_out"), opl.get_pll_min(), opl.get_pll_max())


def railed_for(opl, seconds: float, sleep: Callable[[float], None] = time.sleep, poll_s: float = 0.2,
               check: Callable[[], None] = lambda: None) -> bool:
    """True if the PLL output is on a rail for the whole of ``seconds`` (any sample off the rails → False)."""
    t_end = time.time() + seconds
    while True:
        check()
        st = read_rail(opl)
        if st == "" or st is None and seconds <= 0:
            return False
        if time.time() >= t_end:
            return bool(st)
        sleep(poll_s)


def engage(opl, log: Callable[[str], None] = print, rail_s: float = 2.0, invert_wait_s: float = 2.0,
           sleep: Callable[[float], None] = time.sleep, check: Callable[[], None] = lambda: None,
           poll_s: float = 0.2) -> bool:
    """Servo ON; invert the PLL once if it rails for more than ``rail_s``. True = holding off the rails."""
    opl.set_servo(True)
    for attempt in range(2):
        if not railed_for(opl, rail_s, sleep, poll_s, check):
            return True
        if attempt == 1:
            break
        inv = bool(opl.get_pll_invert() in (True, 1, "1", "ON"))
        log(f"PLL output railed ({read_rail(opl)}) for {rail_s:g} s — beat on the other side of the tooth? "
            f"inverting the PLL ({'ON → OFF' if inv else 'OFF → ON'})")
        opl.set_servo(False)
        opl.set_pll_invert(not inv)
        sleep(invert_wait_s)
        check()
        opl.set_servo(True)
    log("PLL output railed with both polarities")
    return False


def relock(opl, log: Callable[[str], None] = print, off_wait_s: float = 5.0, rail_s: float = 2.0,
           invert_wait_s: float = 2.0, sleep: Callable[[float], None] = time.sleep,
           check: Callable[[], None] = lambda: None, poll_s: float = 0.2) -> bool:
    """Servo OFF, wait ``off_wait_s``, then engage (with the invert step)."""
    opl.set_servo(False)
    sleep(off_wait_s)
    check()
    return engage(opl, log, rail_s, invert_wait_s, sleep, check, poll_s)
