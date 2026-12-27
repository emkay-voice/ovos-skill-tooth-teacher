
# <img src='https://raw.githubusercontent.com/emkay-voice/ovos-skill-tooth-teacher/main/icon.png' card_color='#1E2735' width='50' height='50' style='vertical-align:bottom'/> Tooth teacher

> ⚠ **Not reviewed yet** – none of the texts have been read through by a
> dentist or dental hygienist, and twelve of the fourteen languages are
> machine translated. It is released all the same, marked as not reviewed
> here, in the control panel and in the Emkay store: read
> [the guide](https://github.com/emkay-voice/ovos-skill-tooth-teacher/blob/main/docs/guide/README.md)
> first, and try it together. The person brushing never hears this warning –
> it is for the grown-ups. See [Review](#review) and [Languages](#languages).

Brushing together, and why. Two parts, from the plan in the Emkay project:

1. **The brushing buddy** – two minutes of brushing, morning and evening. The
   [jam band](https://github.com/emkay-voice/ovos-skill-jamband) plays along
   when it is installed, a clock counts down, and a drawing of the mouth lights
   up where to brush now: top left, top right, bottom right, bottom left – and
   in each, the outside, the inside and the chewing tops. It can be a step in
   [Day Plan](https://github.com/emkay-voice/ovos-skill-day-plan)'s morning and
   bedtime routines.
2. **The teacher** – three levels, from the learner's grade, as calm talks
   with *true or false?*: about 3–7 (your teeth, the bacteria and the sugar,
   how you brush), about 8–12 (inside a tooth, fluoride, sugar and acid, gums
   and floss) and 13 and up (gum disease, energy and sports drinks, going to
   the dentist); and
   **"How much sugar?"** – guess how many sugar cubes are in a glass of juice
   or a can of cola, and watch them drop onto the screen.

Made for [Emkay](https://github.com/emkay-voice/emkay), works on any
[OpenVoiceOS](https://openvoiceos.org). Built on
[ovos-teacher-core](https://github.com/emkay-voice/ovos-teacher-core), the
shared library behind Emkay's teachers.

<img src="https://raw.githubusercontent.com/emkay-voice/ovos-skill-tooth-teacher/main/docs/guide/screens/brushing.png" alt="The brushing buddy: an open mouth with the top right teeth glowing green, a clock at 1:10, and a small tooth with its inner side lit" width="640">

[![Build](https://github.com/emkay-voice/ovos-skill-tooth-teacher/actions/workflows/publish.yml/badge.svg)](https://github.com/emkay-voice/ovos-skill-tooth-teacher/actions/workflows/publish.yml)

## Examples

- "Let's brush our teeth", "start the brushing buddy" – "Lad os børste tænder", "start børstemakkeren"
- "How many times have I brushed my teeth?"
- "Teach me about teeth" – the first topic not talked about yet
- "Tell me about bacteria and sugar", "teach me about brushing your teeth"
- "How much sugar is in a can of cola?", "which has more sugar, juice or milk?"
- "Let's play how much sugar" – "Hvor meget sukker?"
- "How long should you brush your teeth?", "what is fluoride?", "when do you get adult teeth?"
- "I have a toothache" – a kind pointer to a grown-up and the dentist, never a diagnosis
- "Show me all the examples from the tooth teacher"
- "It's Sofie's turn"

## The brushing buddy

Two minutes, the same way every time so it becomes a habit: four parts of
30 seconds, and in each the outside first (towards the cheek), then the
inside (towards the tongue), then the tops you chew with. The mouth is drawn
as a mirror shows it, so top left is top left on the screen too. "Halfway!"
comes at one minute; at the end the whole mouth sparkles, and the teacher
says to spit the toothpaste out but not rinse – with its source under it.

With the jam band installed, it plays a lively style (funk, disco, reggae,
pop or rock) quietly under the brushing and ends on a last chord; without it,
the buddy counts on its own. "Music while brushing" is on or off in the
control panel.

Afterwards: "You have brushed 5 times in the last seven days" – out of 14.
That is motivation, not surveillance: all that is kept is that a morning or
an evening was brushed, for whoever is learning (or the house), for 14 days.

**For other skills:** `ovos.tooth_teacher.brush.start {"source": "day_plan"}`
starts it, `.stop` stops it and `.status` answers `{"brushing"}`. It says
`ovos.tooth_teacher.brush.started {"source"}` and
`ovos.tooth_teacher.brush.ended {"source", "completed"}`. Day Plan uses them
for a step that says "brush teeth".

## How a talk goes

| Topic | What it says |
|---|---|
| Your teeth | Twenty milk teeth from about half a year; from six to twelve they change to adult teeth; milk teeth matter |
| Bacteria and sugar | Bacteria on the teeth eat sugar and make acid, the acid makes holes; *how often* matters – sweet things at once, not all day |
| Brushing your teeth | Twice a day for about two minutes with fluoride toothpaste; how much toothpaste; spit, don't rinse; a grown-up helps |

A few calm sentences, each with its source written under it on the screen,
then three *true or false?* statements: the teacher says kindly what is so,
whatever was chosen. Only which topics were talked about is kept.

## How much sugar?

A drink or a food is named – a can of cola, a glass of apple juice, a
yoghurt with fruit – and you guess how many sugar cubes it has. Then the
cubes drop onto the screen one by one, and the teacher says how many it
really was (4 grams of sugar to a cube). "Which has more sugar?" compares two.

Asked straight out – "how much sugar is in a can of cola?" – the answer comes
with the cubes beside it on the screen and the food table under it, and then
"shall we play how much sugar?".

The numbers are **total sugars per 100 g** from the country's food
composition database, multiplied by a portion we have chosen (a glass is 200
ml, a can 330 ml). They come from a separate data package with its own
licence – never from this skill's Apache code:

| Country | Package | Source | Licence |
|---|---|---|---|
| Denmark | [ovos-teacher-data-food-dk](https://github.com/emkay-voice/ovos-teacher-data-food-dk) | Frida – The Danish Food Composition Database 6.1, DTU Fødevareinstituttet | CC BY 4.0 |
| Sweden, Norway, France, UK | the Cooking Teacher's `ovos-teacher-data-food-*` | Livsmedelsverket, Matvaretabellen, Ciqual, McCance and Widdowson's | see each package |

The source is said and shown with every answer. Open Food Facts (branded
products) is not used: its database is ODbL, which would make every package
built from it share-alike.

## Advice for your country

Brushing advice differs a little between countries – how much toothpaste,
and until what age a grown-up helps. Every line that gives advice has a
version for each country whose advice we have read, chosen from the location
in `mycroft.conf` (never from the language):

- **Denmark** – sundhed.dk, Lægehåndbogen, the Danish dental schools' clinical
  guideline on fluoride (October 2025) and the municipal dental service
- **The United Kingdom** – NHS
- **Sweden** – 1177 (brushing children's teeth, keeping your teeth clean, dental care costs)
- **Norway** – helsenorge.no, the Norwegian Directorate of Health's guideline for children's dental
  care, NHI.no and Oslo kommune

Anywhere else – or OpenVoiceOS' default location, Lawrence in Kansas, which
nobody chose – the teacher says only what all the sources agree on, and that
the dentist can tell the rest. Every source and the day it was checked is in
[sources.json](https://github.com/emkay-voice/ovos-skill-tooth-teacher/blob/main/sources.json);
a test checks every piece of advice has one.

## Toothache and injuries

"I have a toothache", "I knocked a tooth out": the teacher never guesses what
it is. It says to tell a grown-up and call the dentist (in Denmark: the
dentist or the municipal dental service) – straight away for a tooth knocked
out.

## Safe and calm

Like every Emkay teacher it has teacher-core's safety layer, which can't be
turned off: if someone tells something serious, the teacher answers calmly,
points to a grown-up they feel safe with and the helpline, and keeps nothing
about it ([safety.md](https://github.com/emkay-voice/ovos-teacher-core/blob/main/docs/safety.md)).
Calm mode and "I need a break" work as in every teacher
([calm.md](https://github.com/emkay-voice/ovos-teacher-core/blob/main/docs/calm.md)).

## Settings

On the control panel's **Tooth Teacher** page (in the Learning row): the
profiles and what they have talked about, "Music while brushing", and
teacher-core's shared settings – write on the screen, answer questions,
thinking time.

## Without the control panel

The settings are in `~/.config/mycroft/skills/ovos-skill-tooth-teacher.emkay-voice/settings.json`:

| Setting | Default | What it does |
|---|---|---|
| `music` | `"auto"` | Music from the [jam band](https://github.com/emkay-voice/ovos-skill-jamband) while brushing, if it is installed: `"auto"` or `"off"` |
| `practice_count` | `6` | Questions or problems per lesson, 3–20 |
| `explain` | `"normal"` | `"normal"`: a level the learner already knows starts with one done together. `"short"`: straight to practice |
| `answer_seconds` | `60` | How long the teacher waits for an answer before asking again, 20–300 seconds |
| `answer_questions` | `true` | Answer questions about the subject when they're asked of the assistant, before Wikipedia and others, and offer to show more |
| `show_board` | `true` | Write on the screen while the teacher talks |
| `demo_pause` | `2` | "Show me all the examples": the pause between them, in seconds |
| `learners_file` | not set | Another file for the learners and their progress than the one all the teachers share |

For example, no music while brushing:

```json
{
  "music": "off"
}
```

OpenVoiceOS makes the file the first time the skill runs: add your line inside its `{ }` and keep
the rest. Changes work from the next lesson; restart OpenVoiceOS after changing `learners_file`.

## For parents

[A guide for parents](https://github.com/emkay-voice/ovos-skill-tooth-teacher/blob/main/docs/guide/README.md)
– the brushing buddy step by step with its screens, every topic with its
statements and the teacher's answers, the sources, the sugar numbers and
where they come from – also as a
[PDF](https://github.com/emkay-voice/ovos-skill-tooth-teacher/blob/main/docs/guide/emkay-tooth-teacher-guide.pdf).
It is made from the teacher itself by `tools/make_guide.py`. Like the texts,
it isn't reviewed yet.

`python tools/brush_preview.py --lang da-DK --country dk` writes an HTML page
that plays the brushing buddy's two minutes – the screens and what is said –
without a device.

## Review

Every text is in [review.json](https://github.com/emkay-voice/ovos-skill-tooth-teacher/blob/main/review.json),
marked as not reviewed. A text counts as reviewed when it has a reviewer – a
dentist or dental hygienist – and a date. None are yet. The teacher is released
all the same, like the other teachers: the workflow's `reviewed` job counts the
texts not reviewed yet and writes it in the release, and the README, the guide,
the PyPI description, the control panel and the Emkay store say it isn't
reviewed by a dentist or dental hygienist. I'd like to ask a municipal dental service (kommunal
tandpleje) or the dental schools to read them through.

## Languages

All 14 of Emkay's languages: Danish, English, Catalan, German, Spanish,
Basque, French, Galician, Italian, Norwegian, Dutch, Portuguese (Brazil and
Portugal) and Swedish.

Danish and English are written by hand. The other twelve are **machine
translated from English and not reviewed**. They are kept in one file per
language in
[tools/translations/](https://github.com/emkay-voice/ovos-skill-tooth-teacher/blob/main/tools/translations/),
so a reviewer can read and correct a whole language in one place;
`python tools/translations.py` writes them to `locale/` and checks that every
language has every text with the same fields. Corrections can also come
through OVOS Localize later.

## Category
**Education**

## Tags
#education #teacher #family #teeth #toothbrushing #dental-health

## Questions and ideas

Ask, share an idea or show what you made in [Teachers](https://github.com/orgs/emkay-voice/discussions/categories/teachers) in Emkay's discussions – reading needs no account. Something that doesn't work goes in this repo's [issues](https://github.com/emkay-voice/ovos-skill-tooth-teacher/issues).

## License

Apache-2.0. Made by [emkay-voice](https://github.com/emkay-voice), maintained by Andreas Lorensen.

The food data in the data packages is not part of this code and keeps its own
licence and credits (see each package).
