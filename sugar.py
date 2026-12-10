""""How much sugar?" – guess the sugar cubes in a drink or a food, and see them.

The numbers are not ours. Each country's food composition table is a data
package of its own, with its own licence and credit (the Cooking Teacher's
``ovos-teacher-data-food-*``, found through teacher-core's ``ovos.teacher.data``
entry point). This file only knows:

* which table to use – the country in mycroft.conf first, then the language's
  nearest tables (as the Cooking Teacher does);
* how much a portion is (``PORTIONS`` – our own, everyday sizes);
* that a sugar cube is about 4 grams.

``sugar`` in the tables is total sugars per 100 g. A drink's 100 ml is taken
as 100 g, which is close enough for counting cubes – and said so in the guide.
Nothing is made up: a food the table doesn't have is simply not asked about.
"""
import json
from dataclasses import dataclass
from functools import lru_cache
from typing import Dict, List, Optional

from ovos_teacher_core.engine import CHOICE, NUMBER, Problem, Step
from ovos_teacher_core.lesson import Session

#: grams of sugar in one sugar cube – an everyday rule of thumb
CUBE = 4.0

#: the teachers' food -> (grams in the portion, the portion's id). A glass is
#: 200 ml, a can 330 ml (an energy drink's 250 ml).
PORTIONS: Dict[str, tuple] = {
    "fizzy_drink": (330, "can"),
    "diet_fizzy_drink": (330, "can"),
    "energy_drink": (250, "can"),
    "orange_juice": (200, "glass"),
    "apple_juice": (200, "glass"),
    "squash": (200, "glass"),
    "chocolate_milk": (250, "carton"),
    "fruit_yoghurt": (150, "cup"),
    "ice_cream": (100, "two_scoops"),
    "ketchup": (15, "spoon"),
    "sweets": (50, "small_bag"),
    "milk_chocolate": (50, "bar"),
    "raisins": (30, "small_box"),
    "cornflakes": (30, "bowl"),
    "cake": (60, "piece"),
    "honey": (20, "spoon"),
}
# Whole fruit is left out on purpose: its sugar is in the fruit, and the game
# is about the sweet drinks and snacks, not about eating less fruit.

#: pairs for "which has more sugar?" – the surprises are the point
COMPARE = [("fizzy_drink", "apple_juice"), ("orange_juice", "fizzy_drink"), ("raisins", "milk_chocolate"),
           ("chocolate_milk", "squash"), ("fruit_yoghurt", "ice_cream"), ("diet_fizzy_drink", "fizzy_drink"),
           ("cornflakes", "fruit_yoghurt"), ("energy_drink", "orange_juice")]

#: language -> the national tables to try, nearest first (the Cooking Teacher's order)
CHAINS = {
    "da": ["food-dk", "food-se", "food-no"],
    "sv": ["food-se", "food-no", "food-dk"],
    "nb": ["food-no", "food-se", "food-dk"],
    "en": ["food-gb"],
    "fr": ["food-fr"],
    "es": ["food-fr", "food-gb"], "ca": ["food-fr", "food-gb"], "gl": ["food-fr", "food-gb"],
    "eu": ["food-fr", "food-gb"], "it": ["food-fr", "food-gb"], "pt": ["food-fr", "food-gb"],
    "de": ["food-fr", "food-gb"], "nl": ["food-gb", "food-fr"],
}


