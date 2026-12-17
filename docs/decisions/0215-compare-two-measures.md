# 0215. Compare two measures: the first Analysis view, two day-by-day measures lined up honestly

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** DESIGN 10.3 (the Analysis module and its guardrails), 0005 (standard library first), 0109 (charts
  drawn on the server with an equal table), 0120 and 0145 (private and health lists), 0124 (bars over time), 0128
  (money only after Show), 0185 (the household's own "every entry is in"), 0197 (a running total such as an odometer),
  0214 (notes on charts)

## In plain words
Home has a new link, **Compare two measures**. It opens a page where the household picks two things it records day
by day, such as a pet's food put out and its weight, or how often a routine was done, and a range of dates. The page
lines the two up day by day and says, in one sentence, whether they tended to go up and down together, on the same day
or with the second one up to a week later. It says how many days that rests on, draws each day as a dot, and lists the
same days in a table. It never says one thing caused the other, and says nothing at all below 20 days with both.

## What we chose
1. **One correlation view, as DESIGN 10.3 asks for v1.** Pick two measures and a range (the last 3 months, the last
   year, all dates). Forecast error, change points and day-of-week averages wait.
2. **What can be compared.** Every `bars` rule (how often, or how much in one unit, per day) and every dots `chart`
   (a reading, averaged over the day in the latest reading's unit), per record. Left out: lists that are private or
   health records (0120, 0145), money and amounts marked sensitive (0128), bars read from history, and a dots chart
   of a table that another table's `compare` names as `running` (an odometer only climbs, so it lines up with
   anything over time).
3. **Empty days are left out, not read as 0,** because a day with nothing written down may be a day nobody wrote
   anything down. For a bars measure the household can say **every entry is in** from one date through another;
   inside those dates an empty day counts as 0. It is kept in `core__complete_through` (0185's statement) under
   `analysis.<measure>.<record>`, with Take this back and Undo, and only a person on this page can say it. A reading is
   never filled. A day with an entry in another unit, or with no amount, is left out of "how much", never converted
   and never read as 0.
4. **The arithmetic.** Spearman's rank correlation (ties share a rank) as the headline, because household numbers are
   lumpy, with Pearson's beside it in the table. The second measure is shifted 0 to 7 days (8 lags). A lag is tested
   only with at least 20 days with both and some change on each side. Its two-sided p value uses the t distribution
   with n − 2 degrees of freedom, computed with the standard library (a continued fraction for the incomplete beta
   function). Holm's correction is applied over the lags tested, and the page says how many were tested.
5. **The words.** The headline names the clearest lag that holds after correction ("When “A” was higher, “B” tended
   to be higher 6 days later: a strong association over 24 days."), else says there is no clear association over the
   same-day pairs, else says how many more days are needed. Strength in words: almost no, weak, moderate, strong. A
   fixed line under every result: it shows how the two moved together, and can't tell whether one caused the other.
   A measure that never changes (a count that is always 1 on the days it was done) gets "Nothing to compare yet" and
   points at **every entry is in**.
6. **Drawn and listed.** A scatter of the days used (no line through them), each dot a link to its row in a table of
   the same days, and a table of every lag with its days, both correlations and "Clear after allowing for every lag
   tested", "Could be chance" or "Not tested".

## Why
User 1 asked whether graphing was done, after the first version "felt like an Excel sheet". The charts so
far show one thing at a time; this is the first page that says something a spreadsheet would not say by itself, and
DESIGN 10.3 already set the guardrails. Lags of up to a week cover "food last week, weight this week" without testing
so many shifts that chance findings creep in.

## What else we considered
- **Pearson only.** Thrown off by one odd day; kept as a second column instead.
- **Every measure against every other, with Benjamini–Hochberg.** DESIGN 10.3 allows it, but it invites a list of
  chance findings with no question behind them. Later, once findings feed the question loop.
- **Counting empty days as 0 by default.** Simple, but a week of forgetting to write down would read as a week of
  nothing; the household's own word is needed (0185 made the same choice for months).
- **A statistics package.** Not needed for this much arithmetic (0005).

## Downsides
- The p value is an approximation for Spearman's correlation (exact tables exist for small samples); with at least
  20 pairs it is close.
- Lags overlap, so the 8 tests are not independent; Holm's correction is conservative there, which errs on saying
  less.
- Two measures that both drift over months (a pet slowly losing weight while its food was cut) will line up. The fixed
  caveat says so; removing the trend first is left for later.
- `exclude` notes (DESIGN 10.1) are not built, so no days can be left out by hand yet.

## How hard to undo
Easy. One page, one core file and no table of its own; the "every entry is in" rows sit in the existing
`core__complete_through` table under their own names.

## Revisit if
- Findings start feeding the question loop (DESIGN 10.2, guardrail 5), or `exclude` notes are built (guardrail 6).
- Households want monthly or weekly lining up, or a trend removed before comparing.
- A measure is added whose days are not the household's own days (a time zone question).
