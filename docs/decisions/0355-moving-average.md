# 0355. Smoothed over N days (a moving average)

- **Status:** Accepted
- **Date:** 2026-12-23
- **Decided by:** Claude, building User 1's request for moving averages (22 December 2026); the choices of 7, 14 and 30 days and the half-window rule are Claude's proposal
- **Builds on:** 0215 (Compare two measures and which measures it offers), 0218 (a note's days left out), 0269 (Going up or down)

## In plain words
A new Analysis page, **Smoothed**, shows one thing you record day by day as dots, with a thick line over them that
evens out the ups and downs. You choose 7, 14 or 30 days. The page says plainly "Smoothed over 7 days", the line has
the same words written on the chart, and every day is also in a table below, so nothing depends on colour.

## What we chose
Project decision: a moving average is added as its own page, **Smoothed over N days** (`/analysis/smoothed`),
linked from Going up or down, with its own help section. It takes the same measure list, date choices and left-out
notes as the other Analysis pages.
1. **The window** is one day and the days before it, N days in all (a trailing average), N from a fixed list: 7, 14, 30 (default 7).
2. **Empty days** are skipped, never counted as 0. The average uses only the days that have a value.
3. **Half rule**: a point is drawn only when at least half the days of its window have a value, otherwise there is
   no point (and the table says so).
4. **Which measures**: exactly the ones Compare two measures offers, so private, health and money records and
   running totals are never listed.
5. **The chart** is the existing dots chart (`charts.dot_chart`) with an optional `average` line: thick, drawn over
   the dots, broken where days are missing for longer than the window, and named at its end. The table gives each
   day, its value and its average.
6. If fewer than two points can be drawn, the page says "Not enough days to draw a line smoothed over N days yet".

## Why we chose it
- A day-by-day value such as a weight or a feeding amount jumps about; an average shows the level without hiding the real values.
- A trailing window never uses days that have not happened yet and is easy to say in words.
- Reusing the measure list, the series and the chart keeps one set of rules for what Analysis may look at.

## What else we considered
- A centred window: it looks nicer but ends early and is harder to explain; rejected.
- Any number of days: more to get wrong for a household; a short list is enough.
- Adding a control to every chart: many charts are not offered to Analysis; one page is clearer.

## What this costs us (the downsides)
- A smoothed line lags behind a real change by about half the window.
- Sparse data (a weight every few weeks) gives few or no points at 30 days; the page says so.
- Correlation, the other half of the backlog item, is not part of this.

## How hard it is to undo
Easy: remove the page, its help section and the optional `average` argument; nothing is stored.

## We should revisit this if
- Households ask for other window lengths or a centred line.
