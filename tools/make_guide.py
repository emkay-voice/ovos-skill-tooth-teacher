"""Write the parents' guide – docs/guide/ – from the teacher itself.

    python tools/make_guide.py            # the Markdown and the screens
    python tools/make_guide.py --pdf      # and the PDF (needs weasyprint and markdown)

The brushing buddy's two minutes, every topic with its statements and the
teacher's answer to each – in the Danish, the UK and the plain version – the
"How much sugar?" numbers from every food table installed, the questions it
answers and the source of every piece of advice are taken from the code,
sources.json and the English texts, so the guide says what the teacher
really does. The chapters told in words – the introduction, how to use it,
and safety, review, privacy and languages – are the hand-written files in
docs/guide/ (00-…, 01-…, 20-…); this script leaves those alone and writes
the rest. Like every text in the teacher, none of it is reviewed yet.

It needs the skill and ovos-teacher-core installed (pip install -e ".[test]"),
and ImageMagick (magick) for the screens.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from os.path import dirname, join

from ovos_utils.fakebus import FakeBus

from ovos_skill_tooth_teacher import ToothTeacherSkill, advice, buddy, mouth, sugar
from ovos_skill_tooth_teacher.engines import COUNTRY_QUESTIONS, COUNTRY_STEPS, LEVEL, STATEMENTS, TOPICS

ROOT = dirname(dirname(os.path.abspath(__file__)))
GUIDE = join(ROOT, "docs", "guide")
PICS = join(GUIDE, "screens")
LANG = "en-US"
COUNTRIES = {"dk": "Denmark", "gb": "the United Kingdom", "se": "Sweden", "no": "Norway", None: "anywhere else"}
TABLES = {"dk": "Denmark", "gb": "the United Kingdom", "se": "Sweden", "no": "Norway", "fr": "France"}

ToothTeacherSkill.lang = property(lambda self: LANG)
ToothTeacherSkill.__del__ = lambda self: None
SKILL = ToothTeacherSkill(bus=FakeBus(), skill_id="guide.tooth")
SKILL.settings["learners_file"] = join(tempfile.mkdtemp(), "learners.json")
R = SKILL._teacher().renderer
SOURCES = advice.Sources()


def line(key, data=None):
    try:
        return R.line(key, data or {})
    except KeyError:
        return None


def all_lines(key):
    """Every variant of a dialog (the teacher picks one each time)."""
    return R.variants(key) if R.has(key) else []


def write(path, text):
    os.makedirs(dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text.rstrip() + "\n")


def cite(key):
    """"[NHS – Children's teeth](url), checked 2026-12-10"."""
    out = []
    for c in SOURCES.cite(key):
        out.append(f"[{c['name']} – {c['title']}]({c['url']}), checked {c['checked']}")
    return "; ".join(out)


def picture(name, svg, alt):
    os.makedirs(PICS, exist_ok=True)
    src, png = join(PICS, name + ".svg"), join(PICS, name + ".png")
    with open(src, "w", encoding="utf-8") as f:
        f.write(svg)
    subprocess.run(["magick", "-density", "150", src, "-resize", "960x600", png], check=True)
    os.remove(src)
    return f"![{alt}](screens/{name}.png)"


# ---- the brushing buddy ---------------------------------------------------------------

def buddy_page():
    out = ["# The brushing buddy", "",
           "Two minutes, the same way every time: four parts of 30 seconds, and in each the outside "
           "first (towards the cheek), then the inside (towards the tongue), then the tops you chew with. "
           "The mouth is drawn as a mirror shows it, so top left is top left on the screen too. What is "
           "said below is one of the variants – the teacher varies the words a little each time.", "",
           "| Time | Part | Surface | What is said |", "|---|---|---|---|"]
    for s in buddy.plan():
        if s.first_of_part:
            said = all_lines("brush_part_" + s.part)[0]
            if s.part == buddy.PARTS[2]:
                said = all_lines("brush_halfway")[0] + " " + said
        else:
            said = all_lines("brush_" + s.surface)[0]
        out.append(f"| {buddy.clock(int(s.start))} | {line('part_' + s.part)} | {line('surface_' + s.surface)} "
                   f"| {said} |")
    out += ["", "## Before and after", "",
            f"> {all_lines('brush_ready')[0]}", ">", f"> {all_lines('brush_go')[0]}", "",
            "With the jam band installed, it plays a lively style quietly under the brushing and "
            "\"Three, two, one – brush!\" comes as its intro ends; without it, the buddy counts on its own.", "",
            "At the end:", "", f"> {all_lines('brush_done')[0]} {line('brush_spit_dk')}", "",
            "The advice to spit but not rinse is shown with its source: "
            + "; ".join(f"{cite('brush_spit_' + c)} ({COUNTRIES[c]})" for c in advice.COUNTRIES) + ".", "",
            f"> {line('brush_week', {'count': 5})}", "",
            "That is all that is kept: that a morning or an evening was brushed, for whoever is learning "
            "(or the house), for 14 days.", "", "## The screens", ""]
    pics = []
    pics.append(picture("ready", mouth.brush({"kind": "brush", "state": "ready", "clock": "2:00"},
                                             all_lines("brush_ready")[1]), "Ready: the mouth and a full clock"))
    for part, surface, left in (("upper_left", "outside", 115), ("upper_right", "inside", 80),
                                ("lower_right", "chewing", 37), ("lower_left", "outside", 25)):
        d = {"kind": "brush", "state": "brushing", "part": part, "surface": surface, "left": left,
             "clock": buddy.clock(left), "part_name": line("part_" + part), "surface_name": line("surface_" + surface)}
        pics.append(picture(f"brush_{part}", mouth.brush(d, all_lines("brush_" + surface)[0] if surface != "outside"
                                                         else all_lines("brush_part_" + part)[0]),
                            f"{line('part_' + part)}, {line('surface_' + surface).lower()}"))
    pics.append(picture("done", mouth.brush({"kind": "brush", "state": "done", "clock": "0:00",
                                             "done_name": line("brush_done_written"),
                                             "source_label": f"Source: {SOURCES.cite('brush_spit_gb')[0]['name']}"},
                                            line("brush_spit_gb")), "Done: the whole mouth sparkles"))
    out += [" ".join(pics[:2]), "", " ".join(pics[2:4]), "", " ".join(pics[4:]), "",
            "## In Day Plan", "",
            "In [Day Plan](https://github.com/emkay-voice/ovos-skill-day-plan), a step that says \"brush teeth\" "
            "(in the plan's language) starts the brushing buddy when the plan reaches it, and the plan goes on "
            "by itself when the two minutes are done. Turn it off with the setting \"Brushing buddy for brush "
            "teeth\" on Day Plan's control-panel page."]
    return "\n".join(out)


# ---- the topics ----------------------------------------------------------------------------

def numbered(prefix):
    keys, n = [], 1
    while R.has(f"{prefix}_{n}"):
        keys.append(f"{prefix}_{n}")
        n += 1
    return keys


def versions(key):
    """[(country label, text, sources)] – one row when every country says the same."""
    rows = []
    for c in (*advice.COUNTRIES, None):
        k = advice.key_for(key, c, R.has)
        rows.append((COUNTRIES[c], line(k), cite(k)))
    if len({r[1] for r in rows}) == 1 and rows[0][2] == rows[-1][2]:
        return [("everywhere", rows[0][1], rows[0][2])]
    return rows


def _statement(text):
    """'True or false: Enamel is …' -> 'Enamel is …'."""
    q = text.split(":", 1)[-1].strip()
    return q[:1].upper() + q[1:]


def topics_page():
    ages = {1: "about 3–7 years", 2: "about 8–12 years", 3: "13 and up"}
    out = ["# The topics", "",
           "Three levels. A learner's grade (set in the control panel) decides the level the teacher starts at; "
           "any topic can still be asked for by name.", "",
           "Each topic is a calm talk: a few sentences, each with its source written under it on the screen, "
           "then three *true or false?* statements. Whatever is chosen, the teacher says kindly what is so – "
           "nobody is wrong. Lines that give advice come in the version for the country the assistant stands in.", ""]
    level = None
    for eid in TOPICS:
        if LEVEL[eid] != level:
            level = LEVEL[eid]
            out += [f"## Level {level} ({ages[level]})", ""]
        out += [f"### {line('topic_' + eid).capitalize()}", ""]
        if eid == "inside_tooth":
            labels = {x: line("layer_" + x) for x in mouth.LAYERS}
            out += ["On the screen, the tooth is cut through, and the layer talked about lights up:", "",
                    picture("layers", mouth.layers({"kind": "layers", "lit": ["dentine", "pulp"], "labels": labels},
                                                   line("talk_inside_tooth_2"), line("topic_inside_tooth").capitalize()),
                            "A tooth cut through, the dentine and the pulp lit"), ""]
        out += ["| Where | What is said | Source |", "|---|---|---|"]
        for key in numbered("talk_" + eid):
            for where, text, src in versions(key):
                out.append(f"| {where} | {text} | {src} |")
        out += ["", "**True or false?**", "", "| Statement | Answer | The teacher's explanation |", "|---|---|---|"]
        for st, true in STATEMENTS[eid].items():
            if st in COUNTRY_QUESTIONS:
                q = "<br>".join(f"*{w}:* " + _statement(t) for w, t, _ in versions("q_" + st))
            else:
                q = _statement(line("q_" + st))
            if st in COUNTRY_STEPS:
                why = "<br>".join(f"*{w}:* {t}" for w, t, _ in versions("step_why_" + st))
            else:
                why = line("step_why_" + st)
            out.append(f"| {q} | {'true' if true else 'false'} | {why} |")
        for key in numbered("close_" + eid):
            out += ["", f"> {line(key)}"]
        out.append("")
    return "\n".join(out)


# ---- how much sugar --------------------------------------------------------------------------

def sugar_page():
    out = ["# How much sugar?", "",
           "Three guesses and one \"which has more?\". The numbers are **total sugars per 100 g** from the "
           "country's food composition table, multiplied by an everyday portion we chose (a glass is 200 ml, "
           "a can 330 ml, and a drink's 100 ml is taken as 100 g). One sugar cube is about "
           f"{int(sugar.CUBE)} g, and the cubes are rounded to whole ones. Whole fruit is left out on purpose: "
           "the game is about sweet drinks and snacks, not about eating less fruit.", "",
           "The tables are separate data packages with their own licences, never part of the teacher's code. "
           "The country's own table is used first, then the language's nearest. A food a table doesn't have "
           "is simply not asked about.", ""]
    head = ["Food", "Portion"]
    tables = []
    for c, name in TABLES.items():
        t = sugar.package(f"food-{c}")
        if t:
            tables.append((c, name, t))
            head.append(name)
    out += ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for food, (grams, _) in sugar.PORTIONS.items():
        row = [line("food_" + food), f"{grams} g"]
        for c, _, t in tables:
            per100 = t.get("foods", {}).get(food, {}).get("per_100g", {}).get("sugar")
            if per100 is None:
                row.append("–")
            else:
                g = per100 * grams / 100
                row.append(f"{g:.0f} g = {int(g / sugar.CUBE + 0.5)}")
        out.append("| " + " | ".join(row) + " |")
    out += ["", "Grams of sugar in the portion = sugar cubes. – : the table doesn't have it.", "",
            "## The tables", "", "| Country | Table | Licence | Credit |", "|---|---|---|---|"]
    for c, name, t in tables:
        out.append(f"| {name} | [{t.get('name')}]({t.get('url', '')}) | {t.get('license')} | {t.get('credit')} |")
    out += ["", "Open Food Facts (branded products) is not used: its database is under the ODbL, which would "
            "make every package built from it share-alike.", "", "## On the screen", "",
            picture("sugar", mouth.sugar({"kind": "sugar", "food": line("food_fizzy_drink"), "cubes": 8, "shown": 8,
                                          "grams_text": line("sugar_grams", {"grams": 32}),
                                          "guess_text": line("sugar_your_guess", {"guess": 6}),
                                          "source_label": "Source: Frida"}, "8"), "Eight sugar cubes on a plate")
            + " " + picture("sugar_compare", mouth.sugar(
                {"kind": "sugar", "food": line("food_fruit_yoghurt"), "cubes": 4, "shown": 4,
                 "grams_text": line("sugar_grams", {"grams": 15}), "other_food": line("food_ice_cream"),
                 "other_cubes": 5, "other_shown": 5, "other_grams_text": line("sugar_grams", {"grams": 19}),
                 "source_label": "Source: Frida"}, "", line("sugar_compare_title")), "Which has more sugar?")]
    return "\n".join(out)


# ---- questions -----------------------------------------------------------------------------------

def questions_page():
    out = ["# Questions it answers", "",
           "Asked of the whole assistant – OVOS' common query, beside Wikipedia – the teacher answers its "
           "own questions with a short answer and where it comes from, then offers to brush, play or talk "
           "more. Parents can switch this off (\"Answer questions\").", "",
           "| Asked like | Where | Answer | Source |", "|---|---|---|---|"]
    for voc, (key, _, _) in sorted(__import__("ovos_skill_tooth_teacher").QUESTIONS.items()):
        asked = "; ".join(f"\"{p}\"" for p in (SKILL.voc_list(voc, LANG) or [])[:2])
        for where, text, src in versions(key):
            out.append(f"| {asked} | {where} | {text} | {src} |")
    out += ["", "**How much sugar is in …?** – \"how much sugar is in a can of cola?\": the grams and cubes for "
            "the portion, from the country's food table, and its name.", "",
            "**Toothache and injuries** – \"I have a toothache\", \"I knocked a tooth out\":", ""]
    for where, text, src in versions("qa_toothache"):
        out.append(f"> *{where}:* {text}  ")
    out += ["", "Never a guess at what it is – a grown-up and the dentist."]
    return "\n".join(out)


def sources_page():
    out = ["# Sources", "", "Every piece of advice the teacher gives names its source and the day it was checked "
           "(`sources.json`). A test checks every advice line has one.", "",
           "| Source | Title | Checked |", "|---|---|---|"]
    for sid, s in SOURCES.sources.items():
        out.append(f"| {s['name']} | [{s['title']}]({s['url']}) | {s['checked']} |")
    return "\n".join(out)


def index():
    return "\n".join([
        "# Emkay's tooth teacher – a guide for parents", "",
        "> ⚠ **Not reviewed yet** – none of the texts in the teacher, and so in this guide, have been read "
        "through by a dentist or dental hygienist yet, and twelve of the fourteen languages are machine "
        "translated. Until they have been, the teacher is an alpha: try it together. See chapter 8.", "",
        "**[Download the whole guide as a PDF](emkay-tooth-teacher-guide.pdf)** – or read it here:", "",
        "1. [Introduction](00-introduction.md)", "2. [How to use it](01-how-to-use-it.md)",
        "3. [The brushing buddy](10-brushing-buddy.md)", "4. [The topics](11-topics.md)",
        "5. [How much sugar?](12-sugar.md)", "6. [Questions it answers](13-questions.md)",
        "7. [Sources](14-sources.md)", "8. [Safety, review, privacy and languages](20-safety-review-privacy-languages.md)",
        "", "Most of this guide is made from the teacher itself by "
        "[`tools/make_guide.py`](../../tools/make_guide.py), so it says what the teacher really does. "
        "The chapters told in words are the hand-written files here."])


CSS = """
@page { size: A4; margin: 18mm 16mm 20mm 16mm; }
body { font-family: "Noto Sans", "DejaVu Sans", Arial, sans-serif; font-size: 10pt; line-height: 1.5; color: #1b2430; }
h1 { font-size: 22pt; color: #0b5c8f; page-break-before: always; margin-top: 0; }
h1:first-of-type { page-break-before: avoid; }
h2 { font-size: 14pt; color: #0b5c8f; margin-top: 16pt; page-break-after: avoid; }
table { border-collapse: collapse; width: 100%; font-size: 8pt; margin: 6pt 0 12pt; }
th, td { border: 1px solid #d5dbe3; padding: 3pt 5pt; vertical-align: top; text-align: left; word-break: break-word; }
th { background: #eef3f8; }
blockquote { margin: 4pt 0; padding: 1pt 10pt; border-left: 3px solid #22a7f0; background: #f5f9fc; }
blockquote p { margin: 1pt 0; }
img { width: 48%; margin: 2pt 0.5%; border-radius: 6px; }
blockquote, tr, img { page-break-inside: avoid; }
"""


def build_pdf():
    import markdown
    from weasyprint import HTML
    files = [join(GUIDE, f) for f in sorted(os.listdir(GUIDE)) if re.match(r"\d\d-.*\.md$", f)]
    text = "\n\n".join(open(f, encoding="utf-8").read() for f in files)
    html = markdown.markdown(text, extensions=["tables"])
    out = join(GUIDE, "emkay-tooth-teacher-guide.pdf")
    HTML(string=f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{html}</body></html>",
         base_url=GUIDE).write_pdf(out)
    print("wrote", out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pdf", action="store_true", help="also write the PDF")
    args = ap.parse_args()
    keep = {"brushing.png", "sugar.png"}           # the README's pictures
    if os.path.isdir(PICS):
        for f in os.listdir(PICS):
            if f not in keep:
                os.remove(join(PICS, f))
    write(join(GUIDE, "10-brushing-buddy.md"), buddy_page())
    write(join(GUIDE, "11-topics.md"), topics_page())
    write(join(GUIDE, "12-sugar.md"), sugar_page())
    write(join(GUIDE, "13-questions.md"), questions_page())
    write(join(GUIDE, "14-sources.md"), sources_page())
    write(join(GUIDE, "README.md"), index())
    print("wrote", GUIDE)
    if args.pdf:
        build_pdf()
    SKILL.shutdown()
