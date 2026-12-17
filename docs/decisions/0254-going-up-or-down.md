# 0254. Going up or down

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0119 (trends on the dots chart, a trend line deferred), 0215 (Compare two measures and its
  guardrails), 0218 (a note's days left out), 0219 (When it changed), 0220 (links from a chart)

## In plain words
A new Analysis page, **Going up or down**, looks at one thing you record day by day and says whether it tended to
rise or fall over the dates you choose, and about how fast: "“Pet A: Weight” tended to go down across 64 days with a value: about
0.12 kg a month, from about 4.6 kg to about 4.35 kg along the trend line." It answers the question a slow drift
raises, such as a pet gaining weight a little each month, which When it changed (one shift in level) does not. It
says nothing below 20 days with a value or over less than four weeks, a few odd days barely move it, and it never
says why or that it will carry on. Every chart Analysis offers links to it.

## What we chose
1. **The Mann–Kendall test** for a steady rise or fall: every pair of days counted by which is higher, ties allowed
   for, the normal approximation with a continuity correction, p below 0.05. One test, so no correction for testing
   more.
2. **The Theil–Sen line** for the rate: the middle of every pair of days' change a day, using each value's real
   date, so weekly weigh-ins and daily feedings both give a rate a day.
3. **The guardrails of 0215**: at least 20 days with a value, and those days must cover at least 28 days from first
   to last before a direction is named. The rate is said a week, or a month once the days cover 60 or more, to
   about three figures.
4. **The page works like When it changed**: the same dates, the months as bars and in a table, the household's
   "every entry is in", a note's days left out, a link to When it changed, and a fourth link under each chart.
5. Standard library only.

## Why
0119 left a trend line for when the guardrails existed. They do now, and a pet's weight drifting over months is the
most common question a household asks of its charts. Both methods are rank-based, so a mistyped reading or a single
odd day cannot make a trend on its own.

## What else we considered
- **A least-squares line and its test.** One wrong reading pulls it, and its test assumes values spread evenly
  around the line.
- **A trend line drawn on the chart itself.** Drawing it invites reading it forward; the sentence keeps it to the
  dates looked at.
- **Asking about trends on Noticed in your records.** A drift has no day to ask "what happened around", so it waits
  for a question that fits.

## Downsides
- Days next to each other are often alike, which makes the test more confident than it should be; the caveat says
  so, and the 28-day span keeps a short run from counting.
- A single shift in level also tests as a trend; the page links to When it changed for that.
- Every pair of days is compared, so about four years of daily values take about a second.

## How hard to undo
Easy. Remove the page, its template and the fourth chart link; `analysis.trend` stays unused.

## Revisit if
- Households read the rate as a forecast, or a measure with many years of daily values makes the page slow.
