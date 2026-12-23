# 0345. A receipt for goods still on order

- **Status:** Accepted
- **Date:** 2026-12-22
- **Decided by:** Claude, as a proposal that User 1 has not yet confirmed (a receipt row for goods on order offers "Mark it Received instead" or "Keep it as a separate purchase"). User 1 recorded that linking an order to a bill or bank line is later still (BACKLOG, 2026-12-18)
- **Builds on:** 0324 (Stock On order), 0105 (receipts on Review), 0162 (a check held until answered), 0164 (checks
  read under the write lock)

## In plain words
If a receipt row on Review is for something you still have on order, Review now says "This looks like the order from
<date>: 6 tins expected 12 Mar." and gives two buttons: **Mark it Received instead** and **Keep it as a separate
purchase**. Neither is chosen for you, and plain Accept is held until you choose, so the same tins are never counted
twice.

## What we chose
- **A match is** a suggested bought Stock in for an item already in Stock, with an order for that item still on order
  in the unit the item is counted in now. With several orders the one of the same amount comes first, else the soonest
  expected. Rows that depend on a new item above them are not matched.
- **Mark it Received instead** saves the Stock in through Received (the receipt's amount and day, no price), marks the
  order received and accepts the row as that Stock in, all in one transaction. The button carries the order and its
  revision: if the order changed since the page was read, nothing is saved.
- **Keep it as a separate purchase** is Accept with the match answered, as Save as entered answers a gentle check
  (decision 0162): the Stock in is added and the order stays on order.
- **The hold sits in the same place as gentle checks** (`proposals._unanswered`, under the write lock), so Accept
  all, Accept ticked and a second window are held too, with the row's reason saying what to do.
- A second press of either button finds the row already decided and adds nothing.

## Why we chose it
- A purchase that arrives is the commonest way an order and its receipt both reach Stock; asking once is cheaper than
  finding a doubled count later.
- Using the existing hold keeps one rule for "a row waits until you answer".

## What else we considered
- Marking the order received automatically when a receipt matches: it is a guess, and User 1 asked for a choice.
- Matching by the receipt's words: only the item, the amount and the order are compared, never the receipt's text.

## What this costs us (the downsides)
- A second delivery of the same item needs one extra press (Keep it as a separate purchase).
- A receipt line the helper could not match (choose the item on its own page) is not offered this yet.
- Marking Received instead saves no price; the order's page or the Stock in can take one afterwards.

## How hard it is to undo
Easy. Remove the match from `_unanswered`, the route and the two buttons; orders and Stock ins are ordinary records.

## We should revisit this if
- Households receive the same item in parts, so that keeping a separate purchase is pressed often.
