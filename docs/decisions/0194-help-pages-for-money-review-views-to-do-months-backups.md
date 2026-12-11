# 0194. Six more Help pages: Money, helpers and Review, My views, Things to do, Month by month, backups

- **Status:** Accepted
- **Date:** 2026-12-11
- **Decided by:** Claude (technical decision delegated by User 1)

## In plain words
Help now has fifteen pages instead of nine. The six new ones cover Money (accounts, months, plans, a bank file,
money back, a year in Money and Show), helpers and Review (what a helper is, Look only or suggest, its key, accept,
reject and Undo, suggested changes, and what helpers never see), My views and arranging a page or Home, Things to
do with routines and seasonal checklists, Month by month, and backups with restore and Undo restore. Like the first
nine, they work without the internet, fit a phone and print without the menu, and a test fails if one names a
button or heading the app no longer has.

## What we chose
- Exactly 0189's pattern: one plain template per page in `templates/help/`, one `Topic` per page in
  `help_page.TOPICS` with the list of every name the page puts in bold. No new code paths; the existing tests in
  `tests/test_help_pages_0189.py` cover the new pages because TOPICS drives them (opens from the index, bold words
  equal the list, every listed name still in the app's templates, code or module labels, offline, print rules).
- Each page was written from today's templates, labels and decisions, and every bold name was checked against
  the app (0107, 0147, 0150, 0154, 0155, 0161, 0164, 0166, 0172, 0173, 0179, 0185, 0186, 0187, 0188, 0190). Two
  older words had changed and are written as the app says them now: a Things to do row with no button of its own
  says **Open to update** (0107 said "Open record to update"), and a routine is finished with **Mark done** and
  **Skip this time**, not "Mark this occurrence done".
- Backups says only what exists: daily and on-close copies, the optional second copy, the list with each copy's
  check, a read-only preview of counts, Restore this backup with a copy made first, Undo restore that works after a
  restart, and helper keys left out of backups. It says older copies are cleared away over time, without promising
  how many are kept.
- The Help index order now follows a household's path: getting started, private details, never kept, Things to do,
  calendars, charts, the timeline, My views, Month by month, prices, Money, bringing in an old tracker, helpers and
  Review, sharing, backups.
- Help pages may link to each other (Getting started to Backups, What you paid to Money, Money to What you paid,
  Things to do to calendars). A new test checks every such link names a topic that exists.
- The browser check's 320px sweep already opens every Help page through TOPICS. Its page limit went from 70 to 76,
  so it still reaches as many other pages as before; `tests/test_review_leftovers_0165.py` now checks the limit
  leaves at least 55 pages beyond the named ones, so the next Help page cannot quietly crowd others out.
- The README's Help line lists the new topics.

## Why we chose it
- These were the topics 0189 named as missing, and the ones User 1's household is most likely to open: Money and
  helpers carry the most private details, and backups is where a mistake costs most.
- The same pattern keeps every help name tested with no new machinery.

## What else we considered
- One long Money page per stage (accounts, plans, bank file, year): four pages would repeat Show and privacy four
  times; one page with headings reads better on a phone and prints on a few sheets.
- Putting Arrange this page on its own page: it is short and shares cards, Show and Hide with My views, so it sits
  there, and Home's This week at a glance is named in both Things to do and My views.
- Naming the exact number of copies kept for each kind of backup: true today, but a promise the household might rely
  on if it changes, so the page says only that older copies are cleared away.

## What this costs us (the downsides)
- Six more pages to keep current. Money and Review change often, so their pages will need edits more than most.
- As in 0189, the test proves a bold name exists somewhere in the app, not that it is on the screen the help
  describes, and plain sentences can still drift.
- Some names are made up from parts in a template ("Accept all 3", "Allow 200 more today"), so the help says "the
  Accept all button" and "the Allow more today button" without bold, and they are not checked.
- Short generic names (Order, Task, Remove, Hide, Done) pass the check easily because they appear in many places.
- The sweep opens six more pages, adding a few seconds to each browser run.

## How hard it is to undo
Easy. Delete the six templates and their `Topic` rows, the two cross-links, the new link test, the INDEX rows and
the README words, and set the sweep limit back to 70 with the 0165 check. Nothing is stored.

## We should revisit this if
- A screen these pages describe is reworded and the test does not catch it (a plain-sentence drift).
- Households look for help on the Shopping list and receipts, Needs attention, the way-out sketch or sharing with a
  second computer, which still have no page of their own.
- The Help index grows past what fits comfortably on a phone screen; it may need groups.

## Questions for User 1
1. The index now has fifteen pages. Should it be grouped (for example "Everyday", "Money and helpers", "Keeping it
   safe"), or stay one list?
2. Money's page is the longest. Is one page with headings right, or would you rather have separate pages for plans,
   the bank file and the year?
3. Should the Backups page say how many copies of each kind are kept (today: 14 daily, 10 on closing), or keep to
   "older copies are cleared away over time"?
4. Which next: the Shopping list and receipts, Needs attention, or the way-out sketch?
