"""Run the test modules across several worker processes, split by measured time (decision 0211); a pull request that changes only modules runs only their tests (decision 0212)."""
from __future__ import annotations

import argparse
import json
import os
import re
import statistics
import subprocess
import sys
import tempfile
import time
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEIGHTS_FILE = ROOT / "tools" / "test_weights.toml"
LOADS_FILE = ROOT / "tools" / "test_modules.toml"
MODULES_DIR = ROOT / "modules"
EVERY = "*"  # a test that uses every module, including any added later
# A test that reads the whole modules folder or the default one, walks the repository, or hands the repository
# folder itself to a tool (the privacy, index, map and source checks), depends on every module.
WALKS_REPOSITORY = r"""\brglob\(|os\.walk\(|repofiles|ls-files|\((?:str\()?ROOT\)"""
WHOLE_FOLDER = re.compile(r"""ROOT\s*/\s*["']modules["'](?!\s*/)|DEFAULT_MODULES_DIR|""" + WALKS_REPOSITORY)
# A test that reads documentation or index files; it runs when only paperwork changed.
READS_PAPERWORK = re.compile(r"""["']docs["']|docs/|project_map|INDEX\.md|README|""" + WALKS_REPOSITORY, re.IGNORECASE)
RAN = re.compile(r"^Ran (\d+) tests? in ", re.MULTILINE)
SKIPPED = re.compile(r"skipped=(\d+)")


def discover(tests_dir: Path) -> list[str]:
    """Return the module names of every tests/test_*.py file, sorted."""
    return sorted(p.stem for p in Path(tests_dir).glob("test_*.py"))


def load_weights(path: Path) -> dict[str, float]:
    """Read seconds per module from a TOML file with a [seconds] table; a missing file means none."""
    path = Path(path)
    if not path.is_file():
        return {}
    with path.open("rb") as handle:
        table = tomllib.load(handle).get("seconds", {})
    return {str(name): float(value) for name, value in table.items()}


def weight_of(modules: list[str], weights: dict[str, float]) -> dict[str, float]:
    """Give each module its weight; one missing from the file gets the median of those known."""
    known = [weights[m] for m in modules if m in weights]
    median = statistics.median(known) if known else 1.0
    return {m: weights.get(m, median) for m in modules}


def pack(modules: list[str], parts: int, weights: dict[str, float]) -> list[list[str]]:
    """Split modules into `parts` groups by greedy bin-packing: heaviest first into the lightest group.

    The order depends only on the weights and the names, so the same input always gives the same split.
    """
    parts = max(1, min(parts, len(modules))) if modules else 1
    given = weight_of(modules, weights)
    bins: list[list[str]] = [[] for _ in range(parts)]
    loads = [0.0] * parts
    for name in sorted(modules, key=lambda m: (-given[m], m)):
        target = min(range(parts), key=lambda i: (loads[i], i))
        bins[target].append(name)
        loads[target] += given[name]
    return [sorted(b) for b in bins]


def shards(modules: list[str], count: int, weights: dict[str, float]) -> list[list[str]]:
    """Split modules into `count` CI shards (a shard may be empty only if there are fewer modules)."""
    result = pack(modules, count, weights)
    while len(result) < count:
        result.append([])
    return result


def check_cover(discovered: list[str], parts: list[list[str]]) -> None:
    """Refuse unless the parts together hold exactly the discovered modules, once each."""
    flat = [m for part in parts for m in part]
    duplicates = sorted({m for m in flat if flat.count(m) > 1})
    gaps = sorted(set(discovered) - set(flat))
    extras = sorted(set(flat) - set(discovered))
    if duplicates or gaps or extras:
        raise SystemExit(f"Refusing to run: the split is wrong (duplicates {duplicates}, missing {gaps}, unknown {extras}).")


def module_names(modules_dir: Path = MODULES_DIR) -> set[str]:
    """Return the name of every module folder (one holding a module.toml)."""
    return {p.name for p in Path(modules_dir).iterdir() if (p / "module.toml").is_file()} if Path(modules_dir).is_dir() else set()


