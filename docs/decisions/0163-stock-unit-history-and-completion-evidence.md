# 0163. Stock keeps each amount's unit; completion dates and reminders agree

- **Status:** Accepted
- **Date:** 2026-12-04
- **Decided by:** Claude (technical decision delegated by User 1)

## In plain words
Changing a Stock item's unit, say from kg to packs, no longer quietly turns "2 kg" into "2 packs". Once the item
has stock recorded, the household uses **Change unit**: either "1 kg is 4 packs" (every batch and Keep at least is
converted), or "count again" (they type what each batch holds now, in packs). A preview shows every number before
anything is saved, and one press undoes it. Each batch and each stock in or out keeps the unit it was saved in, so
"used 1 kg" stays 1 kg. For completion dates, a First aid kit and a pet treatment now have a one-save action (Record
a check, Record it given) that records the event and asks for the next date together, with Undo. In Home care and
Routines, a Last done typed by hand is kept, and shows calmly as "not confirmed" when no Work done or Done entry is
recorded on that day.

## What we chose

**Stock unit history** (review `stock.md`, finding 1; Lane B's `stock_unit_history.patch`, adapted).

- Stock declares `[tables.items.unit_change]` with `unit = "unit"`, `scales = ["minimum"]` and
  `kept_on = ["lots", "movements"]`. The loader checks each named table has one link to items and a text column
  `unit`. Batches and Stock in and out gain that column (migration 0010); saved rows take their item's unit as it is
  now. It is filled in by the program on every new row, never typed, and can't be edited.
- Typing over an item's unit is refused once any batch or stock in or out exists, deleted ones included (Lane B's
  rule), with words pointing to Change unit. An item with no stock yet can still be corrected freely.
- **Change unit** (`core/unit_change.py`, `web/unit_change_page.py`): new unit, then Convert (one factor, > 0, at
  most 6 decimals; 1 fixes a spelling) or Count again (a count per batch that holds some, and Keep at least asked
  again, blank for none). The preview lists each batch before and after, the total, Keep at least, and how many
  earlier entries keep their unit. Save is one operation with a one-use number and the revision the preview saw, so
  a double click saves once and a change made meanwhile saves nothing. History says "You changed the unit from kg to
  packs: converted, 1 kg = 4 packs (1.5 kg became 6 packs)". Undo puts the unit, each batch's amount and Keep at
  least back, and is refused once the item, a batch or a stock in or out changed since.
- An entry saved in the old unit can no longer change amounts: editing its amount, batch or reason, deleting it or
  restoring it is refused ("was saved in kg, before the item's unit changed to packs"); its notes can still change.
  A batch deleted before the change can't be restored into the new unit. Deleting and restoring the whole item works.
- The export carries the new Unit column on batches and stock in and out, so each amount reads in its own unit.

**Completion evidence and reminders** (Priority 6 remainder; Garden was done in 0160).

| Module | Choice | Why, following the report |
|---|---|---|
| Home care (`home_care.md` 1) | **Keep the direct date, mark it.** Last done stays editable for older knowledge. When no Work done entry is dated that day, the job's page says "Not confirmed: no Work done entry on this day." and its list says "(not confirmed)". A later Work done entry is named too. Help says to use Mark done for new work. | The report asks to keep an "older date, no detailed log" path and label it as unverified, not to invent a Work done entry. |
| Routines (`routines.md`, minor) | **Keep the direct date, mark it**, the same way; only a Done entry backs it, never a skip. Help says a typed date adds no Done entry or chart bar. | The report suggests explaining the field rather than locking it. |
| Medical (`medical.md` 1) | **Route through an action.** New **Record a check** on a kit adds a Kit checks entry, sets Last checked, asks for Check again by (a date or no date yet) and keeps that date on the entry too (`also_into`), in one save with Undo. A check added straight into Kit checks changes no kit dates, as its help now says; a typed Last checked with no check that day shows as not confirmed. | The report asks for "a clear, atomic update of the kit's last_checked and next_check, with Undo". |
| Pets (`pets.md` 1) | **Route through an action.** New **Record it given** on a treatment adds a Treatments given entry and asks for Give again by: a date, the household's own Every (days) offered as a choice (`repeat.every = "days"`), or no date yet. Nothing is worked out as advice; the intro says to follow the label or the vet. An entry added straight into Treatments given changes no dates. | The report asks for "an explicit next-date decision with Undo; never silently calculate medical advice". |

The "not confirmed" words are generic: `core/evidence.py` reads every action that declares
`latest = { date, into }` and compares the record's date with the live entries it adds (with the action's fixed
values, so a routine's skip never counts). Nothing is stored: the words follow Undo, a backdated entry or a
corrected date at once. Two small declarations were added for actions: `next_date.also_into` (the added record keeps
the chosen next date) and `repeat.every` (a fixed unit instead of a unit column).

## Why we chose it
- No saved amount or date changes meaning, and nothing is made up: no conversion is guessed, no Work done entry is
  invented, no next dose is calculated.
- The household always chooses: a factor they state, a count they make, a date they pick.
- Every new path has Undo and a preview or a one-use number, like Mark done and Count this batch.
- The behaviour is declared in `tables.toml` (`unit_change`, `also_into`, `every`), so the core names no module.

## What else we considered
- **Lane B's patch as it is (refuse any unit change once a batch existed; "add a new item"):** safe, but a typo in a
  unit could never be fixed and a household moving to packs would lose the link to its history. Kept as the guard,
  with Change unit as the way through.
- **A conversion as a Stock in and out row:** it is neither stock in nor out, and would show in the stock list and
  move amounts by the wrong rule. A named history entry on the item is clearer.
- **A separate "Unit changes" list:** more to keep in step with Undo; the item's history already says it.
- **Locking Last done in Home care and Routines once history exists:** it blocks noting older work, which the
  reports want kept.
- **Creating a Work done entry when Last done is typed:** it would invent an event the household did not record.

## What this costs us (the downsides)
- Entries saved before this update take the item's unit as it is now. A unit already changed before (the relabelling
  the review found) can't be detected or repaired automatically.
- After a unit change, an old entry's amount can't be corrected; the household records a new entry in the new unit.
- Count again asks for every batch that holds some; an item with many batches means many boxes.
- "Not confirmed" may show beside dates a household knows are right, until they add an older entry for that day.
- Kits and pet treatments now have one more button each, and Things to do does not yet offer Record a check or
  Record it given from its own rows.

## How hard it is to undo
Medium. Remove `unit_change` from Stock's items and the two `unit` columns from the forms; the guard and Change unit
switch off, and the saved unit columns can stay unused. Remove the two new actions from Medical and Pets; their
entries stay as ordinary records. Remove the call to `evidence.check` in the record page and list to drop the words.

## We should revisit this if
- Households ask to correct an old entry after a unit change: then add a reviewed correction in the old unit.
- "Not confirmed" worries people more than it helps, or appears on many correct dates.
- Lane B finds another place where a free-text unit labels saved amounts (Garden harvests keep their own unit).
