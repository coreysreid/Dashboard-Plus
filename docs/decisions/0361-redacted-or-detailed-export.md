# 0361. Export my records: a redacted or a detailed download, chosen by pressing a button

- **Status:** Accepted
- **Date:** 2026-12-23
- **Decided by:** User 1 (18 December 2026, see 0360); Claude (the shape and the words, delegated)
- **Builds on:** 0078, 0120, 0141, 0307, 0360

## In plain words
Export my records now has two download buttons: **Download redacted records** (private details left out, the
suggested and first one) and **Download detailed records** (private columns included). The page says what is good
and not so good about each. The detailed button asks once more before it downloads.

## What User 1 said
**Decision (User 1), 18 December 2026:** the redacted or detailed choice, see 0360.

## What we chose
- `export.build(..., include_private=False)`. Redacted is exactly the old export. Detailed adds each non-private
  table's private columns (never a retired column, never a table that is private history, 0120).
- The page's two buttons submit `version`; anything but `detailed` is redacted, so an old form or a bare POST stays
  redacted. Detailed without `confirm=yes` shows a question page (it carries the two tick boxes) and sends no file.
- Health lists keep their own tick (0307). Detailed does not turn it on; private history still never leaves (0120).
- Text is still guarded against formulas and card-like numbers; a card number cannot be saved in the first place.
- `manifest.json` says `detailed`, the README says which export it is, and history records `detailed` beside the
  health answer (names and yes/no only, never a value).

## Why / alternatives
Same reasons as 0360. A tick box was rejected for the same reason as there: a pressed button is the choice.

## What this costs us (the downsides)
- A detailed file can be emailed by mistake; the page and README say to keep it private.
- A person's own Notes (free text) come with it.

## How hard it is to undo
Easy: remove the second button; redacted is the old behaviour.

## We should revisit this if
- Anyone wants private columns of health lists in the same download without a second tick.
