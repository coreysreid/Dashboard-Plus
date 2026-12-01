# Readiness module review — 1 December 2026

Scope: `modules/readiness/`, its question and drill screens, and the existing tests. The probes below used a temporary invented household. I did not change shipped code. Source dates below are dates declared in the module, not a fresh verification of the linked authorities.

## What works

The module has 49 sourced questions in seven groups, three explicit answers, record matches that a person must confirm, review dates, and eight practice situations (`modules/readiness/prompts.toml:24-76`; `modules/readiness/tables.toml:6-58`). The question flow keeps an answer's history, recounters when settings change, and asks again after a linked record changes (`tests/test_module_readiness.py:240-249,479-490`). Drill own words are marked private and local only (`modules/readiness/tables.toml:40-58`). These are code and test findings, not a fresh browser accessibility pass.

## Findings, worst first

### Important — the generic Answers form bypasses the question rules

- **Where:** The generic list offers Add and its route accepts the module's answer table (`src/dashboard/web/templates/grid.html:8-12`; `src/dashboard/web/pages.py:439-463,502-521`). The table requires a prompt string, choice and answer date, but has no question-ID, one-answer-per-question or review-date rule (`modules/readiness/tables.toml:6-20`). The normal flow supplies those rules in `src/dashboard/core/questions.py:450-475`.
- **How to see it:** In a temporary invented household, open `/t/readiness__answers/new` and save `prompt=fire-two-ways`, `answer=yes`, `answered_on=21/11/26`, with no look-again date. My local test-client POST returned 302, stored one answer with `review_on=NULL`, and changed the Questions count to **1 of 49 looked at**. The normal question page would have set a 12-month review date (`modules/readiness/prompts.toml:57-65`). The generic forms for practice runs and answers are reachable too; I confirmed GET 200, but did not test invalid drill submissions.
- **Expected:** Every readiness answer goes through the question flow's validation, or the generic route has equivalent rules. A saved Yes should get its intended review date and a person should not accidentally make duplicate or unknown question rows.
- **Actual/impact:** The visible generic Add route makes a Yes count without the normal review date. This can make the calm coverage count misleading over time.
- **Suggested change:** Route Add/Edit for `readiness__answers` to the Questions page or refuse generic writes for this table. Add a regression test for direct `/t/readiness__answers/new` and update, including duplicate and unknown prompt IDs. Apply the same explicit-entry policy to practice-run tables after checking their direct forms.

### Minor, planned — country-specific question guidance has no country pack yet

- **Where:** The general fire question links the US Fire Administration for every household (`modules/readiness/prompts.toml:57-65`); the general question's `fits` has no country filter. Drill emergency numbers do distinguish Australia, US and UK (`modules/readiness/prompts.toml:570-591`). The intended first country pack remains planned (`docs/ROADMAP.md:11`), and `modules/readiness/` has no `packs/` folder.
- **How to see it:** Set an invented household's country to the UK or Australia and open the two-ways-out question. Its source remains the US page. This is a code-inspected content gap; I did not recheck the external URL.
- **Expected:** Local source choices or a clearly general source plus a prompt to check local advice, as appropriate for the household's country.
- **Actual/impact:** The existing link is official and dated `2026-11-16`, but not local to that household. A reader could miss more relevant local instructions.
- **Suggested change:** When the planned country pack lands, keep the neutral question and add locally sourced guidance for each supported country; do not infer a country from an address. Cite each source and review date in the pack.
