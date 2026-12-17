# 0248. Average a day between meter readings

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0244 (meter readings, `running`), 0124 (bars over time), 0109 (an equal table for every chart)

## In plain words
A meter's dots climb steadily, so a cold month or a new heater is hard to see in them. Under the dots, a service's
page now has **Average a day between readings**: one bar for each pair of readings next to each other, the rise
between them divided by the days between them, such as "15/11/26 to 01/12/26, 16 days: 11.27 kWh a day", with the
same values in a table. It says it is an average, not the amount on any one day, and not a bill or a cost.

## What we chose
1. **Only for a chart marked `running`.** Today that is meter readings. Odometer distance stays ruled out (0111).
2. **One bar per pair, never split into weeks or months.** Readings come at uneven times; spreading a rise over
   calendar months would invent amounts for days nobody read. Each bar's name is the first day of its pair, with the
   year ("16 Nov 26"), since readings can span years, and its full words give both days and the count of days.
3. **No bar where there is nothing to average.** A pair on the same day has no row. A reading lower than the one
   before says "lower than the reading before: not averaged", and the same number twice says "no change", each with
   the dashed empty box bars over time already use, so neither looks like a measurement. No reason is guessed (a
   new meter, a wrong reading).
4. **The same rows the dots use.** Only readings in the latest unit and inside the chosen dates; on the service's
   own page, only the latest readings it shows.
5. **Kept out of Analysis,** like the readings themselves.

## Why
Seeing usage change is the point of writing meter readings down. Plain division of two numbers the household wrote,
for the exact days between them, is honest; anything finer would be a guess.

## What else we considered
- **Bars per calendar month.** Refused: needs splitting a rise across months by assumption (choice 2).
- **A line of the averages on the dots chart.** Two scales on one picture are hard to read and to describe.

## Downsides
- Four years of monthly readings on "All dates" make a tall chart of about 48 bars; the 3-month and 1-year ranges
  stay short.
- An average over a long gap hides the peaks inside it; the words say it is an average.

## How hard to undo
Easy: remove `between_view` and its part of the template.

## Revisit if
Households ask for usage by calendar month, or a second running list arrives that should not show averages.
