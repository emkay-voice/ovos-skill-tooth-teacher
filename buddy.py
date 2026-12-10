"""The brushing buddy's two minutes: where to brush, and when.

The mouth is brushed the same way every time, so it becomes a habit: four
parts – up on the left, up on the right, down on the right, down on the left
– and in each part the outside first, then the inside, then the tops you chew
with. "Left" and "right" are the brusher's own, and the screen draws the
mouth as a mirror shows it, so up on the left is up on the left of the
screen too.

This file only knows the plan and the time. What is said is in ``locale/``
(``brush_<part>``, ``brush_inside`` …), how it is drawn in ``mouth.py``,
and the skill runs the clock.
"""
from dataclasses import dataclass
from typing import List, Optional

PARTS = ("upper_left", "upper_right", "lower_right", "lower_left")
SURFACES = ("outside", "inside", "chewing")

#: how the time of one part is shared between its surfaces (outside gets most:
#: it is the biggest, and where the brush starts)
SHARE = {"outside": 0.4, "inside": 0.35, "chewing": 0.25}

#: seconds in all – two minutes, as every brushing advice we know says
TOTAL = 120


@dataclass(frozen=True)
class Stretch:
    """One stretch of brushing: a surface of a part, from ``start`` to ``end``
    seconds after the brushing began."""
    part: str
    surface: str
    start: float
    end: float

    @property
    def first_of_part(self) -> bool:
        return self.surface == SURFACES[0]


def plan(total: float = TOTAL) -> List[Stretch]:
    """The whole brushing, in order: 4 parts x 3 surfaces."""
    out, t = [], 0.0
    per_part = total / len(PARTS)
    for part in PARTS:
        for surface in SURFACES:
            length = per_part * SHARE[surface]
            out.append(Stretch(part, surface, round(t, 3), round(t + length, 3)))
            t += length
    # no rounding left over: the last stretch ends exactly on time
    last = out[-1]
    out[-1] = Stretch(last.part, last.surface, last.start, float(total))
    return out


def at(stretches: List[Stretch], seconds: float) -> Optional[Stretch]:
    """The stretch being brushed ``seconds`` after the start (None when done)."""
    for s in stretches:
        if s.start <= seconds < s.end:
            return s
    return None


def left(seconds: float, total: float = TOTAL) -> int:
    """Whole seconds left, as the clock on the screen shows them (2:00 … 0:01)."""
    import math
    return max(0, math.ceil(total - seconds - 1e-9))


def clock(seconds_left: int) -> str:
    """1:05"""
    return f"{seconds_left // 60}:{seconds_left % 60:02d}"


def this_week(log: List[dict], today: str) -> dict:
    """How many times were brushed in the 7 days up to ``today`` ("2026-12-10"),
    out of how many (morning and evening: 14). ``log`` is the brushing log:
    ``[{"day": "2026-12-09", "when": "evening"}, …]``. A morning or an evening
    counts once, however many times it was brushed."""
    from datetime import date, timedelta
    end = date.fromisoformat(today)
    days = {(end - timedelta(days=n)).isoformat() for n in range(7)}
    done = {(e["day"], e["when"]) for e in log if e.get("day") in days and e.get("when") in ("morning", "evening")}
    return {"done": len(done), "of": 14}


def when(hour: int) -> str:
    """Morning before 14:00, else evening – brushing is twice a day."""
    return "morning" if hour < 14 else "evening"
