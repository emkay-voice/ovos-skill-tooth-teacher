"""The tooth teacher: brushing together, and why.

Two parts, as in the plan (claude/tooth-teacher-plan.md):

* **The brushing buddy** – two minutes of brushing, morning and evening:
  the jam band plays along when it is installed, a clock counts down, and a
  drawing of the mouth lights up where to brush now (buddy.py, mouth.py).
  Day Plan's routines can start it as a step ("brush teeth"): it says on the
  bus when it starts and ends.
* **The teacher** – three levels from the learner's grade (engines/): about
  3–7 years (your teeth, the bacteria and the sugar, how you brush), about
  8–12 (inside a tooth, fluoride, sugar and acid, gums and floss) and 13 and
  up (gum disease, energy and sports drinks, going to the dentist) – a calm
  talk with "true or false?" (teacher-core's Talk) – and "How much sugar?"
  (sugar.py), with the numbers
  from the country's food table, a data package with its own licence.

The rules:

* **Every piece of advice has a source and a date** (sources.json), and comes
  from the country in mycroft.conf's location (advice.py) – never from the
  language. Where we don't know the country's advice, only what all the
  sources agree on is said, and the dentist is named for the rest.
* **No diagnosis.** Toothache and injuries get a kind pointer to the dentist
  and a grown-up – never a guess at what it is.
* **Motivation, not surveillance.** Only which topics were talked about is
  kept, and for the brushing buddy whether a morning or an evening was
  brushed, for the last 14 days – nothing else.
* Every text is marked as not reviewed by a dentist or dental hygienist
  (review.json); a release that isn't an alpha is blocked until they are.
  The person brushing never hears that warning – it is for the grown-ups,
  in the README, the guide, the control panel and the store.

When someone tells something serious, teacher-core's safety layer takes over
as in every teacher.
"""
import json
import random
import threading
import time
from datetime import datetime
from os.path import dirname, join
from typing import Optional

from ovos_bus_client.message import Message
from ovos_teacher_core import board as core_board
from ovos_teacher_core.answer import Answer
from ovos_teacher_core.lesson import Talk
from ovos_teacher_core.progress import TopicsProgress
from ovos_teacher_core.engine import CHOICE
from ovos_teacher_core.skill import TeacherSkill, default_parse
from ovos_utils import classproperty
from ovos_utils.process_utils import RuntimeRequirements

from . import advice, buddy, mouth, sugar
from .engines import COUNTRY_QUESTIONS, LEVEL, TALK_DRAWINGS, STATEMENTS, TOPICS, all_engines, level_for

#: the jam band's styles for brushing: lively, steady, not too loud
BRUSH_MUSIC = {
    "funk": ("funk", ["drums", "bass", "guitar", "piano", "brass"]),
    "disco": ("disco", ["drums", "bass", "strings", "guitar", "brass"]),
    "reggae": ("reggae", ["drums", "bass", "guitar", "organ"]),
    "pop": ("pop", ["drums", "bass", "piano", "strings"]),
    "rock": ("rock", ["drums", "bass", "guitar", "organ"]),
}
BRUSH_TEMPO = 112
BRUSH_VOLUME = 0.35
INTRO_BARS = 2
#: days of the brushing log kept (the week said back is the last seven)
LOG_DAYS = 14

#: everyday questions (OVOS common query): voc -> (answer, offer, what a yes starts)
QUESTIONS = {
    "ask_how_long": ("qa_how_long", "qa_offer_buddy", "brush"),
    "ask_toothpaste": ("qa_toothpaste", "qa_offer_talk", "brushing"),
    "ask_adult_teeth": ("qa_adult_teeth", "qa_offer_talk", "teeth"),
    "ask_fluoride": ("qa_fluoride", "qa_offer_talk", "brushing"),
    "ask_why_holes": ("qa_why_holes", "qa_offer_talk", "sugar"),
}

STARTED = "ovos.tooth_teacher.brush.started"
ENDED = "ovos.tooth_teacher.brush.ended"


