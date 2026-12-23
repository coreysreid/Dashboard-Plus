# 0356. How closely they move together (on the Scatter plot page)

- **Status:** Accepted
- **Date:** 2026-12-23
- **Decided by:** Claude, building User 1's request for correlation plots (recorded in 0339 as "moving averages, correlation plots things like that"); the 10-day minimum, the word bands and the straight line are Claude's proposal
- **Builds on:** 0339 (Scatter plot), 0215 (Compare two measures, which measures are offered), 0218 (a note's days left out)

## In plain words
Decision (User 1): correlation plots were asked for as a later step (see 0339). Under the Scatter plot picture there is now one plain sentence, such as "Across 24 days they move somewhat (correlation 0.45)." It says how many days were used, how closely the two moved together in words, and the number beside it. With fewer than 10 days with both it gives no number and says "Not enough days with both to say." The page says right there that moving together does not show one causes the other.

## What we chose
- **One sentence, not a bare number.** Days used, then "closely", "somewhat" or "hardly at all", then the number rounded to two places. A negative number reads "in opposite directions, closely" (or "somewhat"); a negative number under 0.3 is "hardly at all".
- **The bands** are by size, ignoring the sign: under 0.3 hardly at all, 0.3 up to 0.7 somewhat, 0.7 or more closely.
- **The number is Pearson's r**, worked out in `core/analysis.py` (`pearson`, the same function Compare two measures uses) from the same days the dots and the table show: only days where both have a value, in the same day. A day with one value is left out, as before.
- **Under 10 days with both: no number**, only "Not enough days with both to say." A series that never changes (a constant) has no number either, and says so in words.
- **The same measures and left-out days as before**: private, health, money and running-total measures stay out, and days a note asked to leave out stay out.
- **One cause sentence**: the page's existing sentence, "A scatter plot shows two measures that moved together. It does not show that one caused the other.", now sits directly under the closeness sentence (it moved from the top of the results, so it is still said once).
- **A plain straight line** (least squares, `analysis.straight_line`) is drawn across the dots only with 10 or more days, named on the picture "Straight line through the dots" in the same way as the Smoothed line, and not drawn when no number is given. The table is unchanged.
- **Help** gains a bullet under Scatter plot.

## Why we chose it
- A coefficient alone means little to a household; days used and plain words say what it can and cannot support.
- Ten days is half the 20 days Compare two measures wants before it tests anything, because this is only a description of the dots on the page and never a test or a claim.
- It reuses the arithmetic already checked in `core/analysis.py`, so there is one Pearson in the program.

## What else we considered
- Spearman (rank) correlation or a p-value, as Compare two measures gives: more to explain, and left to that page.
- A grid of every measure against every other: too many comparisons for a household to read and would need a correction for checking many pairs; left for later.
- Always drawing the line: with a handful of dots it suggests more than it shows.

## What this costs us (the downsides)
- Pearson looks only for straight-line patterns; a curved relationship can read "hardly at all".
- A few odd days can move the number a lot, especially with 10 to 20 days; the sentence gives the count so a reader can see how little it rests on.
- The band edges (0.3 and 0.7) are a convention, not a rule of nature.

## How hard it is to undo
Easy. Remove the sentence, the line argument to `scatter_chart`, `straight_line` and `closeness_words`, the Help bullet and the test.

## We should revisit this if
- Households read the number as proof of a cause, or the words contradict what the dots show.
- People ask to compare more than two measures at once (a correlation grid).
