"""The tooth teacher's pictures: a friendly mouth that lights up where to brush.

* **The brushing buddy** (``kind: "brush"``) – an open mouth seen as in a
  mirror, the part being brushed glowing; beside it a clock that counts the
  two minutes down, and a small tooth showing which side of the teeth to
  brush now: the outside (towards the cheek), the inside (towards the tongue)
  or the top you chew with.
* **How much sugar?** (``kind: "sugar"``) – the food's name, and sugar cubes
  that drop onto a plate one at a time as they are counted; for "which has
  more?" two plates side by side. The grams and the food table it is from
  are written small under them.
* Anything else is teacher-core's board – the line being said, written.

Drawn as plain SVG with no filters, so it looks the same on every OVOS
screen. No photos – only drawings.
"""
import math
from html import escape
from textwrap import wrap
from typing import Optional

from ovos_teacher_core import board as core

from .buddy import PARTS, TOTAL

FONT = 'font-family="DejaVu Sans, Arial, sans-serif"'
LIPS = "#e8758c"
INSIDE = "#4a1826"
TONGUE = "#d65a72"
TOOTH = "#f4f1ea"
TOOTH_DIM = "#b9b4aa"
GLOW = "#5ee0a0"          # the part to brush now
SPARKLE = "#f5c518"

W, H = 960, 600
MOUTH = (300, 290)        # the mouth's middle
RING = (735, 205, 118)    # the clock: middle and radius


def _frame():
    return [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}">',
            f'<rect width="{W}" height="{H}" fill="{core.BACKGROUND}"/>',
            f'<rect x="16" y="16" width="{W - 32}" height="{H - 32}" rx="28" fill="{core.CARD}" '
            f'stroke="{core.LINE}" stroke-width="3"/>']


def _teeth(lit: Optional[str], all_lit: bool = False):
    """Eight teeth up and eight down. Screen left is the brusher's left (a
    mirror), so upper_left is the four upper teeth on the left."""
    cx, cy = MOUTH
    out = []
    for row in ("upper", "lower"):
        for i in range(8):
            off = abs(i - 3.5)
            x = cx + (i - 3.5) * 46 - 21
            h = 62 - off * 5
            side = "left" if i < 4 else "right"
            on = all_lit or lit == f"{row}_{side}"
            if row == "upper":
                y = cy - 112 + off ** 2 * 2.6
            else:
                y = cy + 112 - off ** 2 * 2.6 - h
            if on:
                out.append(f'<rect x="{x - 7:.0f}" y="{y - 7:.0f}" width="56" height="{h + 14:.0f}" rx="18" '
                           f'fill="{GLOW}" opacity="0.45"/>')
            fill = TOOTH if (on or lit is None) else TOOTH_DIM
            out.append(f'<rect x="{x:.0f}" y="{y:.0f}" width="42" height="{h:.0f}" rx="13" fill="{fill}" '
                       f'stroke="{GLOW if on else "#00000033"}" stroke-width="{4 if on else 2}"/>')
    return out


def mouth(lit: Optional[str] = None, all_lit: bool = False):
    """The open mouth, with ``lit`` ("upper_left" …) glowing."""
    cx, cy = MOUTH
    out = [f'<ellipse cx="{cx}" cy="{cy}" rx="250" ry="170" fill="{LIPS}"/>',
           f'<ellipse cx="{cx}" cy="{cy}" rx="214" ry="134" fill="{INSIDE}"/>',
           f'<ellipse cx="{cx}" cy="{cy + 70}" rx="130" ry="52" fill="{TONGUE}"/>',
           # the middle line: left of it is your left
           f'<line x1="{cx}" y1="{cy - 150}" x2="{cx}" y2="{cy + 150}" stroke="{core.DIM}" '
           f'stroke-width="2" stroke-dasharray="6 8" opacity="0.5"/>']
    out += _teeth(lit, all_lit)
    if all_lit:
        for x, y, r in ((cx - 190, cy - 140, 16), (cx + 200, cy - 120, 12), (cx + 170, cy + 150, 14),
                        (cx - 160, cy + 140, 10)):
            out.append(_star(x, y, r))
    return out


def _star(x, y, r):
    pts = []
    for k in range(8):
        a = math.pi / 4 * k - math.pi / 2
        rr = r if k % 2 == 0 else r * 0.38
        pts.append(f"{x + rr * math.cos(a):.1f},{y + rr * math.sin(a):.1f}")
    return f'<polygon points="{" ".join(pts)}" fill="{SPARKLE}"/>'


