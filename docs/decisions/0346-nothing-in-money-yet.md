# 0346. "Nothing in ... yet." on Money's pages

- **Status:** Accepted
- **Date:** 2026-12-22
- **Decided by:** User 1 (one "Nothing in ... yet." wording on every page, 20 Dec 2026); Claude (the build, delegated by User 1)
- **Builds on:** 0198 (one wording for every empty list), 0325 (the same wording on Set up my home, Helpers and My views)

## In plain words
Money's own pages now say it the same plain way as the rest of the program. With no accounts they say "Nothing in
Accounts yet."; an account with no entries says "Nothing in Transactions for Everyday account yet."; an empty month or
year says "Nothing in Transactions for this month yet." or "... for this period yet."; a month with no plans says
"Nothing in Money plans for March 2027 in AUD yet." Bills and insurance's own list already said "Nothing in Bills and
policies yet.", and still does.

## What we chose
**Decision (User 1, 20 December 2026):** "one 'Nothing in ... yet.' wording on every page"
- Only the first sentence changes. Each page keeps the sentence after it ("Add an account first, then record its
  money in and out.") and its Add button.
- The lists of Money (Accounts, Money plans, Transactions, Moves, Tags) and of Bills and insurance already use
  decision 0198's wording and are not touched; a test now covers them.
- The month's calendar for Bills and policies keeps the calendar's own "Nothing recorded or planned in <month>."
  because that says something else: nothing falls in that month.

## Why we chose it
- A person learns one empty wording once; Money was the last place with its own.

## What else we considered
- Leaving "No plans cover March yet." as it was: it reads as a statement about cover, not an empty list.

## What this costs us (the downsides)
- "Nothing in Transactions for this month yet." is slightly longer than "No transactions this month."

## How hard it is to undo
Easy: plain text in five templates and one constant.

## We should revisit this if
- Households read "yet" on a past month as a promise that something is missing.
