# 0232. "Collecting a baseline" on What your records did

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** DESIGN 10.4 (the screen says "collecting your baseline" until two periods can be compared), 0185
  (a month is counted only on the household's word), 0216 (month against month), 0223 (What your records did)

## In plain words
On What your records did, a count for a whole month the household has counted, whose month before is not counted,
now reads "Thrown away or expired: 1 entry, collecting a baseline: October 2026 is not counted, so there is nothing to
set it beside." Before, the number stood alone and did not say why it had nothing beside it.

## What we chose
1. **Said only when this month is whole and counted** and the month before is not. A month still going on, or one
   not counted, keeps its own words.
2. **It names the missing month**, so the household knows which "every entry is in" would finish the comparison.
3. **No new rule for comparing.** Two whole counted months in a row are still needed (0216).

## Why
DESIGN 10.4 asks the screen to say what is still collecting a baseline. Without it a lone number looks finished.

## What else we considered
- **A separate list of counts collecting a baseline.** One clause beside the count it belongs to reads faster.
- **Comparing with the last counted month, however far back.** Months apart are not like for like, and 0216 chose
  months in a row.

## Downsides
- The line is longer for a household that counts only some months.

## How hard to undo
Easy. One clause in `outcome_month._counts`.

## Revisit if
- Households read the clause as a request to count every month.
