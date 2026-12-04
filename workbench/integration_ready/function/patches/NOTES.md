# Stock unit history: applyable patch

Checked **3 December 2026** against main `ba43786`, `src/dashboard/core/records.py:995-1047` and `modules/stock/tables.toml:32-96`. This addresses the first half of the Stock-history finding in `../PRIORITY.md`. The patch changes shipped code **only when Lane A applies it**; this Lane B branch edits `workbench/` only.

## What it changes

`stock_unit_history.patch` refuses an edit to `stock__items.unit` once that item has ever had a batch. The check includes empty and deleted batches because their quantities remain in history. A brand-new item with no batch may still change its unit. It is placed in `Records._update`, so generic forms and other callers of the normal update path receive the same refusal. The message directs the person to add a new item for a genuinely different unit. This deliberately does not guess a conversion between kg, packs or tins.

## Apply and check

From a clean branch based on `ba43786` or a compatible later main:

```bash
git apply --check workbench/integration_ready/function/patches/stock_unit_history.patch
git apply workbench/integration_ready/function/patches/stock_unit_history.patch
PYTHONPATH=src:tests python -m unittest test_stock_batches -v
python tools/check_all.py
```

The patch adds two regression tests: a unit change before the first batch succeeds, a change after recorded stock is refused without altering the item or amount, and a change after batches are emptied and deleted is still refused. I applied it in a disposable copy of main on **3 December 2026**: `test_stock_batches` passed (24 tests), and both new tests passed individually. `git apply --check` passed against main. A later main edit may require a refreshed patch.

## Still open

The other half of `../PRIORITY.md` item 1 is **backdated Stock out selecting a batch purchased later**. This patch does not alter batch selection or establish a historical balance. Lane A should require an eligible batch as of the movement day, or ask the person to choose/correct it, with Undo and import checks. Existing records that were already relabelled need a separate evidence-based repair flow; this guard cannot infer their original units. A future conversion workflow should record the old and new amount and unit as a dated, audited action rather than rewriting past quantities.
