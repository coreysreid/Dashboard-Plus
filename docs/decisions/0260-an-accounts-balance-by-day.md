# 0260. An account's balance by day

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0109 (charts drawn on the server with an equal table), 0119 (dots, and a fitted scale that says it
  does not start at 0), 0147 (Money accounts, amounts only after Show)

## In plain words
An account's page lists its entries newest first with the balance after each, once someone presses **Show
amounts**. Now, after Show, the page also draws the balance as dots: one dot for each day with an entry, at the
balance at the end of that day, for the year up to the newest entry. Pressing a dot goes to that day's last row in the
table. A credit card or loan is drawn as what is **owed**, so a higher dot means more owed, and the dot's words say
"owed" or "in credit" just as the table does. If any dot is below zero (an account below zero, or a card in credit),
the scale fits the dots and says plainly where it starts. Fewer than two days draws nothing. Before Show nothing is
drawn, as before.

## What we chose
`ledger_pages._balance_picture` takes the entries the page already worked out, keeps the last counted entry of each
day, keeps the 366 days up to the newest, and draws them with the existing dot chart (no line between dots). Each
table row gets an id so a dot can link to it. Entries dated before the account's starting date are not counted and
are not drawn. No new stored data.

## Why
A household asking "are we going backwards?" reads it far faster from a picture than from a long list of balances.
Every number was already on the page after Show.

## What else we considered
- **A line joining the dots.** A balance stays the same between entries and jumps on the day of one; a sloping line
  would suggest money draining or arriving between days.
- **A dot for every entry.** Several entries on one day would crowd one spot; the end of the day is the balance a
  statement shows.
- **Drawing a card's balance below zero as it is stored.** Correct, but a card owed 250 would sit under the axis and
  read as "minus"; the table already says "owed", so the picture does too.
- **Every day since the starting date.** A long account would draw thousands of dots; a year answers the usual
  question, and the table still has everything.

## Downsides
- An entry not yet recorded makes the balance on later days wrong, just as in the table.
- Older entries than a year are only in the table.

## How hard to undo
Easy. Remove the picture; the table is unchanged.

## Revisit if
- Households ask to choose the dates, or to see two accounts together.
