# 0187. My views: use-by dates in the due table, and running costs month by month

- **Status:** Accepted
- **Date:** 2026-12-11
- **Decided by:** Claude (technical decision delegated by User 1); open questions for User 1 at the end
- **Builds on:** 0155 (My views), 0159 (private view titles), 0166 (Running costs and Due in one month), 0179 (This
  week at a glance); Lane B's My views re-walk (`workbench/reports/2026-11-30-my-views.md`, batch 26 item 150,
  `workbench/drafts/my_views/NOTES.md` and `PLAN.md`)

## In plain words
Lane B's re-walk asked for three things. Most of them were already built by decisions 0159 and 0166; this record
finishes the two pieces still missing. The **Due this month** table on My views now also lists use-by dates (a
tin of beans to use by 25 November), as Needs attention and This week at a glance already do, so it is truly every
date the household recorded. **Running costs** for a vehicle can now be shown **month by month** for this month and
the 11 before: one line a month, a total per month, and a total for the 12 months. The amounts stay private as
before: only a count until you press Show details, and never printed.

## What was already there (checked first)
- **Due this month** (decision 0166): a `due` panel of every list's due dates in this or next calendar month, from
  Things to do's own `checklist.tasks`. It did *not* read the use-by dates Needs attention watches, which This week
  at a glance (0179) does read. That was the gap.
- **Vehicle running costs** (decision 0166): the only shipped record of money actually paid is Money out with its
  optional Vehicle. Vehicles and Vehicle running log still keep dates, odometer readings and service *estimates*
  (quotes, private), not payments, and Bills and policies keeps a reminder's amount; none of them is counted. 0166
  totalled by category over a period, not month by month. That was the gap.
- **Private view title** (decision 0159): a view whose panel reads a private list, a list switched off or gone, or
  a newer definition, is called "Private view" on Home, My views, its page (closed, `?show=1` and after Show), its
  Change page, the browser title and print. Nothing more was needed; the new tests check it again with a private
  use-by list.

## What we chose
1. **One rule for watched dates that are not tasks.** `watch.expiring` gained an optional `until` day (the window
   ends there instead of the list's warning days). `watch.other_dates` returns the watched dates that are not
   Things to do's due dates (today: Household stock batches' use-by dates), through `expiring`, so the same
   `only_positive` (used up: no reminder), `where`, deleted-row and moved-reminder rules apply. This week at a glance
   now calls `other_dates` too, instead of its own copy of the filter, so the two can never disagree.
   `watch.kept_private` says whether a list's watched date is private (a private list, or a private date column).
2. **The due table.** Its rows are Things to do's due dates (as before) and the use-by dates falling in the chosen
   calendar month, sorted together, soonest first. A use-by row says "Use by" under What is due and "Household
   stock" under From, and links to the batch. A use-by date earlier this month reads "10/11/26, passed", never
   "late" (it is not a task), and one from before the month is left to Needs attention: the "N more late from
   before this month" line still counts only Things to do's tasks. The first and last day of the month are in, the
   day after is out. The panel exists while any switched-on list keeps a due or use-by date; a view saved earlier
   needs no change. The builder's help line says it includes "the use-by dates Needs attention watches".
3. **Private items in the due table.** No private list may keep a watched date today (the module check refuses it),
   so nothing private can reach the table. If that changes, or a date column is a private detail, the rows are
   counted ("2 private items also due") until the view's pressed Show details, never printed, and the view is
   "Private view" everywhere (0159), the same as 0166's rule for task lists. This week at a glance still leaves
   such dates out completely, as 0179 chose.
4. **Running costs month by month.** A seventh period for the Running costs panel, "Month by month: this month and
   the 11 before" (saved as `by_month`; the same whole calendar months as 0166's "This month and the 11 before").
   `records_ledger.costs_by_month` adds up the same confirmed, undeleted Money out linked to the vehicle as
   `costs` (one shared query), one block per currency, with every month in order. After Show the table has Month,
   Entries and Money out, one row a month oldest first, this month marked "(so far)", a month with nothing linked
   saying "Nothing recorded" (never 0.00 and never "missed"), then "All 12 months". Amounts use the household's
   usual money words ("1,234.50 AUD"), each account's own currency, nothing converted. Before Show the panel shows
   only the number of entries, and it is never printed, exactly as 0166.
5. **A phone fix found by the new 320px step.** On a phone a chart table's caption takes the full width (0159);
   that also stretched the screen-reader-only caption of the running costs table and pushed the page 32px wider
   than 320px after Show. A caption marked for screen readers only now stays 1px wide.
6. **Browser check.** The My views step now adds a month-by-month Running costs panel for the Smiths' Family car,
   opens the view at 320px, checks it is closed, presses Show details and checks 12 month rows and no sideways
   scroll.

## Why we chose it
- "Due this month" should mean every date the household recorded, the same set Home's week card and Needs attention
  use; reading them through one function keeps one meaning of each date.
- Lane B asked for paid costs by month; Money out is still the only honest source, and a period choice is the
  smallest change that a saved view and the builder already understand.
- Keeping 0166's privacy for amounts and 0159's for titles means no new privacy rule to learn.

## What else we considered
- **Listing a use-by date from before this month as late**: it is not a task, and Needs attention already shows it.
- **A separate "Running costs by month" source** in the builder: more choices for the same thing; a period is
  enough, and the source's words stay as 0166 tested them.
- **Bars for running costs by month**: 0124's bars do not draw money before Show, and a table reads the same on
  paper and with a screen reader; a picture can come later.
- **Counting Service estimates or Bills amounts as running costs**: quotes and reminders are not payments (0166).
- **Showing each month's count before Show**: it would show when the household spent on the car; only the total
  count is shown, as before.

## What this costs us (the downsides)
- Use-by rows can make the due table long in a month with a big shop; it still stops at 50 rows (Things to do and
  Needs attention have the rest).
- The due table's "late" line links to Things to do and does not mention use-by dates from before the month.
- Running costs month by month is in each account's own currency; a household with two currencies gets two tables.
- Show details still opens every private part of the view at once (0155).
- A household's typed view name is still shown for views with no private list, as 0159 chose.

## How hard it is to undo
Easy. Remove `other_dates`, `other_tables`, `kept_private` and `until` from `watch.py` (put the old filter back in
`home_week.py`), the use-by loop in `my_view_panels.due_view`, the `by_month` period, `costs_by_month`,
`costs_by_month_view` and its template lines. A view saved with `by_month` then says its choice is no longer
offered (0155's words) and nothing else changes; no stored data changed shape.

## We should revisit this if
- Households want use-by dates kept out of the due table, or a separate "Use by this month" panel.
- Households ask for running costs per distance, as bars, or for something other than a vehicle.
- A decision lets a private list keep a watched date: then check the closed count and Show again with real lists.

## Open questions for User 1
1. Should the due table include use-by dates at all, or only things to *do*? This record includes them, so "due
   this month" means every date you recorded, as This week at a glance does.
2. Is "passed" the right word for a use-by date earlier this month ("10/11/26, passed")? Other options: "used by",
   "expired".
3. Running costs month by month shows only the total count before Show. Would you rather see the count for each
   month before Show (it says when money was spent on the car, but not how much)?
4. A private view's own name stays hidden even after Show (0159). Do you want a way to show it once Show is
   pressed, on screen only?
