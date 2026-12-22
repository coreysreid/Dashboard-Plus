# 0331. Due for a re-check, and the Stock catalogue without retailer links

- **Status:** Accepted
- **Date:** 2026-12-22
- **Decided by:** User 1 (answers of 20 Dec 2026), built by Claude

## In plain words
A readiness question or seasonal checklist item tells you when its official page was last looked at more than a year ago. The Stock catalogue no longer links to shops; it keeps the common pack sizes.

## What we chose
- Decision (User 1): "Annual review where the updates are added in major releases. Important that content can be updated easily".
- Decision (User 1): "Due for a re-check" beside readiness questions and seasonal checklists: "Yes, show it".
- Decision (User 1): Stock catalogue shop links: "Drop the links but as part of stock list updates common qtys or packs is useful so they can be added or updated in releases".
- Beside a readiness question (its page and the list) and each seasonal checklist item (the switch page and under This month), **Due for a re-check** shows when the source's recorded check date is more than a year before today. The day is passed in; `source_due` in `core/country_packs.py` is the one rule. No new data field: every source already has a `checked` date, and `tools/check_sources.py` already fails any without one.
- The Stock catalogue's retailer and maker pack-size links are removed from its notes. `typical_sizes` stays as plain data, edited in releases. Shelf-life source links (official or maker pages for how long goods keep) stay.

## Why we chose it
- It is what User 1 asked for, and a yearly line matches shipping corrections in major releases.
- Plain data files keep updating easy.

## What else we considered
- A new `review_by` field on every item: more to maintain than checked date plus a year.
- The 90-day default in 0200: replaced for what a household sees; the tool's report is unchanged.

## What this costs us (the downsides)
- Drill steps and the tool's own report still use their earlier dates; only questions and checklists show the words.
- Retailer links gave a way to confirm a pack size; the notes now say to check the label.

## How hard it is to undo
Easy: remove the words from four templates; the catalogue links are in git history.

## We should revisit this if
- Households find the words on everything at once after a year and want them grouped.
