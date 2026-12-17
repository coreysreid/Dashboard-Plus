# 0218. Leave a note's days out of Analysis

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** DESIGN 10.1 (annotations with effect `exclude`) and 10.3 (guardrail 6: excluded days are honoured and
  listed), 0185 (an empty day counts as 0 only on the household's word), 0214 (notes on charts), 0215 (Compare two
  measures), 0217 (Days of the week)

## In plain words
A note on a pet's or vehicle's chart now has a tick box, **Leave these days out of Analysis**. When a week was unusual,
like a stay at the kennel or a long trip, the household writes the note and ticks the box. Compare two measures and
Days of the week then leave that pet's or vehicle's days inside the note out, never count them as 0, and say which
notes they left out. The note is still drawn on the charts as before, and the list under a chart says it is left out.

## What we chose
1. **A declared column, not a kind of note.** `chart_note` takes an optional `leave_out`, naming a yes/no column that
   starts as no. Pets and Vehicle running log declare one (migrations pets 0005 and vehicle_running 0004); older
   notes read as no. Only a person writes these notes (0214), so only a person leaves days out.
2. **Per record.** A note about one pet leaves out that pet's days for every measure kept for that pet, and nothing
   for another pet or a measure kept for no record (a routine).
3. **Left out means left out.** A day inside such a note is removed after the day's value is worked out, and is never
   filled with 0, even inside dates the household said every entry is in.
4. **Said where it matters.** Each page lists every note whose days it left out, with its dates and words, once even
   when it covers both measures. The list under a chart adds "left out of Compare two measures and Days of the week,
   as you asked" beside the note.
5. **Charts, Month by month and Food and weight are unchanged.** They show what was recorded; leaving days out is about
   the arithmetic that compares days.

## Why
DESIGN 10.3 makes excluded days a guardrail: without them, a week at the kennel (no feedings written down, a weight
taken on return) can make two measures look linked. User 1 asked for graphing that does more than a spreadsheet, and
this lets the household correct the arithmetic with what only it knows.

## What else we considered
- **A choice of effect (note, exclude, explain) on every note.** `explain` needs the question loop; a single tick box
  is plainer.
- **Leaving the days out of the charts too.** A chart should show what was written down; hiding readings would make it
  look like nothing happened.
- **A separate list of days to leave out.** The household already writes these notes; a second list would drift.

## Downsides
- One more box on the note's form, which some households will never need.
- A note about a pet can't leave out only one measure; a note is about the days.

## How hard to undo
Moderate. Two small migrations add a column; the code that skips days is a few lines and can be removed, leaving the
column unused.

## Revisit if
- The question loop is built and `explain` notes are wanted.
- Households want to leave days out of one measure only, or out of Month by month.
