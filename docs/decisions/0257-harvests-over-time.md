# 0257. Harvests over time

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0076 (Vegetable garden), 0124 (bars over time), 0129 (garden jobs done per month), 0215 (Compare two
  measures)

## In plain words
The Vegetable garden kept every harvest but never showed them over time, so a household could not see how much a
planting gave or when it slowed down. Now each planting's page draws **Harvested per week** (or per month), the same
way a pet's food put out is drawn: kilograms, items and bunches are each drawn on their own and never added together
or converted, a harvest with no amount is counted and said apart, and a week with nothing written down says "nothing
recorded". Because it is an ordinary bars chart, Analysis offers it too, so a planting's harvests can be compared
with another measure or checked for a change.

## What we chose
One `[[tables.harvests.bars]]` declaration in the garden module: per planting, a sum of Amount in the harvest's Unit,
by week first and by month, with the verb "picked" and a caveat that only harvests written down are added up. No new
code; the garden module's version goes to 1.3.0.

## Why
Harvests were the garden's only measure with an amount and no chart. Seeing what a planting gave week by week is the
first thing a household growing food asks of these records, and the bars, their wording and their guardrails already
exist.

## What else we considered
- **Harvests per crop across plantings.** A crop is a record linked through the planting, and bars group only by a
  link or by a choice of the linked record; two hops would need new code. Each planting is usually one crop in one
  season, so per planting answers the question first.
- **Converting items or bunches to kilograms.** A tomato or a bunch has no fixed weight; converting would make figures
  up.
- **A count of harvests only.** It hides how much was picked, which is what a household wrote the amount down for.

## Downsides
- A household that harvests the same crop from two plantings sees two charts, not one total.
- Analysis and Noticed in your records may now look at harvests too; a harvest season ending can be noticed as a
  shift, which a household may already know about.

## How hard to undo
Easy. Remove the declaration; nothing new is stored.

## Revisit if
- Households ask for one total per crop, or for harvests on the garden's own page rather than each planting's.