def load_loads(path: Path = LOADS_FILE) -> dict[str, object]:
    """Read tools/test_modules.toml: for each test module, the modules it loaded ("*" for every one) (decision 0212)."""
    path = Path(path)
    if not path.is_file():
        return {}
    with path.open("rb") as handle:
        table = tomllib.load(handle).get("loads", {})
    return {str(name): (EVERY if value == EVERY else set(value)) for name, value in table.items()}


def write_loads(path: Path, recorded: dict[str, set[str]], names: set[str]) -> None:
    """Write tools/test_modules.toml from one full run's record: "*" where a test loaded every module."""
    lines = ["# Which modules each test module loads, recorded by: python tools/run_tests.py --record-modules (decision 0212).",
             "# \"*\" means every module. A test missing here is treated as using every module. Generated; do not edit by hand.",
             "[loads]"]
    for test in sorted(recorded):
        used = recorded[test] & names  # made-up modules that tests build for themselves are left out
        value = '"*"' if names and names <= used else "[" + ", ".join(f'"{m}"' for m in sorted(used)) + "]"
        lines.append(f"{test} = {value}")
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def named_modules(source: str, names: set[str]) -> object:
    """The modules a test's source names (quoted, or in a path or table name), or EVERY if it reads the whole folder."""
    if WHOLE_FOLDER.search(source):
        return EVERY
    return {m for m in names if re.search(r"""["'/]""" + re.escape(m) + r"""(?=["'./])""", source)}


def owners(test: str, tests_dir: Path, names: set[str], loads: dict[str, object]) -> object:
    """The modules whose change could break this test: those it names plus those it was recorded loading.

    A test missing from the record counts as using every module, so a new test is never skipped by mistake."""
    named = named_modules((Path(tests_dir) / f"{test}.py").read_text(encoding="utf-8"), names)
    recorded = loads.get(test, EVERY)
    if named == EVERY or recorded == EVERY:
        return EVERY
    return named | recorded


def classify(path: str, names: set[str]) -> tuple[str, str]:
    """Sort one changed file: ("module", name), ("test", module), ("paperwork", path) or ("core", path)."""
    path = path.replace("\\", "/").strip()
    parts = path.split("/")
    if len(parts) >= 3 and parts[0] == "modules" and not parts[1].startswith((".", "_")):
        return ("module", parts[1])  # a folder under modules/, even one being added or removed
    if len(parts) == 2 and parts[0] == "tests" and re.fullmatch(r"test_\w+\.py", parts[1]):
        return ("test", parts[1][:-3])
    if parts[0] == "docs" or parts[-1] == "INDEX.md" or (
            parts[-1].endswith(".md") and parts[0] not in {"src", "tools", "tests", "examples", "modules"}):
        return ("paperwork", path)
    return ("core", path)


def select(changed: list[str] | None, tests_dir: Path, modules_dir: Path = MODULES_DIR,
           loads: dict[str, object] | None = None) -> tuple[list[str] | None, str]:
    """Choose the test modules a set of changed files needs; None means every test. Also returns why, in words.

    Only modules, test files and paperwork can narrow the run; any other file (src/, tools/, shared test helpers,
    config, workflows, requirements, examples) means every test, and so does an unknown or empty list."""
    discovered = discover(tests_dir)
    if not changed:
        return None, "the changed files could not be listed, so every test runs"
    names = module_names(modules_dir)
    sorted_out = [classify(path, names) for path in changed]
    core = [what for kind, what in sorted_out if kind == "core"]
    if core:
        more = f" and {len(core) - 1} more" if len(core) > 1 else ""
        return None, f"shared code or settings changed ({core[0]}{more}), so every test runs"
    touched = {what for kind, what in sorted_out if kind == "module"}
    tests = {what for kind, what in sorted_out if kind == "test"}
    paperwork = any(kind == "paperwork" for kind, _ in sorted_out)
    loads = load_loads() if loads is None else loads
    chosen = set()
    for test in discovered:
        source = (Path(tests_dir) / f"{test}.py").read_text(encoding="utf-8")
        used = owners(test, tests_dir, names | touched, loads)
        if touched and (used == EVERY or used & touched):
            chosen.add(test)
        elif test in tests or (paperwork and READS_PAPERWORK.search(source)):
            chosen.add(test)
    said = []
    if touched:
        said.append("the " + ", ".join(sorted(touched)) + (" module" if len(touched) == 1 else " modules"))
    if tests:
        said.append(f"{len(tests)} test file(s)")
    if paperwork:
        said.append("documents")
    return sorted(chosen), (f"only {' and '.join(said)} changed, so {len(chosen)} of {len(discovered)} test modules "
                            f"run: every test that uses those modules or reads those files")


