# 0162. Older records keep their meaning: answers through their questions, corrected medicines, rechecked weeks, odometer checks on Review

- **Status:** Accepted
- **Date:** 2026-12-04
- **Decided by:** Claude (technical decision delegated by User 1)

## In plain words
Lane B's all-module review (1 December 2026) found three places where a record could quietly say something it
should not. Readiness answers can now only be given on the question's own page; changing a medicine's words asks
whether it is a correction or a different medicine; a feeding week checked as complete goes back to "needs checking
again" when one of its entries changes; and Review asks the same odometer question as the person's own form.
Nothing is deleted and every existing record stays editable.

## What we chose

| Fix | What changed | Where |
|---|---|---|
| Readiness answers (review priority 2) | The generic Add, form, Save and Edit of a module's question answers lead to the question's own page (`/questions/<module>/<question>`, or the list when the key is unknown) and save nothing: a direct POST is answered with a redirect and no record. Practice runs and their steps lead to Think it through the same way. The list's Add button and empty-state link say "Go to the questions" or "Go to Think it through". Reading an answer, its history and Delete stay on the record page, so an older answer with an unknown key can still be looked at and removed. | `pages.guided()` in `web/pages.py`, `grid.html` |
| Medicine words and feeding weeks (priority 7) | **Medicine:** changing the words a dose shows through its link (`link_rule.shows`) while live doses point at it is a gentle check on the person's form: "Doses already recorded show these words. Change them only to correct this same medicine ... If this is now a different medicine, go back and add it as a new medication detail". Go back changes nothing; "This corrects the same medicine" saves the correction, which then shows beside every dose, and a dose's page after Show says "Medicine was corrected on (date), after this was saved", the earlier words kept in that detail's history. A true switch is a new medication detail, so older doses keep the medicine they were. The words are labels.toml `reworded` and `reworded_keep` (new label keys). **Feeding weeks:** a checked week whose entries were added to, edited, moved in or out, deleted, restored, undone, brought in from a spreadsheet or accepted from Review after its latest check is now "changed": it reads "Needs checking again: an entry was added, changed or deleted after it was checked on (date)", is not compared ("No: changed since it was checked"), and offers one Check again press. Worked out from history each time; the old check is kept, never deleted. | `_reworded_warnings`, `_reworded_notice` in `web/pages.py`; `changes_since` and `CHANGED` in `core/bars_compare.py`; `bar_compare_pages.py`, `_compare.html` |
| Odometer on Review (priority 8) | A suggested or imported record on a list with `confirm` rules gets the same sentences on Review (lower than the last reading, higher than a later one, another unit). Its Accept becomes **Save as entered**, which carries the checks' tokens; a plain Accept, Accept all or Accept ticked adds nothing and keeps the reason "Check the warning on this row first. If it is right, accept it on its own with Save as entered; otherwise reject it." Taken from Lane B's `workbench/next_patches/helper_review/` proposal: Review's token also names the earlier and later readings compared and when each last changed, so a choice made before one of them was edited no longer counts; the keyboard A shortcut never presses Save as entered; a suggestion sent without seconds is compared after the same normalising as the form. The helper guide, connector and API description now say so. | `confirm.for_suggestion`, `proposals.ConfirmHeld` and `_unanswered`, `web/review.py`, `review.html`, `helper_examples.py`, `connector/tools.py`, `openapi-v1.json` |

Tests: `tests/test_kept_meaning_0162.py` (direct new and edit, duplicate and unknown keys, practice runs; a correction
versus a true switch; edit, delete, move, backdated bring-in and accepted suggestion inside a checked week; Review
lower and mixed unit with and without Save as entered, Accept all and ticked, a stale choice, a same-minute
reading, deleting an accepted reading, and the person's own form). Two 0151
tests now write their entries before checking the week, as a household would.

## Why we chose it
- Redirecting is simpler and safer than copying the question flow's rules into the generic form: one place decides
  the look-again date, one answer per question and which keys exist.
- A dose-time copy of the medicine's words would also freeze a spelling mistake beside every dose. Asking at the
  moment of the change lets a correction show everywhere and makes a different medicine a new detail, which the
  existing rules (doses keep their link; a detail with doses cannot change person or kind) already protect.
- Reading week changes from history keeps 0151's rule that nothing about a week is stored, so Undo and restore work
  without extra bookkeeping, and nothing the household checked is deleted.
- Review used to say openly that it did not question a helper's odometer reading; using the very same `confirm`
  rules and tokens means the two paths cannot drift apart.

## What else we considered
- Refusing generic writes with an error page: less helpful than taking the person to where the answer belongs.
- Storing a medicine-name snapshot on each dose: loses corrections and copies private words into another table.
- Deleting a week's check when an entry changes: loses the record that it was once checked and fights Undo.
- Letting Accept all skip only warned rows silently: the row now keeps a plain reason instead.

## What this costs us (the downsides)
- A household that wants to fix an answer's typo on the generic form now goes through the question page.
- The medicine check relies on the person choosing the right button; "This corrects the same medicine" pressed for a
  real switch still rewrites what older doses show (the history keeps the earlier words).
- Any change in a checked week, even a note, asks for the week to be checked again; this is cautious by design.
- Each compare page reads the feeding list's history after the oldest check in view; a very long history is read
  each time (small for a household).
- A suggestion that points at a new record waiting in the same batch has nothing to compare with on Review, so it is
  not questioned there (a new vehicle has no earlier readings).

## How hard it is to undo
Easy. Remove `guided()` and its four calls, the `reworded` checks and label keys, `changes_since` and `CHANGED`, and
the `_unanswered` calls in `proposals.py`; no migration or stored data is involved.

## We should revisit this if
- Households report being asked to re-check weeks for edits they consider trivial (such as a note).
- Another module adds a `link_rule` with `shows` whose changes are never corrections.
