"""The tooth teacher: its statements and texts, the brushing buddy's two
minutes on a fake clock – and the rules it must never break."""
import json
import os
import re
from os.path import dirname, join

import pytest
from ovos_bus_client.message import Message
from ovos_teacher_core.testing import check_curriculum, check_dialogs, check_engine, check_locale
from ovos_utils.fakebus import FakeBus

import ovos_skill_tooth_teacher as tooth
from ovos_skill_tooth_teacher import ToothTeacherSkill, advice, buddy, mouth
from ovos_skill_tooth_teacher.engines import COUNTRY_STEPS, STATEMENTS, all_engines

ROOT = dirname(dirname(__file__))
LOCALE = join(ROOT, "locale")
CURRICULUM = join(ROOT, "curriculum")
#: every language; Danish first, as the one the others are checked against
LANGS = ["da-DK"] + sorted(d for d in os.listdir(LOCALE) if d != "da-DK")
HAND = ("da-DK", "en-US")


# ---- the statements and texts ------------------------------------------------------

@pytest.fixture(scope="module")
def engines():
    out = all_engines()
    for e in out:
        assert check_engine(e, seeds=30, curriculum=CURRICULUM) == []
    return out


def test_every_statement_is_in_a_level(engines):
    for e in engines:
        used = {s for lvl in e.levels for s in lvl.params["statements"]}
        assert used == set(STATEMENTS[e.id]), e.id


def test_texts(engines):
    assert check_dialogs(engines, LOCALE, LANGS) == []
    assert check_locale(LOCALE, LANGS) == []
    assert check_curriculum(CURRICULUM, engines) == []


def test_every_language_has_every_file():
    want = set(os.listdir(join(LOCALE, "en-US")))
    for lang in LANGS:
        assert set(os.listdir(join(LOCALE, lang))) == want, lang


def _fields(path):
    with open(path, encoding="utf-8") as f:
        return set(re.findall(r"{(\w+)}", f.read()))


def test_same_fields_in_every_language():
    for name in os.listdir(join(LOCALE, "en-US")):
        if name.endswith(".dialog"):
            want = _fields(join(LOCALE, "en-US", name))
            for lang in LANGS:
                assert _fields(join(LOCALE, lang, name)) == want, (lang, name)


# ---- advice: a source and a date for every piece, from the country ---------------------

ADVICE = re.compile(r"^(talk_[a-z_]+_\d+|step_why_\w+|brush_spit|qa_(how_long|toothpaste|adult_teeth|"
                    r"fluoride|why_holes|toothache))(_dk|_gb)?\.dialog$")


def test_every_piece_of_advice_has_a_source_and_a_date():
    src = advice.Sources()
    for name in os.listdir(join(LOCALE, "en-US")):
        if ADVICE.match(name):
            key = name[:-len(".dialog")]
            cites = src.cite(key)
            assert cites, key
            for c in cites:
                assert c["url"].startswith("https://") and re.match(r"\d{4}-\d{2}-\d{2}$", c["checked"]), key


def test_a_country_gets_its_own_advice_and_others_the_plain():
    has = lambda k: os.path.isfile(join(LOCALE, "da-DK", k + ".dialog"))  # noqa: E731
    assert advice.key_for("talk_brushing_2", "dk", has) == "talk_brushing_2_dk"
    assert advice.key_for("talk_brushing_2", "gb", has) == "talk_brushing_2_gb"
    assert advice.key_for("talk_brushing_2", "se", has) == "talk_brushing_2_se"
    assert advice.key_for("talk_brushing_2", "fr", has) == "talk_brushing_2"
    assert advice.key_for("talk_brushing_2", None, has) == "talk_brushing_2"
    for statement in COUNTRY_STEPS:
        for c in advice.COUNTRIES:
            assert has(f"step_why_{statement}_{c}"), (statement, c)




