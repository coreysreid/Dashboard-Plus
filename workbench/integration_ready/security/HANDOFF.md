# Security and privacy implementation handoff

Checked against main `ba43786` on 2026-12-03. Scope: current shipped code, Lane B's open PR #279 (privacy check), and the repository privacy sweep already on main. No real household details or suspect names are repeated here. The synthetic checks in this folder reproduce the two highest risks without storing a full example account number as one literal.

## 1. Money bank-file import: short account-labelled numbers reach records and backups — high, open

**Proof:** `fraud_guard.mask_for_import("Account number " + "731" + "4567")` reports no change on current main. The guard masks bare numbers only at eight digits (`src/dashboard/core/fraud_guard.py:323-355`), and its later short-number path runs only if `in_any_text(out)` detects a forbidden detail. An account-labelled seven-digit number can therefore enter a payee/description through `src/dashboard/core/records_ledger_import.py:224-247,508-511,623,649-652,720-733`, into Money private records (`modules/money/tables.toml:31`), history, and backups. This is the first finding in PR #279.

**Implement:** In `fraud_guard.mask_for_import`, recognize a forbidden account/card/policy/member/ID/code label followed by a digit run of any supported length before accepting a cell. Mask or replace the **whole forbidden detail** using fixed wording; do not keep last four digits for a short run where that reveals most of it. Apply screening to every candidate cell before display, carry, proposal, commit, or audit. Keep dates, amounts, shop names, and ordinary quantities legible. Treat an already stored value as a separate migration/cleanup decision; changing the import guard does not erase existing backups.

**Accept:** `test_security_handoff.py::test_account_labelled_short_run_is_not_carried`; additional Lane A tests with grouped digits, mixed case labels, and a five-digit PIN/access-code phrase; controls for `20/05/27`, `12.50`, and `3 tins`. Assert no original run appears in preview HTML, hidden carried sheet, stored payee, audit, export, or new backup. Error messages must not echo refused text. Update `tests/test_money_bank_file.py` for new safe wording.

## 2. Money bank-file import: forbidden headings survive as raw `left_out` — high, open

**Proof:** `screen` appends the original heading in its `_never_kept` branch (`src/dashboard/core/records_ledger_import.py:228-234`); `_page` renders `sheet.left_out` and carries it onward (`src/dashboard/web/ledger_import.py:183-200`). `Sheet.from_carried` also trusts posted `l` entries after re-screening headers and rows (`src/dashboard/core/records_ledger_import.py:87-107`). A bank-file heading with a forbidden detail may appear in page text and hidden form data even though its column is dropped. Reproduced by the synthetic test here. This is the second finding in PR #279.

**Implement:** Replace every excluded heading with a fixed, neutral notice at the first screen. Recompute `left_out` on `from_carried` from the re-screened header list, or allow only a bounded fixed vocabulary; never splice client-provided `l` strings back into the sheet. Keep an excluded-column count if useful; it must not reveal names. Keep row/cell masking and the previous-step fingerprint intact.

**Accept:** `test_security_handoff.py::test_forbidden_heading_is_neutral_on_first_and_carried_screen`; a forged `l` value must be rejected or neutralized; HTML and hidden data must contain only neutral notices. Check a bank heading such as `Account No` still gives useful feedback that a column was left out. Update existing tests that currently expect raw excluded names.

## 3. My Views: person-typed title can name a closed private subject — medium, open

PR #274's private panel row and heading work is on an open branch, not yet in main; PR #279 observed that the **view's own name** is still used on Home, the list, page title, and print before Show. `check_name` (`src/dashboard/core/my_views.py:41-51`) filters fraud-grade details but cannot know a household-specific subject name. `home_cards`, `views_page`, `_render_view`, `_view`'s newer-version page, and `_edit` in `src/dashboard/web/my_views_pages.py:31-122` pass `view["name"]` before reveal. This is distinct from the panel source title.

**Implement:** For a view containing any private table panel, present a neutral public name such as `Private view` on Home, list, closed page, browser title, print, and accessibility labels. Preserve the saved typed name for the edit form only when the page is intentionally open for editing, or explicitly require Show for it if edit can be printed or shared. Do not leak it through `href`, metadata, breadcrumbs, errors, or `aria-label`. The Show response may display the title only after the existing session-protected POST and must remain `Cache-Control: no-store`; a reload closes it. Apply the private classification even when a panel's module is temporarily switched off or definition is newer than the program.

**Accept:** create a synthetic private People table view named for `Example Child`, pin it on Home, and inspect HTML of Home, `/views`, closed `/views/<id>`, print, and newer/disabled states for absence of that string. POST Show displays it if product policy allows; GET with `?show=1` never does. Public views retain their names.

## 4. Sessions on two local ports share one cookie name — medium, open design gap

Decision 0055 explicitly records this residual gap. `src/dashboard/web/app.py:23,91,93` uses `dashboard_session` for every instance; browsers scope cookies by host/path, not port. Opening two local Dashboard Plus instances on the same hostname can overwrite one instance's session cookie. Scope the cookie name per instance or otherwise isolate the sessions without putting the secret in the name, URL, or logs. Confirm launch-link exchange, CSRF, strict SameSite, HttpOnly, and logout still work. This is primarily an availability/session confusion issue; no cross-instance disclosure has been demonstrated. Regression: launch two synthetic households on distinct localhost ports in one browser, alternate their pages and writes, and verify each stays bound to its own session with no repeated `/start` redirect.

## 5. Private detail retention and public history — decisions required

`workbench/drafts/private_erase/NOTES.md` and `ACCEPTANCE.md` specify an erasure ledger, audit cleanup, backup inventory, and restore gate. Current soft delete deliberately preserves values for Undo/recovery. Treat this as an **unshipped capability**, not a new leak. Lane A must choose erasure versus recoverability rules and implement in core before claiming private details are erased. No workbench-only patch can guarantee past backups are clean.

The repository privacy sweep (`workbench/reports/2026-11-29-repository-privacy-sweep.md`, on main) found a possible personal-name candidate in an old public PR body and reachable commit messages, without establishing identity. An authorized maintainer should verify privately, then decide whether to edit the PR text or undertake history remediation. Do not quote the candidate in issues, tests, or this handoff. Rewriting public Git history would need a separate coordinated decision.

## 6. Small wording fix — low

`src/dashboard/web/templates/sharing.html:51` says `Everything is as usual` even when five health sharing choices still await an answer (`workbench/reports/2026-11-29-health-sharing-ask-first.md`). Use explicit state wording such as `No sharing choices changed yet. These health lists still need an answer and stay only on this computer.` Verify the sentence changes after each choice and does not imply anything has been shared.

## Findings already resolved; do not reimplement

- Decision 0055 confines module migrations to their own tables and forbids private columns in record names, questions, and units. Recheck new module definitions at promotion, but no regression was found here.
- The private-sheet direct `?show=1` reveal and closed-list/edit leaks from older audits were addressed by decision 0059 and current `src/dashboard/web/sheets.py:104-105`; the reveal requires POST. Emergency-sheet print warnings exist.
- The source text no-secrets warning noted in `workbench/reports/2026-11-28-privacy-notice-0146-check.md` is present in both current Review branches (`src/dashboard/web/templates/review.html:142,177`).
- The Stock example medicine wording flagged by `workbench/reports/2026-11-27-private-lists-leak-audit.md` was replaced with a generic stock item; Stock's labels now direct specific medicine details to People.
- The helper limit race from the 2026-11-19 API recheck was closed by decision 0088 with an in-transaction limit check. Do not open a second fix unless a fresh concurrent regression reproduces it.
