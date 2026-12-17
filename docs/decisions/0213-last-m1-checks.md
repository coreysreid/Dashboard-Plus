# 0213. The last four M1 checks, and three gaps they found

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)

## In plain words
Four boxes on the first-version list had never been checked: backups, no error screens full of code,
nothing reachable from other computers, and the five M1 stories in `JOURNEYS.md`. All four now have
tests and pass. Walking the stories found three small gaps, now fixed: Stock in said "Saved kg", the
water card did not say who it is for or where the water is, and "Use by" did not show the date from last time.

## What we chose
- **Checks as tests** in `tests/test_server_m1_checks.py`:
  - The real program is started on a folder with a second backup folder: today's backup is in both
    when it starts, a close backup is in both after *Save and exit*, and the close copy holds a record
    added while it ran.
  - The one listening socket is bound to 127.0.0.1 (read from the socket itself, not only the setting).
  - A made-up fault shows the plain "Your data is safe" page with no code, file names or fault text, and
    its *Save a report* button writes a report file.
  - Every page reachable in one step from Home, the lists, the records, their calendars and timelines and
    every add form, for every example household, opens with no error and no "Traceback".
  - J2, J3 and J5 lines that were found missing are tested on a household made through the real wizard.
- **Stock in's saved name**: `record_name = "{item}: {reason}, {amount}[ {unit}]"` on Stock in and out, so
  *Save and add another* says `Saved "Rice: Bought or added, 2 kg"`, not `Saved "kg"` (the first text column).
- **Where the water is kept**: a supply rule may name `kept_at`, a link column. Home's water card now says
  "About 2.2 days of drinking water for 3 people" and "Kept at Laundry cupboard." It reads the batches that
  hold the counted stock, so water split over two places names both, and says when some has no place.
  The helper API's answer is unchanged.
- **"Remembered from last time"** (J2): a date field in labels.toml may name `last_time = "item"`. The Stock in
  form then shows "Last time: 24/12/26." under Use by for the item chosen, read from that item's newest batch
  with a use-by date, and updates when another item is picked. It is a hint only: the box stays empty.

## Why we chose it
- The roadmap asks for each box to be shown, not assumed. Tests keep them true after later changes.
- The use-by date is a hint, not a filled-in value, because earlier decisions never invent a use-by date: a
  wrong date filled in silently is worse than an empty box, and the real date is printed on the pack.
- `kept_at` and `last_time` are module-file keys, so People and Stock stay built from module files only (box 6).

## What else we considered
- Filling in the last use-by date: faster, but it would save a wrong date whenever it is not retyped.
- Checking every link on every page: about ten times slower for little more; one step from each starting
  page reaches every screen kind.
- Leaving box 11 to a person: the stories are mostly machine-checkable; only the feel of typing needs a person.

## What this costs us (the downsides)
- The new test file adds about 30 seconds to the test run, mostly the page walk.
- Home makes a few more database reads for the water card (one per counted table).
- The keyboard feel of J2 (typing the first letters, pressing Enter) is checked by form order only;
  it still needs a person, during check 3 of `docs/releases/M1.md`.

## How hard it is to undo
Easy: remove the two keys from the Stock module files and the matching lines in the loader and templates.

## We should revisit this if
- People type over the "Last time" date often, or ask for it to be filled in.
- The page walk becomes the slowest test file.
