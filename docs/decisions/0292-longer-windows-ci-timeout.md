# 0292. Give each Windows test part 150 minutes before CI stops it

- **Status:** Accepted
- **Date:** 2026-12-18
- **Decided by:** Claude (technical decision delegated by User 1, who said waiting time is not an issue)
- **Builds on:** 0211 (parallel tests and faster CI), 0212 (test by module on pull requests)

## In plain words
GitHub's shared Windows computers have become slow enough that one of the four Windows test parts was stopped at its
90-minute limit before it finished, so a pull request that was otherwise fully green could not be merged. Each Windows
part now has 150 minutes. Nothing about what is tested changes.

## What we chose
- In `.github/workflows/ci.yml`, the `checks` job's Windows timeout goes from 90 to 150 minutes. Ubuntu stays at 30.
- Nothing else changes: the same four Windows parts, the same tests, the same other timeouts.

## Why we chose it
- On 17 December 2026 Windows parts took about 80 to 85 minutes, and part 4 of the collections total pull request was
  cancelled at exactly 90 minutes (started 15:14, cancelled 16:44 UTC) while the other parts and every other job passed.
- 0211 set 90 minutes as "twice a hoped-for time, to be tightened once real runs exist"; real runs now show the shared
  runners, busy with a dozen open pull requests, need more room.
- A cancelled part means a full re-run of about 90 minutes, so a timeout that is too tight costs more time than it saves.

## What else we considered
- **A fifth or sixth Windows part:** spreads the work, but more parts compete for the same busy machines and each repeats
  the set-up; worth trying later, together with speeding up the slowest tests.
- **Re-running the cancelled part by hand:** works once, but the next busy evening hits the same limit.
- **Skipping slow tests on Windows:** would hide Windows-only faults; rejected.

## What this costs us (the downsides)
- A Windows part that truly hangs now wastes up to 150 minutes of runner time before it is stopped, not 90.
- It treats the symptom: the tests themselves are no faster.

## How hard it is to undo
Easy. Change the one number in `ci.yml` back.

## We should revisit this if
- Windows parts regularly finish in under 60 minutes again, or regularly need more than 120 (then split them further or
  speed up the slowest tests).
