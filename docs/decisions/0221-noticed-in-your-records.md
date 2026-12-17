# 0221. Noticed in your records: clear recent shifts, asked about

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** DESIGN 10.2 (detect, ask, remember, a budget of questions) and 10.3 (guardrails, correction for
  testing many), 0171 ("Do you know why?"), 0215 (which measures Analysis offers), 0218 (a note's days left out),
  0219 (When it changed), 0220 (Add a note about a day)

## In plain words
A new page, **Noticed in your records**, linked from Home and from When it changed, checks every thing a household
records day by day, for every pet, vehicle or routine, for one clear shift in its level. It lists up to 3 shifts that
began in the last 3 months, newest first, each with the same sentence as When it changed, the question "Do you know
what happened around" that day with **Add a note about** it, a link to When it changed, and **Not now**. A note
within a week of the shift answers it; Not now sets it aside, with Undo and **Ask again**. The page says how many
things were checked, and never says why.

## What we chose
1. **The same measures and rules as Analysis.** Every measure Analysis offers (0215: never private, health, money or
   running totals), for every record, over the last year, with "every entry is in" and left-out notes as the household
   set them (0218), and Pettitt's test as in 0219.
2. **Allowing for checking them all.** Holm's correction is applied over every measure checked, so with many pets and
   routines a shift must be clearer than on When it changed, where one measure is chosen on purpose. A shift also needs
   a week of days on each side.
3. **Recent and unanswered only.** Only a shift whose day is in the last 91 days. A note of the household's within a
   week of the day counts as an answer, so a shift already written about is not asked about.
4. **A budget.** At most 3 shown; the rest wait, and the page says how many.
5. **Not now, remembered by measure, record and day.** Kept in household settings (`analysis_noticed_set_aside`, the
   last 200), so a new shift on another day is asked about afresh. Only a shift on the page now can be set aside or
   asked again; anything else is refused as changed, with nothing saved. No core migration.
6. **On its own page, linked from Home.** Home only links; the checking runs when the page is opened, so Home stays
   as fast as before.

## Why
User 1 said the first version felt like a spreadsheet. A spreadsheet waits to be asked; this is the program
noticing something in the household's own records and asking about it, the "Notice, Look, Ask, Remember" in
`docs/VISION.md`, with the guardrails that keep it from crying wolf.

## What else we considered
- **A card on Home with the questions.** Checking every measure on every Home visit would slow Home; the link is
  enough until checks are kept between visits.
- **"No" and "That doesn't make sense" answers with plausibility topics (DESIGN 10.2).** No module declares topics
  yet; Not now covers "don't ask me about this" without claiming anything about the reason.
- **Benjamini–Hochberg instead of Holm.** DESIGN 10.3 allows it for large families, but Holm is already used by
  Compare two measures and errs on the side of asking less.

## Downsides
- With many records, Holm's correction can hide a modest real shift; When it changed on that one measure still finds it.
- Set-aside shifts are kept in settings, not as records, so they have no history and are not in Export my records.
- The page reads a year of every measure each time it opens.

## How hard to undo
Easy. One page, a settings key and no table.

## Revisit if
- Households want the questions on Home, which needs the results kept between visits.
- Modules declare topics for the plausibility gate, so nearby events can be offered as candidates.
