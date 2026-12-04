# 0164. Undo on Review, and the gentle checks read inside the save

- **Status:** Accepted
- **Date:** 2026-12-04
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0101 (Accept all by group, Accept ticked), 0162 (odometer checks on Review), 0137 and 0150 (one
  Undo for a bring-in), 0100 (history and the change log)

## In plain words
After Accept, Accept all or Accept ticked on Review, the message now has an **Undo** button. One press takes off
exactly the records that press added and puts the suggestions back as waiting. If something you added has been
edited, deleted, linked to or used since (for example a Stock out took from the new batch), Undo says so calmly and
changes nothing, so it never removes something you changed afterwards. Reject, Reject all and Reject ticked have
the same Undo, which puts the rejected rows back as waiting. The odometer check (a reading lower than the last, or
in another unit) is now read in the same step as the save, so two windows accepting at once cannot both slip past.

## What we chose
- **What one acceptance created is written down when it happens.** Each acceptance is already one transaction
  (one row and the rows it needs, or one group of Accept all or Accept ticked). Inside it, under SQLite's write
  lock (`BEGIN IMMEDIATE`), `proposals_undo.note_accepted` reads the history lines that same transaction wrote and
  keeps one history entry (`review_accept`, on `core__proposals`) naming the suggestions decided, every record
  created (a new batch a Stock in started, an item's first batch, a new item from the same batch) and the newest
  history line at that moment (`upto`). Nothing new is stored in any module table and no migration is needed.
- **Undo** (`POST /review/undo`, `proposals_undo.undo`) takes one or more of those entries (Accept all writes one
  per group) and, in one transaction or not at all: deletes each created record newest first through the ordinary
  delete (so a Stock in goes before the batch it started and the item's amount is worked out again; everything is
  kept in history and restorable, as every delete is), puts each suggestion back to waiting (`status = 'pending'`,
  no record id, no reason), writes an `unaccept` line for each and one `review_undo` line per entry.
- **Refused, changing nothing,** when any created record: has a history line after `upto` (edited, a batch a Stock
  out took from, a restore), was deleted, belongs to a module switched off since, or is pointed at by a live record
  or a many-to-many link the acceptance did not create (such as a Stock in added to a new item). Any delete rule
  that still refuses (a linked money back, a moved reminder) also refuses the whole Undo. The page says "Nothing was
  undone: 1 record was added then has been changed, linked or used since, and Undo never removes something you
  changed afterwards. Open it to change or delete it on its own."
- **A second press** finds the `review_undo` line and says "That was already undone. Nothing more changed." The
  form also uses `data-once`. The Undo button is shown only while `proposals_undo.problem` finds nothing, read
  afresh each time the page is drawn; the ids in the address are checked again when pressed.
- **Rejections:** `reject_counted`, `reject_batch` and `reject_ticked` report the ids they rejected (including the
  rows rejected with one they needed); Review writes one `review_reject` entry, and Undo puts exactly those rows
  back as waiting, once. Nothing was added, so nothing is deleted.
- **Gentle checks inside the save.** `accept_counted` and `accept_group` now call `_unanswered` inside the same
  `db.transaction` as the insert, after the receipt guard, instead of just before it. A held row raises
  `ConfirmHeld` (single) or is held with the same reason (group); the transaction is rolled back with nothing done.
  Save as entered and its tokens are unchanged.
- **Helpers** read that a person can undo an acceptance or a rejection, so a suggestion can be waiting again and an
  undone acceptance's record deleted: in the connector's Get one suggestion batch tool, the starting message's
  "When you finish" line, and the API description (`getBatch` and the row `status`). They never see why.

Tests: `tests/test_review_undo_0164.py` (single accept, Accept all with a new item and its Stock in, Accept ticked;
refused after an edit, a delete, a Stock out from the new batch and a Stock in added to a new item; a double press
and an unknown Undo; Reject with the row that needed it, Reject all and Reject ticked; a higher reading accepted by
"another window" between the press and the save, for one row and for a group; two presses in a row with Save as
entered and its Undo; Accept and Undo in the Smith, Garcia and Taylor example households).

## Why we chose it
- The history already records every create in the transaction that made it, so reading it back is exact: it names
  records made indirectly (a new batch) that the suggestion row itself does not know about.
- "Any later history line, or anything pointing at it" is the same safety rule Bring in earlier entries (0137) and
  the bank file (0150) use, extended to dependants because a Stock out or a new Stock in can point at a new record
  without changing it.
- Reading the gentle check inside `BEGIN IMMEDIATE` is the only place where no other window can add a reading
  between the check and the insert.

## What else we considered
- **Storing created ids on `core__proposals`:** a migration, and still one record per row, missing new batches.
- **Undo that deletes whatever is left:** would remove records the person changed or used, which User 1's rule
  forbids; and a cascade could take a person's later Stock in along with a new item.
- **No Undo for rejections:** cheap to add with the same machinery, and a mis-press on Reject all was otherwise
  final.
- **A check and a retry outside the transaction:** still leaves a window between the two.

## What this costs us (the downsides)
- Undo is all or nothing: after Accept all, one changed record blocks the whole Undo; the person then changes or
  deletes records one by one.
- Undo is only offered from the message after the press; there is no list of earlier acceptances to undo later.
- An undone suggestion counts again towards the helper's waiting limit, which can briefly exceed 500.
- A helper that already reported "accepted" may find the row waiting again; its guide now says to read again.
- A record in a module switched off since the acceptance blocks Undo, because it cannot be checked.

## How hard it is to undo
Easy. Remove `core/proposals_undo.py`, the `undo`/`decided` parameters and the two `note_accepted` calls in
`proposals.py`, the route and button on Review, and the sentences for helpers. Moving the `_unanswered` call back
before the transaction is a two-line change. The extra history lines are harmless if left.

## We should revisit this if
- Households ask to undo an acceptance later than right after pressing it.
- Undo is often refused after Accept all because one row of many was changed.
