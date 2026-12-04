# All-module and interconnection review — 1 December 2026

Checked against `origin/main` `ba43786`. Six agents each reviewed distinct shipped modules, then three agents traced cross-module journeys. All 19 shipped modules have an individual file here; the three reports in `links/` cover supplies and places, care and emergency use, and money and commitments. An independent agent checked coverage, citations and invented-data rules across the 19 module files, and I corrected its one wording finding in `home_layout.md`. The agents reached their usage limit at the end of the cross-module pass; I read those completed files and checked the cited source locations directly. No shipped code was edited. This is not a full browser, physical-sheet or real-household test.

## First actions for Lane A, worst first

| Priority | Action | Evidence and acceptance gate |
|---|---|---|
| 1 — important, known privacy risk | Close Money import's short account-reference and discarded-heading paths already reported in PR #279. | `money.md`; screen before persistence and Review HTML, then rerun invented CSV cases. This is a tracked finding, not a new independent defect. |
| 2 — important, reproduced | Keep generic Readiness Answers forms from bypassing the reviewed question flow. | `readiness.md`; direct add without a review date was stored and counted as 1 of 49. Test direct new/edit routes, duplicates and unknown question keys. |
| 3 — important, reproduced | Protect Stock's historical unit and batch chronology. | `stock.md`; changing kg to packs relabelled saved amounts, and a backdated use drew from a future purchase. Require explicit conversion/reconciliation and a date-aware batch choice; test exports and Undo. |
| 4 — important, reproduced across modules | Make recorded water with no place visible as “place missing” to Readiness. | `links/stewardship.md`; Stock counted 12 litres and 3 days while the heat water question offered no candidate. Test supply card, question and drill together. |
| 5 — important, reproduced in separate modules | Use one clear linked-contact phone rule for People, Pets and Vehicles. | `links/care.md`; an alternate-only number can be treated as missing or print blank, while a selected roadside contact closes its gap without a number. Test all three views and sheets. |
| 6 — important, reproduced | Keep completion evidence and reminders together. | `garden.md`, `home_care.md`, `routines.md`, `medical.md`, `pets.md`; direct dates or done flags can disagree with event rows or next reminders. Decide whether to route edits through actions or mark older dates as unverified; test backdated entries and Undo. |
| 7 — important, code-inspected | Preserve the meaning of older Medicine doses and feeding-week checks after source edits. | `medicine_doses.md`, `pet_feeding.md`; later medication wording changes the linked display, and feeding edits do not invalidate a previously checked week. Test correction versus true switch and backdated import. |
| 8 — important, code-inspected | Apply the Vehicle running odometer warning when a helper proposal is accepted. | `vehicle_running.md`; the person form warns on lower/mixed readings but helper Review explicitly does not. Test both Review and direct entry with a deliberate override. |

## Cross-module decisions to schedule after correctness

`links/finances.md` sets out person-reviewed links from Money entries to Bill checks, Stock purchases and refunds, plus a deliberate Utilities-to-Bills link. These are planned integrations, not evidence that current Money totals are wrong. `links/care.md` also asks whether a Vehicle kit should relate to Medical's kit, because the current Stock item link says nothing about its first-aid checks. `links/stewardship.md` proposes optional, reviewed Stock movements from Garden harvests and food put out for a pet; it explicitly avoids guessing what was eaten. Each report gives acceptance gates and record boundaries.

## How to use these reports

Each module file states its own working behavior and ranks findings with exact source locations, invented reproduction steps, expected and observed behavior, suggested changes, and whether the claim was exercised or inferred from code. Start with the first-action table, open the named file, and make one Lane A change with a focused regression check. Preserve existing reviewed-record, privacy and no-assumed-safety boundaries. Later checks should include 320px browser use and rendered sheets for changes that affect emergency information.