def ring(seconds_left: float, text: str):
    """The clock: a ring that empties as the two minutes go, with four marks
    where a new part of the mouth begins."""
    x, y, r = RING
    length = 2 * math.pi * r
    share = max(0.0, min(1.0, seconds_left / TOTAL))
    out = [f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="{core.LINE}" stroke-width="20"/>']
    if share > 0.005:               # nothing left: no green dot at the top
        out.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="{GLOW}" stroke-width="20" '
                   f'stroke-linecap="round" stroke-dasharray="{length * share:.1f} {length:.1f}" '
                   f'transform="rotate(-90 {x} {y})"/>')
    for k in range(len(PARTS)):
        a = 2 * math.pi * k / len(PARTS) - math.pi / 2
        out.append(f'<circle cx="{x + r * math.cos(a):.1f}" cy="{y + r * math.sin(a):.1f}" r="5" '
                   f'fill="{core.CARD}"/>')
    out.append(f'<text x="{x}" y="{y + 26}" {FONT} font-size="76" font-weight="bold" fill="{core.TEXT}" '
               f'text-anchor="middle">{escape(text)}</text>')
    return out


def tooth(surface: Optional[str], name: str = ""):
    """A small back tooth from the side: the cheek on the left, the tongue on
    the right. The side to brush now glows."""
    x, y = RING[0], 400
    crown = (f'M{x - 52},{y - 10} Q{x - 54},{y - 46} {x - 30},{y - 50} Q{x - 16},{y - 36} {x},{y - 48} '
             f'Q{x + 16},{y - 36} {x + 30},{y - 50} Q{x + 54},{y - 46} {x + 52},{y - 10} '
             f'L{x + 40},{y + 28} Q{x + 34},{y + 70} {x + 18},{y + 74} L{x + 8},{y + 34} '
             f'L{x - 8},{y + 34} L{x - 18},{y + 74} Q{x - 34},{y + 70} {x - 40},{y + 28} Z')
    out = [f'<path d="{crown}" fill="{TOOTH}" stroke="#00000044" stroke-width="2"/>']
    edges = {"outside": f'M{x - 58},{y - 40} L{x - 58},{y + 20}',
             "inside": f'M{x + 58},{y - 40} L{x + 58},{y + 20}',
             "chewing": f'M{x - 34},{y - 62} Q{x},{y - 70} {x + 34},{y - 62}'}
    if surface in edges:
        out.append(f'<path d="{edges[surface]}" fill="none" stroke="{GLOW}" stroke-width="12" '
                   f'stroke-linecap="round"/>')
    if name:
        out.append(f'<text x="{x}" y="{y + 100}" {FONT} font-size="30" font-weight="bold" fill="{GLOW}" '
                   f'text-anchor="middle">{escape(name)}</text>')
    return out


def _current(text: str):
    """The line being said, at the bottom, two lines at most."""
    rows = wrap(text or "", 54)[:2]
    y = H - 40 - 40 * (len(rows) - 1)
    return [f'<text x="{W / 2}" y="{y + 40 * i}" {FONT} font-size="30" font-weight="bold" '
            f'fill="{core.ACCENT}" text-anchor="middle">{escape(r)}</text>' for i, r in enumerate(rows)]


def brush(drawing: dict, current: str = "") -> str:
    """The brushing buddy's screen. ``drawing``: ``state`` (ready, brushing,
    done), ``part``, ``surface``, ``left`` (seconds), ``clock`` ("1:45"),
    ``part_name`` and ``surface_name`` (written in the learner's language)."""
    state = drawing.get("state", "brushing")
    out = _frame()
    if state == "done":
        out += mouth(all_lit=True)
        out += ring(0, drawing.get("clock", "0:00"))
        out.append(f'<text x="{RING[0]}" y="440" {FONT} font-size="44" font-weight="bold" fill="{SPARKLE}" '
                   f'text-anchor="middle">{escape(drawing.get("done_name", ""))}</text>')
    elif state == "ready":
        out += mouth()
        out += ring(TOTAL, drawing.get("clock", "2:00"))
    else:
        out += mouth(drawing.get("part"))
        out += ring(float(drawing.get("left", 0)), drawing.get("clock", ""))
        out += tooth(drawing.get("surface"), drawing.get("surface_name", ""))
        if drawing.get("part_name"):
            out.append(f'<text x="{MOUTH[0]}" y="64" {FONT} font-size="34" font-weight="bold" '
                       f'fill="{core.TEXT}" text-anchor="middle">{escape(drawing["part_name"])}</text>')
    if drawing.get("source_label"):        # where the advice being said comes from
        out.append(f'<text x="{W / 2}" y="{H - 96}" {FONT} font-size="20" fill="{core.DIM}" '
                   f'text-anchor="middle">{escape(drawing["source_label"])}</text>')
    out += _current(current)
    out.append("</svg>")
    return "".join(out)