def test_danish_advice_is_the_danish_sources():
    src = advice.Sources()
    for key, ids in src.texts.items():
        if key.endswith("_dk"):
            assert all(src.sources[i]["name"] != "NHS" for i in ids), key
        if key.endswith("_gb"):
            assert all(src.sources[i]["name"] == "NHS" for i in ids), key


def test_no_diagnosis_for_toothache():
    for lang in HAND:
        for name in ("qa_toothache.dialog", "qa_toothache_dk.dialog"):
            with open(join(LOCALE, lang, name), encoding="utf-8") as f:
                text = f.read().lower()
            assert ("tandlæge" in text) if lang == "da-DK" else ("dentist" in text)
            for word in ("caries", "betændelse", "infection", "hul i", "a hole"):
                assert word not in text


# ---- the brushing buddy's plan --------------------------------------------------------

def test_two_minutes_four_parts_three_surfaces():
    plan = buddy.plan()
    assert len(plan) == 12
    assert plan[0].start == 0 and plan[-1].end == buddy.TOTAL
    for a, b in zip(plan, plan[1:]):
        assert a.end == pytest.approx(b.start)
    assert [s.part for s in plan[::3]] == list(buddy.PARTS)
    assert buddy.at(plan, 0).part == "upper_left" and buddy.at(plan, 0).surface == "outside"
    assert buddy.at(plan, 60).part == "lower_right"
    assert buddy.at(plan, 120) is None


def test_clock_and_week():
    assert buddy.clock(buddy.left(0)) == "2:00"
    assert buddy.clock(buddy.left(55.2)) == "1:05"
    log = [{"day": "2026-12-10", "when": "morning"}, {"day": "2026-12-10", "when": "morning"},
           {"day": "2026-12-09", "when": "evening"}, {"day": "2026-12-01", "when": "evening"}]
    assert buddy.this_week(log, "2026-12-10") == {"done": 2, "of": 14}
    assert buddy.when(7) == "morning" and buddy.when(19) == "evening"


def test_the_mouth_lights_up_where_to_brush():
    d = {"kind": "brush", "state": "brushing", "part": "upper_left", "surface": "inside", "left": 100,
         "clock": "1:40", "part_name": "Top left", "surface_name": "The inside"}
    svg = mouth.svg({"drawing": d, "current": "Now the inside"})
    assert svg.startswith("<svg") and svg.count(mouth.GLOW) >= 5 and "1:40" in svg
    assert "<image" not in svg and "filter" not in svg          # drawings only, no photos, no filters
    done = mouth.svg({"drawing": {"kind": "brush", "state": "done", "clock": "0:00", "done_name": "Clean teeth!"}})
    assert "Clean teeth!" in done


# ---- the skill on a fake bus ----------------------------------------------------------

@pytest.fixture
def skill(tmp_path):
    bus = FakeBus()
    s = ToothTeacherSkill(skill_id="ovos-skill-tooth-teacher.test", bus=bus)
    s.settings["learners_file"] = str(tmp_path / "learners.json")
    s._log_path = lambda: str(tmp_path / "brushing.json")
    s.said = []
    s.say = lambda text, *a, **k: s.said.append(text)
    s.frames = []
    s._brush_show = lambda drawing, current="": s.frames.append((dict(drawing), current))
    return s


class _Clock:
    """A fake monotonic clock: waiting moves it on, nothing sleeps."""

    def __init__(self):
        self.t = 1000.0

    def monotonic(self):
        return self.t

    def wait(self, seconds=None):
        self.t += seconds or 0
        return False

    def is_set(self):
        return False


def test_two_minutes_brushed_on_a_fake_clock(skill, monkeypatch):
    clock = _Clock()
    monkeypatch.setattr(tooth.time, "monotonic", clock.monotonic)
    monkeypatch.setattr(skill, "_music_start", lambda: None)     # no jam band
    assert skill._brush_two_minutes(clock) is True
    r = skill._r()
    said = " ".join(skill.said)
    for part in buddy.PARTS:
        assert any(line in said for line in r.variants("brush_part_" + part)), part
    assert any(line in said for line in r.variants("brush_halfway"))
    clocks = [d["clock"] for d, _ in skill.frames]
    assert clocks[0] == "2:00" and "1:00" in clocks and skill.frames[-1][0]["state"] == "done"
    lit = {d.get("part") for d, _ in skill.frames if d.get("state") == "brushing"}
    assert lit == set(buddy.PARTS)


