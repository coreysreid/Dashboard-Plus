# 0411. Sample records never answer a safety check, and go in one step

- **Status:** Accepted
- **Date:** 2026-12-30
- **Decided by:** User 1 (finding 11 of [the connector test](../plans/connector-test-recommendations.md): "Sample records never satisfy a safety prompt, and all sample data can be removed in one step"; a sample household or a mark on records, either would do); Claude for the choice of a mark and how it is done (delegated)
- **Builds on:** 0050 (deleting and bringing back), 0113 (answers that lean on a record), 0173 (suggestions)

## In plain words
Invented exits, alarms, contacts and first aid kits had switched off the warnings that the real ones were missing. Now a
record can be marked as a sample. A sample stays in its list to try things out with, but the program acts as if it were
not there whenever it matters.

## Decision
- **The mark** is the record's own `review_status`, set to `sample`. Charts, totals, Month by month, Money and Sync
  already read only confirmed records, so they leave samples out with no change.
- **Never counted:** details worth filling in, days of cover (people, pets and supplies), readiness questions, which
  drills fit, the way-out sketch and Set up my home. A real record's link to a sample counts as blank in the missing
  details check: a sample clinic is nobody to call. An answer that leaned on a sample is asked again.
- **Never printed** on a sheet, which says how many it left off.
- **Still shown, marked (sample):** in its list, on its page, and in the lines of Needs attention and Things to do.
- **A record about a sample is a sample:** one that needs it, or is deleted with it, such as a sample pet's weigh-in. It
  is so whenever it is added, and the mark comes off with it.
- **A sample never changes a real item's amount.** A Stock in or a batch follows its item and is not marked alone.
- **Only a person marks a record already here.** Settings, Sample records offers those with "sample", "demo" or "dummy"
  in their words, and everything each connection sent, by send. Nothing is ticked beforehand: a real record may say
  "sample" too, and hiding a real alarm would be the worse mistake.
- **A connection may say `sample: true`** for a whole send. Review says so, and what is accepted is marked. When a
  connection reads a sample, the record carries `sample: true`. A receipt is never a sample.
- **Removing them all** is one press after a page that says what goes, which real records only lose a link, and which
  samples stay because something real still needs them. A backup is made first, and one press puts them all back.

## What we did not choose
- **A separate sample household** needs a second data file and a way to move between them, and would not help with
  invented records already mixed in with real ones.

## What this costs us (the downsides)
- A sample does not show in charts and totals, so those cannot be tried out with samples. The example households
  (`tools/load_example.py`) are for that: a data folder of their own, with nothing marked.
- The mark stays on this computer. A record already synced must be marked on the other computer too; one marked before
  it was ever synced is never sent.
- An export for spreadsheets holds samples too, without the mark.

## How hard it is to undo
Easy: setting `review_status` back to `confirmed` makes them ordinary records.