def cube(x, y, size=44):
    """A sugar cube, a little from above: a white top, two grey sides."""
    k = size * 0.35
    return (f'<path d="M{x},{y + k} L{x + k},{y} L{x + size + k},{y} L{x + size},{y + k} Z" fill="#ffffff"/>'
            f'<path d="M{x + size},{y + k} L{x + size + k},{y} L{x + size + k},{y + size} L{x + size},{y + size + k} Z" '
            f'fill="#c9ced6"/>'
            f'<rect x="{x}" y="{y + k}" width="{size}" height="{size}" fill="#eef1f5" stroke="#b8bec8" stroke-width="2"/>')


def pile(cx, base, shown, size=44, per_row=5):
    """``shown`` cubes stacked in rows on a plate whose top is at ``base``."""
    out = [f'<ellipse cx="{cx}" cy="{base + 18}" rx="{per_row * (size + 6) / 2 + 40}" ry="22" fill="{core.LINE}"/>']
    for i in range(shown):
        row, col = divmod(i, per_row)
        in_row = min(per_row, shown - row * per_row)
        x = cx - in_row * (size + 6) / 2 + col * (size + 6)
        y = base - (row + 1) * (size + 2)
        out.append(cube(x, y, size))
    return out


def sugar(drawing: dict, current: str = "", title: str = "") -> str:
    """The sugar cubes: one plate, or two side by side for "which has more?"."""
    out = _frame()
    two = drawing.get("other_food") is not None
    if title and two:
        out.append(f'<text x="{W / 2}" y="70" {FONT} font-size="36" font-weight="bold" fill="{core.TEXT}" '
                   f'text-anchor="middle">{escape(title)}</text>')
    plates = [(drawing.get("food", ""), drawing.get("shown", 0), drawing.get("grams_text", ""),
               drawing.get("cubes", 0))]
    if two:
        plates.append((drawing["other_food"], drawing.get("other_shown", 0), drawing.get("other_grams_text", ""),
                       drawing.get("other_cubes", 0)))
    centres = [W / 2] if not two else [W / 4 + 20, 3 * W / 4 - 20]
    for cx, (name, shown, grams, cubes) in zip(centres, plates):
        size = 64 if not two else 46
        out.append(f'<text x="{cx}" y="{120 if two else 90}" {FONT} font-size="{30 if two else 44}" '
                   f'font-weight="bold" fill="{core.TEXT}" text-anchor="middle">{escape(name)}</text>')
        out += pile(cx, 400, shown, size)
        if shown and shown == cubes:
            out.append(f'<text x="{cx}" y="458" {FONT} font-size="28" fill="{SPARKLE}" font-weight="bold" '
                       f'text-anchor="middle">{escape(grams)}</text>')
    if drawing.get("guess_text"):
        out.append(f'<text x="{W - 60}" y="80" {FONT} font-size="24" fill="{core.DIM}" '
                   f'text-anchor="end">{escape(drawing["guess_text"])}</text>')
    if drawing.get("source_label"):
        out.append(f'<text x="{W / 2}" y="{H - 96}" {FONT} font-size="20" fill="{core.DIM}" '
                   f'text-anchor="middle">{escape(drawing["source_label"])}</text>')
    out += _current(current)
    out.append("</svg>")
    return "".join(out)


#: inside a tooth: the layers, outside in, and their colours
LAYERS = ("enamel", "dentine", "pulp", "gum")
ENAMEL, DENTINE, PULP, GUM, BONE = "#fbfaf6", "#efd9a8", "#e06a7a", "#f19aa8", "#d9cbb4"


def _tooth_shape(x, y, s):
    """A back tooth from the front, ``s`` times its size: crown on top, two
    roots down into the jaw. (x, y) is the top of the crown's middle."""
    def p(dx, dy):
        return f"{x + dx * s:.0f},{y + dy * s:.0f}"
    return (f"M{p(-120, 70)} Q{p(-128, 0)} {p(-80, -4)} Q{p(-40, 20)} {p(0, 0)} Q{p(40, 20)} {p(80, -4)} "
            f"Q{p(128, 0)} {p(120, 70)} L{p(104, 170)} Q{p(98, 330)} {p(66, 372)} Q{p(42, 360)} {p(30, 210)} "
            f"L{p(-30, 210)} Q{p(-42, 360)} {p(-66, 372)} Q{p(-98, 330)} {p(-104, 170)} Z")


