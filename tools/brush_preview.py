"""See and hear the brushing buddy without a device: runs the real two
minutes on a fake clock and writes one HTML page that plays them back – the
screen as it is drawn each second, and what is said, when (read aloud by
the browser if you like). For checking the pictures and the timing, and for
showing it to people.

    python tools/brush_preview.py --lang da-DK --country dk -o brush-preview.html
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PAGE = """<!DOCTYPE html>
<html lang="{lang}"><head><meta charset="utf-8"><title>{title}</title>
<style>
 body {{ background:#05070a; color:#c7d0dc; font-family:DejaVu Sans, Arial, sans-serif; margin:0; padding:24px; }}
 #screen {{ width:min(960px, 100%); aspect-ratio:960/600; }}
 #screen svg {{ width:100%; height:100%; }}
 .bar {{ display:flex; gap:12px; align-items:center; margin:14px 0; flex-wrap:wrap; }}
 button, select {{ background:#141b24; color:#fff; border:2px solid #2c3846; border-radius:10px; padding:8px 14px; font-size:16px; }}
 #said {{ font-size:15px; max-width:960px; line-height:1.5; }}
 #said div.now {{ color:#22a7f0; font-weight:bold; }}
</style></head><body>
<div id="screen"></div>
<div class="bar">
 <button id="play">▶ {play}</button>
 <select id="speed"><option value="1">1×</option><option value="2">2×</option><option value="4">4×</option><option value="8">8×</option></select>
 <label><input type="checkbox" id="voice"> {voice}</label>
 <span id="time"></span>
</div>
<div id="said"></div>
<script>
const frames = {frames};
const screen = document.getElementById('screen'), saidBox = document.getElementById('said');
let timers = [];
function show(i) {{ screen.innerHTML = frames[i].svg; document.getElementById('time').textContent = frames[i].t.toFixed(1) + ' s'; }}
function stop() {{ timers.forEach(clearTimeout); timers = []; speechSynthesis.cancel(); }}
function play() {{
  stop(); saidBox.innerHTML = '';
  const speed = +document.getElementById('speed').value, voice = document.getElementById('voice').checked;
  frames.forEach((f, i) => timers.push(setTimeout(() => {{
    show(i);
    if (f.said) {{
      saidBox.querySelectorAll('.now').forEach(d => d.classList.remove('now'));
      const d = document.createElement('div'); d.className = 'now';
      d.textContent = f.t.toFixed(0).padStart(3) + ' s  ' + f.said; saidBox.appendChild(d);
      if (voice) {{ const u = new SpeechSynthesisUtterance(f.said); u.lang = '{lang}'; u.rate = Math.min(2, speed); speechSynthesis.speak(u); }}
    }}
  }}, f.t * 1000 / speed)));
}}
document.getElementById('play').onclick = play;
show(0);
</script></body></html>
"""


def run(lang: str, country):
    """The buddy's two minutes: [(seconds, svg, said or None)]."""
    sys.path.insert(0, str(ROOT.parent))
    import ovos_skill_tooth_teacher as tooth
    from ovos_utils.fakebus import FakeBus

    class Clock:
        def __init__(self):
            self.t = 0.0

        def monotonic(self):
            return self.t

        def wait(self, seconds=None):
            self.t += seconds or 0
            return False

        def is_set(self):
            return False

    clock = Clock()
    tooth.time.monotonic = clock.monotonic
    tooth.ToothTeacherSkill.lang = property(lambda self: lang)
    s = tooth.ToothTeacherSkill(skill_id="ovos-skill-tooth-teacher.preview", bus=FakeBus())
    s.country = lambda: country
    s._music_start = lambda: None
    s._log_brushing = lambda now=None: 5            # the preview keeps nothing
    events, state = [], {"drawing": None, "current": ""}

    def show(drawing, current=""):
        state["drawing"], state["current"] = dict(drawing), current
        events.append((clock.t, tooth.mouth.brush(drawing, current), None))

    def say(text, *a, **k):
        events.append((clock.t, tooth.mouth.brush(state["drawing"], state["current"]) if state["drawing"] else "",
                       text))
        if k.get("wait", True):
            clock.t += max(1.5, len(text) / 14)        # about how long it takes to say

    s._brush_show, s.say = show, say
    assert s._brush_two_minutes(clock)
    return events


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", default="da-DK")
    ap.add_argument("--country", default="dk", help="dk, gb, or none for the plain advice")
    ap.add_argument("-o", "--out", default="brush-preview.html")
    a = ap.parse_args()
    events = run(a.lang, None if a.country == "none" else a.country)
    frames = [{"t": round(t, 2), "svg": svg, "said": said} for t, svg, said in events if svg]
    words = {"da": ("Afspil", "Læs op (browserens stemme)"), "en": ("Play", "Read aloud (the browser's voice)")}
    play, voice = words.get(a.lang[:2], words["en"])
    Path(a.out).write_text(PAGE.format(lang=a.lang, title="Brushing buddy preview", play=play, voice=voice,
                                       frames=json.dumps(frames, ensure_ascii=False)), encoding="utf-8")
    print(f"{len(frames)} frames, {frames[-1]['t']:.0f} s -> {a.out}")


if __name__ == "__main__":
    main()
