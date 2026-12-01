# Routines module review — 1 December 2026

Scope: `modules/routines/`, the generic record routes, Things to do and the existing tests. I exercised the date finding in a temporary invented household and inspected the privacy and wording paths. No shipped files changed.

## What works

A routine offers one next date, an optional repeat, Mark done, Skip this time and Undo. Each action adds one dated occurrence and never silently backfills missed repeats (`modules/routines/tables.toml:7-51`; `tests/test_routine_checklists.py:146-190`). Paused routines stay off reminders (`modules/routines/tables.toml:53-55`; `tests/test_routine_checklists.py:427-430`). The calendar and bars distinguish a skip from work done (`modules/routines/tables.toml:71-94`). Existing tests cover month-end and leap-day offers (`tests/test_routine_checklists.py:224-235`).

## Findings, worst first

### Important — free-text routine names can expose health details

- **Where:** The routine's `name` and `notes` are ordinary text, with no private flag (`modules/routines/tables.toml:7-19`). The form asks for a task name and suggests household examples, while the note help warns about access codes but not health details (`modules/routines/labels.toml:3-15`). The name appears on the list (`modules/routines/labels.toml:5`); generic export omits only columns marked sensitive (`src/dashboard/core/export.py:201-209`), and a helper's record view does the same (`src/dashboard/web/api.py:166-181`).
- **How to see it:** In an invented household, name a routine “Give Example Person a named treatment” and open Routines, Things to do, a broad helper view, or Export my records. This is a code-inspected exposure path, not a claim that a household has entered such a task.
- **Expected:** The form makes it clear that routine names can be seen and exported, so a person can choose neutral words. A truly private health reminder needs an explicit private design.
- **Actual/impact:** The current help only cautions about access codes. A plausible health task typed in the name would be visible like an ordinary task.
- **Suggested change:** Add concise name and note help: use general wording for health tasks because routines appear in lists, calendars, exports and helpers. If private routines are wanted, design the whole task and calendar privacy flow before adding a field flag.

### Minor — editing Last done can disagree with Times done

- **Where:** `last_done` is directly editable in the normal routine form (`modules/routines/labels.toml:4,13`), while Mark done adds a `times` row and updates Last done together (`modules/routines/tables.toml:21-35`); the Times done chart counts only `times` rows (`modules/routines/tables.toml:83-94`). The generic edit route saves form values (`src/dashboard/web/pages.py:554-571`).
- **How to see it:** I created an invented “Water Example seedlings” routine, then used the edit POST to set Last done to `20/05/27`. It returned 302 and stored `2027-05-20`, with **zero** Done or skipped rows. The chart therefore has no recorded completion for that date. This was exercised with a temporary test client; the UI layout was code-inspected.
- **Expected:** A person understands whether Last done is a historical note or a recorded completion.
- **Actual/impact:** The record can say it was last done while the detailed log and chart say no completion was recorded. This may be intentional for importing old knowledge, but the form gives no explanation.
- **Suggested change:** Add help beside Last done: editing it does not add a Done or skipped entry or a chart bar; use Mark done for a new completion. Consider making it read-only after a routine has occurrence history, with a separate correction flow if needed.
