# 0339. Scatter plot: choose the across and the up

- **Status:** Accepted
- **Date:** 2026-12-22
- **Decided by:** User 1 asked for it; Claude chose how (technical decision delegated by User 1)
- **Builds on:** 0004 (charting library, superseded by 0109), 0109 (charts drawn on the server), 0139 (strict script rules), 0215 (Compare two measures), 0218 (leave days out)

## In plain words
Decision (User 1): "I'd like to also add other graphing methods to scatter plots, etc and let users choose the x and y values. Long term I'd like more advanced analytics options as well. Moving averages, correlation plots things like that." This is the first step: a new Analysis page, **Scatter plot**. Pick one thing for across and one for up, and optionally the dates. Each day that has both is a dot, and the same days are in a table under it. The page says how many days have both and that two things moving together does not show one caused the other.

## What we chose
- **A page at `/analysis/scatter-plot`**, linked from Compare two measures, Help ("Help with this page" opens its section on Charts and bars) and the 320px and accessibility sweep of the browser check.
- **The same choices as Compare two measures**: the very same list (`chart_analysis._choices`), so private, health, money and running-total measures stay out, as does everything Analysis hides now. The same date choices as the other Analysis pages.
- **One dot per day where both have a value**, the same day only (no days later). A day with nothing written down is left out, unless the household said every entry is in on Compare two measures; days the household asked to leave out (0218) are left out and listed.
- **Words**: "Only N days have both." (or "Only 1 day has both.", "No days have both."), a one-sentence description of the chart with the number of dots, and "A scatter plot shows two measures that moved together. It does not show that one caused the other."
- **A plain table** of the same points, three equal columns (day, across, up), each dot linking to its row, one card per row on a phone. It works without the picture and for screen readers.
- **No new library.** The drawing is the existing server-made SVG `charts.scatter_chart` that Compare two measures already uses (decision 0109 replaced ECharts for the charts, and the program ships no ECharts file), so the strict script rules need no change and there is no script on the page.
- **Same measure twice is refused** in words: one against itself is only a straight line.
- **No correlation number, no line drawn through the dots, no moving average.**

## Why we chose it
- It reuses what Analysis already checks (which measures, which days, which units are never mixed), so a second set of rules cannot drift.
- Server-drawn SVG keeps the page working with scripts off, in print and in high contrast, like every other chart.

## What else we considered
- Bringing ECharts back for this page: a few hundred kilobytes of script and a rule change for one chart; decision 0109 chose against it for charts like this, so no.
- Letting a measure be plotted against a later day (a lag) as Compare two measures does: left to Compare, to keep this page simple.

## What this costs us (the downsides)
- Dots that land on the same spot are drawn once over the other (all are in the table).
- "Only N days" is said however many days there are; with hundreds of days "Only" reads oddly.
- No hovering or zooming, as with every chart here.

## How hard it is to undo
Easy. Remove `chart_scatter.py`, `analysis_scatter.html`, the import at the end of `chart_analysis.py`, the link, the Help section and the test.

## Later
Not built yet, and asked for by User 1: **moving averages** (a line through a measure's days, with the window said in words) and **correlation plots** (a number or grid showing how closely measures match, with the same guardrails as Compare two measures: a minimum number of days, never a cause).

## We should revisit this if
- People want to plot more than two measures or choose a different kind of chart on this page.
- The size of the dots or the number of days makes the picture hard to read.
