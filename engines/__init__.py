"""The tooth teacher's engines: short statements – "true or false?" – about
teeth, where the teacher explains whatever was chosen.

Every statement is written by hand, with its source (sources.json), and
read through before it is used – none are made up on the fly. An engine
knows only ids ("rinse_after", "true"); the words are in ``locale/``.

Level 1 (about 3–7 years) has three topics, talked through as a calm talk
(teacher-core's Talk): your teeth, the bacteria and the sugar, and how you
brush. Levels 2 and 3 come later (claude/tooth-teacher-plan.md).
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
}

#: statements whose explanation is advice that differs by country (advice.py)
COUNTRY_STEPS = {"rinse_after", "two_minutes", "brush_alone"}

#: topic -> level
LEVEL = {"teeth": 1, "sugar": 1, "brushing": 1}

#: level -> (grade_from, grade_to) on teacher-core's grade ladder
GRADES = {1: ("p3", "g2")}

TOPICS = list(STATEMENTS)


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
                       display="",
                       steps=[Step("why_" + statement)],
                       hints=[Step("hint_" + self.id)])


def all_engines():
    return [Statements(topic) for topic in TOPICS]
