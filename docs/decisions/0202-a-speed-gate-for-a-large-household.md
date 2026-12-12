# 0202. A speed gate for a large household: 600 places five deep, 2,000 supplies

- **Status:** Accepted
- **Date:** 2026-12-12
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0136 (a timing tool and loose query limits), 0199 (reads kept for one page), 0049 (nested places),
  0103 (Set up my home); promotes Lane B's speed fixture (`workbench/drafts/speed_fixture/`)

## In plain words
We now test the program every time against an invented household with a lot of stuff: 60 people, 10 pets, 600
storage places nested five deep (room › cupboard › shelf › box › tub), 2,000 supplies and three years of using and
buying them. The test found four real problems, now fixed:
- **Places past the 500th were missing.** The Places list stopped at 500 and its "Next 50 rows" button then showed
  nothing; typing a place's name to find it missed those 100 places too. Now every place is listed and found.
- **Typing two words found nothing.** "Top shelf" did not find "Garage › Top shelf", and "supply 1234" did not find
  Example supply 1234 among 2,000. Now several words are found from the start of any word in the name, so a middle
  place name finds that place and everything inside it.
- **Set up my home was 44 MB.** Each storage spot's "Inside" list held every place, so 600 places made 360,000
  choices and the page took 2 seconds to build here (far longer for a browser to show). With more than 150 places,
  each spot's list now offers the rooms and areas and the spots in its own room, and says so; any place is still two
  moves away. The page is now 3.7 MB and builds in 0.17 seconds. A home with 150 places or fewer sees no change.
- **Lists asked once per row.** Naming each batch's place ("Level 1 › … › Level 5") asked the data file once per
  level, per row: 408 questions for one page of batches, 712 for the printed supplies sheet. Now a page reads what
  its rows link to in one go: 12 and 18. Every page shows exactly what it showed before (tested).

## What we chose
- **The fixture is made in the test, not stored.** Lane B's file is 745 KB of TOML. `large_household()` in
  `tests/test_speed_large_household_0202.py` builds the same 6,270 records from a few rules (checked once, while
  writing this, to give a dictionary equal to the file's in every field). Every name begins "Example" or "Level".
  The file stays in `workbench/` as Lane B left it, and nothing reads it.
- **Loaded once for the class.** `setUpClass` loads it through the shipped example loader (`apply_setup` and
  `load_records`, with normal checks and history) into a temporary folder, with the file's safe-save setting off, as
  `tools/time_pages.py` does. That takes about 9 seconds here; the whole file runs in about 11 seconds.
- **Query ceilings are the gate, time is a backstop.** Nineteen pages each have a ceiling on database questions,
  with room over what was measured and not growing with the household, and a 4-second limit (every page took under
  0.35 s here). Removing the read-ahead breaks four ceilings at once (checked by hand).
- **Same pages, proven.** Twelve pages (movements, batches at two offsets and sorted by place, the supplies sheet,
  Places, a record of each kind, Set up my home) are drawn with kept reads and read-ahead, then with both off, and
  must match. By hand, 100 pages of this household were also compared before and after the change: all identical
  except the four that were wrong (two searches, and the Places list past 450).
- **The fixes, in code:** `Records.every` reads every record a page at a time (the Places list, a place search and
  Set up my home's places and connections used to stop at 500); `Records.ancestors` reads through the page's kept
  reads (0199); `Records.prime` and `Formatter.prime` read a page's linked records in one go, with the places
  around a nested one one level at a time and the records a batch's own name mentions (only where reads are kept,
  so they never add a question); the sheet's linked rows use the same kept reads; `suggest` matches several words
  from the start of any word; a list's typed search narrows by every word (up to four), not only the first; Set up
  my home works out each place's room once and, above `MOVE_ALL_LIMIT` (150) places, offers shorter lists.

## Before and after
Database questions and milliseconds per page on the large household (best of three, this machine). Pages not in
the table were already well under their ceilings and did not change.

| Page | Questions before | Questions after | Ceiling | ms before | ms after |
|---|---:|---:|---:|---:|---:|
| Home | 43 | 43 | 55 | 14 | 15 |
| Needs attention | 19 | 19 | 30 | 12 | 12 |
| Stock list, any sort, any page | 6 | 6 | 12 | 5 | 7 |
| Stock item page | 15 | 15 | 25 | 8 | 8 |
| A place's page | 27 | 21 | 30 | 10 | 12 |
| Batches, one page | 408 | 12 | 20 | 16 | 12 |
| Movements, first or last page | 208 | 13 | 20 | 15 | 13 |
| Printed supplies sheet | 712 | 18 | 30 | 25 | 18 |
| Places, first page | 138 | 7 | 15 | 10 | 10 |
| Places, last page | 5 (empty) | 9 | 15 | 7 | 12 |
| Set up my home | 6 | 6 | 12 | 2,049 (44 MB) | 172 (3.7 MB) |
| Shopping list | 8 | 8 | 15 | 29 | 27 |

## Why we chose it
- A household that keeps a big house of stuff should find every place and supply, and see each page quickly.
  The fixture proved two of those were not true (places past 500, two-word search), which is worth more than speed.
- Reading a page's links in one go removes the questions that grow with the rows without changing any card, and
  it rides on 0199's kept reads, so it is dropped with them and never runs on a save.
- Generating the fixture keeps the repository small and the rules readable; a 745 KB file would be the largest in it.

## What else we considered
- **Copying the TOML to `tests/fixtures/`.** Simple, but 745 KB of repeated lines to review and keep, and
  no folder of that kind exists yet.
- **A saved database file to copy instead of loading.** Faster (under a second), but a binary file in a public
  repository, and it would not follow migrations.
- **Paging Set up my home or loading spot lists on demand with a script.** The page works without scripts (tested
  since 0103); two short lists keep that.
- **A full-text index for search.** The ordinary search is now right and fast at 2,000 supplies; an index would need
  a migration.

## What this costs us (the downsides)
- The test suite takes about 11 seconds longer here, perhaps 30 to 40 on a slow Windows CI machine.
- In a home with more than 150 places, moving a spot into a spot in another room takes two saves.
- Set up my home is still 3.7 MB with 600 places: each spot keeps its rename form. Fine on a computer, slow on an old
  phone.
- Several-word search finds a little more than before ("kidney beans" now finds "Red kidney beans"); that is the
  intent, but the order of suggestions can change.
- Not covered: realistic spread of items (all 2,000 are pantry), receipts, attachments, Money, Medical, a household
  with years of history in other modules (0136's tool covers that), and a real browser drawing these pages. The
  numbers are from one Linux machine.

## How hard it is to undo
Easy. Each part stands alone: remove the `prime` calls (pages ask per row again), put `store.page(limit=5000)` back
in `_paths` (and lose places past 500), put `any(word.startswith(q) ...)` back in `suggest._score`, raise
`MOVE_ALL_LIMIT`. The test file can be deleted.

## We should revisit this if
- A ceiling in `tests/test_speed_large_household_0202.py` fails: a page has started asking once per row again.
- A household has more than a few thousand places or supplies: `Records.every` reads them all for a path list.
- People with large homes find the two-step move on Set up my home confusing.
