# 0267. A Collections total, only after Show

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** User 1 ("Yes, show a total", answering 0174's open question and 0210's question 1); Claude for
  how it is built
- **Builds on:** 0174 (Collections), 0210 (round five, question 1), 0121 (private lists and Show), 0071 (Show is a
  pressed button)

## In plain words
Collections never added anything up. Now the Collection items list links to **Total of your estimates**. That page
says nothing about money until the household presses Show; then it adds up Your value now of the items still owned,
in the household's currency, and says how many owned items have no estimate yet, so a blank is never counted as
zero. Sold and given-away items and deleted ones are left out. The sum is not a valuation, and the page says so.

## What we chose
A table may declare `estimate_total` with `amount` (a money column that is sensitive and never travels), `where` (one
choice of one choice column, here status = owned), a `title` and `entry` words. The module check refuses anything
else. Collections declares it on its items. `/t/<table>/total` shows the words and a Show button; Show is a POST with
the session check and adds up on that page only. Nothing keeps the sum, and it is not on Home, a sheet, a helper's
screen, the ordinary export or the order of any list.

## Why
User 1 answered the open question: show a total. 0174 set the conditions for one: only after Show, owned items only,
the count of items with no estimate beside it, in one household currency, never reaching Home, ordering, a sheet, a
helper or the ordinary export. A declaration keeps it in the module's files, as the other private sums are.

## What else we considered
- **The total on the list itself.** The list is opened often and is not private; a separate page keeps the sum one
  pressed button away.
- **Counting a blank as zero.** That would make the total look complete when it is not; the count of blanks says how
  much is missing.
- **A total of Bought for or Sold for.** Not asked for; the same declaration can add them later.

## Downsides
- The household currency is assumed for every estimate, since an estimate has no currency of its own.
- One more page and route to keep private.

## How hard to undo
Easy. Remove the declaration from collections/tables.toml; nothing is stored.

## Revisit if
- Households keep estimates in more than one currency, or ask for a total per collection.
