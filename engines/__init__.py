"""The tooth teacher's engines: short statements – "true or false?" – about
teeth, where the teacher explains whatever was chosen.

Every statement is written by hand, with its source (sources.json), and
read through before it is used – none are made up on the fly. An engine
knows only ids ("rinse_after", "true"); the words are in ``locale/``.

Each topic is talked through as a calm talk (teacher-core's Talk). Three
levels, as in the plan (claude/tooth-teacher-plan.md):

1. about 3–7 years: your teeth, the bacteria and the sugar, how you brush
2. about 8–12 years: inside a tooth, fluoride, sugar and acid, gums and floss
3. 13 and up: gum disease, energy and sports drinks, going to the dentist
"""
from ovos_teacher_core.engine import BOTH, CHOICE, Engine, Param, Problem, Step

#: topic -> statement -> whether it is true
STATEMENTS = {
    # ---- level 1 ----
    "teeth": {
        "milk_teeth_matter": False,     # "milk teeth don't matter, they fall out anyway"
        "more_adult_teeth": True,       # "you get more adult teeth than milk teeth"
        "teeth_change": True,           # "the milk teeth fall out from about six"
    },
    "sugar": {
        "bacteria_sugar": True,         # "the bacteria on your teeth love sugar"
        "often_sweets": False,          # "nibbling sweets all day is better than eating them at once"
        "see_bacteria": False,          # "you can see the bacteria on your teeth"
    },
    "brushing": {
        "rinse_after": False,           # "rinse with water after brushing"
        "two_minutes": True,            # "brush for about two minutes"
        "brush_alone": False,           # "small children can brush their teeth clean by themselves"
    },
    # ---- level 2 ----
    "inside_tooth": {
        "enamel_hardest": True,         # "enamel is the hardest thing in your body"
        "nerve_inside": True,           # "there are nerves inside every tooth"
        "enamel_grows_back": False,     # "worn-away enamel grows back"
    },
    "fluoride": {
        "fluoride_protects": True,      # "fluoride in toothpaste helps protect against holes"
        "more_paste_better": False,     # "the more toothpaste, the better"
        "no_fluoride_same": False,      # "toothpaste without fluoride protects just as well"
    },
    "acid": {
        "juice_good_teeth": False,      # "juice is good for your teeth, it's made from fruit"
        "how_often": True,              # "how often you have something sweet matters a lot"
        "light_no_acid": False,         # "sugar-free fizzy drinks can't harm your teeth"
    },
    "gums": {
        "bleeding_stop": False,         # "if your gums bleed, stop brushing there"
        "floss_between": True,          # "the toothbrush can't clean between your teeth"
        "gums_heal": True,              # "gums that bleed can get healthy again"
    },
    # ---- level 3 ----
    "gum_disease": {
        "bleeding_first_sign": True,    # "bleeding gums can be an early sign of gum disease"
        "periodontitis_teeth": True,    # "untreated gum disease can make you lose teeth"
        "always_hurts": False,          # "gum disease always hurts, so you'd notice"
    },
    "drinks": {
        "energy_just_soda": False,      # "an energy drink is basically a fizzy drink"
        "sports_drinks_acid": True,     # "sports drinks are acidic too"
        "brush_right_after": False,     # "brush straight after a fizzy drink"
    },
    "dentist": {
        "only_when_pain": False,        # "you only need the dentist when something hurts"
        "wisdom_everyone": False,       # "everyone gets four wisdom teeth"
        "free_dental": True,            # "children can see the dentist for free" (the country's rule)
        "braces_only_looks": False,     # "braces are only there to look nicer"
    },
}

#: statements whose explanation is advice that differs by country (advice.py)
COUNTRY_STEPS = {"rinse_after", "two_minutes", "brush_alone", "more_paste_better", "floss_between",
                 "free_dental"}

#: statements whose question itself is the country's (``q_<statement>_<cc>``)
COUNTRY_QUESTIONS = {"free_dental"}

#: what the screen shows for a statement: the tooth cut through, the layer lit (mouth.layers)
DRAWINGS = {
    "enamel_hardest": {"kind": "layers", "lit": ["enamel"]},
    "nerve_inside": {"kind": "layers", "lit": ["pulp"]},
    "enamel_grows_back": {"kind": "layers", "lit": ["enamel"]},
}

#: talk lines with the tooth cut through on the screen, and the layers they are about
TALK_DRAWINGS = {
    "talk_inside_tooth_1": ["enamel"],
    "talk_inside_tooth_2": ["dentine", "pulp"],
    "talk_inside_tooth_3": ["enamel"],
}

#: topic -> level
LEVEL = {**{t: 1 for t in ("teeth", "sugar", "brushing")},
         **{t: 2 for t in ("inside_tooth", "fluoride", "acid", "gums")},
         **{t: 3 for t in ("gum_disease", "drinks", "dentist")}}

#: level -> (grade_from, grade_to) on teacher-core's grade ladder
GRADES = {1: ("p3", "g2"), 2: ("g3", "g6"), 3: ("g7", "g10")}

TOPICS = list(STATEMENTS)


def level_for(grade) -> int:
    """The level a learner's grade belongs to (1–3); no grade is level 1."""
    from ovos_teacher_core.grades import GRADE_IDS
    i = GRADE_IDS.index(grade) if grade in GRADE_IDS else 0
    for level in (3, 2):
        if i >= GRADE_IDS.index(GRADES[level][0]):
            return level
    return 1


class Statements(Engine):
    """One topic's true-or-false statements. ``id`` is the topic."""
    voice_fit = BOTH          # it works by voice; the screen writes it too
    levels = []               # from curriculum/levels/<topic>.yaml
    explain_after_right = True

    def __init__(self, topic: str):
        self.id = topic
        self.level_no = LEVEL[topic]
        self.grade_from, self.grade_to = GRADES[self.level_no]
        self.params = [Param("statements", "list", choices=list(STATEMENTS[topic]))]

    def make(self, params, rng):
        return self.problem(rng.choice(params["statements"]))

    def problem(self, statement: str, rng=None) -> Problem:
        answer = "true" if STATEMENTS[self.id][statement] else "false"
        return Problem(question=statement, answer=answer, kind=CHOICE, choices=["true", "false"],
                       data={"statement": statement, "answer": answer},
                       display="", drawing=dict(DRAWINGS[statement]) if statement in DRAWINGS else None,
                       steps=[Step("why_" + statement)],
                       hints=[Step("hint_" + self.id)])


def all_engines():
    return [Statements(topic) for topic in TOPICS]
