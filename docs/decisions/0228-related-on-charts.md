# 0228. What the household said shows on its charts, and can be taken back there

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** DESIGN 10.1 (`explain`) and 10.2 (remember: a Yes "shown on the chart"), 0214 (notes on charts),
  0224 (Could they be related)

## In plain words
When the household answers **Yes, they may be related** about a note and a shift, the record's own chart now says
so, under that note: "You said this may be related to a change in food put out around 21/10/26." A link goes to When
it changed, and the note's mark on the drawing says the same to a screen reader. **Take back** beside it, for anyone
who changes their mind, keeps their answer as a No, so the note is never asked about with that shift again. **Undo**
the same day puts the Yes back; after that day the line simply goes.

## What we chose
1. **Under the note, in the household's words.** The line says what they said ("You said …") and nothing the program
   worked out, and the chart keeps "A note says what you wrote down, not why a reading changed."
2. **On every dots chart that lists the note**, which are the record's own charts (a pet's weights on its page, the
   Recorded weights page, My views), because notes are about a record, not one measure. The change named is the
   measure the household answered about, even when that is another chart's measure.
3. **Take back is kept as a No** marked as taken back, appended to the same answers list as 0224. No new table.
4. **Undo only for a take back, and only that day.** Undo removes the newest answer only when it is that take back.
5. **The press comes back to the same page**: only an address on this program, never another site, at the note.

## Why
DESIGN 10.2 says a Yes "creates an annotation shown on the chart". After 0224 a Yes was only visible on When it
changed, a page few households open twice; the record's own chart is where they look.

## What else we considered
- **Drawing the shift itself on the chart.** Clearer, but it would put the program's finding on a chart beside the
  household's notes; the line under the note keeps it as their word.
- **A `core__annotations` table.** Still not needed: nothing yet changes charts or averages because of a Yes.
- **Take back as a fresh question.** Asking again about something the household just withdrew would nag.

## Downsides
- One more short line per answered note under each chart that lists it.
- A taken-back answer cannot be put back after that day, except by a new shift and question.

## How hard to undo
Easy. Remove the lines in `_dot_chart.html`, `related_words` and the two routes; answers already kept stay valid
0224 answers.

## Revisit if
- A Yes should change averages or split a period (DESIGN 10.2's "treat the new period separately").
- Households want the shift drawn on the chart, or the answer on the record's timeline too.
