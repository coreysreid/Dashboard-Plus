# 0216. Month by month: bars and a whole month against the one before

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** DESIGN 10.4 (outcomes: "nothing is shown until there are at least two full periods to compare",
  "collecting your baseline"), 0109 (charts drawn on the server with an equal table), 0124 (bars over time), 0185
  (a month counted only on the household's word), 0190 (How worked out, the printable view)

## In plain words
Each count on **Month by month** now has one sentence under its title. Once two whole months in a row are counted, it
says the newer month's number against the one before, for example "November 2026: 1 entry, 2 fewer than October 2026
(3 entries)." Until then it says "Collecting your baseline", and how many whole months it has. Under the sentence the
same six months are drawn as bars, one per counted month; a month not counted yet has no bar and says so. Each bar
goes to its month in the list.

## What we chose
1. **Only whole counted months are compared.** The newest counted month that has ended is set against the month just
   before it, if that month is counted too. A month still going on is never compared, and a gap is never bridged
   (September against November would hide October).
2. **Counts only, in "more" and "fewer".** The sentence gives both numbers and the difference, or "the same as". It
   never says better, worse, reduced or saved: a count of jobs done going down is not the same kind of news as food
   thrown away going down, and the page has no way to know which the household wants. DESIGN 10.4's `good_direction`
   and percentages wait for the metrics part.
3. **Collecting your baseline.** With fewer than two whole counted months in a row, the sentence says a month is set
   against the one before once two are counted, and how many it has so far.
4. **Bars with the same words.** The months shown in the list, oldest first, as 0124's bars over time with a scale of
   whole entries. A counted month with nothing in it is a 0 with an empty box; a month not counted yet has no bar and
   "not counted yet", never a zero. Each bar is a link to that month's line in the list, which is its equal table.
   No chart is drawn while no month is counted.
5. **The printable view says the same sentence** under each count's table.

## Why
User 1 asked whether graphing was done, after the first version "felt like an Excel sheet". Month by month showed
numbers in a list; this is the first comparison DESIGN 10.4 promised, kept to what the household has vouched for.

## What else we considered
- **A percentage change.** Misleading on small counts (1 to 3 is "200% more"); the counts say it plainly.
- **Comparing with the same month last year.** Needs a year of counted months first; later.
- **Comparing a month still going on "so far".** Half a month against a whole one reads as a fall every time.

## Downsides
- One month against one month is noisy; a household may read meaning into a difference of one.
- A gap of one month not counted stops the comparison until two in a row are counted again.

## How hard to undo
Easy. Two small functions in `core/outcomes.py`, one sentence and one chart on two pages; nothing is stored.

## Revisit if
- DESIGN 10.4's metrics with a `good_direction` are built, or households ask for a longer comparison (three months
  against three).
- A count is added where the household's words already judge direction.