def changed_files(base: str, cwd: Path = ROOT) -> list[str] | None:
    """List the files changed between `base` and HEAD (from where they part), old and new names; None if git fails."""
    result = subprocess.run(["git", "diff", "--name-only", "--no-renames", f"{base}...HEAD"], cwd=cwd,
                            capture_output=True, text=True)
    if result.returncode != 0:
        return None
    return [line for line in result.stdout.splitlines() if line.strip()]


def pull_request_base(cwd: Path = ROOT) -> str | None:
    """On GitHub's trial merge of a pull request, return its first parent (the target branch); else None."""
    result = subprocess.run(["git", "rev-list", "--parents", "-n", "1", "HEAD"], cwd=cwd, capture_output=True, text=True)
    commits = result.stdout.split()
    return commits[1] if result.returncode == 0 and len(commits) == 3 else None


def test_env() -> dict[str, str]:
    """The environment every test process gets: the same search path check_all has always used."""
    paths = [str(ROOT / "src"), str(ROOT / "tools"), str(ROOT / "tests")]
    return dict(os.environ, PYTHONPATH=os.pathsep.join(paths))


def start_group(modules: list[str], verbose: bool, tests_dir: Path | None, log, record: Path):
    """Start one worker process running unittest over its modules, writing to the open file `log` and noting in
    `record` which module folders each test module loads."""
    command = [sys.executable, str(Path(__file__).resolve()), "--worker", "--record", str(record)]
    command += (["--verbose"] if verbose else []) + modules
    env = test_env()
    if tests_dir is not None:
        env["PYTHONPATH"] = os.pathsep.join([str(Path(tests_dir).resolve()), env["PYTHONPATH"]])
    return subprocess.Popen(command, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)


def worker(modules: list[str], verbose: bool, record: Path | None) -> int:
    """Inside one worker process: run the named test modules like `python -m unittest`, and if `record` is given,
    write which module folders each test module loaded, as JSON (decision 0212)."""
    sys.path[:0] = [str(ROOT)]
    loaded: dict[str, set[str]] = {}
    current = {"test": ""}
    if record is not None:
        from dashboard.core import modules as module_loader

        original = module_loader.load_module

        def load_module(folder, *args, **kwargs):
            loaded.setdefault(current["test"], set()).add(Path(folder).name)
            return original(folder, *args, **kwargs)

        module_loader.load_module = load_module

    class Marked(unittest.TestSuite):
        """One test module's tests; notes which module is running, for the record."""

        def __init__(self, name, tests):
            super().__init__(tests)
            self.name = name

        def run(self, result, debug=False):
            current["test"] = self.name
            loaded.setdefault(self.name, set())
            return super().run(result, debug)

    loader = unittest.TestLoader()
    suite = unittest.TestSuite(Marked(name, loader.loadTestsFromName(name)) for name in modules)
    runner = unittest.TextTestRunner(verbosity=2 if verbose else 1, warnings=None if sys.warnoptions else "default")
    result = runner.run(suite)
    if record is not None:
        record.write_text(json.dumps({test: sorted(used) for test, used in loaded.items() if test}), encoding="utf-8")
    return 0 if result.wasSuccessful() else 1


def check_loads(recorded: dict[str, set[str]], loads: dict[str, object], names: set[str]) -> list[str]:
    """Return a line for each test that loaded a module tools/test_modules.toml does not list for it.

    A test missing from the file is fine (it already counts as using every module); a listed one that now loads
    more would be skipped when it should run, so that must be fixed by recording again."""
    problems = []
    for test in sorted(recorded):
        listed = loads.get(test, EVERY)
        if listed == EVERY:
            continue
        extra = sorted((recorded[test] & names) - listed)
        if extra:
            problems.append(f"{test} now loads {', '.join(extra)}, which tools/test_modules.toml does not list for it.")
    return problems


