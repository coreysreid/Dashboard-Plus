# Check a suggested reading before it is saved

Checked **4 December 2026** against main `1e405a3`, the Vehicle running `confirm` declarations in `modules/vehicle_running/tables.toml`, and `src/dashboard/core/confirm.py`. This is an applyable proposal in Lane B's workbench; the running app does not change until Lane A applies it.

## What the household sees

A helper may suggest an odometer reading lower than the previous one, or one in a different unit. Review now shows the same gentle sentence as the ordinary Add reading form. The household can **Save as entered** after checking it, or close Review and return later; the row stays waiting. Nothing is silently corrected or converted. A normal reading still says **Accept**. An imported spreadsheet row gets the same check.

Accept all and Accept ticked keep a row needing this choice waiting, with the reason on that row. Other independent rows can still be accepted. A changed earlier reading, including an edit made after Review was opened, invalidates the old Save as entered choice. The person refreshes Review and chooses again. A repeated press cannot add the row twice. Deleting the accepted reading removes it from the current list and leaves the earlier reading intact; Review has no one-step Undo button for an accepted suggestion.

## Apply and verify

From a clean Lane A branch based on `1e405a3` or a compatible newer main:

```bash
git apply --check workbench/next_patches/helper_review/helper_review.patch
git apply workbench/next_patches/helper_review/helper_review.patch
PYTHONPATH=src:tests python -m unittest test_module_vehicle_running test_helper_review test_grouped_suggestions -q
python tools/check_all.py
```

The patch guards acceptance in `core/proposals.py`, so direct calls and the single, batch and ticked routes all check the current proposed value. Review normalizes the proposed date and time before comparing, and binds a choice token to the comparison rows, their values and revisions; a stale token is refused after a change. The keyboard A shortcut does not press Save as entered. It adds regression tests for same-minute and lower readings, unit changes, bulk routes, a stale choice and deleting an accepted reading. In a disposable checkout, **68 focused tests passed**. Lane A should add a technical decision record for the Review confirmation contract when applying the patch.

## Limits

This is a gentle check, not an odometer verification or a service calculation. The household can choose to save a rollover or a corrected reading. A batch containing a row that needs confirmation requires that row's individual Save as entered choice; bulk buttons do not carry an override. Suggestions linked to a newly proposed vehicle have no earlier reading for that new vehicle to compare against. The patch does not alter the historical direct Add reading check. A one-step Undo of a Review acceptance remains a separate core and screen gap; this proposal verifies record deletion instead and does not claim the full Undo acceptance gate.
