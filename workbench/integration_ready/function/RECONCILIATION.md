# Older UX findings: fixed versus still worth a focused pass

Checked **3 December 2026** against main `ba43786`. This reconciles reports from 27–29 November before Lane A acts on them. A report date alone does not prove that its finding remains open after later decisions. Use invented data only.

## Already acted on; keep their regression tests

| Earlier report | Current recorded resolution | Gate to retain |
|---|---|---|
| `2026-11-27-bring-in-messy-trackers.md` blocker and future-date rows | Decision 0144 says empty and future dates are row-level problems, not a crash or silently accepted future entry (`docs/decisions/0144-batch-23-checks-acted-on.md`). | Keep a mixed file with one blank date: good rows remain ready and nothing is dated today by default. |
| `2026-11-27-rewalk-after-tidy.md` focus/skip/heading findings | Decision 0144 moves record-page focus to the top, adds skip links and focuses the Undo notice. | Keep keyboard and screen-reader checks after changes to record tools and calendar actions. |
| `2026-11-27-read-me-check.md` and core wording from `2026-11-27-words-audit.md` | Decision 0144 adopts the exact read-me and agreed-word changes. | Recheck the built Windows/Mac read-me after release packaging changes, not a duplicate wording patch. |
| `2026-11-27-store-what-must-not-be-stored.md` broad input leaks | Decision 0143 closes the tested card separator and plain-note patterns, with normalisation and refusal; separate Money bank-file import gaps remain in PR #279. | Keep the original adversarial invented strings in the privacy suite and add the PR #279 bank-file cases. |
| `2026-11-29-read-first-pages.md` phone and 1280px layout | Decision 0156 puts the first facts sooner on phone and fills the wide grid. | Recheck with custom layouts and a long name; do not implement the old two findings again. |

## Defined leftovers from accepted decision 0144

Decision 0144 explicitly leaves these for later. They are small, specific integration candidates; use the named old report for exact words, then confirm on current main before changing the route.

| Candidate | Current source and next test |
|---|---|
| Bring in a feeding row with no Food column | `workbench/reports/2026-11-27-bring-in-messy-trackers.md:41-47`; import an invented old tracker that records pet, date/time and amount but no food. Offer a deliberate “Food not recorded” choice if data rules permit, never fabricate a food name. |
| Narrow Medicine doses' recipient chooser | `workbench/reports/2026-11-27-bring-in-messy-trackers.md:55-62`; with People containing a business contact and two residents, Given to should not silently allow an irrelevant business, while genuine care recipients remain selectable. |
| Help for month-name and no-year dates | `workbench/reports/2026-11-27-bring-in-messy-trackers.md:77-83`; refuse ambiguous dates with an exact example in the household's date order and preserve the original row for correction. |
| A long medicine choice in Bring in | `workbench/reports/2026-11-27-bring-in-messy-trackers.md:63-71`; a 60-character medication detail should remain distinguishable behind Show without leaking it on a closed list or print. |

## High-value reruns before treating a prior report as an open defect

| Report and claim | Fresh check to run on main | Why it is not labelled confirmed open here |
|---|---|---|
| `2026-11-27-bar-charts-check.md`: a dose bar named for one medicine can include two medicines | Add two invented medicines for one person and inspect the same bar before/after Show; its title, grouping and equal table must agree. | The dated report is precise, but no new run was made in this handoff. |
| `2026-11-27-calendars-check.md`: a record-page calendar prints without day-list words | Print an invented one-record calendar on A4 and Letter; include the same day list or an explicit accessible print equivalent. | PDF layout and current templates need a fresh rendered check. |
| `2026-11-27-timeline-check.md`: a shown dose timeline is unreadable on paper | Press Show in a disposable private dose page, then print; compare screen, default closed print and any deliberate private print choice. | A prior private-print limitation may have changed with later privacy work. |
| `2026-11-27-bar-charts-check.md`: chart opens on an empty subject while another has records | Use two invented people, one with dated entries, and open the chart; choose a meaningful default or explain the empty subject. | This is UX rather than data integrity and has not been rerun against decision 0155's My views. |

**Promotion rule:** carry a candidate into Lane A's implementation queue only after this exact rerun confirms it on current main. The primary queue in [PRIORITY.md](PRIORITY.md) contains the newer, source-checked findings from PR #281; privacy is handled by the separate security handoff.
