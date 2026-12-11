# 0192. A fourth example household with years of records: the Nguyen household, made by a script

- **Status:** Accepted
- **Date:** 2026-12-11
- **Decided by:** Claude (technical decision delegated by User 1)

## In plain words
There is now a fourth made-up household, the Nguyens: two adults, a teenager, a grandparent, a dog and a cat,
with four years of records. The other three examples have only a few entries each, so their charts, calendars and
timelines look nearly empty. With the Nguyens, Biscuit the dog's weight chart runs over four years (up slowly, then
down after a vet-advised diet), the feeding bars and calendars have two years of entries with honest gaps, the
grandfather's Dose calendar has a year of doses beside his medicine plan, his visits run back three years, and the
bins, watering, car readings, home care and priced shopping all have years of history. Load it with
`python tools/load_example.py nguyen --data <an empty folder>`. It names no state, city or town.

## What we chose
- Lane B's draft (`workbench/drafts/demo_household/`, batch 23 item 125) is promoted. The generator is re-homed as
  `tools/make_demo_household.py` with the same fixed seed, so the same file comes out on every run; it writes
  `examples/households/nguyen.toml` (about 590 KB, 3,641 records). `--check` says whether the file is current, and a
  test fails if anyone edits the file instead of the script. Dates are written relative to today ("today-540"), as
  in the other examples, so the history always ends now.
- Brought up to date with today's modules: every table and column it writes was checked against today's
  declarations (the draft already loaded cleanly). Added, where they fit the story: a **Medicine plan** for each of
  Bao's two medicines (0184), so the Dose calendar shows planned times beside recorded doses; three years of
  **Doctor and other visits** (0181) for Bao and Ava, so a person's timeline pages back years (counted until Show,
  as for every private health list); Biscuit's **weight range** (21 to 27 kg, 0183), which the latest weigh-in sits
  inside; and the mechanic as the car's **roadside contact**. Left out on purpose: Month by month's "complete
  through" (0185) and Food and weight's checked weeks (0151), because both are the household's own word that its
  records are complete, not records; and food taken from Stock (0182), because the dog food is counted in bags in
  Stock and in grams when put out, which Stock refuses to convert.
- De-identified: the draft's `region` (an Australian state) is removed from `[setup]` and the summary, leaving only
  the country, which the seasonal checklists and currency need. Phones are only from the regulator's published
  fiction list for mobiles (0491 570 006, 110, 313, 737, 0491 571 266, 491); the draft's 0491 570 111 to 114 are
  not on that list and are gone. Emails are only example.com. A test checks the generated text for every Australian
  state and territory name, their short forms (NSW, Vic, Qld and so on) and every capital city.
- The tests that load every example household for a general rule (refunds, units kept with each entry, Review's
  Undo, record summaries, the sync stage 1 upgrade, "Do you know why?" never asking without checked weeks) now loop
  over `EXAMPLE_HOUSEHOLDS` in `tests/support.py`, which lists the folder, so a fifth household is covered without
  editing them. Tests that check one household's exact numbers keep their own lists.
- New tests (`tests/test_example_nguyen_0192.py`): the same output twice and equal to the committed file; no place
  names; phones and emails; every row loads with the modules it chose and no region; the weight chart's all-dates
  range starts more than three years back with 49 weigh-ins; Biscuit's timeline, paged back three years, shows
  weigh-ins in months three years ago; Bao's timeline shows a visit counted, its reason not shown.
- Page speed: `tools/time_pages.py` (0136) builds its own, larger synthetic household (three pets, five years) and
  never reads the examples, so it is unaffected and still passes. As a one-off check, its 29 pages were timed on
  the loaded Nguyen folder too: all answered 200, the slowest (a pet's page with panels) in 24 ms.
- Not added to the screenshots or the browser check (a follow-up below); `tools/make_screenshots.py` still makes
  the three-household gallery, and `docs/EXAMPLES.md` is unchanged.

## Why we chose it
- Charts, calendars, paging timelines and month bars cannot be judged with two entries; a household with years of
  plausible, gappy records shows them as a real household would see them.
- A script with a fixed seed is easier to keep correct than a 28,000-line file: it can be changed in one place when
  a module changes, and the test proves the file and the script agree.
- Listing the folder in the general tests means every example is held to the same rules automatically.

## What else we considered
- Generating the file at test time only and not committing it (the draft's suggestion for a large file): rejected,
  because `tools/load_example.py nguyen` should work for a person without running anything first, and 590 KB of
  plain text is small next to the screenshots.
- Keeping the state: rejected; decision 0188 already keeps state names out, and a demo needs only the country.
- Adding Nguyen to every test that names households: the exact-number tests describe one household's story and
  would only repeat the new file's own tests.

## What this costs us (the downsides)
- It is the largest example: loading it takes about 6 seconds, and the six general tests that now include it add
  about 35 seconds to the full test run.
- 590 KB of generated text in the repository; a module change that renames a column means re-running the script.
- The relative dates make the oldest records move forward each day; a screenshot of it would change daily.
- Lane B's draft stays in `workbench/` (Lane A does not edit it); its `make_demo.py` now differs from the tool.

## How hard it is to undo
Easy: delete `examples/households/nguyen.toml`, `tools/make_demo_household.py` and the new test file, and remove
their index rows. The general tests keep working from the folder listing.

## We should revisit this if
- The full test run gets noticeably slower, or a module change makes the script fail to load.
- User 1 wants it in the screenshot gallery or the browser check.

## Follow-ups
- Add Nguyen to `tools/make_screenshots.py` (Biscuit's weight over all dates, feedings by month, Bao's Dose
  calendar before and after Show, Spent per month) and to the browser check's 320px sweep. Not done here: it needs
  new screenshot stages and gallery text, and the lead regenerates screenshots.
- Lane B's draft folder can be removed from `workbench/` once Lane B is restarted (its item 180).

## Open questions for User 1
1. Is a fourth example with four years of records useful to you, and should it join the screenshot gallery in
   `docs/EXAMPLES.md`?
2. Should Food and weight's checked weeks be filled in for Biscuit, so "Do you know why?" can be shown on the diet?
   They are the household's own word that a week is complete, so they are left out for now.
3. Should the example keep a state or region at all? It is left out; the country alone drives the seasonal lists.
4. The fiction phone list we used is the one we understand the Australian regulator publishes for drama; the
   Smith example uses two numbers (0491 570 161 and 162) we could not find on it. Should someone re-check both?
