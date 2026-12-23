# 0370. Stock: use across batches in one reviewed step

- **Status:** Accepted
- **Date:** 2026-12-23
- **Decided by:** User 1 (what), Claude (how; technical decision delegated by User 1)
- **Builds on:** 0053 (batches), 0160 (stock out and the day a batch came in), 0205 (open question 2), 0324 (On order),
  0333 (a day on Count this batch)

## In plain words
Using more than the oldest batch holds is no longer a dead end. If you use 3 tins and the batch to use first holds 2,
Stock in and out shows a step: "This takes 2 from the batch used by 01/05/27 and 1 from the batch used by 01/11/27.
Use the oldest first." Press **Confirm and record** to save it, or **Go back** to change it. Nothing is saved before
you confirm, and one **Undo** takes every part back together.

Decision (User 1, 18 December 2026): "reviewed split across batches: yes". Before this, 0053 refused such a use and
asked for it batch by batch, so as never to split silently.

## What we chose
- **When it shows.** A Stock out with no batch chosen, larger than the oldest batch but not larger than all the
  batches it may use. A use that fits the oldest batch is saved as before. A use larger than the total still says
  "only N left".
- **The parts.** Oldest known use-by first, batches with no date last (as 0053). Only batches that had stock by the
  Stock out's day are used (0160); a batch that came in later is left out, and if what is left is too little the
  existing refusal about earlier days stands.
- **A chosen batch means that batch.** Typing or choosing one under Which batch is never split.
- **Nothing silent.** The step always shows the parts and waits for **Confirm and record**. It shows amounts and
  use-by dates only: never a price or cost.
- **One operation.** Confirming saves one ordinary Stock out per batch (same checks, totals and history as any) in
  one transaction, with a one-use number: a second press (a double click) returns the first result and saves
  nothing more. The page after says what was saved and offers **Undo**, which deletes every part together (kept in
  history, as every delete is). Undo is refused, changing nothing, if a part changed since.
- **A stale step is refused.** The step carries what it showed (each batch, how much it takes, how much it held).
  If a batch changed meanwhile, or the use now fits one batch, Confirm saves nothing and says to check again.
- **In history.** Each part is a normal Stock out, so Recent activity and the item's history show each one, and the
  first part's history also reads "used across batches: 2 tins from ... and 1 tin from ...".
- **How.** `Records._choose_batch` now raises `NeedsSplit` (a kind of ValidationError with the same words as before) with
  the parts, so the program interface, imports and anything else that is not this page refuse exactly as before.
  Only the Stock out form's save catches it and shows the step (`core/stock_split.py`, `web/stock_split_pages.py`).
  Works without scripts: plain forms.

## Why we chose it
- It is what User 1 answered, and it removes a dead end without making a guess in secret.
- Reusing the ordinary create path keeps every rule (day, unit, totals) in one place.

## What else we considered
- Splitting automatically with no step: rejected, 0053's reason stands (harder to check and undo).
- A new table for a "use" that owns its parts: more to keep in step; the audit entry names the parts instead.
- Letting the program interface or a helper split: not in scope (a helper cannot suggest a Stock out).

## What this costs us (the downsides)
- Undo is for the whole use, not for one part; to change one part, delete that Stock out on its own.
- Not offered for a feeding that takes food from Stock (0182), a helper's suggestion, Count this batch, On order or
  units: those keep their old behaviour.
- The note typed on the Stock out is copied to each part.

## How hard it is to undo
Easy. Remove the `NeedsSplit` catch in the Stock out save and the two new files; the refusal is still there.
No saved data changed shape.

## We should revisit this if
- Households want to change one part before confirming, or want the same step for helpers or feeding.
