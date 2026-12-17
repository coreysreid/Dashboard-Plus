# 0220. From a chart to Analysis, and a note about a shift

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** DESIGN 10.2 (the question loop: ask, remember) and 10.3, 0124 (bars over time), 0171 (the first
  "Do you know why?"), 0214 (notes on charts), 0215 (Compare two measures), 0217 (Days of the week), 0218 (a note's
  days left out), 0219 (When it changed)

## In plain words
A chart now ends with **Look closer in Analysis: Days of the week · When it changed · Compare with something
else**, each opening that page about the chart's own measure for the same record, so a household goes from a pet's
weights to "when did it change?" in one step. When When it changed finds a clear shift and the household has no note
within a week of it, the page asks **Do you know what happened around** that day, with **Add a note about** that day:
the record's own note form with the record and the day already filled in. Nothing is saved unless the household writes
a note, and the page says it is fine not to know. A note marked to leave its days out now says "left out of
Analysis", since all three Analysis pages honour it.

## What we chose
1. **Links only where Analysis offers the measure.** The links come from the same list Analysis uses
   (`analysis.measures`), so a private, health, money, private-amount or running-total chart never gets them. They show
   under a chart that has something to show; an empty chart, and the group parts of a private chart, get none.
2. **The chart's own record.** The links carry the measure and the record (`first=<measure>:<record>`). Days of the
   week and When it changed open with the result; Compare two measures opens with that measure chosen and the second
   left to the household, with no error.
3. **A question, never a reason.** The question is asked only after a clear shift (0219's rules), only for a record
   that has a notes table, and only when no note of the household's is within a week. It suggests no reason, mines no
   free text and offers no list of candidates. The note form is the ordinary one (0214): the household can change the
   day, write across several days, or leave its days out of Analysis.
4. **Nothing stored for the question.** It is asked on a page the household opened on purpose, so "No" and "Not sure"
   need no record: closing the page is the answer. A note written from it is an ordinary dated note, shown on the
   record's charts and listed by When it changed as a note near the shift.
5. **One shared piece.** `_analysis_links.html` is included under the dots chart and under bars over time, so My
   views and record pages show the same line.

## Why
User 1 felt the program read like a spreadsheet. The Analysis pages only help if a household finds them from the
chart they are already looking at, and a shift is the moment a household most wants to write down what happened.

## What else we considered
- **Asking "Do you know why?" on the record's own page, unprompted (DESIGN 10.2 detect).** That needs a budget for
  questions, a record of answers so nothing is asked twice, and the plausibility gate; 0171 does it for Food and weight
  only. Asking on a page the household chose to open needs none of that.
- **Offering nearby events as candidates.** No event is declared plausible for a measure yet, and Lane B's notes warn
  against suggesting reasons from free text.
- **Links on every chart, even when Analysis has too few days.** The Analysis pages already say how many more days
  they need, so the links show as soon as the chart has something.

## Downsides
- One more line under every chart that Analysis offers.
- The question is not on the record's own page, so a household that never opens When it changed is never asked.

## How hard to undo
Easy. One shared template, one function, one early return in Compare two measures and no stored data.

## Revisit if
- The question loop gets a question budget and remembered answers, so a shift can be asked about on the record's
  own page.
- Households ask for the links on the Home page's charts or in printouts.
