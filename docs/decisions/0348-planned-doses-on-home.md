# 0348. An optional line on Home counting today's planned doses

- **Status:** Accepted
- **Date:** 2026-12-22
- **Decided by:** User 1 (that it is wanted, as an option); Claude (how it is built, delegated by User 1)
- **Builds on:** 0184 (the plan's open question 6), 0329, 0347, 0120 and 0123 (private history never on Home, Show)

**Decision (User 1):** a count of planned doses on Home is "fine as optional" (18 December 2026).

## In plain words
Settings has a choice, **Planned doses on Home**, off until you choose it (and only offered when a medicine plan or a pet
treatment plan is switched on). When it is on and some planned times today have nothing written down yet, Home shows one
calm line such as "3 planned doses today, not recorded yet". It links to the plan list. It never names a person, a pet
or a medicine, and shows no time or amount. When nothing is planned and unrecorded, Home shows nothing at all. The
details stay behind **Show**, where they already were.

## What we chose
1. **A household choice, `plan_count`, off by default** (`on` or `off`, in Settings beside Review's keys), read only when
   Home is built; with it off nothing is worked out.
2. **What is counted:** every planned time today, for every person and pet with a plan, that is still "planned" or
   "Not recorded yet" by the same matching as the calendar (0184, 0329, 0347). A time a dose met, and a time a person marked
   not needed or missed, is not counted. So the line counts what is still open, and goes away by itself when the day is dealt with.
3. **A card, `planned-doses`, like the other Home cards:** it can be moved or hidden with Arrange Home, and is left out
   when there is nothing to say. Its wording is "N planned dose(s) today, not recorded yet", the phrase the calendar
   already uses; the second line says the details need Show.
4. **The link** goes to the first plan list that has an open time. The plan list says only counts until Show.

## Why we chose it
- User 1 asked for it as an option, and a count of today's open times is the smallest thing that is useful.
- A number cannot tell anyone which medicine someone takes, so it keeps the private-until-Show rule of 0120 and 0123.

## What else we considered
- **Naming whose doses.** Refused: names plus "medicine" on a screen anyone may see is exactly what Show protects.
- **Counting all planned times, recorded or not.** Lost: "3 planned" all day long is noise; a line that fades as the day is
  looked after is calmer. (A different count can be chosen later if wanted.)
- **Calling an old time "late".** Refused, as in 0184: no word that judges.

## What this costs us (the downsides)
- Someone who sees Home learns that a plan exists in the household and how many doses are open. That is why it is off until chosen.
- The line sums people and pets: it cannot say which, by design.
- The link goes to a list, not straight to today's day page.

## How hard it is to undo
Easy. Choose Off in Settings (a saved choice is ignored when no plan is switched on), or delete `web/home_plan_count.py`,
the Home card and the `plan_count` choice.

## We should revisit this if
- Households want the line for one person or pet only, or want it to include times already recorded.
