# 0219. When it changed: one measure's clearest shift in level

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** DESIGN 10.3 ("change-point detection: something shifted in June", and the guardrails), 0005
  (standard library first), 0124 (bars over time), 0214 (notes on charts), 0215 (Compare two measures), 0217 (Days of
  the week), 0218 (a note's days left out)

## In plain words
The Analysis pages link to a third page, **When it changed**. The household picks one thing it records day by day,
and the page finds the one day where its level shifted most and stayed there, such as a pet eating less from one week
on. If the shift is clear, one sentence names the day and the middle value before and after; otherwise it says there
is no clear shift. The months are shown as bars and in a table, and any note the household wrote within a week of the
shift is listed, with a line saying a note is not a reason.

## What we chose
1. **Pettitt's test, one shift.** It ranks the days (ties share a rank) and looks at every day the shift could have
   been, so it is one test with no correction needed; its approximate p value is 2 exp(-6K² / (n³ + n²)). Ranks keep
   one odd day from deciding it.
2. **Named only when clear and settled.** At least 20 days in all, p below 0.05, and at least 7 days on each side of
   the shift; a jump in the last few days is never named.
3. **Middle values, "around" and "up" or "down".** The sentence gives the median before and from the shift, with the
   number of days behind each, and never better or worse.
4. **Months as bars and a table.** Each month's average a day over the days with a value, the month of the shift
   marked in the table; every bar goes to its row.
5. **Notes near the shift, listed as notes.** The household's own notes on that record within a week of the day are
   listed, with "A note says what you wrote down, not why the level shifted". This is the first step towards the
   question loop's "gather candidates" (DESIGN 10.2), with no question asked yet.
6. **The same measures, dates, empty days and left-out days as 0215 to 0218.** "Every entry is in", Take this back
   and Undo return to this page; the form is now one shared piece for the pages about one measure.

## Why
User 1 wanted the program to say more than a spreadsheet. "When did Biscuit start eating less?" is the question a
household asks before a vet visit, and DESIGN 10.3 names change points as part of Analysis.

## What else we considered
- **Several shifts (binary segmentation).** More findings mean more chances of noise; one shift is what a household
  asks about first.
- **Comparing means with a t test at each day.** Testing every day would need a correction and is thrown off by odd
  days.
- **Asking "Do you know why?" at once.** That is the question loop's job (0171 did it for Food and weight); listing
  nearby notes is the safe first step.

## Downsides
- A slow drift can look like a shift; the caveat says so.
- Pettitt's p value is an approximation, a little generous for very short series; the 20-day minimum keeps it sound.
- Days are taken in order without regard to gaps, so a long gap in the records sits between two neighbouring days.

## How hard to undo
Easy. One page, two functions and no stored data.

## Revisit if
- The question loop is widened, so a clear shift becomes a question.
- Households ask for more than one shift, or for forecast error (DESIGN 10.3's remaining item).
