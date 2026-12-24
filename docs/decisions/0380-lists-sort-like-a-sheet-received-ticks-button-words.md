# 0380. Lists sort like a sheet, Received asks only for the quantity, and warnings move beside the button

- **Status:** Accepted
- **Date:** 2026-12-24
- **Decided by:** User 1 for all three (answers of 23 and 24 December 2026, recorded in 0371); Claude for how they are built (delegated)
- **Builds on:** 0371 (the answers), 0343 and 0345 (the earlier Received proposals, which this replaces), 0155 and 0340
  (My views), 0128 (a private Stock in price), 0198 (the "Add to <list>" wording), 0375 (whose list it is)

## In plain words
Every list can be sorted like a sheet: press a heading for A to Z, again for Z to A, and add a second and third column
inside it (type, then price, then shelf). A sort you like can be saved under a name and comes back with one press.
When an order arrives, Received asks only how much came; the day, use-by date and price are tick boxes you tick only if
you have them now. And a button no longer carries its warning in its words: it says "Add to <list>" with the warning
written beside it.

## What we chose
**Decision (User 1):** "In the same way I can sort a sheet by column so should the list function. Place A to Z or Z to A.
Then type, then price or name or whatever, sub space like shelf 1. Then they can save a view or setting for quickly
reference."
- Every list heading is a link that sorts A to Z, then Z to A; the sorted heading carries `aria-sort`, an arrow and a
  spoken "sorted a to z". Numbers read low to high and dates oldest first. Text ignores capitals; a choice sorts by the
  words shown; a link sorts by the name of what it links to; a blank is last either way; a private column and a link
  into a list that is switched off are never sortable (as 0115).
- Up to three levels: a **Sort by** box (a column and a direction for each level, no script needed) or Shift and a
  heading. **Sorted by:** lists the levels in use in words. The address is `?sort=type,price:desc,place`; the older
  `?sort=name&desc=1` still works. Loading more rows keeps the sort.
- **Save this view** names the sort. Saved views are a row of buttons above the list, each recalling its sort; **Rename
  or delete a saved view** changes them. Up to 12 per list, 40 letters a name, the name passes the same fraud guard as My
  views names, and a name used again replaces its sort. Core migration 0034 `core__list_views` holds only the list's
  name, the view's name, the sort (column names and directions, never a value) and `owner_uid`: the signed-in person's,
  or empty for the household while nobody signs in, the way the other per-person settings work (0375). Nobody else's
  views are listed, renamed or deleted.
- The list has no filter yet, so a saved view holds a sort only; a filter joins the same row when lists get one. My
  views' own storage holds pages of tiles with history and Undo, so it is not reused: a sort is a small preference.
- The controls are left out of print. Private lists (0121) have no sorting and no views.

**Decision (User 1):** "The receive step should ask for what information is available to be keyed now. With tick boxes."
and, of a receipt, "Can the receipt provide pricing but not use bys? Do only have time for qty right now".
- Received asks **How much came** (the only required part). **The day it came is not today**, **I have the use-by date**
  and **I have the price** are tick boxes, unticked unless wanted now; a ticked box with nothing typed is asked for in a
  sentence; an unticked one is ignored even if its field was sent, and stays blank to fill in later. This replaces 0343.
- When **Mark it Received instead** (0345) saves the Stock in from a receipt line, the line's price is kept as the Stock
  in's private price (a plain amount only, taken as the line total, in the usual currency), and the use-by date is left
  empty. A line price that is not a plain amount is left out and the goods are still counted once. The price stays as
  private as any Stock in price (never on a list, page, export or connection).

**Decision (User 1):** a button that carried a warning in its label becomes the ordinary add button, with the warning as a
short note beside it; Money's add buttons are "Add to Accounts" and "Add to Transactions", and its action buttons
("Move money between my accounts", "Plan an amount for a month") keep their plain words.
- A module's `adds` may give `add_note` (the note) instead of putting a warning in `add_button`; the five modules that
  had one (Home care, Routines, First aid kit, Vehicles, Pets) now show their list's normal add words, and the note
  ("Does not change Give again by.") beside it, on the record's page and on the Mark done form. The "already recorded
  today" message no longer names the old button.

## Why we chose it
- It is what User 1 asked for, in the order asked.
- A heading link is the smallest change that makes every list sortable, and an address that holds the sort makes a saved
  view a plain link.
- Ticks let a person with only seconds key the quantity and come back for the rest; nothing is guessed.
- A button that says what it does, with the warning in ordinary words next to it, is easier to read and to find.

## What else we considered
- Reusing My views' storage: it has panels, history and Undo that a sort does not need.
- Copying the receipt price as an each-price: a line total is what is printed on a line.

## What this costs us (the downsides)
- A signed-in person's views are theirs only, so a household that wants a shared one saves it with sign-in off.
- A receipt line's price now reaches the Stock in without being retyped; a wrong price on the paper is wrong in Stock
  too, and can be corrected on the Stock in. This reverses 0097's "never copied" for this one path.
- Migration 0034 is a new core table; an older program cannot open a newer data file (the usual rule).

## How hard it is to undo
Easy. Remove the heading links and the controls, drop `core__list_views`, and return the old Received form and button
words; no record is changed by any of it.

## We should revisit this if
- Households want a filter in a saved view, a view shared with a group, or the receipt price offered for a person to
  confirm instead of kept.