def test_brushing_is_kept_as_a_morning_or_an_evening_only(skill):
    from datetime import datetime
    assert skill._log_brushing(datetime(2026, 12, 10, 7, 30)) == 1
    assert skill._log_brushing(datetime(2026, 12, 10, 7, 45)) == 1     # the same morning
    assert skill._log_brushing(datetime(2026, 12, 10, 19, 0)) == 2
    log = skill._read_log()
    assert all(set(e) == {"day", "when"} for entries in log.values() for e in entries)


def test_stop_ends_the_brushing(skill):
    import threading
    skill._brushing = threading.Event()
    assert skill.can_stop() is True
    assert skill.stop() is True
    assert skill._brushing is None or skill._brushing.is_set()


def test_day_plan_can_start_it(skill):
    started = []
    skill.start_brushing = lambda source="asked": started.append(source)
    skill.handle_brush_bus(Message("ovos.tooth_teacher.brush.start", {"source": "day_plan"}))
    assert started == ["day_plan"]


def test_questions_in_common_query(skill, monkeypatch):
    monkeypatch.setattr(ToothTeacherSkill, "lang", property(lambda self: "en-US"))
    got = skill.answer_question("how long should you brush your teeth")
    assert got and got.then == "brush" and got.offer == "qa_offer_buddy"
    assert len(got.lines) == 2 and "minutes" in got.lines[0][0]          # the advice, and its source under it
    assert skill.answer_question("what is the capital of france") is None


def test_the_country_is_from_the_location_never_the_default(skill, monkeypatch):
    """teacher-core's place(): OpenVoiceOS' default location is nobody's place."""
    for loc, country in (({"city": {"name": "Lawrence", "state": {"code": "KS", "country": {"code": "US"}}},
                           "coordinate": {"latitude": 38.97, "longitude": -95.24}, "timezone": {"code": "America/Chicago"}},
                          None),
                         ({}, None),
                         ({"city": {"name": "Helsingør", "state": {"code": "84", "country": {"code": "DK"}}}}, "dk")):
        monkeypatch.setattr(ToothTeacherSkill, "location", property(lambda self, loc=loc: loc))
        assert skill.country() == country, loc


def test_yes_starts_the_buddy_or_the_game(skill, monkeypatch):
    """The offer's yes calls then_brush / then_sugar – the same from common query and an intent."""
    monkeypatch.setattr(ToothTeacherSkill, "lang", property(lambda self: "en-US"))
    monkeypatch.setattr(skill, "country", lambda: "gb")
    started = []
    skill.start_brushing = lambda source="asked": started.append(("brush", source))
    skill.start_sugar = lambda first=None: started.append(("sugar", first))
    skill.show_board = lambda b: None
    skill.ask_yesno = lambda *a, **k: "yes"
    skill.say_answer(skill.answer_question("how long should you brush your teeth"))
    skill.say_answer(skill.answer_question("how much sugar is in a can of cola"))
    assert started == [("brush", "asked"), ("sugar", "fizzy_drink")]


# ---- not reviewed: marked, and blocking a real release -----------------------------------

def test_review_json_lists_every_text_and_none_is_reviewed_yet():
    with open(join(ROOT, "review.json"), encoding="utf-8") as f:
        review = json.load(f)
    for lang in LANGS:
        names = {n for n in os.listdir(join(LOCALE, lang)) if n.endswith((".dialog", ".intent", ".voc", ".json"))}
        assert set(review[lang]) == names, lang
    for lang, files in review.items():
        if lang.startswith("_"):
            continue
        for name, state in files.items():
            if state["reviewed"]:
                assert state["by"] and state["date"], (lang, name)


