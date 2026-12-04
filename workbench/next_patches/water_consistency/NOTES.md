# One recorded water fact, consistent words

Checked **3 December 2026** against main `ba43786`, `src/dashboard/core/watch.py:231-263`, the two water matches in `modules/readiness/prompts.toml`, and the Readiness question/drill screens. This is an **applyable proposal** in Lane B's workbench; the running app is unchanged until Lane A applies it. All test records are invented.

## Household behaviour

Stock counts recorded water marked as drinking water in litres even when its batch has no place. The Readiness heat question and water-warning drill still require a place before offering that batch as a possible answer to **where** water is kept. The patch keeps that rule. When a counted batch has no place, both screens instead say: “Stock counts these drinking-water litres in the days estimate, but at least one batch has no place recorded. Check that water and add its place before choosing it here.” They link to each missing-place batch. The drill no longer says no drinking water was recorded in this case and retains its existing caution that only the person, following the authority's advice, can judge fitness to drink. Located batches remain selectable; no question or drill is answered automatically.

The Stock supply contract already counts an unset item unit as litres. The two Readiness water matches now accept that same unset unit, including a database `NULL`, so a batch with a place does not disappear from Readiness while contributing to Stock's estimate. This follows the existing Stock rule, **not** a new claim that an unlabelled physical container has a known volume. A separate product decision could require an explicit unit in both places.

## Apply and verify

From a clean Lane A branch based on `ba43786` or a compatible newer main:

```bash
git apply --check workbench/next_patches/water_consistency/water_consistency.patch
git apply workbench/next_patches/water_consistency/water_consistency.patch
PYTHONPATH=src:tests:tools python -m unittest test_module_readiness test_module_readiness_drills test_readiness_ask_again -q
python tools/check_all.py
```

The patch applies cleanly to current main. In a disposable checkout, **72 targeted tests passed**, including three new cases: a place-free safe-to-drink litre batch counted by Stock but not offered as a where-answer; located and unlocated batches together; and blank-unit alignment. The tests also exclude non-drinking water, bottles, zero/deleted batches, confirm the drill's caution and link, and check the notice disappears after a place is saved.

## Integration limits

- A recorded amount and the household's drinking-water tick are not proof that water is fit to drink now. Local authority advice and a person's current check still govern the answer.
- This patch does not verify the batch's place, dates, container, quality or actual quantity. It does not turn a Stock count into a readiness verdict.
- A household may have several unlocated batches. The screens link to each; Lane A should check long-list layout at 320px and A4/Letter print, then decide whether to cap or group links without hiding the remaining count.
- Recheck question, drill and supply wording together if Stock's blank-unit rule changes later. Current water source citations in the shipped prompt remain as they were; this patch adds no external water guidance.
