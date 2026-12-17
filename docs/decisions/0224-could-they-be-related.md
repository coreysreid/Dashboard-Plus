# 0224. Could they be related: asking about a note near a shift, and keeping the answer

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** DESIGN 10.1 (`explain`) and 10.2 (the loop: ask, remember, "That doesn't make sense"), 0214 (notes on
  charts), 0219 (When it changed), 0221 (Noticed in your records)

## In plain words
Noticed in your records used to skip a shift when the household had written a note within a week of it. Now it asks
instead: "Your note on 19/10/26 says “Smaller bowl”. Could they be related?", with **Yes, they may be related**,
**No**, **Not sure** and **That doesn't make sense**. The answer is kept on this computer. A Yes shows beside the
note on When it changed and stops the questions about that shift; No moves on to the next note near it, if any; Not
sure may come back once, a month later; That doesn't make sense stops asking about notes in that list with that
measure, for good. Undo takes an answer back straight after.

## What we chose
1. **Only notes about the same record, within a week.** The plausibility gate in DESIGN 10.2 starts with "the same
   subject": a pet's note is asked about with that pet's measures only. A week matches When it changed.
2. **One question at a time.** The note nearest the shift first; a shift with a Yes, or with every note answered,
   leaves the page.
3. **Answers in settings.** A short list of shift, note, answer and day, and a list of muted measure-and-notes pairs.
   No new table: nothing else reads them yet, and both go with Export my records like any setting.
4. **A Yes is the household's word, shown as theirs.** When it changed says "(you said they may be related)" beside
   the note. It is not drawn on charts and does not change any average yet.
5. **Only the question on the page now can be answered**, and Undo removes the newest answer for that note and shift,
   and the mute it set.

## Why
DESIGN 10.2's loop is detect, gather, ask, remember. Noticed did the first three for shifts with no note; a shift
with a note near it is exactly the one worth asking about, and remembering the answer means it is never asked twice.

## What else we considered
- **A new `core__annotations` table with effect `explain`.** Right once answers change charts or averages; for now a
  setting is enough and easy to move later.
- **Asking on When it changed as well.** One place to answer keeps it calm; When it changed shows the answer.
- **A 14-day window.** DESIGN suggests about ±14 days; a week keeps the same window across the Analysis pages.
- **Muting per note kind or topic.** Modules don't declare topics yet; a measure and a notes list is the finest pair
  available.

## Downsides
- A Yes does not yet let the household treat the days after the shift separately, as DESIGN 10.2 suggests.
- Shifts are keyed by their day: if more records move the shift by a day, the question can be asked again.
- Mutes are kept per measure and list, so a household with one notes list per pet can only mute it whole.

## How hard to undo
Easy. Two settings and a few functions in `web/chart_noticed.py`; removing them restores decision 0221's behaviour.

## Revisit if
- Answers should change charts or averages (`explain` annotations, a period treated separately).
- Modules declare topics (DESIGN 10.2), or households report being asked about the same shift twice.
