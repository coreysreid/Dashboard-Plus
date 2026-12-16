# 0217. Days of the week: one measure by day of the week, with one honest test

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** DESIGN 10.3 ("day-of-week and month averages", and the guardrails), 0005 (standard library first),
  0109 (charts drawn on the server with an equal table), 0124 (bars over time), 0185 (the household's own "every entry
  is in"), 0215 (Compare two measures: the measures offered, empty days, the range choice)

## In plain words
Compare two measures now links to a second page, **Days of the week**. The household picks one thing it records day
by day, such as a pet's food put out or how often a routine was done, and sees its average on each day of the week,
as seven bars and in a table with the number of days behind each. One sentence says whether some days of the week
tended to be higher or lower, naming the highest and lowest, or that the difference could be chance. Nothing is said
until every day of the week has at least 3 days with a value.

## What we chose
1. **The same measures, dates and empty days as 0215.** Any measure Compare two measures offers, over the last 3
   months, the last year or all dates. A day with nothing recorded is left out, unless the household said every entry
   is in for those dates (the same statement, kept under the same name, so saying it on either page counts on both).
2. **The household's week order.** The days run from the household's first day of the week (Monday, or Sunday where
   that is the setting), as everywhere else.
3. **At least 3 days on every day of the week, and 20 in all.** Below that the page names the short days and shows
   only how many days each has: no averages, no bars, no sentence about a difference.
4. **One test, Kruskal–Wallis.** It compares ranks, so one odd day does not decide it, and it is one test across all
   seven days, so no correction for testing many is needed; the page says so. Its p value comes from chi-squared with
   6 degrees of freedom (the regularised upper incomplete gamma function, standard library only). At p below 0.05 the
   sentence names the days of the week with the highest and lowest average; otherwise it says there is no clear
   difference and the averages could be chance. A measure that is the same on every day it has says there is nothing
   to compare.
5. **Words, bars and a table that say the same.** Averages are shown with the middle value and the lowest and highest,
   each bar is a link to its row, and a fixed line says the page can't say why a day differs.

## Why
User 1 wanted more than a spreadsheet. "Do we feed more at the weekend?" or "is the bins routine done on the same
day?" are everyday questions a household can't easily see in a list, and DESIGN 10.3 names day-of-week averages as
part of Analysis.

## What else we considered
- **Comparing each day of the week with the others in turn.** 21 pairs invite chance findings; one test across the
  week is enough to say whether to look closer.
- **An analysis of variance (comparing means).** Thrown off by lumpy household numbers and odd days; ranks are safer.
- **Month-of-the-year averages.** Need several years of records to say anything; later.
- **A section on the Compare page.** That page is about two measures; one measure on its own page keeps both simple.

## Downsides
- The test says whether days differ, not which ones; the highest and lowest are named from the averages.
- A household that writes things down on some days and not others (a weekend catch-up) will show a pattern that is
  about the writing, not the thing. The caveat says so, and "every entry is in" is the fix.
- Weeks are not independent of one another; a slow drift over months can tilt the averages slightly.

## How hard to undo
Easy. One page, a few functions in `core/analysis.py`, nothing stored of its own.

## Revisit if
- Findings start feeding the question loop (DESIGN 10.2), or households ask for months of the year.
- Households often have one day of the week short of 3 days over a year (a sign the minimum is too strict).
