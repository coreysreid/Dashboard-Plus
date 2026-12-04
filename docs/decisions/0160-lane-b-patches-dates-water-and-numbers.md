# 0160. Lane B's four small patches: Stock days, water places, either phone number, Garden done days

- **Status:** Accepted
- **Date:** 2026-12-04
- **Decided by:** Claude (technical decision delegated by User 1)

## In plain words
Four small fixes Lane B proposed were checked against today's code. All four are in, three of them adapted.
A Stock out can no longer be taken from stock that only arrived later. Water counted in days of water but with
no place saved is now named on the Readiness question and drill, so the household can add its place. Either
saved phone number now counts for Who to call, a pet's vet and a vehicle's roadside contact, and both print.
A Garden job ticked Done now needs its Done on day. Older undated done jobs stay as they are.

## What we chose

| Patch (workbench/next_patches/) | Result | Why |
|---|---|---|
| stock_chronology/ | **Adapted** | The bug is real: a September use could be taken from a batch bought in October, because the earliest use-by date came first. The guard is kept, but four parts changed. (1) Lane B refused any use dated before the day an opening amount was typed. That blocks ordinary catch-up ("I have 3 kg today, I used 1 kg last week") and broke all three example households. A typed amount has no day of its own, so it now counts for any day. Only a batch whose stock all came from a Stock in dated later is skipped or refused. (2) Lane B compared a UTC creation time with the household's local date. In the evening west of UTC, that would have refused a same-day use. Point (1) removes the comparison. (3) The core code named `stock__movements`, `happened_on`, Stock's migration 5 and `module:stock`. It now reads a declared `dated_by = "happened_on"` in Stock's `adjusts` rule; the loader checks that it names a date column. A batch with no "create" line in its history (carried over from before batches existed) uses the amount its first change remembers. (4) Lane B re-checked a saved Stock out on every edit. Some uses saved earlier, and some carried over by migration 0005, are dated before their batch's first Stock in. Editing their notes would have been refused. The check now runs only for a new Stock out or one whose day, batch or reason changes. Nothing already saved is rewritten. |
| water_consistency/ | **Adapted** | Sound, and it follows Stock's rule that a blank unit counts as litres. The place requirement stays, and no question or drill answers itself. Two changes: each link now names the batch ("Example water, 12 litres: add its place") instead of repeating "Open a water batch without a place". The note is plainer and has no apostrophe, so it reads the same escaped or not. The two prompt IDs are a named constant, `WATER_PLACE_PROMPTS`. |
| contact_paths/ | **Applied** | Checked: it only asks when both numbers on the linked People record are blank. It asks once per person, as `missing` already did, and links to Phone. The loader refuses mixed links, private columns and links into optional modules. Nothing is copied into Pets or Vehicles. Vehicles gains a new question: a roadside contact with no number. The cross-module check now also refuses a private column for a single `missing`; no shipped module uses one. |
| completion_dates/ | **Applied** | Checked: `required_when` on a yes/no column is a small extension. A choice controller behaves as before. The exception for older rows is narrow. A job saved before Done on existed (Done ticked, no day) can still be edited, and no day is made up. Unticking it and ticking it again needs a day. Clearing the day on a done job is refused, so the household gives a day or unticks Done. Mark done still fills in today, and its Undo still works (it unticks Done). The Smith example's finished job gets an invented Done on. A date `required_when` field now says "Please enter a date for this answer." (Lent out's Returned on included) instead of "Please choose one." |

Each of Lane B's acceptance checks is a test: `tests/test_stock_batches.py` (plus four new cases: catch-up after a
typed amount, an older use still editable, a later Stock in never proving an earlier "thrown away", and the
`dated_by` loader check), `tests/test_module_readiness.py`, `tests/test_module_readiness_drills.py`,
`tests/test_gaps.py`, `tests/test_module_people.py`, `tests/test_module_pets.py`, `tests/test_module_vehicles.py` and
`tests/test_module_garden.py`.

## Why we chose it
- Each fix stops something misleading without changing what is already saved: a use from stock not yet bought,
  water that seemed unrecorded, a number that seemed missing, a done job with no day.
- The adaptations keep existing records working, as required: catch-up entry, editing older uses and the
  example households.
- New behaviour is declared in tables.toml (`dated_by`, `missing_all`, `required_when` on a yes/no column), not
  hard-coded in the core.

## What else we considered
- **Lane B's stricter Stock rule (an opening amount proves stock only from the day it was typed):** more
  cautious, but it refuses ordinary catch-up entry and the example households. Declined.
- **Replaying dated movements into a real balance on a past day:** the honest full answer, but it needs a
  reviewed opening balance and handling of backdated corrections, Undo, restore and import. Still open.
- **A declarative "near miss" note on prompts instead of two named water prompts:** cleaner later. For now only
  water needs it.
- **Backfilling Done on from due dates or history:** refused. It would make up a day.

## What this costs us (the downsides)
- The Stock check is not a past balance. A batch with a typed amount counts for any day, so a use dated before
  the household really had it is still accepted. Editing or deleting an earlier Stock in does not re-check later
  uses already saved. A direct quantity correction on a batch is not dated evidence; Count this batch is.
- A household that imports or asks a helper to add done Garden jobs with no day now gets them refused, row by row.
- The Pets and Vehicles sheets have one or two more columns. They are narrower on A4 and Letter.
- The water note checks two prompt IDs by name. A new water question must be added to `WATER_PLACE_PROMPTS`.

## How hard it is to undo
Easy. Remove `dated_by` from Stock's `adjusts`, so the guard switches off. Change `missing_all` back to
`missing = "…phone"`. Take the blank unit out of the two water matches and the note out of the templates. Remove
`required_when` from Garden's `done_on`. No table or saved value changed, so nothing needs migrating.

## We should revisit this if
- A household is refused a Stock out it really made. The message says the batch's stock "all came in later";
  if they did have it, the Stock in day is wrong.
- Lane B or User 1 wants a dated stock history: then build replay with an opening balance and retire this guard.
- Households report the wider sheets are hard to read on paper.