def run_parallel(modules: list[str], workers: int, weights: dict[str, float], verbose: bool, tests_dir: Path | None = None,
                 recorded: dict[str, set[str]] | None = None) -> int:
    """Split modules over `workers` separate processes, print each one's output and the totals; return the exit code.

    If `recorded` is a dict, it is filled with the module folders each test module loaded."""
    groups = [g for g in pack(modules, workers, weights) if g]
    if not groups:
        print("No test modules to run.")
        return 0
    check_cover(modules, groups)
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        logs = [open(Path(tmp) / f"worker{i}.log", "wb") for i in range(len(groups))]
        records = [Path(tmp) / f"worker{i}.json" for i in range(len(groups))]
        started = time.perf_counter()
        procs = [start_group(g, verbose, tests_dir, log, rec) for g, log, rec in zip(groups, logs, records)]
        for group, proc, log, rec in zip(groups, procs, logs, records):
            code = proc.wait()
            log.close()
            if recorded is not None and rec.is_file():
                for test, used in json.loads(rec.read_text(encoding="utf-8")).items():
                    recorded.setdefault(test, set()).update(used)
            text = Path(log.name).read_text(encoding="utf-8", errors="replace")
            ran = RAN.search(text)
            last = text.strip().splitlines()[-1] if text.strip() else ""
            results.append({
                "modules": group, "code": code, "output": text,
                "ran": int(ran.group(1)) if ran else 0,
                "skipped": sum(int(n) for n in SKIPPED.findall(last)),
                "seconds": time.perf_counter() - started,
            })
    failed = 0
    for number, res in enumerate(results, 1):
        print(f"===== Worker {number}/{len(results)}: {len(res['modules'])} modules =====")
        print(res["output"].rstrip())
        print(f"Worker {number}: Ran {res['ran']} tests, skipped {res['skipped']}, exit {res['code']}")
        if res["code"] != 0:
            failed += 1
    total = sum(r["ran"] for r in results)
    skipped = sum(r["skipped"] for r in results)
    print(f"\nRan {total} tests in {len(results)} workers, skipped {skipped}.")
    if failed:
        print(f"{failed} worker(s) failed.")
        # A CI log keeps only the end of this output, so name each failing test and its last line here.
        blocks = re.split(r"\n={20,}\n", "\n".join(res["output"] for res in results))
        for block in blocks:
            head = block.strip().splitlines()[:1]
            if head and re.match(r"(FAIL|ERROR): ", head[0]):
                lines = block.strip().splitlines()
                why = [line for line in lines[1:] if re.match(r"\w*(Error|Exception|Timeout)", line)]  # the traceback ends before any later noise
                print(f"  {head[0][:200]}\n    {(why[0] if why else lines[-1])[:300]}")
        return 1
    print("All workers passed.")
    return 0


def weigh(modules: list[str], tests_dir: Path) -> int:
    """Time every module in this one process, one after another; print module seconds and the 15 slowest tests."""
    sys.path[:0] = [str(Path(tests_dir).resolve()), str(ROOT / "tools"), str(ROOT / "src")]
    module_times: dict[str, float] = {}
    test_times: dict[str, float] = {}

    class Timed(unittest.TestResult):
        started = 0.0

        def startTest(self, test):  # noqa: N802
            super().startTest(test)
            self.started = time.perf_counter()

        def stopTest(self, test):  # noqa: N802
            test_times[test.id()] = time.perf_counter() - self.started
            super().stopTest(test)

    loader = unittest.TestLoader()
    for name in modules:
        suite = loader.loadTestsFromName(name)
        begin = time.perf_counter()
        suite.run(Timed())
        module_times[name] = time.perf_counter() - begin
    print("[seconds]")
    for name in modules:
        print(f"{name} = {module_times[name]:.2f}")
    print(f"\n# total {sum(module_times.values()):.0f}s over {len(modules)} modules")
    print("# 15 slowest modules: " + ", ".join(f"{n} {module_times[n]:.1f}s" for n in sorted(module_times, key=module_times.get, reverse=True)[:15]))
    print("# 15 slowest tests:")
    for name in sorted(test_times, key=test_times.get, reverse=True)[:15]:
        print(f"#   {test_times[name]:.1f}s {name}")
    return 0


