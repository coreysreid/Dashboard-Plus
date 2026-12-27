# 0404. Two people editing one record: the second save asks

- **Status:** Accepted
- **Date:** 2026-12-27
- **Decided by:** User 1 ("Fix the overwrite", 27 December 2026); Claude for how it is done (delegated)
- **Builds on:** 0032 (one checked write path), 0121 and 0134 (private details stay closed until Show), 0377 (other devices at home)

## In plain words
Two people opened the same record. The first saved a note, the second saved from their older page, and the first note was
replaced without a word. Now the second person is told, sees what is saved now beside what they typed, and nothing is
saved until they press Save changes again. What they typed stays in the form.

## Decision
- The edit form carries `_opened`: a short mark for each answer as it was when the page opened. The marks are keyed with
  this run's own secret, so they say whether an answer changed and nothing about what it is.
- On Save, each answer is compared three ways: when opened, as saved now, as typed.
  - **Nobody else changed it, or both say the same:** saved as before, no question.
  - **Only the other person changed it:** the form comes back with their answer in it.
  - **Both changed it, differently:** the form keeps what was typed, and the words above it show both.
- The question is asked once. A third change while it is open is asked about again.
- The check is repeated inside the save itself, so two saves in the same moment cannot both pass.
- A private detail is never written on the page: the words say it changed, and Show reads the saved one.
- Renaming or moving a place in Set up my home has the same check. That page has no typed words worth keeping, so it shows
  the place as it is saved and asks for the change again.
- Buttons such as Mark done, Received and Review's suggested changes already refused an old page. They are unchanged.

## Considered
- **One revision number for the whole record.** Simpler, but it also moves when stock is used or a total is worked out, so
  people would be asked about changes that are not on their form.
- **Joining the two edits without asking.** Fewer presses, but two answers can be right alone and wrong together, such as
  an amount and its unit.
- **Locking a record while it is open.** A page left open on a phone would block everybody.

## Limits
- A form sent without `_opened` is saved as before. Every form of ours that saves a whole record carries it, and a test
  fails if one does not.
- If the record was **deleted** meanwhile, Save says it was not found, as before. The browser's Back button still has what
  was typed.
- Answers to the Questions pages and practice drills replace the earlier answer, as they always have. History keeps it.
- Settings pages are not covered.

## How hard it is to undo
Easy: remove `web/edit_conflict.py` and its uses. Nothing is stored and there is no migration.
