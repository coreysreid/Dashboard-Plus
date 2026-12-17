# 0212. A pull request that changes only modules runs the tests that use them

- **Status:** Accepted
- **Date:** 2026-12-16
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0211 (parallel tests and faster CI)

## In plain words
Decision (User 1): test by module: "if you update a module you check that module". Running 4 Windows test jobs side by
side is fine, and time is not an issue (16 December 2026).

Now a pull request that changes only modules (with their own tests and documents) runs every test that uses those
modules and skips the tests that cannot be affected. A change to the program itself still runs every test, and so does
every push to `main` after a merge. Most tests try every module together through the example households, so a module
change still runs about two thirds to nine tenths of the tests; a change to documents alone runs about a fifth.

## What we chose
- **`tools/run_tests.py --pull-request`** (used by CI on pull requests only). On GitHub's trial merge of a pull request
  it lists the files the pull request changed (the merge against its first parent) and sorts each one:
  - a file under `modules/<name>/`: that module (also for a module being added or removed);
  - a `tests/test_*.py` file: that test runs;
  - paperwork: anything under `docs/`, any `INDEX.md`, and other Markdown files outside `src/`, `tools/`, `tests/`,
    `examples/` and `modules/`: the tests that read documents run;
  - anything else (`src/`, `tools/`, shared test helpers such as `tests/support.py`, `examples/`, `workbench/` drafts,
    workflows, requirements, settings): **every test runs**. So does a list git cannot give, an empty one, or a run
    that is not a pull request's trial merge.
- **Which modules a test uses** is the union of two things, so a fault is not missed:
  1. **What it really loaded.** `tools/test_modules.toml` records, for every test module, the module folders it loaded
     in a full run (`"*"` when it loaded every one, so a module added later counts too). Every run's workers note each
     `load_module` call (the one function every module goes through) against the test module running.
     `python tools/run_tests.py --record-modules` runs every test and rewrites the file.
  2. **What its source names.** A module named in a quoted string, a path or a table name (`"stock.items"`), and every
     module if the test reads the whole `modules` folder or the default one, walks the repository, or hands the
     repository folder to a check (privacy, index, project map, official sources).

  A test missing from the record counts as using every module, so a new test is never skipped by mistake.
- **The record checks itself.** After any run, if a test loaded a module the record does not list for it, the run fails
  and says to run `--record-modules`. A test that changes is always run on its pull request, so it is caught there.
- **`ci.yml`:** the checks jobs and the Mac job fetch two commits on a pull request and pass `--pull-request` (the Mac
  job through `tools/check_all.py --pull-request`). Pushes to `main` and manual runs pass nothing and run everything.
  The 6-part split (2 Ubuntu, 4 Windows) is unchanged and shares out only the chosen tests. The privacy, index,
  official-source and project-map checks, the real-browser check and the portable Windows build run as before.
- Measured on this repository (share of the test time in `tools/test_weights.toml`): a change to the Wine module with
  its decision record runs 78 of 177 test modules (68% of the test time); most modules 68% to 74%; Pets 78%;
  People 90%; Stock 94% (nearly every test uses Stock); documents
  alone 21%.

## Why we chose it
- It is what User 1 asked for, without trusting a guess: the record comes from what each test really did.
- Modules here are declarations read by the shared program, and most tests load the example households, which use
  every module. Skipping those tests on a module change would leave real faults to be found on `main`, after Lane A
  has merged. Running them keeps "green on the pull request" meaning what it meant before.
- Nothing new is needed: the standard library and git, which every runner has.

## What else we considered
- **Only the tests whose file names match the module** (`test_module_wine.py` for Wine): simple, but it would skip
  the example-household, export, restore, help and privacy tests that load every module; rejected.
- **Guessing from the test's source alone:** tests can load every module without naming any (through the default
  modules folder or the example households); rejected as the only rule, kept as half of it.
- **GitHub's `paths` filters on the workflow:** they can only run or skip whole jobs, not choose tests; rejected.
- **Skipping the tests that load every module on a module change, leaving them to `main`:** much faster for small
  modules, but a fault would reach `main` before anyone saw it; not chosen. It can be revisited if User 1 prefers speed.

## What this costs us (the downsides)
- The saving is modest for most module changes (about a third of the test time), and small for People and Stock.
- `tools/test_modules.toml` must be rewritten when a test starts loading more modules (a run fails and says how). A
  stale file errs one way only when it lists too much, which just runs a few extra tests.
- A pull request's checks no longer prove every test passes; `main` does that after the merge. A fault that only a
  skipped test would catch shows up on `main`'s next run.
- Module files read outside `load_module` and not named in a test's source would be missed; none exist today.

## How hard it is to undo
Easy. Remove `--pull-request` from `ci.yml` (and `fetch-depth`); every run is then the full run of decision 0211.

## We should revisit this if
- A pull request passes and the next run on `main` fails in a test that was skipped.
- The record needs rewriting on most pull requests, which would mean the rule is too fiddly to live with.
