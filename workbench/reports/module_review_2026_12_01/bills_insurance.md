# Bills and insurance: individual module review

Checked **1 December 2026** against `origin/main` at `ba43786`. This is a declaration and test read-through, not a new browser run. Names and scenarios below are invented. Findings distinguish a designed limit from a failure.

## What ships and holds

A commitment stores a household-entered check date, provider, optional Vehicle and Place links, and private amount and policy summary (`modules/bills_insurance/tables.toml:1-24`). Needs attention uses the date 30 days ahead and says **due**, without asserting payment or cover (`modules/bills_insurance/tables.toml:26-43`). Moving an existing Vehicle insurance reminder is an explicit per-record choice, and focused tests cover one active reminder, Transfer back, off modules, printing and private fields (`tests/test_module_bills_insurance.py:164-313`, `tests/test_module_bills_insurance.py:346-614`). The sheet deliberately omits amounts and references (`modules/bills_insurance/sheets.toml:1-10`).

## Findings, worst first

1. **Important — a saved bill without a check date has no follow-up question.** `next_due` is optional, and the only declared watch is `expiring` on that field (`modules/bills_insurance/tables.toml:15`, `modules/bills_insurance/tables.toml:26-30`). The focused test explicitly accepts a date-free bill (`tests/test_module_bills_insurance.py:181-188`). **See it:** save an invented “Example electricity” bill with kind `bill`, category `electricity`, no date; open Needs attention. **Expected:** a gentle question asks which date the household wants to check, or the record says clearly that no reminder is set. **Actual from the declaration:** no date yields no expiring reminder and there is no `watch.gaps` rule for `next_due`; this was code-inspected, not newly exercised. **Change:** add a missing-date gap question with a direct record link, while preserving the ability to save a bill before the household knows its date. The question must not imply the bill is unpaid.
2. **Minor — recurring frequency is reference text only, so an overdue reminder stays overdue until the date is edited.** The form says frequency does not calculate a date (`modules/bills_insurance/labels.toml:10-11`), and the test confirms that even a weekly bill with an old date is not rolled forward (`tests/test_module_bills_insurance.py:181-188`). **See it:** enter a weekly invented bill dated eight days ago and revisit Things to do after a new cycle. **Expected for a repeated-bill workflow:** a clear action to enter the next date after checking this bill. **Actual:** the original check date remains; no payment or next cycle is inferred, by design. **Change:** offer a dated “Checked; set next date” flow with Undo if requested by households; do not auto-renew from frequency or claim it was paid.

## Next check

Exercise the date-free and overdue examples at 320px and in the printed sheet after any gap or checked-date change. Keep Vehicle reminder transfer tests as a regression gate.
