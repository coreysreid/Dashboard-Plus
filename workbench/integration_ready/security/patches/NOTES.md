# Money bank-file privacy patch for Lane A

Checked **3 December 2026** against `origin/main` `ba43786`, decision 0150's bank-file path, and the two high findings in `workbench/integration_ready/security/HANDOFF.md`. The patch is an **applyable proposal**, not a change to the running product. Only this workbench folder was edited in Lane B's branch.

## Apply and check

From a clean Lane A branch based on `ba43786` or a compatible newer main:

```bash
git apply --check workbench/integration_ready/security/patches/0001-money-import-redaction.patch
git apply workbench/integration_ready/security/patches/0001-money-import-redaction.patch
PYTHONPATH=src:tests python -m unittest test_no_fraud_grade_data_0141 test_money_bank_file -q
python tools/check_all.py
```

This patch leaves out the **whole cell** when a 3–7 digit fragment follows an account, card, policy, member, branch, ID or code label, including comma-, colon- and bracket-grouped digits and mixed-case labels. It preserves existing long-card and long-number last-four behaviour and ordinary dates, amounts and quantities. Excluded columns use one fixed notice rather than the source heading. A carried preview accepts at most 32 copies of that fixed notice in its `left_out` list; a forged raw heading expires the page without echoing it. Preview text now says short runs and codes keep no digits. The tests check labelled 3–7 digit numbers, grouped dates and ordinary controls, a short number in preview HTML and base64 carried data, the saved Money row and audit, a forbidden heading, and a forged carried heading.

In a disposable copy of the repository with the patch applied, **54 Money and fraud-guard tests passed**. `git apply --check` passed against the current shared branch's shipped files (identical to `origin/main` for this patch), and `git apply --reverse --check` passed in that disposable copy. The full `tools/check_all.py` still belongs on Lane A's integration branch. The three `@expectedFailure` probes in `workbench/integration_ready/security/test_security_handoff.py` should become ordinary passing regression tests when this patch is integrated; leaving them as expected failures would cause `unexpected success` test results.

## Remaining privacy gates

- Search preview HTML, carried hidden data, stored payee/description, audit, ordinary export and a new backup for grouped short identifiers, labelled headings, long accounts and codes. The new tests cover preview, carry, a saved short-number row and audit; the existing Money suite covers storage for a long card and code. Add a fresh-backup scan before shipping.
- Test repeated excluded columns, Unicode digits and policy/member variants against a real browser preview using invented numbers. A raw original file is read in memory and cannot be repaired by changing its displayed fields alone.
- This patch prevents new imports; it does **not** remove previously stored details from history or existing backups. That needs a separate private erasure/recovery decision.
- Recheck this patch after any Money import or fraud-guard changes on main; do not blindly apply it if contexts differ.
