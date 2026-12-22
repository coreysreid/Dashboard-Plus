# 0333. Stock: a day on Count this batch, and Review says what accepting will do

- **Status:** Accepted
- **Date:** 2026-12-22
- **Decided by:** User 1 (what), Claude (how; technical decision delegated by User 1)
- **Builds on:** 0053 (batches), 0070 (stocktake corrections), 0160 (stock out and the day a batch came in), 0205
  (Lane B's Stock drafts), 0324 (On order)

## In plain words
**Count this batch** now asks which day you counted, with today filled in, so a count done earlier can be
recorded for that day. On **Review**, a suggested Stock in says "If you accept, it will say 6 tins", and a
**Change then accept** button lets you fix the amount or the day before it is saved.

Decision (User 1, 18 December 2026): "a day on the count" yes, and "the new amount on Review" yes: "Count this batch
asks for the day, today filled in. Review shows 'If you accept, it will say 6 tins' and offers Change then accept."
The split across batches, the double-arriving receipt and linking On order to a bill are later pieces.

## What we chose
- **The day on a count.** The count form has a day (today by default). A day after today is refused with "The day is
  after today. A count is for something you have already counted: pick today or an earlier day." The day is saved as
  the date of the one stocktake correction, as before.
- **No guessing about earlier days.** A batch's amount is the sum of its movements, so an earlier-dated correction
  changes totals exactly as a later one would. But the amount the batch held on an earlier day cannot be known
  from a count, so a count dated **before the batch's latest stock in or out** is refused: "The day is before 18/12/26,
  the last time stock came in or went out of this batch. Pick 18/12/26 or a later day." (`Records.check_count_day`.)
  An earlier count therefore never reorders or corrupts later movements.
- **Review's sentence.** A waiting Stock in to an item already there shows "If you accept, it will say 6 tins": the
  item's amount now plus the suggested amount, in the item's own unit. It only reads; nothing is saved.
- **Change then accept** (`web/review_change.py`) opens a small page with the amount and day filled in. Saving it
  checks them (an amount above 0, a real day not after today), writes them on the waiting suggestion with an audit
  entry, and accepts it through the usual accept path, so the checks, history and Undo are the same.

## Why we chose it
- It is what User 1 answered. Refusing the unsafe case is simpler and safer than rebuilding history from a guess.

## What else we considered
- Allowing any earlier day and re-ordering movements: rejected, the batch's amount on that day is unknowable.

## What this costs us (the downsides)
- A count for a day before the latest movement has to be done today or on the last movement's day.
- The sentence is shown only for a Stock in to an item already there, not for a new item or a Stock out.

## How hard it is to undo
Easy. Remove the day field and `review_change.py`; no stored data changed shape.

## We should revisit this if
- Households keep wanting to count for days before a later movement, or the sentence confuses a Stock in that
  shares a Review batch with a new item.