@lru_cache(maxsize=None)
def package(name: str) -> Optional[dict]:
    """A food table's food.json with its licence and credit, or None when
    it isn't installed (or has no data yet)."""
    try:
        from ovos_teacher_core.data import get
        info = get(name)
    except Exception:  # noqa: BLE001
        return None
    if not info or not info.get("ready") or not info.get("file"):
        return None
    try:
        with open(info["file"], encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return None
    for key in ("name", "credit", "license", "source"):
        data.setdefault(key, info.get(key))
    data["id"] = name
    return data


def tables(country: Optional[str], lang: str) -> List[dict]:
    """The tables to use, nearest first: the country's own, then the language's."""
    names = ([f"food-{country}"] if country else []) + CHAINS.get((lang or "en").split("-")[0].lower(), ["food-gb"])
    out, seen = [], set()
    for n in names:
        if n not in seen:
            seen.add(n)
            p = package(n)
            if p:
                out.append(p)
    return out


@dataclass
class Amount:
    food: str
    portion: str
    grams: float          # the portion
    sugar: float          # grams of sugar in the portion
    cubes: int            # sugar cubes, rounded
    table: dict           # the food table it is from

    @property
    def credit_name(self) -> str:
        return self.table.get("name") or self.table.get("id", "")


def amount(food: str, country: Optional[str], lang: str) -> Optional[Amount]:
    """How much sugar is in a portion of ``food`` – from the nearest table that has it."""
    if food not in PORTIONS:
        return None
    grams, portion = PORTIONS[food]
    for t in tables(country, lang):
        per100 = t.get("foods", {}).get(food, {}).get("per_100g", {}).get("sugar")
        if per100 is not None:
            sugar = round(per100 * grams / 100.0, 1)
            return Amount(food, portion, grams, sugar, int(sugar / CUBE + 0.5), t)
    return None


def foods(country: Optional[str], lang: str) -> List[str]:
    """The foods we have numbers for here."""
    return [f for f in PORTIONS if amount(f, country, lang)]


def _cap(text: str) -> str:
    """"en dåse sodavand" -> "En dåse sodavand", at the start of a sentence."""
    return text[:1].upper() + text[1:]


def drawing(r, a: Amount, shown: Optional[int] = None) -> dict:
    """The sugar cubes of ``a`` on the board, ``shown`` of them (all when None),
    with the grams and where the number is from – in the game and beside an answer."""
    return {"kind": "sugar", "food": r.line("food_" + a.food), "cubes": a.cubes,
            "shown": a.cubes if shown is None else shown, "grams": a.sugar,
            "grams_text": r.pair("sugar_grams", {"grams": SugarGame._grams(a.sugar)})[1],
            "source_label": r.pair("source_line", {"sources": a.credit_name})[1]}


class SugarGame(Session):
    """Three "how many sugar cubes?" and one "which has more?". Nothing is
    kept – it is a game. The cubes drop onto the screen one at a time while
    the teacher counts them."""

    ROUNDS = 3

    def __init__(self, teacher, country: Optional[str], lang: str, first: Optional[str] = None, seed=None):
        super().__init__(teacher, seed)
        self.country, self.lang = country, lang
        self.first = first
        self.credits: List[dict] = []

    def _name(self, food: str) -> str:
        return self.r.line("food_" + food)

    def _drawing(self, a: Amount, shown: int, guess=None, other: Optional[Amount] = None, other_shown: int = 0):
        d = drawing(self.r, a, shown)
        if guess is not None:
            d["guess_text"] = self.r.pair("sugar_your_guess", {"guess": guess})[1]
        if other is not None:
            d.update(other_food=self._name(other.food), other_cubes=other.cubes, other_shown=other_shown,
                     other_grams_text=self.r.pair("sugar_grams", {"grams": self._grams(other.sugar)})[1])
        return d

    @staticmethod
    def _grams(g: float) -> str:
        return str(int(g + 0.5))

    def _cubes(self, n: int) -> str:
        """"8 sukkerknalder", "1 sukkerknald"."""
        return self.r.line("sugar_cubes_one" if n == 1 else "sugar_cubes", {"cubes": n})

    def _credit(self, a: Amount):
        if a.table not in self.credits:
            self.credits.append(a.table)

    def _count(self, a: Amount, guess=None):
        """The cubes drop one at a time, counted aloud (in fives when there are many)."""
        step = 1 if a.cubes <= 10 else 5
        n = 0
        while n < a.cubes:
            n = min(a.cubes, n + step)
            self.board.drawing = self._drawing(a, n, guess)
            self.say("sugar_count", {"count": n})
        self.board.drawing = self._drawing(a, a.cubes, guess)

    def guess_round(self, food: str):
        a = amount(food, self.country, self.lang)
        self._credit(a)
        self.board.clear(self._name(food), self._drawing(a, 0))
        p = Problem(question="sugar_guess", answer=a.cubes, kind=NUMBER,
                    data={"food": self._name(food), "cubes": a.cubes})
        kind, guess = yield from self.ask(self.r.pair("sugar_ask", {"food": self._name(food)}), p)
        guess = guess if kind == "answer" and isinstance(guess, (int, float)) else None
        self.say("sugar_lets_see")
        self._count(a, guess)
        data = {"food": self._name(food), "cubes": self._cubes(a.cubes), "grams": self._grams(a.sugar)}
        if a.cubes == 0:
            self.say("sugar_none", data)
        elif guess is not None and int(guess) == a.cubes:
            self.say("sugar_spot_on", data)
        elif guess is not None and abs(int(guess) - a.cubes) <= 1:
            self.say("sugar_close", data)
        else:
            self.say("sugar_it_was", data)

    def compare_round(self, left: str, right: str):
        a, b = amount(left, self.country, self.lang), amount(right, self.country, self.lang)
        self._credit(a)
        self._credit(b)
        self.board.clear(self.r.pair("sugar_compare_title")[1], self._drawing(a, 0, other=b))
        p = Problem(question="sugar_compare", answer=left if a.sugar >= b.sugar else right, kind=CHOICE,
                    choices=[left, right], data={"first": self._name(left), "second": self._name(right)})
        kind, choice = yield from self.ask(self.r.pair("sugar_compare", p.data), p)
        self.board.drawing = self._drawing(a, a.cubes, other=b, other_shown=b.cubes)
        more, less = (a, b) if a.sugar >= b.sugar else (b, a)
        data = {"more": _cap(self._name(more.food)), "less": _cap(self._name(less.food)), "more_cubes": self._cubes(more.cubes),
                "less_cubes": self._cubes(less.cubes)}
        if a.cubes == b.cubes:
            self.say("sugar_compare_same", {"first": self._name(left), "second": self._name(right),
                                            "cubes": self._cubes(a.cubes)})
        else:
            self.say("sugar_compare_answer", data)

    def _run(self):
        here = foods(self.country, self.lang)
        if len(here) < 4:
            self.board.clear(self.r.pair("sugar_title")[1])
            self.say("sugar_no_data")
            return
        self.board.clear(self.r.pair("sugar_title")[1])
        self.say("sugar_intro")
        guessing = [f for f in here if f != "diet_fizzy_drink"]
        self.rng.shuffle(guessing)
        if self.first in guessing:
            guessing.remove(self.first)
            guessing.insert(0, self.first)
        for n, food in enumerate(guessing[:self.ROUNDS]):
            if n:
                self.say("sugar_next")
            yield from self.guess_round(food)
        pairs = [(x, y) for x, y in COMPARE if x in here and y in here]
        if pairs:
            self.say("sugar_next_compare")
            left, right = self.rng.choice(pairs)
            if self.rng.random() < 0.5:
                left, right = right, left
            yield from self.compare_round(left, right)
        self.say("sugar_close_1")
        names = []
        for t in self.credits:
            if t.get("credit") and t["credit"] not in names:
                names.append(t.get("name") or t["id"])
        if names:
            self.say("sugar_numbers_from", {"sources": self.r.join(names)})


def answer(food: str, country: Optional[str], lang: str) -> Optional[Amount]:
    """For a question asked of the whole assistant: "how much sugar is in a cola?"."""
    return amount(food, country, lang)
