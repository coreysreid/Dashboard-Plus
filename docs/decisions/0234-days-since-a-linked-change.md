# 0234. Looking at the days since a change you linked to a note

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** DESIGN 10.2 (a Yes "may also choose whether later averages should treat the new period
  separately"), 0215, 0217, 0219 (the Analysis pages and their ranges), 0224 and 0228 (Could they be related?)

## In plain words
Once the household says a shift and a note may be related ("Pepper ate less from 21 October; we got a smaller
bowl"), the days before and after that shift are not like for like. Now Compare two measures, Days of the week and
When it changed offer one more range beside the last 3 months, the last year and all dates: **Since the change you
linked to a note (21 October 2026)**. When it changed also links to **Days of the week since this change**. Nothing
is changed for good: it is one more choice, and a Yes taken back takes it away.

## What we chose
1. **A range, not a rule.** The household chooses to look at the new period; the other ranges are unchanged, so
   no average quietly changes under them.
2. **Only after their Yes.** The household's own answer is what makes the shift's day a starting point. A shift
   no one linked to a note is never offered: the program does not decide the old days are wrong.
3. **The latest linked shift** in the measures on the page. On Compare two measures either measure's counts.
4. **The words say where it starts and why**, "Since 21 October 2026, when the change you linked to a note
   began", and never give a reason for the shift.

## Why
DESIGN 10.2 promised that a Yes could let later averages treat the new period separately. Before this, the only
way to see only the new days was to wait until the old ones fell out of "the last 3 months".

## What else we considered
- **Changing every average on the record's charts after a Yes.** Bigger, and an average that changes without a
  press is hard to trust.
- **Any start date the household types.** More general, but a date picker on every Analysis page is heavier, and
  the question this answers comes from a linked change.

## Downsides
- Only one starting point, the latest linked shift, is offered per page.
- The new period can be short; the pages' usual minimums still apply and say so.

## How hard to undo
Easy. `period` and `linked_change` in `web/chart_analysis.py`, one sentence on When it changed, no stored data.

## Revisit if
- Households want an earlier linked shift, or a start date of their own.
- They expect a Yes to change the averages on the record's own charts.
