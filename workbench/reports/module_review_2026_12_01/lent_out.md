# Things lent out — module review

Checked 1 December 2026 against shipped declarations, tests and temporary invented records. Each loan links a People borrower and optionally a Stock item, with the agreed due date and return state. The Stock count intentionally stays unchanged and the still-out sheet omits notes (`modules/lent_out/tables.toml:1-19`, `tests/test_module_lent_out.py:128-148`). Mark returned is one press with Undo and rejects a return before lending (`tests/test_module_lent_out.py:150-193`).

## Findings, worst first

1. **Important — Due back can precede Lent on.** `modules/lent_out/tables.toml:12-18` sets a date-order rule for `returned_on` only. I saved an invented ladder loan with `lent_on` five days ahead and `due_back` one day ahead in temporary records; it was accepted. Expected: the due date is on or after the lending date, or a clear correction before saving. Actual: the record can be overdue before it was lent. Add `not_before = "lent_on"` to `due_back`, with a migration/Review approach for old contradictory rows; test create, edit, helper proposals and local date entry.

2. **Minor — an email-only borrower still prompts for a phone.** The gap checks only `borrower.phone` (`modules/lent_out/tables.toml:35-39`), while People offers email and another phone (`modules/people/tables.toml:4-12`). I saved `invented@example.com` for the invented borrower and a loan; Needs attention still asked “How would you reach …? Add a phone number if you have one.” Expected: a contact-method prompt acknowledges the saved email, while the printable sheet can still say its phone column is empty. Actual: the question implies no way to reach the borrower. Let the gap accept any suitable contact method, or narrow its text to “No phone saved for the printed loan list.” Test email-only and other-phone-only borrowers; send nothing automatically.

## Limits

Both cases were exercised through `Records` and the gap engine, not a browser. The first is an invalid-date defect; the second is a wording and matching problem. No shipped files were changed.
