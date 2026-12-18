# 0285. Things lent out, counted as bars over time

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0073 (Things lent out), 0124 (bars over time), 0250 (back by the Due back date)

## In plain words
The Things lent out list now links to **Things lent** per month or week: one bar each, counting the things written
down as lent on a day in that period, with the same table under it. It is the whole list on one chart.

## What we chose
One `[[tables.loans.bars]]` declaration with no `per`: `measure = "count"` by the day lent, by month or week. It uses
the bars code every other module uses; no new code. The module goes to version 1.1.0.

## Why
User 1 wants each list's records to be seen, not only read as rows, and graphing comes first in the plan. The day
lent is required on every loan, so the count needs nothing guessed.

## What else we considered
- **Bars per borrower.** A chart about how often one named person borrows is a record about that person, and the
  household did not ask for one. The whole list says how much the household lends without pointing at anyone.
- **Things returned per month.** Returned on is blank until a thing comes back, and the bars need a date every row
  has. What your records did already counts things back by their Due back date (decision 0250).

## Downsides
- The bars say nothing about whether things came back; that stays on the calendar and What your records did.

## How hard to undo
Easy. Remove the declaration; nothing is stored.

## Revisit if
- Households ask for returns drawn as bars too.
