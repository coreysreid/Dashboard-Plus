# 0211. Run the tests on several processes and split them across CI jobs

- **Status:** Accepted
- **Date:** 2026-12-14
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0064 (the real-browser check), 0096 (the Mac app preview)

## In plain words
Checking a change took 3 to 4 hours on the Windows computer GitHub lends us, and every pull request paid for it twice.
Now the tests are shared out across several jobs and several processes, and a pull request is checked once. Nothing is
skipped: the same 2,756 tests (before this decision's own 13) run, with the same single skip.

## What we chose
- **`tools/run_tests.py`** (Python only, no new library). It finds every `tests/test_*.py`, shares the modules among
  worker processes (one per CPU, or `--workers N`) and runs `python -m unittest <modules>` in each with
  `PYTHONPATH=src:tools:tests`, as `check_all.py` did before. It prints each worker's output, "Ran N" for each worker and
  the total, and exits non-zero if any worker fails or errors. Workers are separate processes, never threads.
- **The split** is greedy bin-packing (heaviest module into the lightest bin) over `tools/test_weights.toml`, seconds per
  module measured on Linux. It is deterministic (ties break by name). A module missing from the file gets the median
  weight. The runner refuses to run unless the shards together hold exactly the discovered modules, none twice, none
  missing.
- `--shard i/n` runs one part for a CI matrix job; `--serial` is the old single `unittest discover`; `--weigh` times
  every module and the 15 slowest tests in one process, and writes nothing (copy its table into the weights file by hand).
- **`tools/check_all.py`** runs the tests through `tools/run_tests.py`.
- **`ci.yml`:** pushes run only on `main`, plus every pull request and manual runs. A new push to a pull request cancels
  the older run (not on `main`). The checks job is a matrix of 2 Ubuntu parts and 4 Windows parts, each also using every
  CPU of its machine. The privacy, index and project-map checks run once per OS (in part 1). pip downloads are cached
  against `requirements.lock`. Every job has a timeout. The browser, Mac and portable jobs are unchanged; `portable`
  still has `needs: checks`, which waits for every part of the matrix and so still waits for all of them to pass.
- The Windows timeout is 90 minutes, Ubuntu 30, browser 30, Mac 40, portable 40. These are guesses at twice a hoped-for
  time, to be tightened once real runs exist.

## Why we chose it
- The tests are independent of each other (each builds its own temporary folder), and the work is CPU bound, so processes
  give close to a straight speed-up.
- Measured here on a 4-CPU Linux machine: the old serial run took 14m16s ("Ran 2756 tests", 1 skipped, in 852s); the new
  default run took 4m15s ("Ran 2769 tests", 1 skipped; the extra 13 are this decision's own tests). A second serial run with the 13 new tests took 13m51s ("Ran 2769 tests in 829s", 1 skipped), the same totals and skips as the parallel run. Running each of `--shard 1/4` to `4/4` also adds up to 2769 tests (see the report; one worker per CPU in each). The one failure in both serial runs was the project-map test, because the map was not yet regenerated while the files were being added; it is regenerated in this change. The speed-up is about 3.3 times on 4 CPUs; on the 4-CPU Windows runner split into 4 parts it should be far larger, to be confirmed on the pull request.
- Weights keep the parts even: with them every one of 4 parts is predicted at about 208s of work, and the largest single
  test (the Chromium click-through, 70s) fits easily.
- Counting "Ran N" and "skipped" per worker and in total makes any lost coverage visible, and the cover check makes it
  impossible by construction.

## What else we considered
- **Only `pytest-xdist`:** a new dependency, and unittest tests would need a different runner; rejected.
- **Threads:** the tests share the interpreter's state and are CPU bound; rejected.
- **A matrix without in-job workers:** would need more Windows jobs for the same time; rejected.
- **Splitting by file name alone:** unbalanced, since one module takes 70s and many take under a second.

## What this costs us (the downsides)
- Plain branch pushes no longer start CI; a branch gets checked when its pull request opens.
- More jobs at once (6 instead of 2 for checks), and more total machine minutes: each part repeats set-up (checkout,
  Python, install) so the cost in billed minutes goes up even though the waiting time drops.
- The weights file can go stale. That only makes the split a little uneven; it never skips a test.
- If two tests ever share something fixed on one machine (a port, a fixed file name), they could clash when run side by
  side. None did in the full runs of this decision.
- Windows timing was not measured here (Linux only); it can only be confirmed on the pull request.

## How hard it is to undo
Easy. Revert `check_all.py` and `ci.yml` to `python -m unittest discover -s tests` and a two-OS matrix. `run_tests.py
--serial` already behaves like the old command.

## We should revisit this if
- A Windows part regularly takes more than half its timeout, or the parts differ by more than 20% (re-run `--weigh`).
- A test starts failing only in the parallel run.

## Slowest work, for later (Linux, seconds, serial in one process)
Fifteen slowest modules: test_browser_check 70.1, test_sync_stage1 25.9, test_charts 25.5, test_restore 25.0,
test_export 21.6, test_mcp_connector 16.9, test_kept_reads_0199 15.0, test_question_loop_0171 14.5,
test_record_summary_fixes_0168 13.8, test_module_readiness 13.6, test_refunds_and_review_price 13.2,
test_review_undo_0164 12.0, test_speed_mixed_household_0207 11.7, test_no_secrets_notice_0146 11.1, test_server 10.8.

Fifteen slowest tests:
1. test_browser_check ... test_the_dashboard_works_in_a_real_browser 70.1
2. test_sync_stage1 UpgradeTests test_each_example_household_gets_permanent_ids_once_and_no_record_changes 14.2
3. test_kept_reads_0199 SamePagesTests test_every_example_household_looks_the_same_with_and_without_kept_reads 14.2
4. test_record_summary_fixes_0168 ExampleHouseholdsTests test_each_example_summary_keeps_its_own_date_and_the_soonest_linked_ones 10.6
5. test_review_undo_0164 ExampleHouseholds test_accept_and_undo_leave_each_example_household_as_it_was 9.1
6. test_stock_unit_history_0163 UpgradeAndExampleTests test_example_households_keep_each_entry_in_its_item_unit 8.7
7. test_refunds_and_review_price ExampleTests test_each_example_household_has_at_most_one_invented_refund_on_a_priced_stock_in 8.6
8. test_question_loop_0171 ExampleTests test_the_smiths_are_asked_about_whiskers_and_the_others_are_not 8.2
9. test_repository RepositoryTests test_nothing_private_is_committed 3.7
10. test_mcp_connector RealDashboardCheckTests test_a_wrong_proof_is_refused 3.2
11. test_routine_checklists ExampleHouseholds test_three_households_show_their_tasks_and_no_private_values 3.0
12. test_receipt_intake_0170 ExampleHouseholds test_each_household_brings_in_a_receipt 2.8
13. test_module_readiness ReadinessDataTests test_examples_load_their_answers_and_list_readiness_once 2.8
14. test_help_links_0203 HelpLinksTest test_every_full_page_shows_its_help_link 2.7
15. test_module_vehicle_running AcceptanceTests test_1_examples_link_each_reading_to_a_vehicle_and_each_estimate_to_a_service_and_unknown_ones_are_refused 2.6

Most of the slow ones load the example households again and again; sharing that set-up would speed them up, but that
means editing test code, which this decision does not do.

## Questions for User 1
- Is it fine that plain branch pushes no longer run CI (a branch is checked once its pull request is open, and `main` is
  checked after every merge)?
- Are about 4 parallel Windows jobs acceptable (6 check jobs in all, using more billed minutes in total)?
- Should a later piece speed up the slowest tests themselves?
