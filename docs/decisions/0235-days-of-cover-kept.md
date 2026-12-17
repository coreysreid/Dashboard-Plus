# 0235. Days of cover kept each day

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** DESIGN 10.4 (days of cover against the aim on the monthly screen), 0109 (the drinking-water
  working), 0230 (Days of cover today, whose "Revisit if" was "daily totals of supplies are kept")

## In plain words
Home works out how many days the household's drinking water would last, but until now only today's figure existed:
a month in the past could not say how it went. Now, each day Home is opened, each supply's figure is kept beside its
aim. What your records did says, for the month shown, "In December 2026, the lowest was about 2 days on 02/12/26;
under the aim on 1 of the 3 days kept", and the water page ends with the last 90 days kept, as dots and a table.

## What we chose
1. **One new core table, `core__cover_kept`** (migration 0018): one row per supply per local day, the day's last
   figure, its aim and the people and pets it was worked out for. A later figure the same day replaces the earlier
   one. Nothing here is a record, so it is not on Review, in the change log or in Export my records.
2. **Kept when Home is opened**, from the same `watch.supplies` result Home shows, so the kept figure is exactly
   what the household saw. Most households open Home every time they use the dashboard.
3. **A missing day is unknown, never zero.** A supply with no figure (no people set) keeps nothing, and the pages
   count only the days kept.
4. **The month says its lowest and the days under that day's aim**, never "enough" or "short", and keeps today's
   figure beside it.

## Why
DESIGN 10.4 asks the monthly screen for days of cover against the aim; with only today's figure, every month showed
the same number with a note saying so. Keeping a few numbers a day is cheap and needs no guesswork.

## What else we considered
- **Working each past day out from Stock in and out.** Counts typed over in a stocktake would make old days wrong
  without saying so (0230).
- **Keeping it from the hourly backup check instead of Home.** It would also cover days the program ran without Home
  being opened, but the backup thread has no household day or modules loaded; Home is where the figure is made.
- **Keeping every change through the day.** More rows and no better answer to "how low did it get"; the day's last
  figure is what the household saw last.

## Downsides
- A day when Home was not opened has no figure, so a month can look better than it was if the low days were the
  ones not opened. The page says how many days were kept.
- One small write each time Home opens.
- Months before this version have no figures.

## How hard to undo
Easy. Stop calling `outcomes.keep_cover`; the table can stay or be dropped by a later migration. The kept figures are
not records, so nothing else depends on them.

## Revisit if
- Households expect a figure for days they did not open the dashboard, or want the kept days in Export my records.
- Other supplies (food, fuel) get days of cover, which this keeps already by table.