def main(argv: list[str] | None = None) -> int:
    """Parse the options and run the tests in the chosen way; return the exit code."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")  # a worker's output may hold a character a Windows console cannot print
    parser = argparse.ArgumentParser(description="Run tests/test_*.py across worker processes.")
    parser.add_argument("--workers", type=int, default=os.cpu_count() or 1, help="worker processes (default: CPU count)")
    parser.add_argument("--shard", metavar="I/N", help="run only part I of N (1-based), for a CI matrix job")
    parser.add_argument("--serial", action="store_true", help="one process running unittest discover, as before")
    parser.add_argument("--weigh", action="store_true", help="print per-module times (serial, writes nothing)")
    parser.add_argument("--verbose", action="store_true", help="pass -v to unittest")
    parser.add_argument("--tests-dir", default=str(ROOT / "tests"), help="folder holding test_*.py (default: tests)")
    parser.add_argument("--weights", default=str(WEIGHTS_FILE), help="weights file (default: tools/test_weights.toml)")
    parser.add_argument("--changed-since", metavar="REF",
                        help="run only the tests the files changed since REF need (decision 0212), for example origin/main")
    parser.add_argument("--pull-request", action="store_true",
                        help="on GitHub's trial merge of a pull request, run only the tests its changes need; "
                             "anywhere else, every test")
    parser.add_argument("--record-modules", action="store_true",
                        help="run every test and rewrite tools/test_modules.toml with the modules each one loads")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--record", help=argparse.SUPPRESS)
    parser.add_argument("names", nargs="*", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)

    if args.names and not args.worker:
        parser.error("unexpected arguments: " + " ".join(args.names))
    if args.worker:
        return worker(args.names, args.verbose, Path(args.record) if args.record else None)
    tests_dir = Path(args.tests_dir)
    modules = discover(tests_dir)
    if args.workers < 1:
        parser.error("--workers must be 1 or more")
    if args.weigh:
        return weigh(modules, tests_dir)
    if args.serial:
        command = [sys.executable, "-m", "unittest", "discover", "-s", str(tests_dir)] + (["-v"] if args.verbose else [])
        return subprocess.run(command, cwd=ROOT, env=test_env()).returncode
    if args.record_modules and (args.shard or args.changed_since or args.pull_request):
        parser.error("--record-modules runs every test, so it cannot be combined with --shard, --changed-since or --pull-request")

    loads = load_loads()
    if args.changed_since or args.pull_request:
        base = args.changed_since or pull_request_base()
        chosen, why = select(changed_files(base) if base else None, tests_dir, loads=loads)
        if base is None:
            why = "this is not a pull request's trial merge, so every test runs"
        print(f"Choosing tests (decision 0212): {why}.")
        if chosen is not None:
            print("Every test runs again on main after the merge.")
            modules = chosen

    weights = load_weights(Path(args.weights))
    recorded: dict[str, set[str]] = {}
    if args.shard:
        match = re.fullmatch(r"(\d+)/(\d+)", args.shard)
        if not match or not 1 <= int(match.group(1)) <= int(match.group(2)):
            parser.error("--shard must look like I/N with 1 <= I <= N, for example 2/4")
        index, count = int(match.group(1)), int(match.group(2))
        parts = shards(modules, count, weights)
        check_cover(modules, parts)
        chosen = parts[index - 1]
        print(f"Shard {index}/{count}: {len(chosen)} of {len(modules)} modules.")
        code = run_parallel(chosen, args.workers, weights, args.verbose, tests_dir, recorded)
    else:
        code = run_parallel(modules, args.workers, weights, args.verbose, tests_dir, recorded)

    names = module_names()
    if args.record_modules:
        if code != 0:
            print("Not writing tools/test_modules.toml: fix the failing tests first.")
            return code
        write_loads(LOADS_FILE, recorded, names)
        print(f"Wrote tools/test_modules.toml for {len(recorded)} test modules.")
        return 0
    problems = check_loads(recorded, loads, names)
    if problems and Path(args.tests_dir).resolve() == (ROOT / "tests").resolve():
        print("\nThe record of which modules each test loads is out of date (decision 0212):")
        for line in problems:
            print("  " + line)
        print("Run: python tools/run_tests.py --record-modules")
        return 1
    return code


if __name__ == "__main__":
    sys.exit(main())
