# 0214. Notes on charts: a household's own dated notes drawn on a record's charts

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** DESIGN 10.1 (annotations), 0109 (charts drawn on the server with an equal table), 0119 (a fitted
  scale and an optional line), 0126 (one timeline), 0171 (Do you know why?: an answer kept as a dated note), 0111 and
  0197 (vehicle running log)

## In plain words
A pet's weight chart and a vehicle's odometer chart can now carry the household's own notes, such as "Started the new
dry food" on one day or "Stayed at the kennel" across a week. Each note is drawn as a numbered dashed line, or a light
band across its days, and listed under the chart with its number, its dates and its words. **Add a note to this
chart** opens a short form with the pet or vehicle filled in. A note says what someone wrote down; nothing in the
program says a note explains a reading.

## What we chose
1. **The first stage of DESIGN 10.1, effect `note` only.** An annotation there may later say `exclude` (leave these
   days out of averages) or `explain` (a known reason). Both change what Analysis counts, and Analysis is not built,
   so only display notes ship now.
2. **Notes are module records, not a core table.** A module declares a table with
   `chart_note = { per = "pet", from = "from_day", to = "to_day", note = "note" }`. The loader checks: `per` is a
   required link (the record the notes are about), `from` a required date, `to` an optional date that is not
   required (the last day of a range), `note` a required text column that is not private, the table is not private,
   and it says `suggestions = false`, because a note is written only by a person (DESIGN 10.1). Because they are
   ordinary records they get the generic form and list, history, delete and Restore, the export, sync stage 1 and the
   sharing choices without new code.
3. **Two tables to start:** Pets (`pets.chart_notes`, migration `pets/0004`) and Vehicle running log
   (`vehicle_running.chart_notes`, migration `vehicle_running/0003`), each with a timeline line on the record's page
   for Pets. The Smith example household has two pet notes.
4. **Drawn on every dots chart of that record** (`core/chart_notes.py`, `web/chart_pages.py`, `web/charts.py`): any
   accepted, undeleted note whose days touch the chart's dates. A note on one day is a dashed line; a note across
   several days is a light band. Each has a small numbered circle along the top, moved down a row when two would
   touch. The number links to the note in the list under the chart, and every note in the list opens its record. The
   date axis widens to include a note just outside the readings, so a note is never cut off. The marks sit in their
   own group, under the dots, and are hidden from nothing: each has its own label for a screen reader ("Note 1,
   23/08/26: Started the new dry food"), and the chart's description says how many notes it shows.
5. **One fixed sentence** under every list of notes: "A note says what you wrote down, not why a reading changed."

## Why we chose it
- The household asked for charts that do more than a spreadsheet. Seeing "new food" on the day the weight line turns
  is the simplest step from a table of numbers to something a person can think with, and it needs no statistics.
- Module records reuse everything already tested (history, Undo, export, sharing) instead of a second, special kind of
  record.
- Notes only, no `exclude` or `explain`, keeps every number on the page exactly what was recorded.

## What else we considered
- **One core annotations table for every record.** More general, but it would need its own history, export, sharing
  and sync rules, and a module could not choose whether its records take notes. Possible later if many modules want
  notes.
- **Reusing each list's own `notes` column.** Those notes belong to one reading, not to a day or a range, and some are
  private.
- **Notes on bars charts too.** Bars are per day, week or month; drawing a one-day note on a weekly bar needs its own
  wording. Left for a later stage.

## What this costs us (the downsides)
- Each module that wants notes adds its own small table and migration; a household with notes on a pet and the same
  words on a vehicle keeps them in two lists.
- Bars charts, calendars and My views' tables don't show notes yet; My views shows them only where it shows a dots
  chart.
- Many notes close together make a busy chart; the list under it stays the full record.

## How hard it is to undo
Easy. Remove the two `chart_note` declarations and the drawing; the tables stay as ordinary lists (a later migration
could drop them). Nothing else reads them.

## We should revisit this if
- Households write notes that should change what is counted: build `exclude` and `explain` with Analysis.
- More than three or four modules declare a notes table: consider one core table.
