# 0230. Days of cover today on What your records did

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** DESIGN 10.4 (the monthly screen shows days of cover against target), 0109 (drinking-water chart and
  its working), 0223 (What your records did)

## In plain words
What your records did now has a part called **Days of cover today**: "Drinking water: about 2 days for 2 people and
1 pet; the aim is 3 days." The name links to the drinking-water page, which shows how the number is worked out. The
part says it is today's figure, shown the same on every month's page.

## What we chose
1. **Today's figure only, said plainly.** Past totals are not kept, so a month in the past cannot have its own
   number. The page says so rather than leave it out or guess one.
2. **The same sum as Home.** It uses `watch.supplies`, so Home, the water page and this part always agree.
3. **Beside the aim, never judged.** It gives the days and the aim side by side, and never says enough, short or
   behind.
4. **The household's own next step when it cannot be worked out**, such as telling the program how many people
   live here.

## Why
User 1 felt the dashboard read like a spreadsheet. DESIGN 10.4 lists days of cover against target for the monthly
screen, and putting it beside the month's wins and counts gathers what the records show in one place.

## What else we considered
- **Working out each past month's cover from Stock in and out.** Possible for items whose every movement is
  recorded, but counts typed over in a stocktake would make old months wrong without saying so.
- **Showing it only on the month still going on.** The page opens on last month, so it would almost never show.

## Downsides
- The same line appears on every month, which can read as if it belonged to that month despite the note.

## How hard to undo
Easy. One function and one part of the page.

## Revisit if
- Daily totals of supplies are kept (then each month can show its own days of cover), or households misread it.