def layers(drawing: dict, current: str = "", title: str = "") -> str:
    """A tooth cut through: enamel outside, dentine under it, the pulp with
    nerves and blood vessels in the middle, the gum and the jaw around the
    roots. ``lit`` is the layer (or layers) talked about now; ``labels`` are
    the names in the listener's language."""
    lit = drawing.get("lit") or []
    lit = [lit] if isinstance(lit, str) else list(lit)
    names = drawing.get("labels") or {}
    x, y = 300, 122
    out = _frame()
    if title:
        out.append(f'<text x="{W / 2}" y="78" {FONT} font-size="38" font-weight="bold" fill="{core.TEXT}" '
                   f'text-anchor="middle">{escape(title)}</text>')
    # the jaw and the gum around the roots
    out.append(f'<rect x="{x - 200}" y="{y + 250}" width="400" height="126" rx="24" fill="{BONE}"/>')
    out.append(f'<path d="M{x - 200},{y + 250} Q{x - 150},{y + 180} {x - 110},{y + 190} L{x + 110},{y + 190} '
               f'Q{x + 150},{y + 180} {x + 200},{y + 250} Z" fill="{GUM}" '
               f'stroke="{GLOW if "gum" in lit else "none"}" stroke-width="8"/>')
    # enamel only on the crown: drawn as the whole tooth, then dentine over it lower down
    on = "dentine" in lit
    out.append(f'<path d="{_tooth_shape(x, y, 1.0)}" fill="{DENTINE}" stroke="{GLOW if on else "#00000055"}" '
               f'stroke-width="{9 if on else 3}"/>')
    crown = (f'M{x - 120},{y + 70} Q{x - 128},{y} {x - 80},{y - 4} Q{x - 40},{y + 20} {x},{y} '
             f'Q{x + 40},{y + 20} {x + 80},{y - 4} Q{x + 128},{y} {x + 120},{y + 70} L{x + 112},{y + 120} '
             f'Q{x},{y + 100} {x - 112},{y + 120} Z')
    inner = (f'M{x - 96},{y + 74} Q{x - 100},{y + 26} {x - 70},{y + 22} Q{x - 36},{y + 40} {x},{y + 24} '
             f'Q{x + 36},{y + 40} {x + 70},{y + 22} Q{x + 100},{y + 26} {x + 96},{y + 74} L{x + 92},{y + 112} '
             f'Q{x},{y + 94} {x - 92},{y + 112} Z')
    out.append(f'<path d="{crown}" fill="{ENAMEL}" stroke="{GLOW if "enamel" in lit else "#00000055"}" '
               f'stroke-width="{9 if "enamel" in lit else 3}"/>')
    out.append(f'<path d="{inner}" fill="{DENTINE}"/>')
    # the pulp: a chamber in the middle and a canal down each root
    pulp = (f'M{x - 50},{y + 150} Q{x - 54},{y + 92} {x - 30},{y + 88} Q{x},{y + 100} {x + 30},{y + 88} '
            f'Q{x + 54},{y + 92} {x + 50},{y + 150} L{x + 76},{y + 330} L{x + 66},{y + 334} L{x + 42},{y + 196} '
            f'Q{x},{y + 176} {x - 42},{y + 196} L{x - 66},{y + 334} L{x - 76},{y + 330} Z')
    out.append(f'<path d="{pulp}" fill="{PULP}" stroke="{GLOW if "pulp" in lit else "none"}" stroke-width="8"/>')
    for dx, colour in ((-8, "#c0303f"), (8, "#3a5fbf")):
        out.append(f'<path d="M{x + dx * 0.3 - 71},{y + 326} L{x + dx * 0.3 - 46},{y + 170} Q{x + dx},{y + 112} '
                   f'{x + dx * 0.3 + 46},{y + 170} L{x + dx * 0.3 + 71},{y + 326}" fill="none" stroke="{colour}" '
                   f'stroke-width="3" opacity="0.8"/>')
    # the names on the right, with a line to their layer
    spots = {"enamel": (x + 108, y + 40), "dentine": (x + 80, y + 150), "pulp": (x + 20, y + 130),
             "gum": (x + 160, y + 230)}
    for i, layer in enumerate(LAYERS):
        ty = 170 + i * 86
        on = layer in lit
        sx, sy = spots[layer]
        out.append(f'<line x1="{sx}" y1="{sy}" x2="600" y2="{ty - 10}" stroke="{GLOW if on else core.DIM}" '
                   f'stroke-width="{4 if on else 2}"/>')
        out.append(f'<circle cx="{sx}" cy="{sy}" r="7" fill="{GLOW if on else core.DIM}"/>')
        out.append(f'<text x="614" y="{ty}" {FONT} font-size="{40 if on else 32}" font-weight="bold" '
                   f'fill="{GLOW if on else core.DIM}">{escape(names.get(layer, layer))}</text>')
    out += _current(current)
    out.append("</svg>")
    return "".join(out)


def svg(board: dict) -> str:
    drawing = board.get("drawing") or {}
    if drawing.get("kind") == "layers":
        return layers(drawing, board.get("current") or "", board.get("title") or "")
    if drawing.get("kind") == "brush":
        return brush(drawing, board.get("current") or "")
    if drawing.get("kind") == "sugar":
        return sugar(drawing, board.get("current") or "", board.get("title") or "")
    return core.svg(board)
