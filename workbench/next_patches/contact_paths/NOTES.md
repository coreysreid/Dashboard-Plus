# One callable number rule for People, Pets and Vehicles

Checked **3 December 2026** against main `ba43786`, the shipped People, Pets and Vehicles declarations, `src/dashboard/core/watch.py` and the sheet renderer. This is an applyable source patch **inside workbench**; the running app does not change until Lane A applies it. All tests use invented people and fiction-reserved `555 01xx` numbers.

## Household behaviour

Either **Phone** or **Other phone** on the linked People record can supply a number to call. A Who to call role, pet's vet or vehicle roadside contact is asked for a number only when **both** are blank. If the linked person itself is missing, the existing missing-person question remains. No phone number is copied into a Pet or Vehicle record: changing People updates the printed sheets. The Who to call, Pet details and Vehicles sheets print labelled Phone and Other phone columns so the household can use either number offline. A person linked in two Who to call roles produces one missing-number question with a direct link to that person's Phone field.

The patch adds a declarative `missing_all = ["person.phone", "person.other_phone"]` gap rule. The loader requires two or more distinct fields on the same linked record, checks the target columns and rejects private fields and optional-module links. The watch engine asks only when every listed field is blank. It does not treat an email or a name as a usable number.

Lane A must write a `docs/decisions/` record for the new core contract when applying this patch, including its alternatives, tradeoffs and way back, as `AGENTS.md` requires.

## Apply and check

On a clean Lane A branch based on `ba43786` or compatible newer main:

```bash
git apply --check workbench/next_patches/contact_paths/contact_paths.patch
git apply workbench/next_patches/contact_paths/contact_paths.patch
PYTHONPATH=src:tests python -m unittest test_module_people test_module_pets test_module_vehicles -q
python tools/check_all.py
```

The patch applies cleanly to current main. In a disposable patched checkout, **44 targeted tests passed**, including alternate-only contacts, one deduplicated gap when both fields are blank, linked values on all three sheets, and loader rejection of a mixed link or private target. The full repository check is a separate Lane A integration gate. Do not call a number tested or reachable just because it prints: households must verify their contact details.

## Remaining gates

- Review sheet width and legibility at A4 and Letter with both phone columns, plus the 320px Needs attention page. Print is a copy of household-entered details and can go stale.
- Check all other call paths before asserting app-wide consistency. This patch covers the People role, Pets vet and Vehicles roadside routes named in the review; it does not rewrite Medical, Utilities or custom contact fields.
- A later decision could make **Other phone** a labelled mobile/work preference or add a priority order. This patch leaves the person's entered labels and values intact and shows both.
