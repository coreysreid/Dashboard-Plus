# 0199. Reads kept for one page: the vehicle page back under 50 database questions

- **Status:** Accepted
- **Date:** 2026-12-12
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0136 (a timing tool and loose query limits), 0197 (Fuel and distance raised the vehicle page's limit to 70)

## In plain words
A page used to ask the data file the same small question many times: the household's country fifteen times on a
vehicle's page, the car itself nine times, and on a calendar one question per routine just to write its name. Now
a page remembers what it read while it is being drawn, and asks for many records in one go where it named them one
by one. Pages look exactly the same (checked page by page on all four example households); they ask the data file
about half as often. A vehicle's page went from 59 questions to 31, so its limit is back to 45 (it was 50 before
0197 raised it to 70), and most other limits are tighter too.

## What we chose
- **Reads kept for one page (`db.keep_reads`, `db.kept_read`).** While a page answers a GET (a page that only
  shows), its own database connection keeps each read it is told to keep, and gives the same answer again without
  asking. A kept answer is used only while nothing has changed through that connection since it was read
  (SQLite's `total_changes` count is unchanged), so if a page does save something, the next read asks afresh. The
  kept reads are dropped when the page closes its connection. A POST (a save) never keeps reads, and code outside a
  page (tests, tools, the helper connector) always asks the file, as before.
- **What is kept.** `settings.get` (the country, time zone and week start: read up to 36 times on one page), a
  record by its id (`db.row_by_id`, used by `Records.get`, record names and linked names), `Records.count` and
  `Records.page`, suggestions still waiting on Review for a list (`daily.waiting_values`, which bars, daily logs and
  Month by month each asked), and a few whole reads that two cards on one page both make (`db.kept_rows`): the
  entries, checked weeks and weigh-ins Food and weight reads twice, its answers, the watched dates Home reads for
  Needs attention and again for This week at a glance, "Not a done day" corrections, a person's medications,
  the pets and people counts, a list's rows for its gaps, and the Undo lines Things to do reads per list.
  A kept read gives rows that cannot be changed, and a setting is decoded afresh each time, so a caller that
  changes what it was given never changes the next caller's answer (tested).
- **Many records in one go (`db.prime_rows`).** A calendar reads every record its month names in one question
  before naming them (Routines: 40 routines, 40 questions before, 1 now), and so does the list of done presses
  that bars and calendars share. "Which subject was recorded most recently" on a bars page asks once for every
  subject's latest entry (`GROUP BY`) instead of once per routine or job.
- **Read only the lists wanted.** This week at a glance asked every watched list for its dates and kept only the
  use-by dates; it now asks only the lists it keeps (`watch.expiring(..., only=...)`).
- **The proof that nothing changed.** `tests/test_kept_reads_0199.py` loads each example household (Smith, Garcia,
  Taylor, Nguyen), opens Home, Needs attention, Things to do and its calendar, and for every list with records its
  list, first record's page, calendar and timeline (over 200 pages), once with kept reads and once without, and
  requires the same HTML, apart from the minute the page was drawn. The same check was run once by hand against the
  code before this change: 557 pages over the four households (Home, Needs attention, Things to do in each view,
  and the first three records of every list), all identical. A change saved through the page's connection is read
  afresh, and only GET pages keep reads (both tested).
- **Limits tightened, and more pages watched.** `tools/time_pages.py` now also times a person's page, a Stock
  item, a Garden job, an alarm, a loan, and the Garden, alarm checks and Lent out calendars.
  `tests/test_speed_0136.py` has a ceiling for 25 pages (was 11), each with modest room over what it measured.

## Before and after
Database questions per page. "Test" is the small invented household the speed test builds (scale 0.12, about
three weeks of a five-year household); "Full" is `tools/time_pages.py`'s five-year household (about 19,000 records).
A dash: the page was not in the tool before.

| Page | Test before | Test after | Limit before | Limit now | Full before | Full after |
|---|---|---|---|---|---|---|
| Home (with This week at a glance) | 135 | 113 | 200 | 140 | 135 | 113 |
| Needs attention | 48 | 40 | 100 | 55 | 48 | 40 |
| Things to do: Today | 20 | 19 | none | none | 20 | 19 |
| Things to do: Calendar, all lists | 111 | 52 | 200 | 70 | 89 | 76 |
| Feeding calendar, this month | 13 | 10 | 30 | 20 | 13 | 10 |
| Vehicle services calendar | 96 | 20 | 150 | 35 | 39 | 18 |
| Routines calendar | 15 | 10 | none | 20 | 50 | 10 |
| Garden calendar | 31 | 23 | none | 35 | - | 29 |
| Alarm checks calendar | 14 | 12 | none | 20 | - | 12 |
| Lent out calendar | 52 | 15 | none | 25 | - | 15 |
| Feeding bars by month | 17 | 12 | 30 | 20 | 17 | 12 |
| Routines bars by week | 18 | 12 | none | 20 | 53 | 12 |
| Home care bars by month | 15 | 12 | none | 20 | 33 | 12 |
| Spent per month: after Show (a POST) | 33 | 33 | 80 | 45 | 33 | 33 |
| Pet timeline, first page | 13 | 12 | 30 | 20 | 13 | 12 |
| Pet timeline, Earlier | 18 | 16 | 30 | 25 | 13 | 12 |
| Pet page with panels | 79 | 34 | 90 | 45 | 79 | 34 |
| **Vehicle page with panels** | **59** | **31** | **70** | **45** | **60** | **32** |
| Person page with panels | 45 | 23 | none | 35 | - | 23 |
| Routine page with panels | 35 | 20 | none | 30 | 35 | 20 |
| Home care job page | 37 | 21 | none | 30 | 37 | 21 |
| Service page (history) | 19 | 13 | none | 20 | 19 | 13 |
| Stock item page | 23 | 15 | none | 25 | - | 15 |
| Garden job page | 13 | 10 | none | 20 | - | 10 |
| Alarm page | 14 | 10 | none | 20 | - | 10 |
| Lent out page | 19 | 12 | none | 20 | - | 12 |

Every page in the full household still opens in well under 300 ms (the slowest, the Garden calendar, 46 ms);
`tools/time_pages.py` reports 0 of 37 pages slow.

## Why we chose it
- **The repeats were the cost, not the data.** Most of a record page's questions were the same few small reads
  asked again by each card (each card works out the date style, the time zone, the record's name). Keeping them
  for one page removes the repeats without changing any card, so every card still reads the records fresh on each
  page, as 0136 and 0142 require.
- **Safe by construction.** A kept read lives only as long as one page, only on that page's own connection, only
  for a page that shows rather than saves, and is dropped the moment anything is saved through that connection.
- **Proven, not assumed.** The page-by-page comparison over four households is a test, so a later card that
  depends on reading something twice would fail it.

## What else we considered
- **Passing values down to each card** (the style, the zone, the record). It would touch dozens of functions and
  every card's signature for the same effect; kept reads need a few lines in the shared readers.
- **Keeping every SELECT a page makes.** Simpler to switch on, but it would keep large reads that are used once
  (thousands of feedings) and hide reads whose callers change lists they were given. Keeping only named reads keeps
  memory small and each kept read checked.
- **Keeping reads across pages** (a cache for the whole program). A second window, the helper connector or a
  restore could then see an old answer. Not worth it: one page's repeats are the waste.
- **Keeping reads on a save (POST) too.** "Spent per month: after Show" is a POST and still asks 33 questions. A
  save can be followed by reads through other connections (a backup, a restore), so saves stay as they were.

## What this costs us (the downsides)
- A new rule for code that reads in a page: a read made through `settings.get`, `Records.get` or `db.kept_rows`
  may be answered from earlier in the same page. If a page ever changes the data file through a *second*
  connection and then reads through the first, it would see the earlier answer. No page does this today; a
  restore swaps the whole file only when no page is open (0079).
- A kept read's rows are immutable `sqlite3.Row`s; a future caller that wants to change them must copy them
  (they all do today with `dict(row)`).
- Home still reads Things to do's due dates twice (once to the end of this week for its count, once to six days
  ahead for This week at a glance), and calendars and the bars under them each read their own window of history.
  Both are small; sharing them would change how those cards are put together.

## How hard it is to undo
Easy. Removing the two lines in `app.py` that call `db.keep_reads` and `db.forget_reads` makes every kept read ask
the file again; the one-go reads (`prime_rows`, the `GROUP BY` for the latest entry, `only=`) can stay or be put
back one by one. The ceilings in `tests/test_speed_0136.py` would then need raising to their old values.

## We should revisit this if
- `tests/test_kept_reads_0199.py` ever shows a page that differs with kept reads: a card depends on reading
  something twice within one page.
- A page needs to save through one connection and read the result through another.
- A page's count climbs back towards its ceiling: look for a card asking once per record again.

## Open questions for User 1
None. This changes nothing a household sees or does; it only makes pages ask the data file less.
