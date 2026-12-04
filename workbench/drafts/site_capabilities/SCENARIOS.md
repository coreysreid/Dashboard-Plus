# Try the layered site draft

Checked 2 December 2026. All people, goods, places and planning numbers below are invented. The figures demonstrate entry and arithmetic boundaries; they are not water, medical, workplace or emergency advice. `example.toml` is a complete standalone household fixture. Do not load it into a real household data folder.

## Load it into a disposable data folder

From the repository root, run this exact command after the draft's migration exists:

```bash
PYTHONPATH=src:tools python - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import load_example
from dashboard.core import db, modules, records

with TemporaryDirectory(prefix="site-capabilities-demo-") as temporary:
    root = Path(temporary)
    shutil.copytree("modules", root / "modules")
    shutil.copytree("workbench/drafts/site_capabilities", root / "modules/site_capabilities")
    added = load_example.load("workbench/drafts/site_capabilities/example.toml",
                              root / "data", modules_dir=root / "modules")
    found, problems = modules.discover(root / "modules")
    assert not problems, problems
    registry = records.build_registry(found)
    with db.connect(root / "data/dashboard.db") as connection:
        for table in ("site_capabilities__capabilities", "site_capabilities__scenarios",
                      "site_capabilities__supports", "site_capabilities__demands"):
            count = connection.execute(f"SELECT count(*) FROM {table} WHERE deleted_at IS NULL").fetchone()[0]
            print(table, count)
    print("records loaded", added)
PY
```

The command copies the shipped modules and draft into a temporary location, adds only the invented rows, prints table counts and deletes the disposable data when done. It printed **4 capabilities, 1 scenario, 4 supports, 1 demand and 25 total records** when run on 2 December 2026. The other draft rows are 3 needs, 1 dependency, 1 resupply and 2 follow-ups. A failed link or field name must stop loading with a specific error; do not edit shipped code to make the example pass.

The separate proposed calculation can be checked with `python -m unittest discover -s workbench/drafts/site_capabilities -p 'test_reference.py' -v` (15 tests on 3 December 2026). It uses the chosen duration to show planned need and shortfall, treats empty or excluded sources as unknown, and marks changed source or plan revisions for review. `reference.py` is a reference for Lane A's future core work. It is **not connected to the draft module or shipped app**, so its water estimate and dependency results do not appear on any current screen.

## Walk A: stop after the first layer

Add an optional capability named **Example pantry supply**. Leave its purpose, state, person and verification date blank. This is a useful index entry without a claim that the pantry is sufficient or checked. Open it again and add detail only if the household wants it. In the fixture, this entry stands for a customer who wants a small list and nothing more.

**Expected now:** the record saves and opens without demanding a scenario, a demand rate, a supplier or a professional checklist. A blank state remains unknown, never shown as “ready.” Delete the untouched capability and Undo to verify that a simple entry has the same safe history behavior as other modules. Any custom Home capability badge is a future core feature, not an expected result of this draft.

The module also needs to load when People and Stock are switched off; a name-only capability must still save. Those optional modules are needed only for the deeper person, place and item links. Keep absent links blank instead of inventing a contact or stock count.

## Walk B: go deeper for one water capability

The invented site records **Example drinking water** as a Stock item in one saved place. It then links that Stock item to **Drinking water available** as supporting evidence. The invented **Power out for three days** scenario names that capability as needed and records a person-chosen duration, a daily demand and a reserve. A resupply row names who would arrange more, a typical lead time and an order state. A follow-up says to confirm the place and amount. None of these rows orders supplies or changes Stock.

Open the capability, the supporting item, the scenario, its demand, the resupply and the follow-up in that order. Confirm that each link points to the same named record and that Stock remains the one source for its current amount. A later Stock count should change Stock's amount while the saved planning assumptions remain visible for review. Do **not** treat the recorded demand as a validated days-of-cover answer: the current core does not sum eligible batches across supports, check units, subtract reserves, or traverse dependencies for this draft. The future calculation must show its inputs and any excluded batch.

## Walk C: a power and communication edge

The fixture records a second capability, **Contact help**, and a dependency on **Backup power**. It also records an alternate support. In a hypothetical power outage, changing the power capability's manually recorded state to unavailable must not silently mark the contact capability safe or unsafe: the current draft only stores the dependency. A future scenario view should show the affected chain and the alternative, ask a person to confirm what still works, and keep unknowns visible.

The supporting item can be in two plans, but one physical Stock amount must never be added twice to a site-wide total. A circular dependency, deleted supporting item, mismatched unit or missing check date should produce a visible issue rather than a green status. The exact future checks are in `ACCEPTANCE.md` and the missing core contracts are in `NOTES.md`.