def test_marked_as_not_reviewed_for_the_grown_ups():
    with open(join(ROOT, "README.md"), encoding="utf-8") as f:
        assert "Not reviewed yet" in f.read()
    with open(join(ROOT, "pyproject.toml"), encoding="utf-8") as f:
        assert "not reviewed yet" in f.read().lower()
    for lang in LANGS:
        with open(join(LOCALE, lang, "controlpanel.json"), encoding="utf-8") as f:
            assert json.load(f).get("tooth.not_reviewed"), lang
        with open(join(LOCALE, lang, "skill.json"), encoding="utf-8") as f:
            assert json.load(f)["description"], lang


def test_the_child_never_hears_the_warning():
    for lang in HAND:
        for name in os.listdir(join(LOCALE, lang)):
            if name.endswith(".dialog"):
                with open(join(LOCALE, lang, name), encoding="utf-8") as f:
                    text = f.read().lower()
                assert "gennemset" not in text and "reviewed" not in text, (lang, name)


# ---- how much sugar? --------------------------------------------------------------------

from ovos_skill_tooth_teacher import sugar  # noqa: E402


def test_sugar_comes_from_a_data_package_with_its_licence():
    a = sugar.amount("fizzy_drink", "gb", "en-US")
    assert a and a.table.get("license") and a.table.get("credit")
    assert a.cubes == int(a.sugar / sugar.CUBE + 0.5)
    assert sugar.amount("not_a_food", "gb", "en-US") is None
    # no numbers in the code: every amount is a table's per-100 g times our portion
    src = open(sugar.__file__, encoding="utf-8").read()
    assert "per_100g" in src and "sugar\": " not in src


def test_the_country_table_first_then_the_languages():
    names = [t["id"] for t in sugar.tables("gb", "da-DK")]
    assert names[0] == "food-gb"
    assert [t["id"] for t in sugar.tables(None, "sv-SE")][0] == "food-se"


def test_every_portion_has_its_words():
    for lang in HAND:
        for food in sugar.PORTIONS:
            for ext in ("dialog", "voc"):
                assert os.path.isfile(join(LOCALE, lang, f"food_{food}.{ext}")), (lang, food, ext)


def test_the_sugar_game_counts_the_cubes(skill, monkeypatch):
    monkeypatch.setattr(ToothTeacherSkill, "lang", property(lambda self: "en-US"))
    game = sugar.SugarGame(skill._teacher(), "gb", "en-US", first="fizzy_drink", seed=3)
    turn = game.start()
    said = list(turn.lines)
    for answer in ("7", "4", "3", "the first one"):
        if turn.done:
            break
        turn = game.respond(answer)
        said += turn.lines
    while not turn.done:
        turn = game.respond("I don't know")
        said += turn.lines
    text = " ".join(x if isinstance(x, str) else x[0] for x in said)
    a = sugar.amount("fizzy_drink", "gb", "en-US")
    assert f"{a.cubes} sugar cube" in text
    assert "The numbers are from" in text
    boards = [b for b in game._boards]  # all emitted
    assert game.done


def test_sugar_question_in_common_query(skill, monkeypatch):
    monkeypatch.setattr(ToothTeacherSkill, "lang", property(lambda self: "en-US"))
    monkeypatch.setattr(skill, "country", lambda: "gb")
    got = skill.answer_question("how much sugar is in a can of cola")
    assert got and got.then == "sugar" and "sugar cubes" in got.said and got.said[0].isupper()
    assert got.drawing["kind"] == "sugar" and got.drawing["shown"] == got.drawing["cubes"] > 0


def test_the_cubes_are_drawn():
    d = {"kind": "sugar", "food": "a can of cola", "cubes": 8, "shown": 8, "grams_text": "32 g sugar",
         "source_label": "Source: CoFID"}
    svg = mouth.svg({"drawing": d, "current": "8"})
    assert svg.count("#eef1f5") == 8 and "32 g sugar" in svg


