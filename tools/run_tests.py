"""Run every test module across several worker processes, split by measured time (decision 0211)."""
from __future__ import annotations

import argparse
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


def test_env() -> dict[str, str]:
    """The environment every test process gets: the same search path check_all has always used."""
    paths = [str(ROOT / "src"), str(ROOT / "tools"), str(ROOT / "tests")]
    return dict(os.environ, PYTHONPATH=os.pathsep.join(paths))


def start_group(modules: list[str], verbose: bool, tests_dir: Path | None, log):
    """Start one worker process: python -m unittest over its modules, writing to the open file `log`."""
    command = [sys.executable, "-m", "unittest"] + (["-v"] if verbose else []) + modules
    env = test_env()
    if tests_dir is not None:
        env["PYTHONPATH"] = os.pathsep.join([str(Path(tests_dir).resolve()), env["PYTHONPATH"]])
    return subprocess.Popen(command, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)


def run_parallel(modules: list[str], workers: int, weights: dict[str, float], verbose: bool, tests_dir: Path | None = None) -> int:
    """Split modules over `workers` separate processes, print each one's output and the totals; return the exit code."""
    groups = [g for g in pack(modules, workers, weights) if g]
    if not groups:
        print("No test modules to run.")
        return 0
    check_cover(modules, groups)
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        logs = [open(Path(tmp) / f"worker{i}.log", "wb") for i in range(len(groups))]
        started = time.perf_counter()
        procs = [start_group(g, verbose, tests_dir, log) for g, log in zip(groups, logs)]
        for group, proc, log in zip(groups, procs, logs):
            code = proc.wait()
            log.close()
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
    parser = argparse.ArgumentParser(description="Run tests/test_*.py across worker processes.")
    parser.add_argument("--workers", type=int, default=os.cpu_count() or 1, help="worker processes (default: CPU count)")
    parser.add_argument("--shard", metavar="I/N", help="run only part I of N (1-based), for a CI matrix job")
    parser.add_argument("--serial", action="store_true", help="one process running unittest discover, as before")
    parser.add_argument("--weigh", action="store_true", help="print per-module times (serial, writes nothing)")
    parser.add_argument("--verbose", action="store_true", help="pass -v to unittest")
    parser.add_argument("--tests-dir", default=str(ROOT / "tests"), help="folder holding test_*.py (default: tests)")
    parser.add_argument("--weights", default=str(WEIGHTS_FILE), help="weights file (default: tools/test_weights.toml)")
    args = parser.parse_args(argv)

    tests_dir = Path(args.tests_dir)
    modules = discover(tests_dir)
    if args.workers < 1:
        parser.error("--workers must be 1 or more")
    if args.weigh:
        return weigh(modules, tests_dir)
    if args.serial:
        command = [sys.executable, "-m", "unittest", "discover", "-s", str(tests_dir)] + (["-v"] if args.verbose else [])
        return subprocess.run(command, cwd=ROOT, env=test_env()).returncode

    weights = load_weights(Path(args.weights))
    if args.shard:
        match = re.fullmatch(r"(\d+)/(\d+)", args.shard)
        if not match or not 1 <= int(match.group(1)) <= int(match.group(2)):
            parser.error("--shard must look like I/N with 1 <= I <= N, for example 2/4")
        index, count = int(match.group(1)), int(match.group(2))
        parts = shards(modules, count, weights)
        check_cover(modules, parts)
        chosen = parts[index - 1]
        print(f"Shard {index}/{count}: {len(chosen)} of {len(modules)} modules.")
        return run_parallel(chosen, args.workers, weights, args.verbose, tests_dir)
    return run_parallel(modules, args.workers, weights, args.verbose, tests_dir)


if __name__ == "__main__":
    sys.exit(main())