class ToothTalk(Talk):
    """teacher-core's talk, with every advice line in the country's version
    (advice.key_for) and its source written under it."""

    def __init__(self, teacher, learner, engine_id, country, sources, covered, questions=None):
        self.country = country
        super().__init__(teacher, learner, engine_id, covered=covered, questions=questions,
                         sources=sources.cite)

    def say_text(self, key, data=None):
        if key in TALK_DRAWINGS:                # the tooth cut through, the layer talked about lit
            self.board.drawing = self._labelled({"kind": "layers", "lit": TALK_DRAWINGS[key]})
        super().say_text(advice.key_for(key, self.country, self.r.has), data)

    def _labelled(self, drawing):
        """A drawing of the tooth's layers, with their names in this language."""
        if drawing and drawing.get("kind") == "layers":
            drawing = {**drawing, "labels": {x: self.r.line("layer_" + x) for x in mouth.LAYERS}}
        return drawing

    def question(self, p):
        self.board.drawing = self._labelled(self.board.drawing)
        """A few questions are the country's own ("free until 22" in Denmark)."""
        if p.question in COUNTRY_QUESTIONS:
            return self.r.pair(advice.key_for("q_" + p.question, self.country, self.r.has), p.data)
        return super().question(p)


class ToothTeacherSkill(TeacherSkill):
    teacher_id = "tooth"

    @classproperty
    def runtime_requirements(self):
        # everything happens on the device: no network needed at any time
        return RuntimeRequirements(
            internet_before_load=False, network_before_load=False,
            requires_internet=False, requires_network=False,
            no_internet_fallback=True, no_network_fallback=True)

    def __init__(self, *args, **kwargs):
        self._brushing = None          # the stop flag (threading.Event) while the buddy runs
        self._brush_shown = False
        self._music_on = False
        super().__init__(*args, **kwargs)

    @property
    def curriculum_dir(self):
        return join(dirname(__file__), "curriculum")

    def make_engines(self):
        return all_engines()

    def make_progress(self, path, owner):
        # only which topics were talked about – never an answer
        return TopicsProgress(path, owner=owner)

    def initialize(self):
        super().initialize()
        self.sources = advice.Sources()
        self.register_intent_file("brush.intent", self.handle_brush)
        self.register_intent_file("brush_week.intent", self.handle_brush_week)
        self.register_intent_file("toothache.intent", self.handle_toothache)
        self.register_intent_file("sugar_game.intent", self.handle_sugar_game)
        # other skills (Day Plan's "brush teeth" step) start and stop the buddy
        self.add_event("ovos.tooth_teacher.brush.start", self.handle_brush_bus)
        self.add_event("ovos.tooth_teacher.brush.stop", lambda _: self.stop())
        self.add_event("ovos.tooth_teacher.brush.status", self.handle_brush_status)
        # Day Plan's "brush teeth" step: tell it we can help, and again when it asks
        self.add_event("ovos.day_plan.helpers.ping", self.register_with_day_plan)
        self.register_with_day_plan()

    # ---- where the assistant is ---------------------------------------------
    def country(self) -> Optional[str]:
        """"dk" – None when nobody chose a place (then the plain advice)."""
        place = self.place()
        return place.country.lower() if place and place.country else None

    def _r(self):
        return self._teacher().renderer

    def _key(self, key: str) -> str:
        """The country's version of an advice line, else the plain one."""
        return advice.key_for(key, self.country(), self._r().has)

    # ---- how values are said and drawn ---------------------------------------
    def say_value(self, value, field, lang):
        if field == "answer" and isinstance(value, str):
            r = self._teacher(lang).renderer
            return r.line("opt_" + value) if r.has("opt_" + value) else None
        return None

    def draw_board(self, b):
        return mouth.svg(b)

    def parse_answer(self, utterance, problem, lang):
        """"Which has more sugar?": the food named ("saften", "the cola") –
        the longest phrase wins; anything else as teacher-core hears it."""
        if problem is not None and problem.kind == CHOICE and all(c in sugar.PORTIONS for c in problem.choices):
            found = sorted(((self._said(utterance, "food_" + c, lang), c) for c in problem.choices), reverse=True)
            if found[0][0] and found[0][0] != found[1][0]:
                return found[0][1]
            return None
        return default_parse(utterance, problem, lang)

    # ---- the talks -------------------------------------------------------------
    def covered(self, learner: dict, topic: str):
        """The one thing kept about a talk: that ``topic`` was talked about."""
        learner.setdefault("teachers", {}).setdefault(self.teacher_id, {})[topic] = \
            {"covered_at": int(time.time())}
        self.progress.save()

    def _covered(self, learner: dict) -> dict:
        return (learner or {}).get("teachers", {}).get(self.teacher_id, {})

    def choose(self, learner: dict):
        """No topic asked for: the first topic of the learner's level not talked
        about yet, else the first of the level."""
        done = self._covered(learner)
        mine = [t for t in TOPICS if LEVEL[t] == level_for((learner or {}).get("grade"))]
        left = [t for t in mine if t not in done]
        return (left or mine)[0], None, "lesson"

    def start_talk(self, eid: Optional[str] = None):
        learner = self._learner()
        if not learner:
            return
        eid = eid or self.choose(learner)[0]
        engine = self.engines[eid]
        questions = [engine.problem(s) for s in STATEMENTS[eid]]
        self.run(ToothTalk(self._teacher(), learner, eid, self.country(), self.sources, self.covered,
                           questions=questions))

    def _talk(self, message):
        topic = message.data.get("topic") or ""
        eid = self.topic_in(topic) if topic else None
        eid = eid or self.topic_in(message.data.get("utterance", ""))
        if topic and not eid:
            self._say("topic_unknown", {"topics": self._topics()})
            return
        self.start_talk(eid)

    def handle_lesson(self, message):
        self._talk(message)

    def handle_explain(self, message):
        self._talk(message)

    # ---- what a parent sees: only the topics talked about ----------------------
    def section(self, learner) -> dict:
        r = self._r()
        done = self._covered(learner)
        topics = [{"title": r.line(f"topic_{t}"), "step": 1, "steps": 1, "full": True,
                   "last_seen": done[t].get("covered_at")} for t in TOPICS if t in done]
        return {"teacher": self.teacher_id, "title": r.line("subject"), "made": int(time.time()),
                "grade": learner.get("grade"), "topics": topics}

    def handle_progress(self, message):
        learner = self._learner(ask=False)
        if not learner:
            self._say("progress_nobody")
            return
        r = self._r()
        done = [r.line(f"topic_{t}") for t in TOPICS if t in self._covered(learner)]
        if not done:
            self._say("progress_none", {"name": learner["name"]})
            return
        self._say("progress_talked", {"name": learner["name"], "topics": r.join(done)})

    def handle_panel_learners(self, message):
        r = self._r()
        rows = []
        for name in self.progress.names():
            ln = self.progress.learner(name)
            done = [r.line(f"topic_{t}") for t in TOPICS if t in self._covered(ln)]
            rows.append({"name": ln["name"], "grade": r.line(f'grade_{ln["grade"]}'),
                         "topics": ", ".join(done), "totals": ""})
        self.bus.emit(message.response({"items": rows}))

    # ---- everyday questions in OVOS' common query ---------------------------------
    def _said(self, utterance: str, name: str, lang: Optional[str] = None) -> int:
        """How long the longest phrase of ``name``.voc in ``utterance`` is (0: none)."""
        import re
        text = " " + " ".join(re.sub(r"[^\w\s]", " ", (utterance or "").lower()).split()) + " "
        best = 0
        for phrase in self.voc_list(name, lang or self.lang) or []:
            phrase = " ".join(re.sub(r"[^\w\s]", " ", phrase.lower()).split())
            if phrase and f" {phrase} " in text:
                best = max(best, len(phrase))
        return best

    def _sourced(self, key: str, data=None) -> list:
        """A line, and where it comes from as a line of its own under it:
        "… " / "Det siger sundhed.dk."."""
        r = self._r()
        lines = [r.pair(key, data)]
        names = []
        for x in self.sources.cite(key):
            if x["name"] not in names:
                names.append(x["name"])
        if names:
            lines.append(r.pair("qa_source", {"sources": r.join(names)}))
        return lines

    def sugar_answer(self, food: str) -> Optional[Answer]:
        """"En dåse sodavand har 35 gram sukker – det er 9 sukkerknalder.",
        with the cubes beside it and the food table under it."""
        a = sugar.amount(food, self.country(), self.lang)
        if not a:
            return None
        r = self._r()
        said, written = r.pair("sugar_answer", {"food": r.line("food_" + food), "grams": int(a.sugar + 0.5),
                                                "cubes": r.line("sugar_cubes_one" if a.cubes == 1 else "sugar_cubes",
                                                                {"cubes": a.cubes})})
        answer = Answer(r.line("food_" + food), conf=0.9, drawing=sugar.drawing(r, a))
        answer.add((sugar._cap(said), sugar._cap(written)))
        answer.add(r.pair("qa_source", {"sources": a.credit_name}))
        answer.offer, answer.then, answer.offer_data = "qa_offer_sugar", "sugar", {"food": food}
        return answer

    def answer_question(self, utterance: str):
        """"Hvor længe skal man børste tænder?", "hvad er fluor?": a short answer
        with its source, and an offer to brush or to talk more. "Hvor meget
        sukker er der i en cola?": the grams and the cubes, from the food table."""
        if self._said(utterance, "ask_sugar"):
            food = self._food_in(utterance)
            answer = self.sugar_answer(food) if food else None
            if answer:
                return answer
        best, found = 0, None
        for voc, entry in QUESTIONS.items():
            n = self._said(utterance, voc)
            if n > best:
                best, found = n, entry
        if not found:
            return None
        key, offer, then = found
        r = self._r()
        a = Answer(r.line("topic_" + then) if then in self.engines else r.line("subject"), conf=0.9)
        for line in self._sourced(self._key(key)):
            a.add(line)
        if then in self.engines:
            a.offer, a.then, a.offer_data = offer, "talk", {"topic": r.line("topic_" + then), "eid": then}
        else:
            a.offer, a.then = offer, then
        return a

    def _food_in(self, utterance: str) -> Optional[str]:
        best, found = 0, None
        for food in sugar.PORTIONS:
            n = self._said(utterance, "food_" + food)
            if n > best:
                best, found = n, food
        return found

    def then_sugar(self, data: dict):
        self.start_sugar((data.get("offer_data") or {}).get("food"))

    def then_brush(self, data: dict):
        self.start_brushing("asked")

    def then_talk(self, data: dict):
        eid = (data.get("offer_data") or {}).get("eid")
        if eid in self.engines:
            self.start_talk(eid)

    def handle_toothache(self, message):
        """Toothache, a broken or knocked-out tooth: never a diagnosis – a
        grown-up, and the dentist."""
        a = Answer(self._r().line("subject"), conf=1.0)
        for line in self._sourced(self._key("qa_toothache")):
            a.add(line)
        self.say_answer(a)

    # ---- how much sugar? ------------------------------------------------------------
    def handle_sugar_game(self, message):
        self.start_sugar(self._food_in(message.data.get("utterance", "")))

    def start_sugar(self, first: Optional[str] = None):
        """The game: nothing about it is kept, so nobody is asked their name."""
        self.run(sugar.SugarGame(self._teacher(), self.country(), self.lang, first=first))

    # ---- the brushing buddy ----------------------------------------------------------
    def handle_brush(self, message):
        self.start_brushing("asked")

    def handle_brush_bus(self, message):
        """Another skill starts the buddy – Day Plan, for a "brush teeth" step.
        ``data.source`` comes back in the ended message."""
        self.start_brushing((message.data or {}).get("source") or "bus")

    def register_with_day_plan(self, message=None):
        """Day Plan starts the buddy for a step with a toothbrush picture
        ("brush teeth" in any language), and goes on when it has ended."""
        self.bus.emit(Message("ovos.day_plan.helper.register",
                              {"id": self.skill_id, "picture": "toothbrush",
                               "start": "ovos.tooth_teacher.brush.start",
                               "stop": "ovos.tooth_teacher.brush.stop", "ended": ENDED}))

    def handle_brush_status(self, message):
        self.bus.emit(message.response({"brushing": self._brushing is not None}))

    def start_brushing(self, source: str = "asked"):
        if self._brushing is not None:
            self._say("brush_busy")
            return
        if self._session is not None:          # a talk running: the brushing comes first
            super().stop()
        stop = threading.Event()
        self._brushing = stop
        threading.Thread(target=self._brush, args=(stop, source), daemon=True).start()

    def _brush_show(self, drawing: dict, current: str = ""):
        if self.gui is None or not self.settings.get("show_board", True):
            return
        import base64
        svg = mouth.brush(drawing, current)
        picture = "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")
        if not self._brush_shown:
            self.gui["title"] = ""
            self.gui["caption"] = ""
            self.gui["fill"] = "PreserveAspectFit"
            self.gui["background_color"] = core_board.BACKGROUND
            self.gui["image"] = picture
            self.gui.show_page("SYSTEM_ImageFrame", override_idle=True)
            self._brush_shown = True
        self.gui["image"] = picture

    def _drawing(self, stretch: Optional[buddy.Stretch], seconds_left: int) -> dict:
        r = self._r()
        d = {"kind": "brush", "state": "brushing", "left": seconds_left, "clock": buddy.clock(seconds_left)}
        if stretch:
            d.update(part=stretch.part, surface=stretch.surface,
                     part_name=r.line("part_" + stretch.part), surface_name=r.line("surface_" + stretch.surface))
        return d

    def _music_start(self) -> Optional[float]:
        """Ask the jam band to play along. The monotonic time its intro is over
        (when brushing starts), or None: no band, no instrument, or music off."""
        if str(self.settings.get("music", "auto")).lower() == "off":
            return None
        style, parts = BRUSH_MUSIC[random.choice(list(BRUSH_MUSIC))]
        data = {"style": style, "parts": parts, "volume": BRUSH_VOLUME, "source": self.skill_id,
                "tempo": BRUSH_TEMPO, "intro": INTRO_BARS, "steady": True, "tune": "any", "lang": self.lang}
        answer = self.bus.wait_for_response(Message("ovos.jamband.background.start", data),
                                            "ovos.jamband.background.start.response", timeout=5)
        got = answer.data if answer else {}
        if not got.get("ok"):
            return None
        self._music_on = True
        top = float(got.get("top_start", got.get("bar_start", time.time())))
        return top - time.time() + time.monotonic()

    def _music_stop(self, finish: bool = True):
        if self._music_on:
            self._music_on = False
            self.bus.emit(Message("ovos.jamband.background.stop", {"finish": finish, "source": self.skill_id}))

    def _brush(self, stop: threading.Event, source: str):
        completed = False
        try:
            self.bus.emit(Message(STARTED, {"source": source}))
            completed = self._brush_two_minutes(stop)
        except Exception:  # noqa: BLE001 – never leave the music playing
            self.log.exception("brushing buddy")
        finally:
            self._music_stop(finish=completed)
            self._brushing = None
            self.bus.emit(Message(ENDED, {"source": source, "completed": completed}))
            if not completed and self._brush_shown and self.gui is not None:
                self.gui.release()
                self._brush_shown = False

    def _wait_until(self, when: float, stop: threading.Event) -> bool:
        """Sleep until the monotonic time ``when``; False if stopped meanwhile."""
        return not stop.wait(max(0.0, when - time.monotonic()))

    def _brush_two_minutes(self, stop: threading.Event) -> bool:
        r = self._r()
        self._brush_shown = False
        self._brush_show({"kind": "brush", "state": "ready", "clock": buddy.clock(buddy.TOTAL)})
        top = self._music_start()
        ready = r.line("brush_ready" if top else "brush_ready_quiet")
        self._brush_show({"kind": "brush", "state": "ready", "clock": buddy.clock(buddy.TOTAL)}, ready)
        self.say(ready)
        if stop.is_set():
            return False
        if top is None or top < time.monotonic() + 1.5:
            top = max(top or 0.0, time.monotonic() + 1.5)
        if not self._wait_until(top - 1.4, stop):
            return False
        go = r.line("brush_go")
        self._brush_show({"kind": "brush", "state": "ready", "clock": buddy.clock(buddy.TOTAL)}, go)
        self.say(go, wait=False)
        if not self._wait_until(top, stop):
            return False

        stretches, last, last_second, current = buddy.plan(), None, None, go
        while True:
            elapsed = time.monotonic() - top
            if elapsed >= buddy.TOTAL:
                break
            s = buddy.at(stretches, elapsed)
            if s is not None and s != last:
                if s.first_of_part:
                    current = r.line("brush_part_" + s.part)
                    if s.part == buddy.PARTS[2]:          # the second minute begins
                        current = r.line("brush_halfway") + " " + current
                else:
                    current = r.line("brush_" + s.surface)
                self.say(current, wait=False)
                last = s
            second = buddy.left(elapsed)
            if second != last_second or s is not last:
                self._brush_show(self._drawing(s, second), current)
                last_second = second
            if stop.wait(0.2):
                return False

        # done: the music ends on a last chord, the whole mouth shines
        self._music_stop(finish=True)
        spit = self._key("brush_spit")
        done = r.line("brush_done") + " " + r.line(spit)
        names = []
        for x in self.sources.cite(spit):
            if x["name"] not in names:
                names.append(x["name"])
        label = r.pair("source_line", {"sources": r.join(names)})[1] if names else ""
        self._brush_show({"kind": "brush", "state": "done", "clock": buddy.clock(0),
                          "done_name": r.line("brush_done_written"), "source_label": label}, done)
        self.say(done)
        count = self._log_brushing()
        self.say(self._week_line(count))
        return True

    # ---- the brushing log: a morning or an evening, nothing else --------------------
    def _log_path(self):
        return join(self.file_system.path, "brushing.json")

    def _read_log(self) -> dict:
        try:
            with open(self._log_path(), encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return {}

    def _who(self) -> str:
        learner = self.progress.learner() if getattr(self, "progress", None) else None
        return learner["name"] if learner else ""

    def _log_brushing(self, now: Optional[datetime] = None) -> int:
        """Keep that this morning or evening was brushed (for whoever is
        learning now, or the house) – and only the last 14 days. Returns how
        many of the last seven days' mornings and evenings were brushed."""
        now = now or datetime.now()
        today = now.date().isoformat()
        log = self._read_log()
        who = self._who()
        entries = log.get(who, [])
        entry = {"day": today, "when": buddy.when(now.hour)}
        if entry not in entries:
            entries.append(entry)
        from datetime import timedelta
        oldest = (now.date() - timedelta(days=LOG_DAYS - 1)).isoformat()
        log[who] = [e for e in entries if e.get("day", "") >= oldest]
        try:
            with open(self._log_path(), "w", encoding="utf-8") as f:
                json.dump(log, f, ensure_ascii=False, indent=1)
        except OSError:
            self.log.exception("could not keep the brushing log")
        return buddy.this_week(log[who], today)["done"]

    def _week_line(self, count: int) -> str:
        r = self._r()
        if count <= 0:
            return r.line("brush_week_none")
        if count == 1:
            return r.line("brush_week_one")
        if count >= 14:
            return r.line("brush_week_all")
        return r.line("brush_week", {"count": count})

    def handle_brush_week(self, message):
        log = self._read_log().get(self._who(), [])
        self.say(self._week_line(buddy.this_week(log, datetime.now().date().isoformat())["done"]))

    # ---- stop ---------------------------------------------------------------------
    def can_stop(self, message=None) -> bool:
        return self._brushing is not None or self._session is not None

    def stop(self):
        stop = self._brushing
        if stop is not None:
            stop.set()
            self._music_stop(finish=False)
            self._say("brush_stopped")
            return True
        return super().stop()
