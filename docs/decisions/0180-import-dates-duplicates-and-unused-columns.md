# 0180. Import asks about unclear date order and names the columns it left out

- **Status:** Accepted
- **Date:** 2026-12-10
- **Decided by:** Claude (technical decision delegated by User 1)
- **Refines:** decision 0094 (the one-tick date check becomes a question about the whole column); acts on
  `workbench/drafts/csv_import/NOTES.md` and the three-household report `workbench/reports/2026-11-20-restore-export-import-ux.md`

## In plain words
When you bring in a spreadsheet, the check page now does three things more plainly. If a row's name is already in
the list it says "Already in your list: Rice — adding this makes a second one", and you choose; nothing is merged or
quietly dropped. If a date such as 03/04/2026 could be day first or month first, Dashboard Plus no longer guesses:
it reads the order from the other dates in the column when it can (a 20/05/27 can only be day first) and says so,
and otherwise asks once, "Are these day first or month first?", before anything can go to Review. Columns it did not
use are listed ("Not brought in: Colour, Barcode"). The import only adds new records, and the page says so.

## What we chose
- **Duplicate wording.** The existing same-name check (decision 0094: unticked "Add anyway" rows are not sent, and
  the count says how many were left out) now reads "Already in your list: Rice — adding this makes a second one."
  Review's matching warning reads "Already in your list: Rice — accepting this makes a second one." (plus the Stock
  in and Count this batch pointer for Stock items). Case and spacing are ignored; places under different parents are
  still different.
- **Date order per column.** For each matched date column, `csv_import.date_orders` collects the short dates
  (`dates.order_hint`). A day over 12 shows day first; a month over 12 shows month first. If only one order appears,
  it is used for the whole column for any household, and the page says "Use by is read day first, because
  "20/05/27" can only be written that way." If every short date could be either (or the column shows both orders),
  the page shows one question with two unticked choices and Send stays off until one is chosen. The answer is read
  back from the form on each check and Send, and is not stored. ISO dates (2027-05-20) and dates like 5/5/27 raise no
  question. The household's date habit still applies to forms; it no longer decides an import column.
- **Not brought in.** Every column not matched to a field is listed by heading, up to 12 (then "and N more"). A
  heading that names a forbidden detail (decision 0141's list: password, PIN, codes, card, bank or ID numbers, scans)
  or a private field of the list is never copied: it is counted as "a column that looks like a private detail". The
  column's heading and first-rows values are also left out of the file preview. This sits beside the existing line
  that says how many rows lose a value when a field-named column is skipped (0094).
- **Add-only.** The check page says "This import only adds new records. It never changes or removes what you already
  have."

## Why we chose it
- A day-first household silently read a month-first file as the wrong date in the three-household run; the other
  dates in the same column are the best evidence of how the file was written.
- A question once per column is far less than one per row, and it comes before Review so no wrong date is staged.
- Naming left-out columns lets the person fix the file while that is cheap; naming forbidden ones generically keeps
  the 0141, 0159 and 0167 refusals intact.

## What else we considered
- **Keeping the one tick for all dates.** Easy to tick without reading, and it never asked which order.
- **Using the household's order when nothing contradicts it.** That is the guess we are removing.
- **Merging duplicates or fixing values on Review.** Import stays add-only (decision 0080).

## What this costs us (the downsides)
- An all-ambiguous column needs one extra press of Check again after choosing.
- A column written both ways asks the question too; rows in the other order are then listed as needing fixing.
- Two rows with the same name inside one file are still not flagged against each other.
- The forbidden-heading test is a pattern on words, so an oddly named private column can still be listed by name.
- Hiding a private column's preview values means the person cannot see them while matching.

## How hard it is to undo
Easy. Nothing is stored; the question, the lists and the wording are computed on the check page and Review.

## We should revisit this if
- People skip the date question by always picking the first choice, or want the answer remembered per file source.
- The not-brought-in list gets long on real files (then fold it).
