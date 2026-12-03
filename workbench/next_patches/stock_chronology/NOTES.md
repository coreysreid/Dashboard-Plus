# Stock out must not choose a future-only batch

Checked **3 December 2026** against main `ba43786`, `src/dashboard/core/records.py:805-861`, Stock's batch declaration and `tests/test_stock_batches.py`. This is a **proposed source patch** in Lane B's workbench, not a change to the running app. It complements the separate unit-history patch in ready PR #284.

## Household behavior

An undirected Stock out dated in September chooses only a batch with some recorded positive source by September, even if an October batch has an earlier use-by date. Choosing the October batch explicitly, or changing an October use to September, is refused with a message that no stock was recorded for that batch by then. Nothing is written on refusal. A purchase and use on the same day can use the purchased batch.

The check uses a dated **positive** Stock movement as evidence for an ordinary batch; a zero-amount entry is no evidence. For a batch created with an initial positive amount, it uses the **day the amount was entered**, never an assumed purchase day. It refuses an earlier out because the app cannot tell whether that initial batch existed then. A batch carried forward by the old single-item migration has no create audit: the first audited quantity change's **before** value supplies its migration-time opening amount. If no change exists, the copied amount remains current. Its migration day is the earliest reliable baseline unless a dated positive movement is recorded. This is conservative and can ask for correction even if the household actually held stock earlier.

## Apply and verify

From a clean Lane A branch based on `ba43786` or a compatible later main:

```bash
git apply --check workbench/next_patches/stock_chronology/stock_chronology.patch
git apply workbench/next_patches/stock_chronology/stock_chronology.patch
PYTHONPATH=src:tests python -m unittest test_stock_batches -q
python tools/check_all.py
```

The patch applies cleanly to current main. In a disposable copy, **30 Stock batch tests passed**, including eight new cases: August versus October lots with opposite expiry order; an October-only lot refused for a September use, both automatic and explicit; a refused use-date edit with unchanged row and audit; an initial positive batch that does not prove earlier stock; zero-amount Stock in; eligible-only wording; and migrated zero and positive opening amounts. The same-day purchase/use control passes. Applied alongside PR #284's unit-history patch in the disposable copy, **32 tests passed**.

## Remaining core gates

This is a **future-only batch guard**, not a reconstructed historical balance. Current batch quantity may include later Stock in or out. The check excludes future-only batches from its amount warning, and calls the remaining amount what eligible batches **currently hold**; it does not call that an earlier-day balance. Before a full dated stock-history promise, replay dated movements with a reviewed opening balance, handle backdated corrections and multi-batch use, and test Undo, restore, import and a deleted source. Editing or deleting an earlier purchase could invalidate a later use already saved; this patch does not revalidate those dependents. A migrated batch's original acquisition day remains unknown. Lane A should keep exact history claims conservative until those cases are solved.
