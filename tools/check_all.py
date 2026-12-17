"""Run every check a change must pass before it is pushed, with one command."""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECKS = [
    ("Privacy check", [sys.executable, "tools/check_privacy.py"]),
    ("Index check", [sys.executable, "tools/check_indexes.py"]),
    ("Official sources are well formed", [sys.executable, "tools/check_sources.py"]),
    ("Project map is up to date", [sys.executable, "tools/make_project_map.py", "--check"]),
    ("Tests", [sys.executable, "tools/run_tests.py"]),
]


def main(argv: list[str] | None = None) -> int:
    """Run each check in turn and print a one-line verdict for each; return 1 if any failed.

    `--pull-request` is passed on to the tests, which then run only what a pull request's changes need (decision 0212)."""
    parser = argparse.ArgumentParser(description="Run every check a change must pass.")
    parser.add_argument("--pull-request", action="store_true",
                        help="on GitHub's trial merge of a pull request, run only the tests its changes need")
    args = parser.parse_args(argv)
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
    failed = []
    for name, command in CHECKS:
        if name == "Tests" and args.pull_request:
            command = command + ["--pull-request"]
        result = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"PASS  {name}")
        else:
            failed.append(name)
            print(f"FAIL  {name}")
            print((result.stdout + result.stderr).strip()[-3000:])
    if failed:
        print(f"\n{len(failed)} check(s) failed. Fix them before pushing.")
        if "Project map is up to date" in failed:
            print("For the project map, run: python tools/make_project_map.py")
        return 1
    print("\nAll checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
