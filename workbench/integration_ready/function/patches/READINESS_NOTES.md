# Readiness answers: question-only browser routes

Checked **3 December 2026** against main `ba43786`, decision 0104 and the generic routes in `src/dashboard/web/pages.py`. This is an applyable proposal in `workbench/`; Lane B has not changed the running app.

## What the patch closes

`/t/readiness__answers` and its New form redirect to the reviewed question list. An existing generic answer page redirects to that answer's question. Generic POST New, Edit, Delete, Restore and operation Undo return 404 before reading or saving form values. Answers declare no generic action; the Undo guard makes that boundary explicit. The question page still uses `questions.save`, which chooses the prompt, answer day, review date and eligible linked record. This prevents a browser POST from saving an unknown prompt or a Yes without its review date through the generic form. It also avoids offering a form that cannot uphold the question contract. The generic rows endpoint remains read-only.

## Apply and verify

From a clean Lane A branch based on `ba43786` or a compatible newer main:

```bash
git apply --check workbench/integration_ready/function/patches/readiness_question_routes.patch
git apply workbench/integration_ready/function/patches/readiness_question_routes.patch
PYTHONPATH=src:tests:tools python -m unittest test_module_readiness test_readiness_ask_again -q
python tools/check_all.py
```

In a disposable copy with the patch applied, **49 Readiness tests passed**, including a new test for generic GET/POST routes, canonical answer saving, review date, unchanged row and history after refused edits. `git apply --check` passed against main. The shipped CSV-import contract refuses Readiness answers, and helpers cannot suggest them (`tests/test_module_readiness.py`); this patch does not change those paths. It does not alter the example loader, migrations, backup restore, paired sync or Undo.

## Remaining core gate

Direct in-process `Records.create` and `Records.update` calls can still write `readiness__answers` without `questions.save`. The example loader uses ordinary `Records.create` for its shipped invented answer fixtures, so a blanket Records guard would break those fixtures and possibly restore flows. Lane A should define a trusted, explicit question-answer write contract, migrate the example loader to it, and then reject all other direct writes. Test a forged prompt, duplicate prompt and missing review date through every approved write path, including import, helper Review, restore and sync, before claiming an all-path invariant. Existing rows with missing dates need a reviewed repair path rather than an invented answer.
