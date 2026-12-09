# 0175. Home inventory is switched on, with a complete sheet grouped by full place

- **Status:** Accepted
- **Date:** 2026-12-09
- **Decided by:** Claude (technical decision delegated by User 1)

## In plain words
A household can now list its belongings and say where each one is kept, using the
places it already has in Household stock (Kitchen › Pantry › Shelf 3). A **Home
inventory** sheet prints every belonging, grouped by its full place, with the day it was
printed and a count such as "201 belongings". It never stops part way: if a household
has 300 belongings, all 300 print. Serial numbers, what was paid, where receipts and
photos are kept and private notes are kept on this computer and are left off the sheet,
the list, a helper's view and the ordinary spreadsheet export.

## What we chose
- **A new module, `modules/home_inventory/`**, built on Lane B's draft
  (`workbench/drafts/home_inventory/`, left for the lead to remove). One list,
  Belongings: name, place (a link to a Household stock place, so it needs Household
  stock), how many, make or model, bought on, and the private serial, paid, receipt
  place, photo place and notes. The draft's migration is kept as the first migration.
  It is a main list on Home, and one question asks which place holds a belonging with
  no place.
- **Private details start Only on this computer** (decision 0140): the whole list
  is `travels = "never"`, helpers cannot suggest belongings, and the five private
  columns are `sensitive` and `travels = "never"`. Nothing here stores an ID number,
  a code, a card or bank number or a copy of a document (decision 0141): "where the
  receipt is" means a folder name, and the help says so.
- **The sheet changes the core, safely for every other sheet.** A sheet section may now say
  `group_by = "<link column>"`, `complete = true` and `count = ["belonging", "belongings"]`
  (`src/dashboard/core/modules.py`, `src/dashboard/web/sheets.py`, `sheet.html`):
  - `complete = true` removes the 200-row cap for that section, so every belonging prints
    and the "Not complete" line can never apply. Other sections keep the cap and its
    "Not complete" line exactly as before.
  - `group_by` groups and sorts by the text the column shows, so a place reads
    "Kitchen › Pantry › Shelf 3". A parent comes before the places inside it, groups
    with no place come last under "No place chosen", and two shelves with the same name
    in different rooms are two groups. A place that was moved shows its new path on the
    next print.
  - Each group is its own table whose head holds the group heading, so a printed page
    break repeats the heading on the new page (`thead { display: table-header-group }`).
    A row never splits across pages. On a 320px screen the heading shows and the column
    heads fold into each row's labels, as on other sheets.
  - `count` prints "N belongings" (or "1 belonging") from the true total; the sheet already
    printed its date ("Printed 09 December 2026").
- **The sheet lists name, place, how many, make or model and bought on only.** It has no
  sensitive column, so it opens without the private-sheet warning.
- **Example households:** the Smiths (a laptop in the Study, a stand mixer on Kitchen ›
  Pantry › Shelf 3, a sofa) and the Garcias (a laptop, a rice cooker). The serials are
  plainly made up ("DEMO-...").

## Why we chose it
- A household that wants to know "what do we own, and where?" gets a list it can
  trust: nothing is quietly left off the end of the printout.
- Reusing Stock's places means one tree of rooms and shelves, with its path already
  known.
- Keeping serials and prices off every ordinary output follows User 1's rule that
  sharing is consent based and the most sensitive details stay home (0140, 0141).

## What else we considered
- **Refuse to print past 200 rows with a message.** Simpler, but a household with a big
  home could never print its inventory. Printing everything is safe for one sheet.
- **Remove the cap for every sheet.** Other sheets are meant to fit one page and some
  tables could be huge; left as it was.
- **A second, private printed version with serial and paid.** Not built.

## What this costs us (the downsides)
- The sheet is long for a large household, and a long sheet takes longer to open.
- It is an honest household list, not an insurer's claim form: it has no serial,
  price or proof, so it is not enough for most claims on its own.
- The name and place of a belonging are ordinary details: a helper allowed to read
  Home inventory, and the ordinary export, can see what the household owns and where.
  The forms say so.
- Grouping is by the place text, so two different places with the same full path would
  share a heading.
- The sheet's printed date is the day it is opened, and group sort is by plain
  lower-case text, not the household's language rules.

## How hard it is to undo
Easy. Switch the module off in Settings (records are kept) or remove the folder. The
new sheet settings are optional; nothing existing uses them.

## Questions for User 1
- Do you want a private printed version that includes serial numbers, what was paid and
  where the receipts and photos are kept, behind the private-sheet warning? It would be a
  separate, clearly warned sheet, and printed copies would then hold sensitive details.
  Not built until you answer.
- Do you want a complete private export of the inventory (for example to hand to an
  insurer)? The ordinary export leaves the private details out.

## We should revisit this if
- Households with hundreds of belongings find the sheet too long or slow.
- Households ask to group by room only, or to sort by value.
- A household wants the inventory to be used as a claim list.
