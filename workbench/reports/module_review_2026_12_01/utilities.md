# Utilities and accounts: individual module review

Checked **1 December 2026** against `origin/main` at `ba43786`. This is a declaration and focused-test read-through; I did not call a provider or check a real fault number. Names and numbers below are invented.

## What ships and holds

Utilities keeps the service kind, provider and fault contact as People links, an optional Home layout meter link, and private last-four and notes (`modules/utilities/tables.toml:1-13`). The fault contact and its missing phone each produce a question (`modules/utilities/tables.toml:15-22`; `tests/test_module_utilities.py:159-167`). The sheet prints the current linked People phone and omits account digits and notes (`modules/utilities/sheets.toml:1-10`; `tests/test_module_utilities.py:169-179`). Focused tests cover meters moving places, module off/on and deleted links (`tests/test_module_utilities.py:97-112`, `tests/test_module_utilities.py:181-218`).

## Findings, worst first

1. **Important — a service can have no provider without a question.** `provider` is optional (`modules/utilities/tables.toml:6`), while the only gap rules cover `fault_contact` and its phone (`modules/utilities/tables.toml:15-22`). **See it:** save an invented “Example power” service with a fault desk and invented phone but no provider, then open Needs attention. **Expected:** the household can see that the provider is missing if it is needed to find the current bill or service terms. **Actual from the declaration:** both existing gap rules are satisfied, so no provider question is declared; this was code-inspected, not newly exercised. **Change:** add a separate, dismissible “Who provides this service?” question or a clear “Provider not recorded” line. Keep the fault desk independent: the provider and outage number may be different organisations.
2. **Minor — the printed contact sheet leaves meter location to another sheet.** The Utilities sheet includes only the meter link (`modules/utilities/sheets.toml:4-10`) and its intro says locations are on Our home. A meter link carries its place through `with_place` (`modules/utilities/tables.toml:12`), and the record/list/picker tests check full paths (`tests/test_module_utilities.py:238-254`). **See it:** print only Utility contacts for an invented electricity meter under “Hall / Cupboard”. **Expected for a one-sheet fault call:** a clear path or an explicit pointer to print Our home too. **Actual:** the intro points to Our home; the printed sheet is intentionally a contact sheet, and this pass did not inspect its rendered PDF. **Change:** test whether `meter` prints the full path; if it prints only a name, add the full path or a stronger “Print Our home for meter locations” prompt. Treat as a print acceptance check until rendered output confirms a defect.

## Next check

Run the two synthetic cases on Needs attention and A4/Letter print before filing a shipped-code issue. Preserve the existing last-four, private-note and optional-link regression tests.
