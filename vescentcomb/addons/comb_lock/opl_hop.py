"""OPL #2 invert hops: keep the laser locked while it drifts further than the AOM can follow.

Ported from the bench notebook "OPL lock with invert hops" (Combined_with_hops.ipynb; its analyzer part isn't used here).
When the PLL output comes close to a rail while locked, toggle PLL Invert: the loop drops the current lock point and
catches the next one the AOM can still reach, 50 MHz away. Each lock point is a *group*, named by its distance from
the start (0, -50, +50 … MHz). A hop at the lower rail goes to the next group down, at the upper rail the next group
up (distances from the start, not a calibrated sign of the optical frequency).

* Locked = |error| < the OPL's lock range. A relock needs ``relock_confirm`` locked samples in a row, ignoring
  samples within ``hop_blank_s`` of an invert.
* No relock within ``relock_timeout_s`` → toggle Invert again, up to ``max_invert_tries`` per attempt. A lock that
  drops before it has held ``try_reset_s`` keeps the attempt (and its try count) going; once held, the count resets.
  After the last try the lock is *lost*: no more inverts until it locks again by itself.
* Which group after a relock comes from the PLL jump: ΔV50 = 50 / AOM range × (rail span); the group change is
  −50 MHz × round(ΔV / ΔV50), with the parity of the number of inverts. After two good hops the measured ΔV50 replaces
  the estimate. An unlock longer than ``new_segment_after_s`` starts a new segment (S2, S3 …), group back to 0.

The controller only decides; the page writes PLLINVT. Feed it every OPL #2 poll with ``update``.
"""
from __future__ import annotations

import collections
import statistics
import time
from dataclasses import asdict, dataclass
from typing import Callable, Dict, List, Optional


@dataclass
class HopParams:
    auto_hop: bool = True               # False: track and log only, never touch Invert
    use_pll_limits: bool = False        # True: rails = PLLMIN / PLLMAX; False: the effective rails below
    rail_lo_v: float = 1.57             # effective rails seen on the bench (the top clips below PLLMAX)
    rail_hi_v: float = 8.44
    hop_margin_v: float = 0.5           # invert when the PLL output is within this of a rail (while locked)
    aom_range_mhz: float = 100.0        # optical shift across the rails → expected PLL jump for one hop
    hop_mhz: float = 50.0
    relock_confirm: int = 1             # consecutive locked samples = relocked
    hop_blank_s: float = 0.3            # ignore samples this soon after writing Invert
    relock_timeout_s: float = 3.0       # no relock by then → toggle Invert again
    max_invert_tries: int = 5           # inverts per attempt before the lock is marked lost
    try_reset_s: float = 3.0            # the try count resets once the lock has held this long
    hop_cooldown_s: float = 3.0         # no new hop this soon after a relock
    new_segment_after_s: float = 30.0   # an unlock longer than this restarts the group count

    def dv50_expected(self, lo: float, hi: float) -> float:
        return self.hop_mhz / self.aom_range_mhz * (hi - lo)


@dataclass
class HopEvent:
    t: float
    kind: str                            # hop · invert · relocked · held · dropped · lost · unlock · relock · segment
    text: str
    segment: int
    group: float
    data: Dict

    def row(self) -> Dict:
        return {"timestamp": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(self.t)), "event": self.kind,
                "segment": self.segment, "group_mhz": self.group, "text": self.text, **self.data}


def gname(seg: int, g: float) -> str:
    return f"S{seg}:{g:+.0f}" if seg > 1 else f"{g:+.0f}"


