"""Tests for decision 0212: a pull request that changes only modules runs every test that uses them, and nothing that could catch a fault is left out."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import run_tests  # noqa: E402

EVERY = run_tests.EVERY
NAMES = {"wine", "pets", "stock", "people"}


class ClassifyTests(unittest.TestCase):
    def kind(self, path):
        return run_tests.classify(path, NAMES)

    def test_a_file_inside_a_module_folder_belongs_to_that_module(self):
        self.assertEqual(self.kind("modules/wine/labels.toml"), ("module", "wine"))
        self.assertEqual(self.kind("modules/wine/migrations/0002_more.sql"), ("module", "wine"))
        self.assertEqual(self.kind("modules/wine/INDEX.md"), ("module", "wine"))
        self.assertEqual(self.kind("modules\\pets\\tables.toml"), ("module", "pets"))  # a Windows-style path

    def test_a_new_or_removed_module_folder_still_counts_as_a_module(self):
        self.assertEqual(self.kind("modules/boats/module.toml"), ("module", "boats"))

    def test_a_test_file_is_a_test_but_shared_test_helpers_are_core(self):
        self.assertEqual(self.kind("tests/test_module_wine.py"), ("test", "test_module_wine"))
        self.assertEqual(self.kind("tests/support.py"), ("core", "tests/support.py"))
        self.assertEqual(self.kind("tests/bank_files/au.csv"), ("core", "tests/bank_files/au.csv"))

    def test_documents_and_index_files_are_paperwork(self):
        for path in ("docs/decisions/0300-x.md", "docs/decisions/INDEX.md", "docs/screenshots/a.png", "PROJECT_MAP.md",
                     "README.md", "modules/INDEX.md", "src/INDEX.md", "workbench/STATUS.md", ".github/pull_request_template.md"):
            self.assertEqual(self.kind(path)[0], "paperwork", path)

    def test_everything_else_is_the_shared_core(self):
        for path in ("src/dashboard/web/app.py", "tools/run_tests.py", "tools/test_modules.toml", ".github/workflows/ci.yml",
                     "requirements.lock", "requirements.txt", "pyproject.toml", "config.example.toml",
                     "examples/households/smith.toml", "workbench/drafts/boats/tables.toml", "modules/stray.txt"):
            self.assertEqual(self.kind(path)[0], "core", path)


class NamedModulesTests(unittest.TestCase):
    def test_a_module_is_named_by_a_quoted_name_a_path_or_a_table(self):
        self.assertEqual(run_tests.named_modules('copy(ROOT / "modules" / "wine", x)', NAMES), {"wine"})
        self.assertEqual(run_tests.named_modules('rows("stock.items")', NAMES), {"stock"})
        self.assertEqual(run_tests.named_modules("open('modules/pets/labels.toml')", NAMES), {"pets"})

    def test_a_longer_word_is_not_a_module_name(self):
        self.assertEqual(run_tests.named_modules('"stocktake" and "winery" and "peoples"', NAMES), set())

    def test_the_whole_folder_or_the_whole_repository_means_every_module(self):
        for source in ('discover(ROOT / "modules")', "prepare(x, DEFAULT_MODULES_DIR)", "check_privacy.scan(ROOT)",
                       'main(["--root", str(ROOT)])', "for p in ROOT.rglob('*'):", "repofiles.listed()"):
            self.assertEqual(run_tests.named_modules(source, NAMES), EVERY, source)


class SelectTests(unittest.TestCase):
    """A made-up repository: four modules and a test for each kind of dependency."""

    TESTS = {
        "test_wine_only": 'copytree(ROOT / "modules" / "wine", dest)',
        "test_pets_only": 'copytree(ROOT / "modules" / "pets", dest)',
        "test_records_wine": "pass  # names nothing; the record says it loads wine",
        "test_loads_everything": "pass  # the record says every module",
        "test_whole_folder": 'discover(ROOT / "modules")',
        "test_new_and_unrecorded": "pass  # not in the record yet",
        "test_core_only": "pass  # the record says no module",
        "test_reads_docs": 'open(ROOT / "docs" / "DESIGN.md")  # and the record says no module',
    }
    LOADS = {"test_wine_only": {"wine"}, "test_pets_only": {"pets", "people"}, "test_records_wine": {"wine"},
             "test_loads_everything": EVERY, "test_whole_folder": set(), "test_core_only": set(),
             "test_reads_docs": set()}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.tests = root / "tests"
        self.tests.mkdir()
        for name, text in self.TESTS.items():
            (self.tests / f"{name}.py").write_text(text + "\n", encoding="utf-8")
        self.modules = root / "modules"
        for name in NAMES:
            (self.modules / name).mkdir(parents=True)
            (self.modules / name / "module.toml").write_text(f'name = "{name}"\n', encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def select(self, changed):
        return run_tests.select(changed, self.tests, self.modules, self.LOADS)

    def test_a_module_change_runs_every_test_that_uses_it_and_skips_the_rest(self):
        chosen, why = self.select(["modules/wine/labels.toml"])
        self.assertEqual(chosen, ["test_loads_everything", "test_new_and_unrecorded", "test_records_wine",
                                  "test_whole_folder", "test_wine_only"])
        self.assertIn("wine", why)

    def test_a_module_another_test_needs_counts_too(self):
        chosen, _ = self.select(["modules/people/tables.toml"])
        self.assertIn("test_pets_only", chosen)  # it was recorded loading people, which pets requires
        self.assertNotIn("test_wine_only", chosen)

    def test_any_core_file_runs_every_test(self):
        for changed in (["src/dashboard/app.py"], ["modules/wine/x.toml", "tools/run_tests.py"],
                        ["tests/support.py"], [".github/workflows/ci.yml"], ["requirements.lock"]):
            chosen, why = self.select(changed)
            self.assertIsNone(chosen, changed)
            self.assertIn("every test runs", why)

    def test_an_unknown_or_empty_list_of_changes_runs_every_test(self):
        self.assertIsNone(self.select(None)[0])
        self.assertIsNone(self.select([])[0])

    def test_a_changed_test_file_runs_itself(self):
        chosen, _ = self.select(["tests/test_core_only.py"])
        self.assertEqual(chosen, ["test_core_only"])

    def test_documents_alone_run_only_the_tests_that_read_documents(self):
        chosen, _ = self.select(["docs/decisions/0300-x.md", "docs/decisions/INDEX.md"])
        self.assertEqual(chosen, ["test_reads_docs"])

    def test_a_module_with_its_decision_record_runs_both_sets(self):
        chosen, _ = self.select(["modules/pets/labels.toml", "docs/decisions/0300-x.md", "PROJECT_MAP.md"])
        self.assertEqual(chosen, ["test_loads_everything", "test_new_and_unrecorded", "test_pets_only",
                                  "test_reads_docs", "test_whole_folder"])

    def test_a_new_module_runs_its_own_tests_and_those_that_use_every_module(self):
        (self.tests / "test_boats.py").write_text('copytree(ROOT / "modules" / "boats", dest)\n', encoding="utf-8")
        chosen, _ = self.select(["modules/boats/module.toml", "tests/test_boats.py"])
        self.assertEqual(chosen, ["test_boats", "test_loads_everything", "test_new_and_unrecorded", "test_whole_folder"])


class RecordTests(unittest.TestCase):
    def test_the_record_file_reads_back_and_drops_made_up_modules(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "loads.toml"
            run_tests.write_loads(path, {"test_a": set(NAMES), "test_b": {"wine", "demo"}, "test_c": set()}, NAMES)
            self.assertEqual(run_tests.load_loads(path), {"test_a": EVERY, "test_b": {"wine"}, "test_c": set()})
            self.assertIn('test_a = "*"', path.read_text(encoding="utf-8"))

    def test_a_test_that_now_loads_more_than_recorded_is_reported(self):
        loads = {"test_a": {"wine"}, "test_b": EVERY}
        recorded = {"test_a": {"wine", "pets", "demo"}, "test_b": set(NAMES), "test_new": {"stock"}}
        problems = run_tests.check_loads(recorded, loads, NAMES)
        self.assertEqual(len(problems), 1)
        self.assertIn("test_a now loads pets", problems[0])

    def test_the_real_record_parses_and_names_only_real_modules(self):
        names = run_tests.module_names()
        loads = run_tests.load_loads()
        self.assertTrue(loads, "tools/test_modules.toml is missing or empty")
        for test, used in loads.items():
            if used != EVERY:
                self.assertLessEqual(used, names, test)

    def test_a_worker_records_which_module_folders_each_test_module_loads(self):
        source = ("import unittest\nfrom pathlib import Path\nfrom dashboard.core import modules\n\n"
                  "class T(unittest.TestCase):\n    def test_load(self):\n"
                  "        with self.assertRaises(Exception):\n"
                  "            modules.load_module(Path(__file__).parent / 'no_such_parent' / 'wine')\n")
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "dummy_tests"
            folder.mkdir()
            (folder / "test_loader_one.py").write_text(source, encoding="utf-8")
            (folder / "test_loader_two.py").write_text("import unittest\n\nclass T(unittest.TestCase):\n"
                                                       "    def test_nothing(self):\n        pass\n", encoding="utf-8")
            recorded = {}
            with open(os.devnull, "w") as quiet:
                stdout, sys.stdout = sys.stdout, quiet
                try:
                    code = run_tests.run_parallel(["test_loader_one", "test_loader_two"], 1, {}, False, folder, recorded)
                finally:
                    sys.stdout = stdout
        self.assertEqual(code, 0)
        self.assertEqual(recorded, {"test_loader_one": {"wine"}, "test_loader_two": set()})


class GitTests(unittest.TestCase):
    """The trial merge GitHub makes for a pull request: its first parent is the target branch."""

    def git(self, *args):
        return subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.com",
                               "-c", "commit.gpgsign=false", "-c", "init.defaultBranch=main", *args],
                              cwd=self.root, capture_output=True, text=True, check=True).stdout.strip()

    def write(self, path, text):
        (self.root / path).parent.mkdir(parents=True, exist_ok=True)
        (self.root / path).write_text(text, encoding="utf-8")

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.git("init", "-q")
        self.write("src/app.py", "one\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "start")
        self.git("checkout", "-q", "-b", "change")
        self.write("modules/wine/labels.toml", "x\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "wine")
        self.git("checkout", "-q", "main")
        self.write("src/other.py", "two\n")  # main moved on meanwhile
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "main moves")

    def tearDown(self):
        self.tmp.cleanup()

    def test_on_a_trial_merge_only_the_pull_requests_own_files_are_listed(self):
        self.git("merge", "-q", "--no-ff", "-m", "trial merge", "change")
        base = run_tests.pull_request_base(self.root)
        self.assertEqual(base, self.git("rev-parse", "HEAD^1"))
        self.assertEqual(run_tests.changed_files(base, self.root), ["modules/wine/labels.toml"])

    def test_anything_but_a_merge_gives_no_base_so_every_test_runs(self):
        self.assertIsNone(run_tests.pull_request_base(self.root))

    def test_a_base_git_cannot_find_gives_no_list(self):
        self.assertIsNone(run_tests.changed_files("no-such-branch", self.root))


class CommandLineTests(unittest.TestCase):
    def test_recording_cannot_be_combined_with_a_shard(self):
        result = subprocess.run([sys.executable, str(ROOT / "tools" / "run_tests.py"), "--record-modules", "--shard", "1/2"],
                                cwd=ROOT, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--record-modules", result.stderr)


if __name__ == "__main__":
    unittest.main()
