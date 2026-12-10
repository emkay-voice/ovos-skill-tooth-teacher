# Safety, review, privacy and languages

## Safe and calm

Like every Emkay teacher, the tooth teacher has teacher-core's safety layer,
which can't be turned off. If someone says something serious during a talk
or a game – that someone hurts them, that they're afraid at home – the
teacher stops, answers calmly, points to a grown-up they feel safe with and
the helpline, and keeps nothing about it
([safety.md](https://github.com/emkay-voice/ovos-teacher-core/blob/main/docs/safety.md)).
Calm mode, set per profile in the control panel, gives the same short words
each time, the plan first and more time to answer
([calm.md](https://github.com/emkay-voice/ovos-teacher-core/blob/main/docs/calm.md)).

Toothache and injuries are not something the teacher can judge, so it never
tries: it says to tell a grown-up and call the dentist – at once for a tooth
knocked out.

## Review

Every text is in `review.json`, marked as not reviewed. A text counts as
reviewed when it has a reviewer – a dentist or dental hygienist – and a
date. Until every text in every language is, only alphas go out (v0.1.0a1,
…): the release workflow refuses anything else, and the README, this guide,
the PyPI description, the control panel in all fourteen languages and the
Emkay store all say it isn't reviewed. The person brushing never hears the
warning.

If you are a dentist or dental hygienist and would read the texts through –
in Danish, English or any of the other languages – please open an issue on
[GitHub](https://github.com/emkay-voice/ovos-skill-tooth-teacher/issues).

## Privacy

Everything runs on the device; no network is needed. Kept on the device, and
nothing else:

- which topics a profile has talked about, and when;
- for the brushing buddy, the day and "morning" or "evening" of each brushing,
  for 14 days – per profile, or for the house when nobody has said whose turn it is.

Nothing a child answers is kept, nor how long or how well they brushed.

## Languages

All 14 of Emkay's languages: Danish, English, Catalan, German, Spanish,
Basque, French, Galician, Italian, Norwegian, Dutch, Portuguese (Brazil and
Portugal) and Swedish. Danish and English are written by hand; the other
twelve are machine translated from English and not reviewed. The advice
itself follows the country, not the language: a Swedish-speaking assistant
in Denmark gives the Danish advice, in Swedish.

The sugar numbers come from the food table of the country (or the nearest
one for the language) – Frida for Denmark, Livsmedelsverket for Sweden,
Matvaretabellen for Norway, Ciqual for France and CoFID for the UK – each a
data package with its own licence and credit.
