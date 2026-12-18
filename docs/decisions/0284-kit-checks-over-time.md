# 0284. A first aid kit's checks, counted as bars over time

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0124 (bars over time), 0125 (kit check calendar), 0241 (checked by the date the kit had)

## In plain words
A first aid kit's page showed its checks on a month calendar. Now it also links to **Kit checks** per month or
week: one bar each, counting the checks written down for that kit, with the same table under it. Over a year the
household can see at a glance how often each kit was looked at.

## What we chose
One `[[tables.kit_checks.bars]]` declaration: `per = "kit"`, `measure = "count"` by the day checked, by month or
week. It uses the bars code every other module uses; no new code. The module goes to version 1.1.0.

## Why
User 1 wants each list's records to be seen, not only read as rows, and graphing comes first in the plan. A count
of checks needs nothing guessed, and the calendar alone makes a year hard to take in.

## What else we considered
- **Bars of every kit together.** One kit at a time keeps each bar about that kit, like Home care's Work done.
- **Marking months with no check as late.** What your records did already sets checks against the date the kit
  had (decision 0241); a bar chart that called an empty month missed would say more than the records do.

## Downsides
- A month with no bar only means no check was written down; the page says so, and never calls it missed.

## How hard to undo
Easy. Remove the declaration; nothing is stored.

## Revisit if
- Households ask for all kits on one chart, or for training renewals drawn over time.
