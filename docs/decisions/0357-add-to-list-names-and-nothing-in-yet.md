# 0357. "Add to <list>" for readings and estimates, and "Nothing in ... yet." on three more lists

- **Status:** Accepted
- **Date:** 2026-12-23
- **Decided by:** User 1 (the answers recorded in BACKLOG, 20 Dec 2026); Claude (the build, delegated by User 1)
- **Builds on:** 0198 (one wording per situation), 0325 (Nothing in ... yet on Set up my home, Helpers, My views), 0346 (Money)

## In plain words
Three Add buttons that had their own special words now read "Add to <list name>": **Add to Odometer readings**,
**Add to Service estimates** and **Add to Meter readings**. Home's pinned view with no tiles, the Backups list and the
exit sketch with no rooms say "Nothing in ... yet." like every other empty list.

## What we chose
**Decision (User 1, 20 December 2026):** "Add to should just reference what the list is called, and all lists should be named by their location and/or category"
**Decision (User 1, 20 December 2026):** "one 'Nothing in ... yet.' wording on every page"
**Decision (User 1, 20 December 2026):** "empty week 'shipped wording plus a pointer'"

Already built before this step (found in the code and INDEX):
- Empty-week pointer: 0325 ("Nothing due this week. Things to do shows later dates.", with a test).
- "Nothing in ... yet." on Set up my home, Helpers, My views (0325) and Money's pages (0346).
- Sharing "four names plus and N more" (`NAMES_SHOWN = 4`, 0198). Its **Show all** link is sharing code and is out of scope.
- Weight wording and Review keys (0325).

Built here:
- Project decision: the `add_button` overrides are removed only where the list's own title already says what it is
  (Odometer readings, Service estimates, Meter readings), so the button falls back to 0198's "Add to <list>".
- Home's pinned view with no tiles: "Nothing in <view name> yet."; the Backups list: "Nothing in Backups yet."; the exit
  sketch with no rooms: "Nothing in rooms yet" (the same words as the page beside it).

Not built, left as questions (see the report): renaming lists to say their location or category, and the other special
wordings, because the new list names must be seen by User 1 first.

## Why we chose it
- A button names the list it adds to, and the same words appear in the list's heading.

## What else we considered
- Renaming every list and dropping every special button at once: the names are not decided, so nothing was guessed.

## What this costs us (the downsides)
- "Add to Odometer readings" is a little longer than "Add a reading".

## How hard it is to undo
Easy: put the `add_button` lines back in two `labels.toml` files and the old words in three templates.

## We should revisit this if
- Households find "Add to ..." harder to read than "Add a ...".