def test_it_offers_day_plan_its_help(skill):
    got = []
    skill.bus.on("ovos.day_plan.helper.register", lambda m: got.append(m.data))
    skill.bus.emit(Message("ovos.day_plan.helpers.ping"))
    assert got and got[-1]["picture"] == "toothbrush" and got[-1]["ended"] == "ovos.tooth_teacher.brush.ended"


# ---- levels 2 and 3 ------------------------------------------------------------------------

def test_the_grade_decides_the_level(skill):
    from ovos_skill_tooth_teacher.engines import LEVEL, level_for
    assert level_for(None) == 1 and level_for("p3") == 1 and level_for("g2") == 1
    assert level_for("g3") == 2 and level_for("g6") == 2
    assert level_for("g7") == 3 and level_for("g10") == 3
    assert skill.choose({"grade": "g1"})[0] == "teeth"
    assert skill.choose({"grade": "g4"})[0] == "inside_tooth"
    assert skill.choose({"grade": "g8"})[0] == "gum_disease"
    done = {"teachers": {"tooth": {"inside_tooth": {"covered_at": 1}}}, "grade": "g4"}
    assert skill.choose(done)[0] == "fluoride"
    assert sorted(set(LEVEL.values())) == [1, 2, 3]


def test_a_country_question_is_the_countrys_own(skill, monkeypatch):
    monkeypatch.setattr(ToothTeacherSkill, "lang", property(lambda self: "en-US"))
    engine = skill.engines["dentist"]
    p = engine.problem("free_dental")
    asked = {}
    for country in ("dk", "gb", None):
        talk = tooth.ToothTalk(skill._teacher(), {"name": "Sonia"}, "dentist", country, skill.sources,
                               skill.covered, questions=[p])
        asked[country] = talk.question(p)[0]
    assert "Denmark" in asked["dk"] and "22" in asked["dk"]
    assert "England" in asked["gb"] and "18" in asked["gb"]
    assert "some countries" in asked[None]


def test_level_2_and_3_advice_is_sourced_per_country():
    src = advice.Sources()
    for statement in ("more_paste_better", "floss_between", "free_dental"):
        for c in advice.COUNTRIES:
            assert src.cite(f"step_why_{statement}_{c}"), (statement, c)
    for key in ("talk_fluoride_2", "talk_gums_2", "talk_dentist_2"):
        for c in advice.COUNTRIES:
            assert src.cite(f"{key}_{c}"), (key, c)


def test_inside_a_tooth_is_drawn_with_the_layer_lit(skill, monkeypatch):
    from ovos_skill_tooth_teacher.engines import TALK_DRAWINGS
    monkeypatch.setattr(ToothTeacherSkill, "lang", property(lambda self: "da-DK"))
    p = skill.engines["inside_tooth"].problem("nerve_inside")
    assert p.drawing == {"kind": "layers", "lit": ["pulp"]}
    talk = tooth.ToothTalk(skill._teacher(), {"name": "Sonia"}, "inside_tooth", "dk", skill.sources,
                           skill.covered, questions=[p])
    talk.board.clear("inde i en tand", p.drawing)
    talk.question(p)
    assert talk.board.drawing["labels"]["pulp"] == "tandnerve"
    svg = mouth.svg(talk.board.snapshot("Inde i hver tand er der nerver."))
    assert "tandnerve" in svg and mouth.GLOW in svg
    assert set(TALK_DRAWINGS) <= {f"talk_inside_tooth_{n}" for n in range(1, 4)}


def test_swedish_and_norwegian_advice_is_their_own_sources():
    src = advice.Sources()
    own = {"se": {"1177"}, "no": {"helsenorge.no", "Helsedirektoratet", "NHI.no", "Oslo kommune"}}
    for key, ids in src.texts.items():
        for c, names in own.items():
            if key.endswith("_" + c):
                assert {src.sources[i]["name"] for i in ids} <= names, key
    has = lambda k: os.path.isfile(join(LOCALE, "da-DK", k + ".dialog"))  # noqa: E731
    for c in own:
        assert has(f"q_free_dental_{c}") and has(f"talk_brushing_4_{c}")
