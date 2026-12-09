# 0173. Helpers suggest changes to records already there, through Review

- **Status:** Accepted
- **Date:** 2026-12-09
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0066 to 0069 (the helper API), 0074 (hidden links), 0101 (Accept all, Accept ticked), 0105 and 0138
  (what a helper may fill), 0141 (retired columns, fraud-grade details), 0111 and 0162 (gentle checks), 0164 (Undo on
  Review), Lane B's `workbench/drafts/agent_api/CHANGE_SUGGESTIONS.md`, `CHANGE_ACCEPTANCE.md` and `ABUSE_CASES.md`

## In plain words
A helper can now suggest a change to something you already keep, such as "Keep at least 6 tins of Kidney beans
instead of 4", not only new records. Nothing changes until you accept it on Review, where each field shows what it
was and what is suggested. If the record has changed since the helper looked at it, Review says so and offers
nothing to apply: you can look at the record again, or reject the suggestion. One Undo puts the earlier values
back, as long as nothing has changed since. A helper can never delete a record, and never see or set a private
detail.

## What we chose
- **One kind of entry, one record each.** On the same route, `POST /api/v1/proposals`, an entry
  `{"kind": "change", "table", "id", "revision", "set"}` names one record, the revision the helper read and only the
  fields to change (left out means "leave it alone", `null` clears an optional field). A request holds changes only:
  no new records, receipt lines or `receipt_context` with them, and at most one change per record. The same request
  key, limits (50 entries, the daily allowance, the Review queue cap) and text screening (keys, hidden characters,
  card numbers, codes) apply as to new records. Deleting has no kind at all.
- **A revision a helper can read.** Every record the API returns now carries `revision`: how many history lines it
  has. Every create, change, delete and restore writes exactly one and history is never shortened, so any write by
  anyone, to any field, raises it. We did not use `row_revision` from sync (0100), because a list the household keeps
  only on this computer is not given a change-log line and its `row_revision` does not move; nor `updated_at`, which
  two edits in one second share. A count says nothing a helper could not see by asking twice.
