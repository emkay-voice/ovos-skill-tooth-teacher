"""Tooth advice for the country the assistant stands in, with its sources.

Brushing advice differs a little from country to country – how much
toothpaste, and until what age a grown-up helps. So every line that gives
advice has a version per country we have read the advice of
(``talk_brushing_2_dk``, ``talk_brushing_2_gb``), and a plain one
(``talk_brushing_2``) for any other country, which says only what all the
sources agree on and points to the local dentist for the rest.

The country comes from the location in mycroft.conf, never from the
language: a Danish-speaking assistant in Sweden is not given Danish advice
as if it were Swedish. OpenVoiceOS' default location (Lawrence, Kansas)
counts as unknown, as in the rights teacher.

Every advice line names its source and the day it was checked
(sources.json); the board writes the source under the line while it is said.
"""
import json
from os.path import dirname, join
from typing import Dict, List, Optional

from ovos_teacher_core.safety import country_of

FILE = join(dirname(__file__), "sources.json")

#: the countries whose advice we have read and written lines for
COUNTRIES = ("dk", "gb", "se", "no")


def is_ovos_default(location: Optional[dict]) -> bool:
    try:
        city = location["city"]
        return city["name"] == "Lawrence" and city["state"]["code"] == "KS"
    except (KeyError, TypeError):
        return False


def country(location: Optional[dict]) -> Optional[str]:
    """"dk" from the location – None when there is none, or it is
    OpenVoiceOS' default that nobody chose."""
    if is_ovos_default(location):
        return None
    try:
        code = country_of(location)
    except Exception:  # noqa: BLE001 – no location
        return None
    return code.lower() if code else None


def key_for(key: str, country_code: Optional[str], has) -> str:
    """The country's version of ``key`` when there is one (``has`` tells
    whether a dialog exists), else the plain one."""
    if country_code in COUNTRIES and has(f"{key}_{country_code}"):
        return f"{key}_{country_code}"
    return key


class Sources:
    def __init__(self, path: str = FILE):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        self.sources: Dict[str, dict] = data["sources"]
        self.texts: Dict[str, List[str]] = data["texts"]

    def of(self, key: str) -> List[str]:
        """The source ids of the text ``key`` ("talk_brushing_2_dk")."""
        return list(self.texts.get(key, []))

    def cite(self, key: str) -> List[dict]:
        """``[{"name", "title", "url", "checked"}]`` for the text ``key`` – what
        teacher-core's board writes under a line."""
        return [dict(self.sources[sid]) for sid in self.of(key)]
