"""Tests for decision 0211: the parallel test runner covers every module once, splits the same way every time and fails loudly."""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import run_tests  # noqa: E402

OK_MODULE = "import unittest\n\nclass T(unittest.TestCase):\n    def test_one(self):\n        self.assertTrue(True)\n\n    def test_two(self):\n        self.assertEqual(1, 1)\n"
SKIP_MODULE = "import unittest\n\nclass T(unittest.TestCase):\n    @unittest.skip('dummy')\n    def test_skipped(self):\n        pass\n\n    def test_ran(self):\n        pass\n"
FAIL_MODULE = "import unittest\n\nclass T(unittest.TestCase):\n    def test_fails(self):\n        self.fail('dummy failure')\n"


def make_folder(root: Path, modules: dict[str, str]) -> Path:
    folder = root / "dummy_tests"
    folder.mkdir()
    for name, text in modules.items():
        (folder / f"{name}.py").write_text(text, encoding="utf-8")
    return folder


def run_cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(ROOT / "tools" / "run_tests.py"), *args], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8")


class SplitTests(unittest.TestCase):
    NAMES = [f"test_m{i:02d}" for i in range(23)]
    WEIGHTS = {name: float((i * 7) % 11 + 1) for i, name in enumerate(NAMES)}

    def test_shards_cover_every_module_exactly_once(self):
        for count in (1, 2, 4, 7):
            parts = run_tests.shards(self.NAMES, count, self.WEIGHTS)
            self.assertEqual(len(parts), count)
            flat = [m for part in parts for m in part]
            self.assertEqual(sorted(flat), sorted(self.NAMES))
            self.assertEqual(len(flat), len(set(flat)))
            run_tests.check_cover(self.NAMES, parts)

    def test_the_split_is_the_same_every_time_and_ignores_input_order(self):
        first = run_tests.shards(self.NAMES, 4, self.WEIGHTS)
        self.assertEqual(first, run_tests.shards(self.NAMES, 4, self.WEIGHTS))
        self.assertEqual(first, run_tests.shards(list(reversed(self.NAMES)), 4, self.WEIGHTS))

    def test_the_split_is_balanced(self):
        parts = run_tests.shards(self.NAMES, 4, self.WEIGHTS)
        loads = [sum(self.WEIGHTS[m] for m in part) for part in parts]
        self.assertLessEqual(max(loads) - min(loads), max(self.WEIGHTS.values()))

    def test_a_module_missing_from_the_weights_gets_the_median(self):
        given = run_tests.weight_of(["test_a", "test_b", "test_c", "test_new"], {"test_a": 1.0, "test_b": 5.0, "test_c": 9.0})
        self.assertEqual(given["test_new"], 5.0)

    def test_a_gap_a_duplicate_or_an_unknown_module_is_refused(self):
        with self.assertRaises(SystemExit):
            run_tests.check_cover(["test_a", "test_b"], [["test_a"]])
        with self.assertRaises(SystemExit):
            run_tests.check_cover(["test_a", "test_b"], [["test_a", "test_b"], ["test_b"]])
        with self.assertRaises(SystemExit):
            run_tests.check_cover(["test_a"], [["test_a", "test_x"]])

    def test_the_committed_weights_file_reads(self):
        weights = run_tests.load_weights(ROOT / "tools" / "test_weights.toml")
        self.assertTrue(weights)
        self.assertTrue(all(value >= 0 for value in weights.values()))


class RunTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_default_run_counts_match_unittest_discover(self):
        folder = make_folder(self.root, {"test_a": OK_MODULE, "test_b": SKIP_MODULE, "test_c": OK_MODULE, "test_d": OK_MODULE})
        discovered = unittest.TestLoader().discover(str(folder))
        expected = discovered.countTestCases()
        serial = run_cli("--serial", "--tests-dir", str(folder))
        parallel = run_cli("--workers", "3", "--tests-dir", str(folder))
        self.assertEqual(serial.returncode, 0, serial.stderr)
        self.assertEqual(parallel.returncode, 0, parallel.stdout)
        self.assertEqual(run_tests.discover(folder), ["test_a", "test_b", "test_c", "test_d"])
        self.assertIn(f"Ran {expected} tests in", serial.stderr)
        self.assertIn(f"Ran {expected} tests in 3 workers, skipped 1.", parallel.stdout)
        self.assertEqual(len(re.findall(r"^Worker \d: Ran ", parallel.stdout, re.MULTILINE)), 3)

    def test_shards_add_up_to_the_whole(self):
        folder = make_folder(self.root, {f"test_m{i}": OK_MODULE for i in range(5)})
        total = 0
        for index in (1, 2, 3):
            result = run_cli("--shard", f"{index}/3", "--workers", "2", "--tests-dir", str(folder))
            self.assertEqual(result.returncode, 0, result.stdout)
            total += int(re.search(r"^Ran (\d+) tests in \d+ workers", result.stdout, re.MULTILINE).group(1))
        self.assertEqual(total, 10)

    def test_a_failing_module_gives_a_non_zero_exit(self):
        folder = make_folder(self.root, {"test_good": OK_MODULE, "test_bad": FAIL_MODULE})
        result = run_cli("--workers", "2", "--tests-dir", str(folder))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("dummy failure", result.stdout)
        self.assertIn("worker(s) failed", result.stdout)

    def test_a_module_that_cannot_be_imported_gives_a_non_zero_exit(self):
        folder = make_folder(self.root, {"test_good": OK_MODULE, "test_broken": "raise RuntimeError('dummy')\n"})
        self.assertNotEqual(run_cli("--tests-dir", str(folder)).returncode, 0)

    def test_a_module_missing_from_the_weights_file_still_runs(self):
        folder = make_folder(self.root, {"test_known": OK_MODULE, "test_new": OK_MODULE})
        weights = self.root / "weights.toml"
        weights.write_text("[seconds]\ntest_known = 3.0\n", encoding="utf-8")
        result = run_cli("--workers", "2", "--tests-dir", str(folder), "--weights", str(weights))
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("Ran 4 tests in 2 workers", result.stdout)

    def test_a_bad_shard_is_refused(self):
        folder = make_folder(self.root, {"test_a": OK_MODULE})
        for bad in ("0/4", "5/4", "x"):
            self.assertNotEqual(run_cli("--shard", bad, "--tests-dir", str(folder)).returncode, 0)

    def test_weigh_prints_times_and_writes_nothing(self):
        folder = make_folder(self.root, {"test_a": OK_MODULE, "test_b": OK_MODULE})
        before = sorted(p.name for p in ROOT.joinpath("tools").iterdir())
        result = run_cli("--weigh", "--tests-dir", str(folder))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(result.stdout, r"test_a = \d+\.\d\d")
        self.assertEqual(before, sorted(p.name for p in ROOT.joinpath("tools").iterdir()))


if __name__ == "__main__":
    unittest.main()
