# Home care — module review

Checked 1 December 2026 against shipped declarations, module tests, and temporary invented records. Home care holds a job, its shared Place and People contact, chosen reminder and optional repeat, plus dated Work done. Mark done writes Work done and updates the job together (`modules/home_care/tables.toml:28-40`); the sheet omits notes and shows the linked contact's phone (`modules/home_care/sheets.toml:1-10`, `tests/test_module_home_care.py:159-187`).

## Findings, worst first

1. **Important — Last done can disagree with Work done.** The ordinary job form edits `last_done` directly (`modules/home_care/labels.toml:1-11`), but Work done is a separate table used by the calendar, bars and timeline (`modules/home_care/tables.toml:50-88`). I saved “Invented boiler check” with `last_done = 10/11/26` in temporary data; its Work done table had zero rows. Expected: a recorded last completion is traceable as one dated event, or clearly labelled as an unverified date. Actual: the job presents a last date while the history and trend say nothing was recorded. Route new completions through Mark done; retain an explicit “older date, no detailed log” migration path for existing jobs, and decide whether direct edits to Last done should create/correct a Work done entry. Test Undo and backdated corrections.

2. **Minor — half of a repeat choice is accepted and then offers no repeat.** The job declares `repeat_count` and `repeat_unit` independently optional (`modules/home_care/tables.toml:24-26`), although the help says to leave both blank for none (`modules/home_care/labels.toml:12-13`). In temporary records, both `repeat_count = 3` alone and `repeat_unit = months` alone saved. Expected: either a complete count-and-unit choice or no repeat. Actual: a partial setting can appear on the job without producing a usable suggestion when Mark done asks for the next date (`modules/home_care/tables.toml:36-38`). Validate the pair at save and in helper/import Review, and provide one clear correction message. Do not invent a due date for existing partial rows.

## Limits

Both inconsistencies were exercised through `Records`, with display effects inferred from the cited declarations. Browser form validation was not exercised. These findings concern consistency, not a claim that reminder dates are automatic: the household still chooses the next date.