class HopController:
    def __init__(self, params: Optional[HopParams] = None, on_event: Callable[[HopEvent], None] = lambda e: None,
                 clock: Callable[[], float] = time.monotonic, wall: Callable[[], float] = time.time):
        self.p = params or HopParams()
        self.on_event, self.clock, self.wall = on_event, clock, wall
        self.events: collections.deque = collections.deque(maxlen=500)
        self.reset()

    # ---- state --------------------------------------------------------------------------------------------
    def reset(self, invert: Optional[bool] = None):
        self.phase = "starting"             # locked · hopping · unlocked · lost · servo off
        self.seg, self.group = 1, 0.0
        self.invert = invert
        self.dv_good: List[float] = []
        self.hop: Optional[Dict] = None
        self.tries = self.seq = 0
        self.t_seq = 0.0
        self.confirm, self.confirm_v = 0, []
        self.last_locked_v = self.v_unlock = self.t_unlock = None
        self.k_unlock = 0
        self.t_cool = self.t_relock = 0.0
        self.n = collections.Counter()

    def rails(self, pll_min=None, pll_max=None):
        if self.p.use_pll_limits and isinstance(pll_min, (int, float)) and isinstance(pll_max, (int, float)) \
                and pll_max > pll_min:
            return float(pll_min), float(pll_max)
        return self.p.rail_lo_v, self.p.rail_hi_v

    def dv50(self, lo, hi) -> float:
        return float(statistics.median(self.dv_good)) if len(self.dv_good) >= 2 else self.p.dv50_expected(lo, hi)

    def group_change(self, dv: float, k: int, lo, hi):
        """PLL jump → group change: a jump up of one ΔV50 = one group down (−50 MHz), as at the lower rail. Lock
        points alternate in polarity, so after k inverts the number of 50 MHz steps has the parity of k."""
        ratio = dv / self.dv50(lo, hi)
        n = int(round(ratio))
        if (n - k) % 2:
            n = n + 1 if ratio > n else n - 1
        return -self.p.hop_mhz * n, n, ratio

    def _event(self, kind: str, text: str, **data):
        e = HopEvent(self.wall(), kind, text, self.seg, self.group, data)
        self.events.append(e)
        self.n[kind] += 1
        self.on_event(e)

    def summary(self) -> Dict:
        return {"phase": self.phase, "group": gname(self.seg, self.group), "segment": self.seg,
                "tries": self.tries, "attempts": self.seq, "dv50_measured": len(self.dv_good) >= 2,
                **{f"n_{k}": v for k, v in self.n.items()}}

    # ---- one OPL sample ------------------------------------------------------------------------------------
    def update(self, d: Dict) -> List[tuple]:
        """Feed one OPL #2 poll (servo_on, error_v, pll_out_v, lock_range, pll_min, pll_max, pll_invert).
        Returns the actions to carry out: [("invert", True/False)]."""
        p, t = self.p, self.clock()
        err, out, rng = d.get("error_v"), d.get("pll_out_v"), d.get("lock_range")
        ok = all(isinstance(x, (int, float)) for x in (err, out, rng))
        if self.invert is None and d.get("pll_invert") is not None:
            self.invert = bool(d.get("pll_invert"))
        if not ok:
            return []
        if not d.get("servo_on"):
            if self.phase != "servo off":
                self.phase, self.hop, self.tries, self.confirm, self.confirm_v = "servo off", None, 0, 0, []
            return []
        if self.phase == "servo off":
            self.phase = "starting"
        lo, hi = self.rails(d.get("pll_min"), d.get("pll_max"))
        locked = abs(err) < rng
        near = "low" if out - lo < p.hop_margin_v else "high" if hi - out < p.hop_margin_v else None
        acts: List[tuple] = []

        def do_invert():
            self.invert = not bool(self.invert)
            acts.append(("invert", self.invert))
            self.n["inverts"] += 1

        if self.phase == "starting":
            self.phase = "locked" if locked else "unlocked"
            if not locked:
                self.t_unlock, self.v_unlock, self.k_unlock = t, None, 0

        elif self.phase == "locked":
            if locked:
                self.last_locked_v = out
                if self.tries and t - self.t_relock >= p.try_reset_s:              # the attempt held
                    self._event("held", f"held {p.try_reset_s:g} s in {gname(self.seg, self.group)} after "
                                        f"{self.tries} invert(s)", seq=self.seq, tries=self.tries)
                    self.tries = 0
                if p.auto_hop and near and t >= self.t_cool and self.tries == 0:
                    self.seq, self.tries, self.t_seq = self.seq + 1, 1, t
                    do_invert()
                    self.hop = {"t_cmd": t, "rail": near, "v_before": out, "group_from": self.group, "n_inv": 1}
                    self._event("hop", f"HOP #{self.seq} from {gname(self.seg, self.group)} at the {near} rail "
                                       f"(PLL {out:.2f} V) → Invert {'ON' if self.invert else 'OFF'}",
                                seq=self.seq, tries=1, rail=near, v_before=round(out, 3), invert=self.invert)
                    self.phase, self.confirm, self.confirm_v = "hopping", 0, []
            elif p.auto_hop and self.tries and self.tries < p.max_invert_tries:      # dropped before it held
                do_invert()
                self.tries += 1
                self.hop = {"t_cmd": t, "rail": self.hop["rail"] if self.hop else "", "v_before": self.last_locked_v,
                            "group_from": self.group, "n_inv": 1}
                self._event("dropped", f"dropped within {p.try_reset_s:g} s → Invert "
                                       f"{'ON' if self.invert else 'OFF'} (try {self.tries}/{p.max_invert_tries})",
                            seq=self.seq, tries=self.tries, pll_v=round(out, 3), error_v=round(err, 3))
                self.phase, self.confirm, self.confirm_v = "hopping", 0, []
            elif p.auto_hop and self.tries:                                          # dropped on the last try
                self._event("lost", f"LOST after {self.tries} inverts; hops paused until it locks again",
                            seq=self.seq, tries=self.tries, pll_v=round(out, 3))
                self.phase, self.t_unlock, self.v_unlock = "lost", t, self.last_locked_v
                self.confirm, self.confirm_v, self.tries, self.k_unlock = 0, [], 0, 0
            else:
                self.phase, self.t_unlock, self.v_unlock = "unlocked", t, self.last_locked_v
                self.confirm, self.confirm_v, self.k_unlock = 0, [], 0
                self._event("unlock", f"UNLOCK in {gname(self.seg, self.group)} (error {err:+.2f} V, "
                                      f"PLL {out:.2f} V)", pll_v=round(out, 3), error_v=round(err, 3))

        elif self.phase == "hopping":
            if locked and t - self.hop["t_cmd"] >= p.hop_blank_s:
                self.confirm += 1
                self.confirm_v.append(out)
            else:
                self.confirm, self.confirm_v = 0, []
            if self.confirm >= p.relock_confirm:
                v_after = float(statistics.median(self.confirm_v))
                dv = v_after - self.hop["v_before"]
                dg, n, ratio = self.group_change(dv, self.hop["n_inv"], lo, hi)
                flags = []
                if self.tries == 1 and self.hop["rail"]:
                    expect = -p.hop_mhz if self.hop["rail"] == "low" else p.hop_mhz
                    if dg != expect:
                        flags.append(f"moved {dg:+.0f} MHz, expected {expect:+.0f}")
                if abs(ratio - round(ratio)) > 0.3:
                    flags.append(f"ΔV is {ratio:.2f} × ΔV50, not a whole number of hops")
                if self.tries == 1 and abs(n) == 1 and not flags:
                    self.dv_good.append(abs(dv))
                    self.dv_good = self.dv_good[-50:]
                self.group += dg
                self._event("relocked", f"relocked {t - self.hop['t_cmd']:.2f} s after invert {self.tries} → "
                                        f"{gname(self.seg, self.group)} (PLL {self.hop['v_before']:.2f} → "
                                        f"{v_after:.2f} V, ΔV {dv:+.2f} V)" + (f"  ⚠ {'; '.join(flags)}" if flags else ""),
                            seq=self.seq, tries=self.tries, rail=self.hop["rail"], group_from=self.hop["group_from"],
                            group_to=self.group, dv_v=round(dv, 3), dv50_v=round(self.dv50(lo, hi), 3),
                            relock_s=round(t - self.hop["t_cmd"], 2), flag="; ".join(flags))
                self.phase, self.t_cool, self.t_relock, self.last_locked_v = "locked", t + p.hop_cooldown_s, t, v_after
            elif t - self.hop["t_cmd"] > p.relock_timeout_s:
                if self.tries < p.max_invert_tries:
                    do_invert()
                    self.tries += 1
                    self.hop = dict(self.hop, t_cmd=t, n_inv=self.hop["n_inv"] + 1)
                    self._event("invert", f"no relock in {p.relock_timeout_s:g} s → Invert "
                                          f"{'ON' if self.invert else 'OFF'} (try {self.tries}/{p.max_invert_tries})",
                                seq=self.seq, tries=self.tries, invert=self.invert, pll_v=round(out, 3))
                    self.confirm, self.confirm_v = 0, []
                else:
                    self._event("lost", f"LOST: no relock after {self.tries} inverts; hops paused until it locks "
                                        "again", seq=self.seq, tries=self.tries, pll_v=round(out, 3))
                    self.phase, self.t_unlock, self.v_unlock = "lost", self.t_seq, self.hop["v_before"]
                    self.confirm, self.confirm_v, self.k_unlock = 0, [], self.hop["n_inv"]
                    self.hop, self.tries = None, 0

        elif self.phase in ("unlocked", "lost"):
            if locked:
                self.confirm += 1
                self.confirm_v.append(out)
            else:
                self.confirm, self.confirm_v = 0, []
            if self.confirm >= p.relock_confirm:
                v_after = float(statistics.median(self.confirm_v))
                gap = t - (self.t_unlock if self.t_unlock is not None else t)
                if self.v_unlock is not None and gap <= p.new_segment_after_s:
                    dg, n, _ = self.group_change(v_after - self.v_unlock, self.k_unlock, lo, hi)
                    self.group += dg
                    self._event("relock", f"relocked by itself after {gap:.1f} s → {gname(self.seg, self.group)}",
                                gap_s=round(gap, 1), group_to=self.group,
                                flag="" if dg == 0 else f"moved {dg:+.0f} MHz")
                else:
                    self.seg, self.group = self.seg + 1, 0.0
                    self._event("segment", f"locked after {gap:.0f} s unlocked → new segment "
                                           f"{gname(self.seg, self.group)} (drift during the gap unknown)",
                                gap_s=round(gap, 1))
                self.phase, self.confirm, self.confirm_v = "locked", 0, []
                self.last_locked_v, self.t_cool, self.t_relock = v_after, t + p.hop_cooldown_s, t
        return acts

    def params_dict(self) -> Dict:
        return asdict(self.p)
