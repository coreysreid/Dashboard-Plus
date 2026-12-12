# 0195. Four more Help pages, and the Help index in groups

- **Status:** Accepted
- **Date:** 2026-12-12
- **Decided by:** Claude (technical decision delegated by User 1)

## In plain words
Help now has nineteen pages. The four new ones cover Stock and batches (Stock in and out, batches and use-by dates,
Count this batch, Change unit, running low, the Shopping list and Bring in a receipt), Needs attention (what shows
there and why, Stop telling me about this one with Undo, and This week at a glance), records for people, pets and
vehicles (a record's page, Edit, the timeline, Food and weight, visits, a medicine plan, and what waits behind
Show), and getting ready for emergencies (the questions, Think it through, the emergency sheets, the way-out sketch
and Home layout, the Grab list, the country pack and seasonal checklists). The Help index is now grouped under five
plain headings, so it stays easy to scan on a phone. Like the others, the pages work without the internet, fit a
phone, print without the menu, and a test fails if one names a button or heading the app no longer has.

## What we chose
- Exactly 0189's and 0194's pattern: one plain template per page in `templates/help/`, one `Topic` per page in
  `help_page.TOPICS` listing every name the page puts in bold. The existing tests in
  `tests/test_help_pages_0189.py` cover the new pages through TOPICS (opens from the index, bold words equal the
  list, every listed name still in the app's templates, code or module labels, offline, print rules, links between
  help pages).
- Each page was written from today's templates, labels and decisions (0070, 0163, 0170, 0177, 0179, 0181, 0183,
  0184, 0151, 0104, 0108, 0178, 0193, 0188), and every bold name was checked against the app. Names that come out
  differently from what one might expect, written as the app says them: the weight line's button is **Stop telling
  me about this one**, not "Stop telling me"; Needs attention's link is **Make a shopping list**; a receipt line's
  choices are **Decide on Review (Choose item there)** and **Leave this line out**; the visit's reason is **Why, in
  your words**; the way-out sketch's button is **We reviewed this sketch together today**.
- **The index is grouped** (`help_page.GROUPS`): First steps; Every day; Money and looking back; Being ready; Helpers
  and other computers. TOPICS is in the same order, so each page's "Other help pages" list reads the same way. The
  order follows a household's path: getting started, private details, never kept, stock, Needs attention, Things to
  do, calendars, records, the timeline, charts, My views, Month by month, prices, Money, bringing in an old tracker,
  getting ready for emergencies, backups, helpers and Review, sharing. Backups moved next to emergencies (both are
  about being ready), and charts moved after the timeline and records it draws from.
- **Grouping is low-risk and reversible.** It is one tuple of headings and a loop in the index template; no address
  changes, nothing is stored, and taking it out puts back one list in the same order.
- **The emergencies page is calm and national-level only.** It never says a home is safe or ready, has no score, and
  points to local instructions for anything happening now. It names the four countries that have packs and no state,
  territory, region, city or local body. A new test (`tests/test_help_pages_0195.py`) checks the page for fear and
  verdict words (the seasonal checklists' list, 0188) and for every place name the country pack test holds (0193).
  It also checks every topic sits under exactly one heading, in TOPICS order, and that each heading appears above its
  own pages on the index.
- **The 320px sweep** already opens every Help page through TOPICS. Its page limit went from 76 to 80, so it still
  reaches as many other pages as before; `tests/test_review_leftovers_0165.py` keeps its check that the limit leaves
  at least 55 pages beyond the named ones.
- **One small fix found on the way:** Needs attention's browser-tab title held a copy of its Worth filling in list as
  text (a template slip since the page was made). The title is now just "Needs attention · Dashboard Plus", and the
  new test checks it.
- README's Help line lists the new topics and the headings.

## Why we chose it
- These were the topics 0189 and 0194 named as still missing, and the ones a household meets first: Stock and Needs
  attention are on Home from day one, and the readiness pages are the reason many households set the app up.
- Nineteen pages in one list is long on a phone; a few plain headings make it easy to find the right page without
  adding any new page or address.
- The same pattern keeps every help name tested with no new machinery.

## What else we considered
- Separate pages for the Shopping list and receipts: they are short and both end on Review with Undo, so they sit
  under Stock with their own headings.
- Separate pages for the way-out sketch and the Grab list: the emergencies page would then be a list of links. One
  page with headings reads in order and prints on a few sheets.
- More headings (for example a heading for each of Stock, Money, People): with nineteen pages, five headings keep
  each group between two and eight pages.
- Leaving the index as one list: 0194 asked User 1 about grouping; the brief for this work judged grouping low-risk
  and reversible, so it is done and the question stays open below.

## What this costs us (the downsides)
- Four more pages to keep current. Stock and Needs attention change often.
- As before, the test proves a bold name exists somewhere in the app, not that it is on the screen described, and
  plain sentences can still drift. Short generic names (Edit, Show, Tick, Yes, Meters) pass easily.
- Names built from parts in a template ("Print the sketch (Letter)" is bold-tested only for A4; "Show the bars")
  are written without bold and are not checked.
- The headings are our own words. A household might look for a page under a different heading.
- The sweep opens four more pages, adding a few seconds to each browser run.

## How hard it is to undo
Easy. Delete the four templates and their `Topic` rows, `GROUPS` and the heading loop in `help/index.html`, the new
test file, the INDEX rows and the README words, and set the sweep limit back to 76. The tab-title fix should stay.
Nothing is stored.

## We should revisit this if
- Households cannot find a page under the headings, or ask for one long list again.
- A screen these pages describe is reworded and the test does not catch it.
- A heading grows past about eight pages.

## Questions for User 1
1. The index now has five headings: First steps, Every day, Money and looking back, Being ready, Helpers and other
   computers. Are those the words you would use, or would you rather have one list again?
2. Backups now sits beside Getting ready for emergencies under Being ready. Is that where you would look for it?
3. The emergencies page is one long page with headings. Would you rather the way-out sketch and the Grab list had
   pages of their own?
4. Which next: Settings and switching lists on or off, the Home inventory and collections, Site plans, or Bills and
   Utilities?
