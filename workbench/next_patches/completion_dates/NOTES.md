# A date for a newly completed Garden job

Checked **4 December 2026** against main `ba43786`, decisions 0075, 0129 and 0132, and `tests/test_module_garden.py`. This is an applyable proposal inside Lane B's workbench. The running app is unchanged until Lane A applies it.

## What the household sees

A newly saved Garden job marked **Done** must have **Done on**. The form help says to enter that day when ticking Done. If someone ticks Done but leaves the day blank, the form asks for a date and saves nothing. **Mark done** already fills in today's date and remains available; Undo remains its existing action. Reopening a job does not erase its previous Done on value or history.

Jobs completed before Done on existed can already say Done with no date. An unrelated edit to one of those old jobs remains allowed and does not guess a day. If the household reopens it and then marks it Done again, the new completion needs a date. The example household's invented finished job gets an illustrative Done on day so the example loader follows the new rule.

## Apply and verify

From a clean Lane A branch based on `ba43786` or a compatible newer main:

```bash
git apply --check workbench/next_patches/completion_dates/garden_done_date.patch
git apply workbench/next_patches/completion_dates/garden_done_date.patch
PYTHONPATH=src:tests python -m unittest test_module_garden -q
python tools/check_all.py
```

The patch extends `required_when` to accept a Boolean controller as well as an existing choice controller, then declares `done_on` required when `done = true`. The existing choice validation remains. It adds tests for create, update, generic form POST, clearing a saved date and editing an undated legacy job. In a disposable checkout, **16 Garden tests and the full `tools/check_all.py` gate passed**. The declaration changes no SQL column; Lane A must review the module version and record a `docs/decisions/` decision for the new Boolean contract under `AGENTS.md`.

## Remaining work

This closes only Garden's generic Done-without-day path. Home care's editable Last done versus Work done, Medical kit checks, Pets treatment dates and Routines times done remain separate findings in PR #284's function handoff. A date is the household's statement, not proof a task happened. Older undated completions stay undated until the household chooses a day; do not backfill from due dates or edit history automatically.
