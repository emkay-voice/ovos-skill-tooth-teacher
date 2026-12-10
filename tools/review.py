"""Writes review.json: every text the tooth teacher says or shows, in every
language, and whether a dentist or dental hygienist has read it through.

A text counts as reviewed only when it has ``reviewed: true``, who read it
(``by``: name and "dentist" or "dental hygienist") and the date. The
workflow's ``reviewed`` job counts the texts not reviewed yet in every
release, and the tests check that the file lists every text.

Run from the repository root after adding or removing texts:

    python tools/review.py

A text already in review.json keeps its state; a text whose words changed
since it was reviewed should be set back to not reviewed by hand (or with
``--reset <lang>/<file>``).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCALE = ROOT / "locale"
FILE = ROOT / "review.json"
#: the files that say or show something (intents and vocs are what is heard)
KINDS = (".dialog", ".intent", ".voc", ".json")
MACHINE = "machine translated from English – not reviewed by a native speaker either"

ABOUT = ("Every text the tooth teacher says or shows, and whether a dentist or dental hygienist has "
         "read it through. A text is reviewed when it has reviewed: true, a reviewer ('by') and a date. "
         "Languages other than da-DK and en-US are machine translated ('note'). Until every text in every "
         "language is reviewed, the README, the guide, the control panel and the store say 'Not reviewed "
         "yet', and the workflow's 'reviewed' job says how many are left in each release.")


def build(old: dict) -> dict:
    out = {"_about": ABOUT}
    for lang_dir in sorted(p for p in LOCALE.iterdir() if p.is_dir()):
        lang = lang_dir.name
        files = {}
        for f in sorted(lang_dir.iterdir()):
            if f.suffix not in KINDS:
                continue
            state = (old.get(lang) or {}).get(f.name) or {"reviewed": False, "by": None, "date": None}
            if lang not in ("da-DK", "en-US"):
                state.setdefault("note", MACHINE)
            files[f.name] = state
        out[lang] = files
    return out


def main(argv):
    old = json.loads(FILE.read_text(encoding="utf-8")) if FILE.exists() else {}
    if argv[:1] == ["--reset"]:
        for item in argv[1:]:
            lang, name = item.split("/", 1)
            old.setdefault(lang, {})[name] = {"reviewed": False, "by": None, "date": None}
    new = build(old)
    FILE.write_text(json.dumps(new, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    left = sum(1 for lang, files in new.items() if not lang.startswith("_")
               for s in files.values() if not (s.get("reviewed") and s.get("by") and s.get("date")))
    print(f"review.json: {sum(len(v) for k, v in new.items() if not k.startswith('_'))} texts, {left} not reviewed")


if __name__ == "__main__":
    main(sys.argv[1:])
