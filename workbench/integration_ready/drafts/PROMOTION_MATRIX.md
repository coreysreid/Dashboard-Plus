# Every draft: current integration state

Checked **3 December 2026** against `origin/main` `ba43786`, each folder's `INDEX.md`, and the draft's `NOTES.md` when it names a core blocker. This is a handoff inventory. **Loadable** means `load_module` accepts the current declaration and its generated migration matches; it does not mean the screen, privacy, print or household flow is ready. **Contract** means a design/acceptance package rather than installable module code. All example data must remain invented. Lane B may edit only `workbench/`; Lane A owns any shipped-code change.

## Installable module drafts: review these first

| Draft | Verified state | Exact next gate for Lane A |
|---|---|---|
| [Collections](../../drafts/collections/) | Loadable, one up-to-date migration, illustrative three-household `example.toml` and standalone invented `DEMO.toml`; not promoted. Money and notes are private; sold date is required for Sold. | Resolve the sale → owned stale-detail warning or clearing action, current-value total and private helper/export/print behavior. Its `NOTES.md` blocks a full-value promise. |
| [Home inventory](../../drafts/home_inventory/) | Loadable, one up-to-date migration and illustrative `example.toml`; not promoted. Serial, paid and evidence notes are private. | The sheet is a name-sorted limited extract with an explicit omitted-row count. Build full-path grouping and complete pagination before calling it a claim list. Decide an explicit private export; test 201 invented items and moved nested places (`NOTES.md`). |
| [Person visits](../../drafts/person_visits/) | Loadable, one up-to-date migration and its own standalone invented `example.toml`; this handoff retains a second two-row fixture. `NOTES.md` reflects 0140, 0141 and 0145. | Live-check private timeline/form, decide a private follow-up reminder and whether a later visit closes it. Test sharing and withheld required reason. |
| [Site capabilities](https://github.com/coreysreid/Dashboard-Plus/pull/283) | Loadable in ready PR #283, migration up to date, standalone fixture loads 25 invented rows. This folder is not yet on main. | Review optional Stock/People links, the eight-table model and `reference.py` tests; promote a truthful static record model first. Calculated cover, freshness, dependency traversal and custom-list builder remain explicit core gates in its `NOTES.md`/`ACCEPTANCE.md`. |

## Content, examples and release material

| Draft | Current shape | Exact integration action |
|---|---|---|
| [Catalogue](../../drafts/catalogue/) | 805-name editorial CSV, only 12 sourced example pack sizes; not installed as a whole. | Diff stable keys against `modules/stock/catalogue.csv`; import only validated additions, preserve water flags and aliases, and review each size/shelf-life source and licence. Never use pack size as counted quantity. |
| [Country packs](../../drafts/country-packs/) | Link/paraphrase content for AU/US/UK/NZ plus jurisdiction index. | Implement country-pack selection and local warning links with a source-date and licence gate; recheck unstable government URLs before shipping each jurisdiction. |
| [Seasonal checklists](../../drafts/seasonal_checklists/) | Five sourced question sets. | Bind each to a supported prompt/answer contract, confirm locale and season, then refresh source links/terms; no universal hazard assertion. |
| [Grab list](../../drafts/grab_list/) | Flow, fixture and print design refreshed for shipped `stock.places` and `documents.documents`. | Build checked cross-module rows, per-row privacy and non-truncating print. See `NOTES.md` and `ACCEPTANCE.md`. |
| [Graphics](../../drafts/graphics/) | Original visual assets and rules; module pictograms also in open PR #276. | Check current screenshots in light/dark/print/high contrast, then adopt only accepted assets; no module schema promotion. |
| [Guide](../../drafts/guide/) | Household getting-started prose. | Reconcile it with shipped batches, Count this batch, restore, helpers and Mac preview; run the first ten minutes with a new user before release copy is called done. |
| [Demo household](../../drafts/demo_household/) | Standalone four-year invented fixture and generator. | Re-run loader on current main, inspect record counts and privacy, then copy into `examples/households/` only if Lane A wants a long-history demo. |
| [Speed fixture](../../drafts/speed_fixture/) | Large invented data set, prior load about 6,270 rows. | Re-run on current main and preserve timing/record counts as a performance gate; this is test data, not a household module. |
| [Finance categories](../../drafts/finance_categories/) | Original category CSV and suggestion rules. | Compare keys with shipped Money categories, preserve saved keys and local names, add picker/suggestion rules behind person Review. |
| [User 1 test](../../drafts/user1_test/) | One-hour script and feedback form. | Run on a clean intended Windows machine with a newcomer; put observed feedback into BACKLOG. A script cannot close the human M1 gates by itself. |

## Feature contracts: exact core work is in each folder

| Draft | Current relationship to shipped app | Next implementation gate |
|---|---|---|
| [Agent API](../../drafts/agent_api/) | Helper read/add Review ships; change proposals and private grant designs remain draft. | Implement revision-checked changes only after grant, stale-record and privacy tests; retain person approval. |
| [Charts](../../drafts/charts/) | Several charts ship; four sketches require additional facts. | Supply dated Stock balances, completeness and annotations before drawing a trend; preserve equal tables. |
| [Correlations](../../drafts/correlations/) | Honest food/weight comparison ships as a narrow case. | Keep complete-week and matched-period gates; decide whether a new pairing has enough evidence and no causal claim. |
| [CSV import](../../drafts/csv_import/) | Generic CSV import and Review ship. | Fix duplicate existing-item warning, ambiguous imported date and skipped-column summary found in the three-household UX report; keep add-only behavior explicit. |
| [Finance](../../drafts/finance/) | Money ledger ships in stages; older Finance plan is reference. | Reconcile stage boundaries with decisions 0147–0154; do not create a second account/transaction schema. Prioritize safe bank import and linked Bills/Stock records. |
| [Helper move in](../../drafts/helper_move_in/) | Checklist for a first helper move. | Exercise with a granted helper and Review, record unresolved rows and human validation of private details. |
| [Helpers](../../drafts/helpers/) | Review queue and connector ship. | Compare draft permission words with actual helper grants; acceptance-check a revoked key, rejected row and staged group. |
| [Home care Mark done](../../drafts/home_care_mark_done/) | Shipped action and Work done now exist. | Treat design as regression oracle; test backdated correction, Undo and date/history agreement, not a second module. |
| [Inbox](../../drafts/inbox/) | OCR/photo intake remains planned; helper receipt Review exists. | Build local bounded intake, forbidden-content screening before write, source-line Review and cleanup; never retain raw photos by default. |
| [MacOS](../../drafts/macos/) | Unsigned Apple-silicon preview ships. | Signed/notarised build, real downloaded-Mac first run, updater and restore remain release gates. |
| [Medication plan](../../drafts/medication_plan/) | Planned doses are separate from private recorded doses. | Decide an opt-in schedule with calendar “not recorded yet”, never infer a missed dose or invent medical advice. |
| [Money budgets](../../drafts/money_budgets/) | Monthly Money plans now ship (0154); draft is reference. | Compare arithmetic and words with shipped 0154, then add month-complete confirmation before outcome claims. |
| [Money helpers](../../drafts/money_helpers/) | Money helper changes do not ship. | Define person-scoped category/tag suggestions and private price refusal; recheck 0141 and grants before enabling. |
| [My views](../../drafts/my_views/) | Decision 0155 ships a bounded page builder. | Use draft as regression specification: private titles, filters and sorts before Show; stale source/subject and print gates. Avoid duplicate view storage. |
| [Outcomes](../../drafts/outcomes/) | Monthly outcome screen remains future M4. | Refresh measures for shipped features and require baseline, complete periods, confirmation and evidence links. |
| [Pet food stock](../../drafts/pet_food_stock/) | Feeding and Stock remain separate. | Add opt-in, unit-checked, person-reviewed Stock out from food *put out*; prevent double deduction and never claim eaten. |
| [Phone](../../drafts/phone/) | Same-network read-only phone and full member apps remain planned. | Implement only after pairing, private sharing, offline store and real-device security gates; start with read-only Needs attention. |
| [Private erase](../../drafts/private_erase/) | Design for erasure across primary DB and backups. | Build explicit per-field erase preview, backup lifecycle and recovery test; preserve no-echo refusal. |
| [Question loop](../../drafts/question_loop/) | Questions/annotations from measured changes remain future M4. | One evidence-gated pairing, person Yes/No/Not sure answer and dated annotation before general engine. |
| [Receipt entry](../../drafts/receipt_entry/) | Group Review/unmatched/possible-repeat rules ship; direct household intake is planned. | Join typed/pasted receipt source lines to Stock ins with correction, unknown item and one Undo. |
| [Restore/export](../../drafts/restore_export/) | Backup restore/Undo and ordinary non-private export ship. | Decide explicitly consented private export and run a new-computer restore, including damaged/old backup cases. |
| [Roadmap next](../../drafts/roadmap_next/) | Conditional planning document. | Reconcile order with shipped 0155 and current review defects before using it as a build queue. |
| [Rules/alerts](../../drafts/rules_alerts/) | Stock minimum and due watches ship; household rules do not. | Start with one checked pet-weight rule and quiet/episode logic; never imply health conclusion. |
| [Shopping list](../../drafts/shopping_list/) | Low stock exists; a trip list remains draft. | Create a person-editable list from current thresholds, dedupe planned purchases, then reviewed Stock in at arrival. |
| [Stock lots](../../drafts/stock_lots/) | Batches, per-lot dates and Count this batch ship. | Use as regression oracle; check historical chronology and unit relabel defects from PR #281 before new lot features. |
| [Stocktake corrections](../../drafts/stocktake_corrections/) | Count this batch ships. | Re-run correction/Undo and date tests; do not install a second stocktake model. |
| [Sync](../../drafts/sync/) | Stage 1 IDs/revisions/change log ships; member exchange remains planned. | Complete secure pair/consent, stale-request Review, conflict and two-device recovery gates before network transfer. |
| [Week at a glance](../../drafts/week_at_a_glance/) | Design for one Home summary from calendars. | Reuse existing due/done calendar facts with text/print equivalents; no new reminder source. |
| [Windows release](../../drafts/windows_release/) | Portable zip ships; installed release is planned. | Signed installer/store choice, update/rollback and clean-machine validation; keep portable recovery. |

**Coverage check:** this matrix names all 42 folders under `workbench/drafts/` on main as of 3 December 2026, plus Site capabilities in ready PR #283. Draft files and PR branches can move independently; rerun the commands in `VALIDATION.md` immediately before promotion. A design contract is ready for a decision only when its stated core gate is owned and tested; it is not a loadable module just because it has an `INDEX.md`.
