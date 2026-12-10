"""Writes the texts for the Emkay languages besides Danish and English (those
two are in locale/ by hand) from tools/translations/<lang>.py, so they can be
read and corrected in one place. Machine translated from English and NOT
reviewed – like every text here they need a dentist or dental hygienist who
speaks the language before any stable release. Run from the repository root:

    python tools/translations.py

Each language file has:
  T      {file in locale/ (with its extension): text, or a list of lines}
  SKILL  {"name", "description", "examples"} -> skill.json
  PANEL  {"tooth.title", "tooth.intro", "tooth.not_reviewed", "tooth.help",
          "tooth.music", "tooth.music.hint", "tooth.music.auto", "tooth.music.off"}
         -> controlpanel.json, with teacher-core's shared words

A file whose English text is the same as another's (a country's version of an
advice line that reads the same everywhere) is written once in T and copied.
It checks that every language has every file English has, with the same
{fields}, and then runs tools/review.py so every file is in review.json as
not reviewed (a text already reviewed keeps its state).
"""
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCALE = ROOT / "locale"
FIELDS = re.compile(r"{(\w+)}")
SKIP = ("skill.json", "controlpanel.json")
LANGS = ["ca-ES", "de-DE", "es-ES", "eu-ES", "fr-FR", "gl-ES", "it-IT", "nb-NO", "nl-NL", "pt-BR", "pt-PT", "sv-SE"]


def load(lang):
    spec = importlib.util.spec_from_file_location(lang, ROOT / "tools" / "translations" / f"{lang}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def core_panel(lang):
    """teacher-core's shared control-panel words, in this language."""
    import ovos_teacher_core
    path = Path(ovos_teacher_core.__file__).parent / "locale" / lang / "controlpanel.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def lines_of(value):
    return [value] if isinstance(value, str) else list(value)


def fields(lines):
    return {f.lower() for line in lines for f in FIELDS.findall(line)}


def english():
    """{file: text} for every English text file, and {file: the file it copies}."""
    texts, first, same = {}, {}, {}
    for f in sorted((LOCALE / "en-US").iterdir()):
        if f.name in SKIP:
            continue
        text = f.read_text(encoding="utf-8").strip()
        texts[f.name] = text
        if text in first:
            same[f.name] = first[text]
        else:
            first[text] = f.name
    return texts, same


def main():
    en, same = english()
    errors = []
    for lang in LANGS:
        mod = load(lang)
        T = dict(mod.T)
        for name, source in same.items():
            if name not in T and source in T:
                T[name] = T[source]
        missing = sorted(set(en) - set(T))
        extra = sorted(set(T) - set(en))
        if missing or extra:
            errors.append(f"{lang}: missing {missing}, extra {extra}")
            continue
        out = LOCALE / lang
        out.mkdir(exist_ok=True)
        for name, value in T.items():
            lines = lines_of(value)
            want = fields(en[name].splitlines())
            if fields(lines) != want:
                errors.append(f"{lang}/{name}: fields {sorted(fields(lines))}, English has {sorted(want)}")
            (out / name).write_text("\n".join(lines) + "\n", encoding="utf-8")
        skill = json.loads((LOCALE / "en-US" / "skill.json").read_text(encoding="utf-8"))
        skill.update(mod.SKILL)
        (out / "skill.json").write_text(json.dumps(skill, ensure_ascii=False, indent=1), encoding="utf-8")
        panel = core_panel(lang)
        panel.update(mod.PANEL)
        (out / "controlpanel.json").write_text(json.dumps(panel, ensure_ascii=False, indent=1), encoding="utf-8")
    if errors:
        sys.exit("\n".join(errors))
    subprocess.run([sys.executable, str(ROOT / "tools" / "review.py")], check=True)
    print(f"{len(LANGS)} languages written")


if __name__ == "__main__":
    main()
