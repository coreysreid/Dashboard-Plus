# 0328. Help index grouped, and Grab list links

- **Status:** Accepted
- **Date:** 2026-12-22
- **Decided by:** User 1 (answers of 20 Dec 2026); the wording and the safe-link rule are a project decision.

## In plain words
The Help page lists its pages under five plain headings, and on the Grab list a person can tap a carrier or a
paper's name to open that person's or paper's own page. Printed sheets look exactly as before.

## What we chose
Decision (User 1): "Group them with those headings", for the Help index: First steps; Every day; Money and looking
back; Being ready; Helpers and other computers. Decision 0195 had already built the grouping (`GROUPS` in
`help_page.py`); this decision pins it with a test that fails if a Help page has no group, is in two, or the headings
change order, and keeps each group a short list that reads at 320px.

Decision (User 1): "Grab list links" - "yes": a Grab list carrier or paper links to its page on screen (print
unchanged). On the Things to take list and on a row's own page, the carrier (a person) and the paper (a Document)
become links to `/t/people__people/<id>` and `/t/documents__documents/<id>`. A link appears only when the other
list is switched on, is not a private list, and the record is still there; otherwise the words stay plain. The
printed Grab list sheet (`/sheet/grab_list/grab_list`), the export and the helper reading are not changed. The
rule lives in `src/dashboard/web/cell_links.py`, which names the Grab list's two columns, so no other list changes.

## Why we chose it
- It is what User 1 asked for, and a tap-through helps in a hurry.
- A link that only exists when its page does never leads to an error.
- Leaving the printed sheet alone keeps what is on paper exactly what was agreed.

## What else we considered
- Linking the place and the Stock item as well: not asked for; places are words on a printed sheet. Easy to add
  later by adding to the list in `cell_links.py`.
- Linking inside the printed sheet's HTML (hidden in print): rejected, so the sheet is byte-for-byte the same.

## What this costs us (the downsides)
- Only the Grab list gets these links; other lists still show linked names as plain words.
- A list of names in `cell_links.py` has to be kept by hand if more lists want links.

## How hard it is to undo
Easy: delete `cell_links.py` and the small `href` lines in the list and record templates; nothing is stored.

## We should revisit this if
- Households ask for the same tap-through on other lists, or for the place to open too.
