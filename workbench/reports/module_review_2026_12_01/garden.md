# Vegetable garden — module review

Checked 1 December 2026 against the shipped module, its tests, and temporary invented records. This is a records and UX review, not growing advice. Garden keeps beds at shared Places, crops, dated plantings and harvests, and one-off jobs. Its job reminders, Place deletion restriction, and notes-free plan sheet are covered in `tests/test_module_garden.py:60-71,104-127`.

## Findings, worst first

1. **Important — a harvest can have an amount without a unit, or a unit without an amount.** `modules/garden/tables.toml:32-39` declares both independently optional; the form exposes both (`modules/garden/labels.toml:23-28`). I created an invented bean planting and saved two harvests, one with `amount = 2` and no unit and another with `unit = kg` and no amount; both were accepted. Expected: a quantified harvest says what was counted, while a harvest with no quantity leaves both blank. Actual: records can say “2” with no meaning or “kg” with no number. Require the pair together in the record validator and show a field-level correction; retain a date-only harvest as valid. Add create, edit, import, and helper Review checks.

2. **Important — the form can finish a job without recording the done day.** `modules/garden/labels.toml:30-37` exposes `done` and `done_on` separately, while the Mark done button sets both (`modules/garden/tables.toml:50-59`). In a temporary fixture I created “Invented mulching” with `done = true` and no `done_on`; the stored row had no done day. Its reminder goes because the watch filters on `done = false` (`modules/garden/tables.toml:61-63`), but the calendar and monthly count rely on `done_on` or a named press (`modules/garden/tables.toml:65-85`). Expected: a person completing a job through either control gets a recorded day or a clear choice to leave it unknown. Actual: the ordinary form can make the job disappear from both the due list and done-day evidence. Make Mark done the primary completion route; if the form still allows `done = true`, ask for `done_on` or explicitly say the day will be unknown. Test form, import, helper Review, and historic records.

3. **Minor, planned — harvests have no trend view.** Harvests have date, amount, unit, and planting (`modules/garden/tables.toml:32-39`), but no `bars` declaration; only jobs done has bars (`modules/garden/tables.toml:78-87`). `workbench/reports/2026-11-27-bar-charts-check.md:81-88` already proposes a harvest chart. For two invented harvests in different months, expected a way to see recorded yield change; actual is the harvest list alone. Add a count and unit-separated amount chart, with a completeness note; never add unlike units or infer yield from missing entries. This is an enhancement, not a regression.

## Limits

The first two cases were exercised through `Records` in temporary data; they were not checked in a browser. The chart observation is declaration inspection. No shipped files were changed.
