# Important documents — module review

Checked 1 December 2026 against shipped declarations, tests and the documented intention. This module keeps a pointer to a paper, a shared Place, a People holder, optional copy-location names and one date. It deliberately holds no scan, document number or password (`modules/documents/tables.toml:1-30`); tests confirm the original Place and holder stay off the sheet (`tests/test_module_documents.py:135-147`).

## Findings, worst first

1. **Important, product decision — one date conflates a paper's expiry with a household review.** The only date is `renew_by`; help says it can be a date on the document *or* one chosen as a reminder (`modules/documents/tables.toml:19-23`, `modules/documents/labels.toml:10`). Needs attention calls either case “review or renewal due” (`modules/documents/tables.toml:32-33`). Reproduction by inspection: enter an invented passport's printed end date, then enter an invented will's next review date. Expected: a household can tell which date came from the issuer and which it chose, especially when acting on an alert. Actual: both render through the same field and wording. Consider a date-purpose choice with “date on paper” and “review again”; preserve the existing date as an unknown-purpose value during migration and avoid legal validity claims. Test reminder, sheet, calendar and imports for both meanings.

2. **Minor, planned — there is no “reviewed” event or completion control.** `modules/documents/tables.toml:6-45` defines the document and due calendar, but no action or review-history table. For an invented policy with `renew_by = 20/05/27`, after physically reviewing it the person must edit or clear the date; no event distinguishes “reviewed and chose a new date” from “corrected a typo.” Expected: a one-step way to record a review and choose the next date without fabricating a renewal. Actual: only the date changes in record history. Add a review event and optional next date if household feedback shows value; keep the paper itself outside the app and make Undo safe. This is an enhancement, not a failed promise in decision 0062 (`docs/DESIGN.md:1117-1127`).

## Limits

These are declaration and intention findings, not browser reproductions or evidence that a wrong expiry is calculated. Existing no-date behavior and Place-deletion protection are covered by `tests/test_module_documents.py:130-133,159-166`.
