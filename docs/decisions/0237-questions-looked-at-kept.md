# 0237. Questions looked at, kept each day

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0104 ("Have you thought about…?" questions and their coverage count), 0235 and 0236 (figures kept
  each day Home is opened), Lane B's chart sketch "Readiness questions looked at" (workbench/drafts/charts)

## In plain words
The questions list says "12 of 18 questions looked at" for today only, so a household could not see what it had
reviewed over time. Now, each day Home or the questions list is opened, that count is kept for each list of
questions. The end of the list draws the last 90 days kept, with a table of the same counts, and What your records
did says, for the month shown, the count on the first and last day kept, such as "2 of the 18 questions that fit were
looked at on 11/12/26, the last day kept in December 2026, and 0 of 18 on 02/12/26, the first".

## What we chose
1. **One new core table, `core__looked_at_kept`** (migration 0020): one row per module per local day, the day's last
   count of questions that fit with a current answer, and how many fit. No answers or question words are copied.
2. **Kept when Home or the questions list is opened.** Home already works out every question to pick its cards;
   `questions.look` now returns each module's coverage from that same reading, so nothing is worked out twice. The
   list keeps the count it shows, so a day of answering is kept even if Home is not opened again.
3. **Counts, never a verdict.** The pages say "looked at" and that it is not how ready the household is, as the
   questions list already does.
4. **Dots joined only across next-door days**, on a scale from 0, with the same days in a table, newest first.

## Why
Lane B's fourth chart sketch asks "What have we actually reviewed together?" and needs month-end figures that were
never kept. Rebuilding past counts from answer history would need to know which questions fitted on each past day,
after settings and question files changed, which the program cannot know. Keeping what was shown is honest and cheap.

## What else we considered
- **Rebuilding from answer history.** Which questions fitted, and which answers had fallen due, change with settings
  and new question files; a rebuilt count could be wrong without saying so.
- **Keeping it by group.** More rows; the list already shows today's groups. Revisit if households ask.
- **A month-end figure only.** A household that opens the dashboard on the 2nd would never have one.

## Downsides
- A day the dashboard was not opened has no count.
- When questions are added in an update, "fit" rises, so a later count can look lower without anything being undone;
  the table shows both numbers.
- One small write a module each time Home opens.

## How hard to undo
Easy. Stop calling `outcomes.keep_looked_at`; the table can stay or be dropped by a later migration. `questions.look`
can stay, as `next_up` uses it.

## Revisit if
- Households want counts by group, or the kept counts in Export my records.
- A question file update makes counts jump and households find it confusing.
