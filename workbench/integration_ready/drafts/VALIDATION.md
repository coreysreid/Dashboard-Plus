# Repeatable checks before promoting a draft

Checked **3 December 2026**. Run these from the repository root on a clean branch from the latest main. The commands inspect only invented data and source declarations. Use `/tmp` or another disposable folder for any loaded database; never point the loader at a real household folder.

1. List draft modules and catch a new folder not in `PROMOTION_MATRIX.md`:

   ```bash
   find workbench/drafts -mindepth 2 -maxdepth 2 -name module.toml -printf '%h\n' | sort
   ```

2. Validate every draft module and its migration (the current repository test also starts each beside all shipped modules):

   ```bash
   PYTHONPATH=src:tests python -m unittest test_workbench_drafts -v
   ```

3. Run the invented Person visits fixture from its draft folder without changing shipped modules or keeping a database:

   ```bash
   PYTHONPATH=src:tools python - <<'PYEXAMPLE'
   from pathlib import Path
   from tempfile import TemporaryDirectory
   from shutil import copytree
   import load_example
   from dashboard.core import db
   with TemporaryDirectory(prefix="draft-visits-") as temporary:
       root = Path(temporary)
       copytree("modules", root / "modules")
       copytree("workbench/drafts/person_visits", root / "modules/person_visits")
       load_example.load("workbench/drafts/person_visits/example.toml",
                         root / "data", modules_dir=root / "modules")
       with db.connect(root / "data/dashboard.db") as connection:
           assert connection.execute("SELECT COUNT(*) FROM person_visits__visits "
                                     "WHERE deleted_at IS NULL").fetchone()[0] == 2
   PYEXAMPLE
   ```

4. Once PR #283 is available on the promotion branch, run `site_capabilities`' invented fixture command in `SCENARIOS.md`, then its separate reference tests:

   ```bash
   python -m unittest discover -s workbench/drafts/site_capabilities -p test_reference.py -v
   ```

5. Run `python tools/check_all.py` after integrating any draft or handoff change and before each push. This checks privacy, indexes, project map and main tests; it does **not** discover the separate `site_capabilities/test_reference.py` file.

6. On the proposed promotion branch, exercise Add, Edit, linked-record deletion, module off/on, private Show, helper grant, ordinary export, A4/Letter print, restore and Undo with invented rows. Copy the module into `modules/` only in Lane A's branch, with a decision record, migration review and the exact target module set. Do not change an already applied migration.

**Evidence limit:** steps 1–5 establish machine compatibility, not physical readiness, reliable emergency guidance, a complete claim sheet or a good first-use experience. The matrix marks the extra gate for each draft. A later main commit can supersede this inventory; recheck against the current branch before integration.
