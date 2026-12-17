# 0255. The direction under a chart

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0109 (the first charts), 0119 (ranges and change words on a dots chart, a trend line deferred),
  0218 (a note's days left out), 0269 (Going up or down)

## In plain words
A pet's weight chart now says, under the change words, which way the weights tended to go over the dates shown, but
only when it is clear: "Across the 40 days with a reading here, it tended to go down: about 0.3 kg a month, from
about 6.05 kg to about 5.27 kg along the trend line. See Going up or down". A household that weighs a pet often sees
a slow drift where it already looks, without opening Analysis. Readings that only go up and down, or too few of
them, add nothing.

## What we chose
1. **The same test and guardrails as 0269**, over the chart's own dates: at least 20 days with a reading covering at
   least 28 days, the Mann–Kendall test and the Theil–Sen rate, a note's days left out as on the Analysis pages.
2. **Only when clear.** No sentence says "no clear direction" under a chart, so a chart never gains a line that
   says nothing.
3. **Full chart pages only**, and any My views panel that shows one; a record's own page keeps its short view.
4. **Any dots chart Analysis offers**; a running total such as a meter or odometer never gets it.
5. A link to Going up or down with the same dates.

## Why
0119 left a trend line for when the guardrails existed. Pet weights are the chart households check most, and a slow
loss is the change they most want to catch; the chart is where they look.

## What else we considered
- **Drawing the trend line on the dots.** A line drawn to the edge invites reading it forward; the sentence stops
  at the last reading.
- **Saying "no clear direction" every time.** It adds a line to every chart that tells the household nothing new.
- **Bars over time, such as food put out.** Their days are counts or totals with empty days left out unless the
  household says every entry is in, which the chart page doesn't offer; Going up or down does.

## Downsides
- The sentence comes and goes as the range changes, which may surprise a household comparing ranges.
- Days next to each other are often alike, so the test is more confident than it should be (0269's caveat, linked).

## How hard to undo
Easy. Remove the `trend` part of `dots_view` and its line in `_dot_chart.html`.

## Revisit if
- Households read the sentence as a health judgement, or ask for it on bars too.
