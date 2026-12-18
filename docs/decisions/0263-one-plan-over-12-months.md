# 0263. One Money plan over 12 months

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0124 (bars over time), 0154 (Money plans), 0259 (A year in Money as bars), 0261 (one category per
  month)

## In plain words
The Money plan page compared one month at a time. Now, after **Show amounts**, a household can choose one of the
month's plans and press **Draw over 12 months**: a bar for each month's Money out recorded in that plan's group or
category, up to the month shown, with what the plan made available that month, or that there was no plan. A table
under it says the same: Planned, Money out recorded and Left in this plan for each month, worked out exactly as each
month's own page does, carried amounts included. So "are we always over on groceries, or was it one month?" has an
answer on one screen.

## What we chose
`records_ledger_plans.over_months` reads each of the 12 months: confirmed Money out in the plan's categories, the plan
that covered the month if any, and the carried amount, worked forward from the first month's `carried_into` with the
same rule. A month without a plan has no planned amount, never 0.00, and carries nothing on. The page offers only
plans shown on it, keeps the choice when moving to an earlier or later month, and draws nothing before Show.

## Why
A plan is useful when a household can see whether it fits month after month, not just this month. The records and
the arithmetic were already there; this only lines the months up.

## What else we considered
- **A page of its own for each plan.** One more address and Show to keep; the plan page already has the month,
  currency and Show.
- **A line of the planned amount over the bars.** The chart drawing has no second series yet; the table and each
  bar's words say the available amount instead.
- **Averages or a "usual month".** A judgement the household can make from the bars; it would also hide months
  without entries.

## Downsides
- The page reads the database once per month for the chosen plan (about 25 more questions), only after Show and a
  press.
- A month whose entries were never recorded looks low, as the page's coverage sentence already says.

## How hard to undo
Easy. Remove the section and the function; nothing new is stored.

## Revisit if
- Households ask to compare two plans together, or for more than 12 months.