- **Refused before anything is kept**, in `core/proposals_change.py`, in the same words a new record gets: a list the
  helper was not given, a private list, a missing or deleted record (404 `not_found`, one answer for all of them, so
  nothing hidden is learned); a private field (403 `private_detail`); a link into a part not given (403
  `not_allowed`, the same whatever is sent); and as 422 `invalid` naming the field: a retired column (0141, "is no
  longer kept in Dashboard Plus. Leave it out."), a file, an amount worked out from batches, an unknown field, a
  field already at that value, a list a helper may only look at (the 0158 reasons), and any entry that moves an
  amount in or out or a batch (their side effects reach other records, so the household corrects those, or a helper
  suggests a new entry). A stale revision is 409 `record_changed`, checked again under the write lock. Then the real
  edit path runs as a dry run and is rolled back, so every rule of the person's own edit form applies.
- **Stored as its own kind of waiting row.** Core migration 0014 rebuilds `core__proposals` so `entry_kind` may be
  `change`, and adds `target_revision` and `before_json` (the values the changed fields had). `record_id` holds the
  record from the start. Nothing is stored in any module table.
- **Review.** Each change reads "Shelf helper suggests changing Kidney beans in Stock items:", then one line per
  field, "Keep at least: Was 4 → Suggested 6" (a screen reader hears "was 4, suggested 6"), and "Only these fields
  change, and only when you accept. Nothing is deleted." Accept and Reject sit in the same fixed column as every
  row, and the Review keys, ticking, Accept ticked and Reject ticked work on them. If the record changed since, the
  row says "This record changed since Shelf helper read it, so this change can no longer be applied. Look at the
  record again: reject this, or make the change yourself.", shows each field's value now, and offers **Look again**
  (the record's page) in place of Accept. A deleted record offers only Reject.
- **Accepting is compare and set.** Inside one `BEGIN IMMEDIATE` transaction the revision and the before values are
  read again; only if both still match is the change applied through `Records._update` (history names the helper as
  the writer, a separate line names the person's acceptance, as for new records), with the row claimed first so a
  second click or window cannot apply it twice. A stale change says "Nothing was changed: the record changed since
  the helper read it." and nothing else happens.
- **Gentle checks as on the edit form** (0111, 0162). `confirm.for_change` compares the record as it would be saved
  with its neighbours, never with itself, so an odometer reading changed to below an earlier one, or into another
  unit, shows the same sentence and Save as entered. The check is read again under the write lock.
- **Accept all and Accept ticked** apply changes one at a time, skip any whose record changed since and say how
  many: "Changed 2 records. 1 change was skipped because the record changed since the helper read it. It is still
  waiting: look at the record again, then reject it or make the change yourself." A change with a gentle check stays
  waiting until Save as entered on its own row, as new records do.
- **Undo** (0164) writes `changed: [[table, record, suggestion]]` in the acceptance's history entry and puts the
  earlier values back through the normal edit path, money turned back into whole units first, only while that record
  has no history line since the acceptance; otherwise it changes nothing and says why. The suggestion then waits
  again against the record's new revision, because the record is once more exactly as the helper read it.
- **Words for helpers kept together.** `/tables` adds `can_suggest_changes` per list and `can_change` per field; the
  guide gains a CHANGES section and "You can never delete or merge records"; the connector gains a tenth tool,
  `dashboard_suggest_changes`, whose schema allows only the change shape; the published description documents the
  entry, `revision`, `record_changed` and an example; DESIGN.md section 9 says the same.

## Why we chose it
- It is the smallest step Lane B's design asked for that keeps the household in charge: one record, a few fields,
  and only through Review, with no new route a helper could use to change anything itself.
- A request of one kind keeps "all or nothing" simple and keeps refs (0097) meaning "a new record above".
- The revision check plus the before values means a change is never applied over something the household did since,
  even an unrelated field, which is the conflict rule in Lane B's checks 7 to 9.

## What else we considered
- **Lane B's `before` values sent by the helper.** The server reads them itself at the revision the helper names;
  asking for them again adds nothing a revision does not already prove.
- **Change then accept** (the person edits the suggestion before accepting) and **a helper amending or withdrawing
  its own waiting change.** Left for later: each needs its own screens and proposal history. Today the person
  rejects and edits the record, or the helper sends a new suggestion.
- **Changes to movements and batches.** Left out on purpose: they move other records' amounts, and Undo would need a
  conflict preview for each side effect (Lane B's checks 13 and 14).
- **A separate route** (`/proposals/changes`). One route with a new kind keeps one place for limits, keys and
  screening, and one batch list for the helper.

## What this costs us (the downsides)
- A household cannot tweak a suggested value on Review; it must reject and edit the record itself.
- Any write to a record, even one the household would not mind, makes a waiting change stale, so a busy record
  may need the helper to read and send again.
- `revision` counts history lines, so it is only as good as "every write is recorded", which Records guarantees; a
  future writer that bypassed Records would weaken it (none does today).
- The migration rebuilds `core__proposals`; it is copied whole in one transaction, but it is one more step at start.

## How hard it is to undo
Medium. Removing the feature means dropping the change kind from the API, the tool and Review, and rejecting any
waiting changes; accepted changes stay as ordinary edits in history. The migration's columns can stay unused.

## Left for User 1
- Whether a helper may ever change entries that move an amount (a Stock in's date, say), with a preview of the
  effect on the item's amount. Today it may not.
- Whether "Change then accept" on Review is wanted, so a person can take part of a suggestion.
- Whether a change that went stale only because of an unrelated field should be offered again automatically,
  instead of asking the helper to send it again.

## We should revisit this if
- Households often find waiting changes stale because of unrelated edits (then compare only the named fields).
- A helper is seen sending many small changes that are tiring to review (then group them per record or per list).
