# 0332. The Nguyen example household joins the gallery

- **Status:** Accepted
- **Date:** 2026-12-22
- **Decided by:** User 1 (the Nguyen household was built under decision 0192)

## In plain words
The Nguyen household, the made-up example with four years of records, now appears in the example gallery
(`docs/EXAMPLES.md`) with its own screenshots, next to the Smiths, the Garcias and Sam Taylor. Its pages show what
charts, calendars and timelines look like once a household has been using the program for years.

## What we chose
- Decision (User 1): "Yes, add it" (20 December 2026, answering whether the Nguyen example with four years of
  synthetic records should join the example gallery and the screenshots).
- `tools/make_screenshots.py` lists `nguyen` with an Australian date style and the featured records (Bao, Biscuit the
  dog, the family wagon). Besides the stages every household gets, Nguyen has two of its own, marked `only`: Biscuit's
  weights over all dates, and Biscuit's timeline. The gallery now says four households.
- `tools/browser_check.py` runs the 320 pixel width sweep and the emergency sheet check on the loaded Nguyen
  household, as it already does for Sam Taylor, so a page that is too wide only with years of records is caught.
- Nguyen's pet feeding log sheet runs to two printed pages (years of daily entries), so that one stage is not
  counted as a one-page sheet for Nguyen (`long_for`); the others still must fit on one.
- The data is unchanged (decision 0192): invented names, example.com emails, fiction phone numbers, no state or town.
- `tests/test_example_nguyen_0332.py` checks that it is in the gallery list, that every module it enables loads,
  that its screenshots exist, and that the file holds no real-looking identifiers.

## Why we chose it
- User 1 asked for it; years of records are the only way a reader of the gallery can judge charts and timelines.

## What else we considered
- Showing all of the Nguyen stages for every household: rejected, the other three have too few records to show it.

## What this costs us (the downsides)
- Generating screenshots takes longer, and the browser check runs one more household (about a minute).

## How hard it is to undo
Easy: remove `nguyen` from the lists in the two tools and regenerate the gallery.

## We should revisit this if
- The browser check or screenshot run becomes too slow.
