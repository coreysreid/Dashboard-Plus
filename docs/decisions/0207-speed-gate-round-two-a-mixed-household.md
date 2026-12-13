# 0207. Speed gate, round two: three years of Money, medicine, receipts and more; and Set up my home made small

- **Status:** Accepted
- **Date:** 2026-12-12
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0136 (timing tool, loose query limits), 0199 (reads kept for one page), 0202 (the large-household
  gate and its "not covered" list)

## In plain words
0202 tested a home with a lot of stuff. This adds a second invented household that has used most of the program
for three years: about 2,400 Money entries in four accounts with moves, plans, tags and linked money back; daily
medicine doses for three people over two years with their plans; 37 monthly receipts brought in through Review (34
accepted, 3 still waiting) and a 150-row spreadsheet waiting; two pets fed every day and weighed every week; ten
routines, eight Home care jobs and two first aid kits with three years of Work done and checks; two cars with fuel
and a reading every twelve days and most months checked complete; and two of My views. Every page we opened now
stays under a fixed number of database questions that does not grow with the years.

The test found five pages that asked the data file more as the years went by, now fixed, each showing exactly what
it showed before:
- **A Money account after Show** asked 693 questions (one for each entry's category words). Now 20.
- **Linking money back to a purchase** asked 599 questions to list the purchases (and 798 after a search). Now 16.
- **Review** asked 1,507 questions to check three waiting receipts against 34 earlier ones. Now 44.
- **A car's page and Fuel and distance** asked once for every fill since the oldest checked month: 124 and 105. Now
  34 and 15.
- **My view with running costs, after Show** asked 72. Now 43.

**Set up my home with 600 places is now 379 KB instead of 3.7 MB** (and is drawn in 20 ms instead of 137 ms). In a
home with more than 150 places, each place has a small **Change** link instead of carrying its own rename, move and
delete form. The link opens that form right under the place (or, without scripts, on its own page). That form now
offers every place, so in a large home a spot can be moved into a spot in another room in one save, not two. A home
with 150 places or fewer sees no change at all.

## What we chose
- **The household is made in the test, not stored.** `build()` in `tests/test_speed_mixed_household_0207.py` makes
  about 9,000 records with the program's own record service (with history, dated as if typed on each day), receipts
  through the real receipt reader and Review's own accept, skip and finish, and views through the example loader.
  Every name begins "Example". It is built once for the class: about 10 seconds here, the whole file about 12.
  `build(years=1)` makes a one-year version, used by hand to see which pages grow (below).
- **Query ceilings that do not grow, plus a loose time limit.** 36 pages, each with room over what was measured and
  a 4-second backstop (every page took under 60 ms here): Money (accounts, an account with three years of entries
  before and after Show, month, year, plan, linking money back, the transactions list, a bank file preview),
  Spent per month, the Dose calendar this month and a year ago and Doses by day (each with and without Show),
  Review, Month by month, My views and two views with and without Show, the person, pet and vehicle timelines, the
  person, pet and vehicle pages, Fuel and distance, Needs attention, Home with This week at a glance, and Things
  to do's Calendar. Against the code before this change the gate fails on seven pages at once (checked).
- **Same pages, proven.** Every one of the 52 pages timed by hand was saved before and after the change on the
  three-year household and compared: all identical apart from the page token and the bank file's one-use number.
  In the test, Review, a car's page, Home, the Dose calendar and Fuel and distance are drawn with kept reads and
  read-ahead, then with both off, and must match.
- **The fixes, in code:**
  - `records_ledger.category_text` takes the group names read once (`groups`), as it already took the category
    names; the account page, linked money back, running costs and the list formatter pass both.
  - Linking money back reads category, group and account names once per page (`_lookups`), not per purchase.
  - Review's "is this receipt sent twice?" check reads the earlier receipts' Stock ins in one question per 500
    (`receipts._live`) and every item's name and unit in one question (`receipts._Items`), not one per line.
    Review reads every record its waiting rows link to in one go (`_prime_links`, through 0199's kept reads), and the
    record service's "does this linked record exist?" check reads through the same kept read.
  - Fuel and distance (and any compared bars, 0151) reads the fills changed since the oldest checked month 500 at a
    time (`bars_compare.changes_since`), not one by one.
  - Set up my home, over 150 places (`MOVE_ALL_LIMIT`): a Change link per place to `/set-up-home/places/<id>`, a new
    page with that place's form offering every place; `static/place-change.js` opens it in place. The forms post to
    the same addresses as before, so saving, moving and deleting work exactly as they did.

## Before and after
Database questions per page on the three-year household, the one-year household after the change (to show the
ceiling does not grow), and milliseconds on this machine (fastest of two). Pages not listed did not change.

| Page | Before | After | One year, after | Ceiling | ms before | ms after |
|---|---:|---:|---:|---:|---:|---:|
| A Money account, after Show | 693 | 20 | 20 | 30 | 40 | 25 |
| Linking money back: choose the purchase | 599 | 16 | 16 | 25 | 24 | 14 |
| Linking money back: a search | 798 | 14 | 14 | 25 | 25 | 14 |
| Review: 3 receipts and a spreadsheet waiting | 1,507 | 44 | 51 | 60 | 52 | 41 |
| A car's page | 124 | 34 | 34 | 45 | 10 | 10 |
| Fuel and distance | 105 | 15 | 15 | 25 | 4 | 4 |
| My view with running costs, after Show | 72 | 43 | 43 | 55 | 8 | 7 |
| Money month, after Show | 15 | 16 | 16 | 25 | 4 | 3 |
| Set up my home, 600 places (0202's household) | 6 | 6 | - | 12 | 137 (3.7 MB) | 20 (379 KB) |
| One place's Change page, 600 places | - | 5 | - | 12 | - | 7 (95 KB) |

Pages that already asked the same at one and three years: Home 104, Needs attention 30, Money accounts 13, a Money
account 18, Money month 9, year 7 and 17 after Show, plan 31 after Show, the transactions list 8, Spent per month 9
and 47 after Show, Dose calendar 17 and 54 after Show, Doses by day 15 and 23, Month by month 10, My views 15,
timelines 7 to 12 (58 for a person's after Show), the person and pet pages 29 and 34, Things to do's Calendar 39.
Review asks about ten questions for each receipt still waiting, which is the work on the page, not the years behind
it. Money month asks one more question than before (the group names are read once, where before they were read only
if a month had linked money back).

## Why we chose it
- The gate asks "does this page ask more as the years go by?", which is what will make a page slow on an old laptop
  after ten years, and it is measured, not guessed: every fix is where the one-year and three-year counts differed.
- Each fix reads the same rows in fewer questions, so what a page shows cannot change (compared page by page).
- Set up my home keeps working without scripts (the link is an ordinary link to an ordinary form), and a home of 150
  places or fewer keeps the page it has, so nothing changes for most households and the browser check's steps.

## What else we considered
- **One bigger household holding both 0202's 600 places and this mix.** One load, but every 0202 ceiling and count
  would change, and the two lists of pages answer different questions. Two households cost about 10 seconds more.
- **A per-place rename form only with scripts** (fetched and drawn by JavaScript). Refused: the page must work
  without scripts (0103); the per-place page is the no-script way and the script only saves a page load.
- **Paging Set up my home by room.** Smaller still, but a household could no longer see its whole home on one page.
- **Making the bank file preview ask less.** It checks each row of the file for real before showing it (0150), about
  14 questions a row; that grows with the file, never with the household, so it has a ceiling for a 28-row file.

## What this costs us (the downsides)
- The test suite takes about 12 seconds longer here, perhaps 30 to 40 on a slow Windows CI machine.
- In a home with more than 150 places, renaming a place opens its form first (one more press, or one more page
  without scripts). The room's "Connects to" list is still the shorter one from 0202.
- A Money account's page lists every entry it ever had (200 KB at three years, about 70 KB a year); the questions
  stay fixed but the page grows. Paging it is a separate change.
- Not covered: attachments and documents, Garden, Lent out and the other modules 0136's tool covers, a household
  with more than one currency, a receipt sent twice that is held on Review (the gate has only near matches), the
  helper connector, and a real browser drawing these pages. The numbers are from one Linux machine.

## How hard it is to undo
Easy. Each part stands alone: drop the `groups` argument (category words ask per row again), put the per-row reads
back in `receipts._basket`, `_Items` and `changes_since`, remove `_prime_links`, and set `MOVE_ALL_LIMIT` aside in
the template (`{% for p in room.within if few %}` back to every place). The new test file can be deleted.

## We should revisit this if
- A ceiling in `tests/test_speed_mixed_household_0207.py` fails: a page has started asking once per row again.
- A household's Money account or Review page feels slow to scroll: page the account's entries, or the waiting rows.
- People with large homes find the Change link harder than the old open-in-place forms.
