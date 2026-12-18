# 0174. Collections is switched on, with a clear-or-keep question when a sale is put back

- **Status:** Accepted
- **Date:** 2026-12-09
- **Decided by:** Claude (technical decision delegated by User 1); the value total is left to User 1 (see the open question)

## In plain words
A household can now keep a list of what it collects: a collection (building sets, cards, records), and each item in it
with its condition, where it is kept and whether it still has it (owned, sold or given away). What was paid, the
household's own value estimate, the sale price and notes are private: they are not in lists, titles, ordering, Home,
printed sheets, a spreadsheet export or anything a helper can read, and they stay on this computer until the household
chooses otherwise. Marking an item Sold needs the date it was sold; the price may be left blank. If a sold item is
put back to Owned, the edit page asks whether to clear the old sale date and price or keep them. Nothing adds up the
estimates.

## What we chose
- A new module, `modules/collections/`, built from Lane B's draft (`workbench/drafts/collections/`, whose notes,
  checks and invented rows are in git history once the lead removes it). It needs Household stock only for the
  optional place of an item. The module is version 1.0.0 and its one migration, `0001_first_tables.sql`, was
  generated again from `tables.toml` the way other modules' first migrations are (the draft's was named
  `0001_update_tables.sql`; the contents are the same tables).
- **Private by rule.** Bought for, Your value now, Sold for and the notes are `sensitive` and `travels = "never"`,
  and both tables start `travels = "never"` (decision 0140), so another household computer learns nothing until the
  household changes that choice. A helper given Collections reads the names, conditions, places and status only; the
  private fields are not offered, listed or accepted. The ordinary export leaves them out (decision 0078).
- **Sold needs a date.** `sold_on` is required when the status is Sold, in the form, a direct POST and any
  spreadsheet import. Sold for may be blank. The refusal names the missing date and does not put any amount in its
  sentence.
- **Putting a sale back asks first.** A new kind of gentle check, `when = "reverted"` (DESIGN 5.10), fires when a saved
  Sold item is saved as Owned while Sold on or Sold for still holds something. The page says "Nothing is saved yet.",
  explains in one sentence and offers **Clear the sale date and price**, **Keep them saved** and Go back. Clear blanks
  both columns (even a private Sold for the person never opened) in the same save; Keep saves what is there. A direct
  POST with no answer is held in the same way, so no save can leave the details behind unseen. Either way the update
  is in the record's history with the earlier values, and Undo and restore bring them back. The check only asks when
  something is saved, so an item with a blank price and no date is not asked.
- **No value total.** Nothing adds up Your value now, and no page says "total", "appraisal" or "insured for". A
  blank value is "not recorded", never zero.
- **Places.** An Owned item with no place asks where it is (a gap); Sold and Given away do not. Removing a Stock place
  clears the link visibly. A collection with items cannot be deleted.
- **A Collection list sheet** prints collection, name, catalogue number, condition, full place and status. No money,
  no notes, no sale date.
- **Examples.** The Smiths get a Building sets collection (two owned, one sold item with the date and an invented
  price) and Sam Taylor gets one Vinyl records item. The Garcias do not use it, so one example shows it switched off.
  All names and amounts are invented. Collections also has an outline on Home like each other module.
- **Tests.** `tests/test_module_collections.py` covers the draft's checks that a computer can run (1 to 5, 7 to 10:
  loading and its migration, a first record with only a name, a missing value, a sold item without a date by form and
  direct POST, the reversal asked, cleared and kept, history and Undo, privacy on pages, search, Home, the sheet, the
  export and a helper, places and deletion). The 320 pixel step is in the browser check.

## Why we chose it
- It turns a finished, reviewed draft into something a household can use without waiting for the optional value total.
- Putting a sale back is a likely mistake and the wrong fix is a silent one: leftover sale details would make an owned
  item look sold. Asking each time, with history kept, never throws away a real sale and never hides one.
- A declared check (rather than a hard-coded Collections rule) lets any module with a "state and its details"
  pair ask the same question, in its own words.

## What else we considered
- **Clear the sale automatically.** Quiet and tidy, but it would erase a sale the person may want to keep (a mistaken
  click on Owned). Refused.
- **Only a warning that the details are still saved.** Leaves the correction to memory. The two buttons say what
  will happen and take one press.
- **A refusal until the person blanks the fields themselves.** The private price may be closed, so they would have to
  open it only to delete it. Refused.
- **Hide the sale fields unless the status is Sold.** Hides stale values instead of resolving them. Refused; the
  fields stay visible so a correction is seen.
- **Making the money ordinary, as Wine does.** Refused: a household's purchase prices and estimates are the kind of
  detail a visitor to a printed list or a helper should not get by default.

## What this costs us (the downsides)
- A new `confirm` kind to maintain, with its own words and tests.
- Money and notes need a pressed Show every time, and a household that wants them on another computer must choose
  that explicitly. A complete private export is a later, separate consent flow.
- A refused save (such as Sold with no date) keeps what the person typed in its box, including a typed price, so they
  need not type it again; it is not in the sentence or anywhere else.
- Item names and places are not private. Anyone who can open the app sees what is collected and where it is kept, and
  a printed list shows places. A household that does not want that can leave the sheet unprinted or keep Collections off.
- Updating a record from another route (a program call) still saves what it is given; only the household's edit form
  asks, because helpers and imports add records and never change saved ones.

## How hard it is to undo
Easy. Switch Collections off in Settings (records are kept, hidden) or remove the module folder. The only core changes
are the declarative `reverted` check, one Clear button in the form template and one line in the edit save; a module
that does not declare it is unaffected. A reversal that was cleared is undone with the record's history.

## We should revisit this if
- Households want a private total of their estimates. **Open question for User 1:** do you want a total of Your value
  now for Owned items, shown only after Show, with the count of items that have no estimate beside it, in one
  household currency? (Answered by User 1: yes, built in decision 0267.) It needs a checked sum that leaves out Sold and Given away rows and never reaches Home counts,
  ordering, a sheet, a helper or the ordinary export. Not built until you say.
- Households want item names or places private until Show, or a photo or a reason for a sale (each needs its own
  privacy and storage decision).
- Someone needs to keep a sale and an Owned state together (an item bought back); one row per item may not fit.
