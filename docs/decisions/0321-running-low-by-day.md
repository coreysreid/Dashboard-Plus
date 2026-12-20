# 0321. Running low by day

- **Status:** Accepted
- **Date:** 2026-12-19
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0235 (days of cover drawn from the figures kept each day), 0236 (Running low kept each day), 0237
  (kept counts drawn as dots and a table), 0320 (Keep at least), 0119 (dots joined only across next-door days)

## In plain words
Needs attention now links to **Running low by day**. It shows, for the last 90 days, how many Stock items were below
their Keep at least on each day the Running low list was saved, as dots, with the same days in a table under it, newest
first, with how many had none left. A day with no dot was not saved because the dashboard was not opened that day; the
page says so and never counts it as 0. It shows counts only: no item names, amounts or prices.

## What we chose
1. **A page and no new storage.** `/attention/running-low-by-day` reads `outcomes.low_kept` (0236) for the last 90
   days. Nothing is added to the database, so there is no migration.
2. **Counts from what was saved.** Each day's count is the saved items whose list is loaded and neither health nor
   private. The "none left" figure is the saved one only when nothing that day was left out, and otherwise reads
   "not shown", so a hidden list is never hinted at by a number.
3. **Dots on a scale from 0, joined only across next-door days** (`charts.dot_chart(..., line=True, gap_days=1)`).
   Fewer than 2 saved days draws no chart and says so; the table still lists the day.
4. **Plain wording**: never "missed", never "nothing low" for an unsaved day, no verdicts, names, reasons or forecasts.
5. **Only where a list declares `running_low`.** Otherwise the page is a 404 and Needs attention shows no link.
6. **Not offered to Analysis (0215) and not added to the helper API.**

## Why we chose it
- The kept days existed since 0236 but only appeared as a sentence on a month; "are we getting low more often?" reads
  faster from a picture, as days of cover does (0235).
- Counts only keep the page free of what a household may not want shown on a shared screen.

## What else we considered
- **Drawing it on Needs attention itself.** That page is already long; one link keeps it short.
- **Naming the items.** 0236 keeps ids only so a rename or removal never leaves old names; counts need none.
- **Showing health or private lists' counts.** Even a count says something about them; they are left out.

## What this costs us (the downsides)
- A day the dashboard was not opened has no dot, so the picture can look calmer than the time was; the page says so.
- A day with a hidden or unloaded list's items shows a lower count and "not shown" for none left.
- Months before 0236 have nothing.

## How hard it is to undo
Easy. Delete the route and `low_kept_view` in `chart_pages.py`, the `running_low_kept.html` template and the link in
`attention.html`. Nothing is stored for it.

## We should revisit this if
- Households want the counts by item or group, or the saved days in Export my records.
