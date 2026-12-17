# Project map

Every part of the project in one page. Generated from the `INDEX.md` in each
folder by `tools/make_project_map.py`; do not edit by hand. To change a
description, edit the folder's `INDEX.md` and run the tool again.

## ./  (summary: Dashboard Plus, a local-first home dashboard; start here)
Follow the INDEX.md in a folder before opening its files. Hidden files are not listed.

| Entry | What it is | Open it when |
|---|---|---|
| README.md | Friendly introduction, status and how to run the checks | first meeting the project |
| AGENTS.md | How an AI agent should work here | before changing anything |
| CONTRIBUTING.md | Public contribution rules and checks | before contributing |
| SECURITY.md | How to report a problem that could expose household data | reporting security concerns |
| CLAUDE.md | One line pointing to AGENTS.md | never; tools read it for you |
| LICENSE | GNU AGPL v3 or later; Copyright (C) 2026 the Dashboard Plus contributors (README) | checking reuse terms |
| PROJECT_MAP.md | Generated one-page map of every INDEX.md | you want the whole picture |
| config.example.toml | Example settings (the real file lives in the data folder) | adding a setting |
| pyproject.toml | Project name, version and Python version | changing project metadata |
| requirements.txt | The few runtime libraries, pinned to exact versions | adding or updating a library |
| requirements.lock | Generated: those libraries with checksums | never by hand; regenerate it |
| .github/ | CI workflow and pull request checklist | changing the automatic checks |
| docs/ | Vision, core promise, design, decision records | understanding why or how |
| examples/ | Optional worked module examples, not installed by default | learning to write a module |
| modules/ | Optional features, one folder each | adding or changing a topic |
| src/ | The program itself | changing how the app works |
| tests/ | Automatic tests | adding or fixing a test |
| workbench/ | The second agent's own space: drafts, reports, research (not part of the program) | reviewing Lane B's work |
| tools/ | Repository checks and generators | changing CI checks |

## docs/  (summary: the plan and the reasons behind it)
| Entry | What it is | Open it when |
|---|---|---|
| VISION.md | Big picture, principles, non-goals | judging if it fits the product |
| CORE.md | The one-page v1 promise and acceptance list | testing any feature against it |
| DESIGN.md | Object model, modules, API, security, packaging, build order | planning or building |
| ROADMAP.md | Milestones M1 to M5, what M1 includes, success measures, open questions | deciding what comes next |
| BACKLOG.md | User 1's feedback from using it, and what happened to each item | adding feedback or choosing the next fix |
| WORKSTREAMS.md | How two agents split the work: lanes, owned files, contracts, status | before starting any work |
| JOURNEYS.md | Short stories of real use, each an acceptance test | reviewing the experience |
| plans/ | Build plans for larger pieces of work, such as the Agent API | building or reviewing a big feature |
| INFLUENCES.md | Books and ideas we build on, credited, and how we credit | adding or checking a credit |
| MODULES.md | Plain-language guide to writing a module with a garden example | making a module |
| EXAMPLES.md | Three made-up households shown at every stage, welcome to closing (generated) | showing what it looks like |
| screenshots/ | The gallery's images, one folder per household (generated) | using a screenshot elsewhere |
| releases/ | Release checks: what was verified for each milestone, and how | preparing or judging a release |
| decisions/ | One record per technical choice, with downsides | questioning or reversing a choice |

## docs/decisions/  (summary: why each technical choice was made)
One record per decision, from `TEMPLATE.md`. Never deleted; reversed ones are marked Superseded. Each lists downsides, cost to undo, and the sign it was wrong.

| Record | Decision | Status |
|---|---|---|
| [0001](0001-write-down-every-technical-decision.md) | Write down every technical decision | Accepted |
| [0002](0002-python-with-server-built-pages-for-the-web-side.md) | Python with server-built pages for the web side | Accepted |
| [0003](0003-bundle-python-using-the-official-embeddable-package.md) | Bundle Python using the official embeddable package | Accepted |
| [0004](0004-apache-echarts-for-charts.md) | Apache ECharts for charts | Superseded by 0109 (for now) |
| [0005](0005-statistics-with-the-standard-library-only-v1.md) | Statistics with the standard library only (v1) | Accepted |
| [0006](0006-second-automatic-backup-on-the-computer-itself.md) | Second automatic backup on the computer itself | Accepted |
| [0007](0007-two-trust-levels-for-modules-with-an-honest-warning.md) | Two trust levels for modules, with an honest warning | Accepted |
| [0008](0008-local-network-addresses-allowed-only-when-typed-in-exactly.md) | Local-network addresses allowed only when typed in exactly | Accepted |
| [0009](0009-sqlite-in-delete-journal-mode-with-full-syncing.md) | SQLite in delete-journal mode with full syncing | Accepted |
| [0010](0010-one-real-sqlite-table-per-declared-table.md) | One real SQLite table per declared table | Accepted |
| [0011](0011-the-program-listens-on-this-computer-only.md) | The program listens on this computer only | Accepted |
| [0012](0012-each-module-has-its-own-migration-track.md) | Each module has its own migration track | Accepted |
| [0013](0013-a-short-index-md-in-every-folder-checked-by-ci.md) | A short INDEX.md in every folder, checked by CI | Accepted |
| [0014](0014-mit-licence.md) | MIT licence | Superseded by 0065 |
| [0015](0015-household-stock-and-watch-views-in-v1.md) | Household stock module and watch views in v1 | Accepted |
| [0016](0016-people-module-in-v1-on-by-default.md) | People module in v1, on by default | Accepted |
| [0017](0017-only-ask-plausible-questions.md) | Only ask plausible questions | Accepted |
| [0018](0018-outcomes-wins-and-monthly-screen.md) | Outcomes, confirmed wins and a monthly screen | Accepted |
| [0019](0019-vegetable-garden-as-the-worked-example.md) | Vegetable garden as the worked example module | Accepted |
| [0020](0020-tests-and-tools-use-only-the-standard-library.md) | Tests and repository tools use only the standard library | Accepted |
| [0021](0021-ci-on-windows-and-linux-with-lf-line-endings.md) | CI runs on Windows and Linux, files use LF line endings | Accepted |
| [0022](0022-index-file-format-and-rules.md) | INDEX.md format and the rules the checker enforces | Accepted |
| [0023](0023-credit-the-ideas-we-build-on.md) | Credit the ideas we build on, in our own words | Accepted |
| [0024](0024-prompt-engine-in-core-content-in-modules.md) | Prompt engine in the core, content in modules | Accepted |
| [0025](0025-country-packs-are-sourced-dated-and-link-first.md) | Country packs: sourced, dated, and link-first | Accepted |
| [0026](0026-medical-and-readiness-modules-in-v1.md) | Medical and Readiness modules in v1 | Accepted |
| [0027](0027-release-in-milestones-starting-with-m1.md) | Release in milestones, starting with M1 | Accepted |
| [0028](0028-flask-and-waitress-for-the-web-layer.md) | Flask and Waitress for the web layer | Accepted |
| [0029](0029-portable-windows-build-pipeline.md) | How the portable Windows folder is built | Accepted |
| [0030](0030-plain-sqlite-with-numbered-sql-migrations.md) | Plain SQLite access and numbered SQL migrations | Accepted |
| [0031](0031-module-files-are-checked-and-migrations-generated.md) | Module files are checked strictly, and their migrations are generated | Accepted |
| [0032](0032-one-checked-path-for-every-record-change.md) | One checked path for every record change, with soft deletes and history | Accepted |
| [0033](0033-screens-generated-from-declarations.md) | Screens generated from declarations, with a launch-link sign-in | Accepted |
| [0034](0034-two-agents-work-in-separate-lanes.md) | Two agents work in separate lanes with fixed contracts | Accepted |
| [0035](0035-watch-views-and-days-of-cover.md) | How running low, expiring soon and days of cover are worked out | Accepted |
| [0036](0036-automatic-backups-in-two-places.md) | Automatic backups: daily and on close, in two places | Accepted |
| [0037](0037-first-run-wizard-and-settings.md) | One first-run wizard that doubles as the settings page | Accepted |
| [0038](0038-printable-sheets-from-module-files.md) | Printable sheets are declared by modules and printed by the browser | Accepted |
| [0039](0039-people-module-shape.md) | What the People module records, and its two emergency sheets | Accepted |
| [0040](0040-household-stock-module-shape.md) | What the Household stock module records, and how water is counted | Accepted |
| [0041](0041-tests-index-may-be-longer.md) | The tests folder index may be longer than 25 lines | Accepted |
| [0042](0042-a-workbench-for-the-second-agent.md) | The second agent works only in a workbench folder, as checker and drafter | Accepted |
| [0043](0043-records-that-change-a-count.md) | Stock in and out updates the item's count automatically | Accepted |
| [0044](0044-gaps-are-asked-not-asserted.md) | Gaps are declared in module files and asked as questions | Accepted |
| [0045](0045-example-households-and-generated-screenshots.md) | Three made-up households, and screenshots made from them automatically | Accepted |
| [0046](0046-show-the-water-basis-and-backup-status.md) | Show the water estimate's daily amount, and whether the second backup worked | Accepted |
| [0047](0047-pets-moved-forward.md) | Pets is switched on now, built from the second agent's draft | Accepted |
| [0048](0048-pick-from-a-catalogue-while-typing.md) | Pick goods from a list while typing, with your own items first | Accepted |
| [0049](0049-nested-places.md) | Places can sit inside other places, and show their full path | Accepted |
| [0050](0050-restore-brings-back-what-went-with-it.md) | Restoring brings back what went with it; backups and counts made safer | Accepted |
| [0051](0051-medical-promoted.md) | Medical readiness switched on from Lane B's draft; `none = {}` gaps | Accepted |
| [0052](0052-dates-the-households-way.md) | Dates typed and shown the household's way (20/05/27 or 05/20/27), stored as 2027-05-20 | Accepted |
| [0053](0053-batches-for-layered-use-by-dates.md) | Stock kept in batches, each with its own use-by date and place | Accepted |
| [0054](0054-home-layout-uses-the-places-you-already-have.md) | Home layout switched on, using the places the household already has; no data moves | Accepted |
| [0055](0055-modules-confined-and-security-review-fixes.md) | Modules confined to their own tables; security review fixes | Accepted |
| [0056](0056-home-page-grouped-by-area.md) | Home page grouped by area: main lists large, other lists as links (`home` in labels.toml); forms save again in current browsers | Accepted |
| [0057](0057-batch-picker-follows-the-item.md) | "Which batch" lists only the chosen item's batches and says what leaving it blank does | Accepted |
| [0058](0058-vehicles-promoted.md) | Vehicles switched on from Lane B's draft, linking to People and Household stock; a roadside assistance role | Accepted |
| [0059](0059-private-details-only-when-asked.md) | Private details sent to the screen only when the person asks (lists, records, private sheets) | Accepted |
| [0060](0060-garden-example-outside-installed-modules.md) | Keep the worked garden outside installed modules | Accepted |
| [0061](0061-public-reporting-and-contribution-rules.md) | Public contribution and private security reporting routes | Accepted |
| [0062](0062-documents-promoted.md) | Important documents switched on from Lane B's draft: places and people linked, no document numbers stored | Accepted |
| [0063](0063-home-care-promoted.md) | Home care switched on from Lane B's draft: jobs at your places, done by your People, on dates you type; no repeats invented | Accepted |
| [0064](0064-real-browser-check.md) | A real-browser check clicks through setup, dates, stock in, private details and closing in Chromium (Linux CI job); a refused save keeps a private detail | Accepted |
| [0065](0065-agpl-licence.md) | Licence changed to GNU AGPL v3 or later (from MIT) | Accepted |
| [0066](0066-helper-keys-shown-once-kept-as-a-fingerprint.md) | Helpers get a key from Settings: shown once, kept only as a fingerprint outside the database | Accepted |
| [0067](0067-agent-api-v1-local-bearer-only-module-scoped.md) | The Agent API v1: local, bearer-only, module-scoped, and never private details | Accepted |
| [0068](0068-helper-suggestions-wait-until-a-person-accepts.md) | Helpers' suggestions wait in their own place until a person accepts them | Accepted |
| [0069](0069-no-module-called-core-or-with-double-underscores.md) | A module may not be called "core" or use double underscores in its name | Accepted |
| [0070](0070-stocktake-corrections.md) | Count this batch saves the difference as one stocktake correction in Stock in and out; never the count on top; an out-of-date review is refused | Accepted |
| [0071](0071-private-sheet-opens-only-by-choice.md) | The private sheet opens only from its Show button (a POST), never from a link such as ?show=1 | Accepted |
| [0072](0072-reminders-skip-finished-rows-and-sheets-print-linked-contacts.md) | Due-date reminders can skip finished rows (`where` on `expiring`); sheets print a linked contact's phone from a required module, never a private column | Accepted |
| [0073](0073-lent-out-promoted.md) | Things lent out switched on from Lane B's draft: borrowers in People, reminders only while still out, Stock count untouched | Accepted |
| [0074](0074-agent-api-hardening.md) | Agent API hardening: links into parts a helper was not given are invisible, one 404 for "not yours" and "not there", hidden characters and key-like text refused, 120 requests a minute, one decision per suggestion | Accepted |
| [0075](0075-one-step-actions-and-date-order.md) | One-step buttons declared in tables.toml (Mark returned), saved through the ordinary change path and refused when pressed twice; `not_before` keeps one date from coming before another | Accepted |
| [0076](0076-garden-promoted.md) | Vegetable garden switched on from Lane B's draft: beds at your Places, job reminders only while not done, no growing advice | Accepted |
| [0077](0077-home-layout-private-access-details.md) | Home layout gets a private "Codes or access details" box, hidden until Show and never printed | Accepted |
| [0078](0078-export-my-records.md) | Export my records: one zip of spreadsheet files for the household, private details left out, text guarded against formulas, read from one moment | Accepted |
| [0079](0079-restore-from-a-backup.md) | Restore from a backup: copies checked read-only, the chosen one prepared on a new file, a checked before-restore copy, an atomic swap while no page holds the file, and an Undo that survives a restart | Accepted |
| [0080](0080-import-from-a-spreadsheet.md) | Import from a spreadsheet (CSV) in Settings: columns matched, every row checked like a helper's suggestion, ready rows wait on Review as one batch by "Import '<file>'"; the file is never kept; private details not imported | Accepted |
| [0081](0081-household-sharing-options.md) | Sharing with the household, three options designed (A: take turns through a shared folder; B: one home base, others use a browser on home Wi-Fi; C: every copy syncs), a mode label on every page, default "On this computer only"; changes the privacy and security rules | Superseded by 0089 |
| [0082](0082-every-page-shows-the-connection-mode.md) | Every page says "On this computer only" and how many helpers can look; the footer no longer says nothing is ever sent | Accepted |
| [0083](0083-local-ai-assistant-connector.md) | A local connector for AI assistants (MCP over stdio, no new library): eight tools, one per helper API route; results labelled as household data, not instructions; address and key only from the person, never echoed; Settings, Helpers shows settings to paste with a placeholder key | Accepted |
| [0084](0084-published-api-description.md) | A published OpenAPI 3.1 description of the helper API, served read-only at /api/v1/openapi.json behind the same key as every route, and held to the real routes, errors and replies by a contract test | Accepted |
| [0085](0085-review-queue-cap.md) | A helper may have at most 500 suggestions waiting on Review (a setting); a batch that would go over is refused whole with 429 `review_queue_full`; imports do not count; accepting or rejecting frees room | Accepted |
| [0086](0086-connector-checks-it-is-really-dashboard.md) | Before every request the connector asks `POST /api/v1/hello` (no key) to prove it is the Dashboard that made its key: an HMAC over a fresh nonce and host:port from the kept fingerprint; only on a match does the key go, down the same connection | Accepted |
| [0087](0087-add-a-helper-form-makes-one-key.md) | An Add a helper form makes one key even if sent twice: a one-use form token, and plain words on a repeat | Accepted |
| [0088](0088-limits-hold-under-simultaneous-requests.md) | Helper limits are checked again inside the write lock; other API versions answer plain 404 JSON; count pages say "1 tin" | Accepted |
| [0089](0089-household-sync-main-and-members.md) | Household sync: one main, members push requests to Review, over a private network (Tailscale or WireGuard); private details never travel in v1 | Accepted (direction; security review before shipping) |
| [0090](0090-documents-record-where-copies-are-kept.md) | Documents record where copies are also kept (a named place such as "Blue USB drive" ticked on each paper); never the paper, a scan or a number | Accepted |
| [0091](0091-home-care-mark-done.md) | Home care Mark done: an action may add a linked record through a small form, saved once in one transaction with the record's revision and a one-use operation number, a deliberate next date (optional household repeat) and an Undo that refuses after any change | Accepted |
| [0092](0092-steady-helper-address.md) | A steady helper address: Dashboard writes `data/run/helper-address.json` (address and run ID only) atomically at start and removes its own on close; the connector reads it for every call via `DASHBOARD_PLUS_ADDRESS_FILE`, then still does the 0086 hello before the key | Accepted |
| [0093](0093-one-step-helper-key-rotation.md) | "Make a new key" for a helper: one press, one-use token, key shown once, old key stopped; same helper, grant and history; pause, file swap, finish in that order, failing closed; in-flight writes rechecked | Accepted |
| [0094](0094-import-pauses-on-duplicates-and-unclear-dates.md) | Import pauses before sending: a name already in the list is skipped unless "Add anyway" is ticked, short dates that read either way need one tick, links that match nothing and skipped columns are summed up; Review wording trimmed | Accepted |
| [0095](0095-wine-promoted.md) | Wine collection is switched on from Lane B's draft: counts typed by hand, free-text place, ordinary price and tasting notes that enter exports (and say so), no reminders or advice, a wine with bottles or notes cannot be deleted; examples in Smith and Taylor | Accepted |
| [0096](0096-macos-build.md) | An unsigned Mac app preview: `tools/build_macos.py` bundles python-build-standalone 3.12.10 (pinned checksums) into `Dashboard Plus.app` for the Mac's processor; inside an app the data folder defaults to `~/Library/Application Support/Dashboard Plus/` (0700), never inside the app; CI builds and starts it on Apple silicon; signing, notarisation and a real-Mac test still to come | Accepted |
| [0097](0097-receipt-lines-and-grouped-suggestions.md) | A suggestion may carry the receipt line and price it was read from (screened, shown on Review as the helper's words, never saved in records); an entry may point at an earlier one with `{"ref": N}`, so a new Stock item and its Stock in are one group: accepting the Stock in adds the item first in one transaction, rejecting the item rejects what needs it | Accepted |
| [0098](0098-empty-pickers-offer-to-add-and-import-waits-for-dates.md) | An empty picker offers to add one in a new tab; Import's Send waits for date choices; Documents Notes help points to the copies field | Accepted |
| [0099](0099-utilities-promoted.md) | Utilities and accounts is switched on from Lane B's draft: services link to People (provider, fault contact) and to an exact Home layout meter; the sheet prints the People fault phone; the account reference and notes stay private and off lists, sheets, exports and helpers; deleting a contact or meter clears the link; examples in all three households | Accepted; needing Home layout replaced by 0115 |
| [0100](0100-sync-stage-1-stable-ids-and-change-log.md) | Sync stage 1, nothing sent: every record gets a random permanent ID and a revision (added by the core after each module's migrations, under that module's own confinement), every change writes a filtered change-log line beside history, `travels`/`travels_when` in tables.toml keep access instructions, Home layout access details and vehicle registration on the computer where they were typed, and a restore starts a new epoch | Accepted; amended by 0140 |
| [0101](0101-review-speed-ups-and-allow-more.md) | Faster Review: Accept all asks first, then accepts group by group (each group all or nothing); tick boxes with Accept or Reject ticked (a group ticks whole); keys (Up/Down or J/K, A, R, Space) as a small script; Accept and Reject in one fixed column; "Allow 200 more today" per helper from a page with a one-use token (core 0008, history), the day being the household's own; 429 tells the helper to stop and ask | Accepted |
| [0102](0102-helper-starting-prompt-and-stock-with-amount.md) | A starting message for the helper's assistant in Settings, Helpers (copy box) and as `GET /api/v1/guide` and the `dashboard_how_to_help` tool: its lists, fields, private fields by name, links to look up first, the stock model and today's limits, never records or the key; a new Stock item may carry its amount, use-by date and place as one suggestion, added with its first batch on Accept | Accepted |
| [0103](0103-set-up-my-home.md) | Set up my home: one page for rooms and areas (Places), storage spots inside them and which rooms connect (new `stock__connections`, migration 0006 in Household stock); offered after the welcome and always on Home and Settings; `pair` in tables.toml refuses self-links and repeats either way round; doors to outside marked by kind; a deleted room takes its connections; nothing private | Accepted |
| [0104](0104-readiness-questions.md) | Readiness switched on from Lane B's draft: 49 sourced "Have you thought about…?" questions in a module `prompts.toml` (schema 1), fitted only from Settings; exact record matches offered, never assumed; answers Yes / Not relevant / Not yet as ordinary records with the record's permanent ID and a revision fingerprint; back for review on the chosen date, after 12 months or when that record changes; at most two on Home; "looked at", never "safe"; helpers look but never answer (`suggestions = false`); answers travel; drills later reuse the same answers | Accepted |
| [0105](0105-receipt-review-unmatched-and-repeat.md) | Receipts on Review: each Stock in in one line with its unit, group words true under group-by-group Accept, the result names what was added; a receipt line a helper could not match waits for Choose item or Skip line (undoable until Finish receipt review); a receipt that looks sent before (same dated items, amounts and units, never its text) waits for Reject this copy or Keep this as another purchase, rechecked under the write lock; card-shaped numbers refused | Accepted |
| [0106](0106-mac-wording-meter-paths-sync-checks.md) | Mac preview wording follows the 21 November read-through (no absolute "nothing is sent", no "only once", two ZIPs, chip check); a link column may say `with_place` so Utilities shows the meter's full place path; Utilities still requires Home layout; sync check also names a pair pointing at nothing, with six more stage 1 tests | Accepted; needing Home layout replaced by 0115 |
| [0107](0107-routine-checklists.md) | Things to do: Today, This week, This month, This year and No date yet over every table whose reminder says `wording = "due"`, read fresh with no stored ticks; each row finished by its record's own Mark done form, a one-step button that ends the reminder, or Open record to update; a late task shows once as Due since; Routines module (repeat in days to years, Mark this occurrence done, Skip this time, Undo); `adds.copy`, `latest` without `into`, `repeat.from`/`anchor` and `counts_as`; household week start in Settings | Accepted |
| [0108](0108-think-it-through-drills.md) | Think it through: eight calm drills (`[[scenario]]` with ordered steps in `prompts.toml` schema 2, drill-only `[[step]]` with exact missing words, `[[emergency]]` numbers by country), fitted from Settings and `has_records`, country-limited sources marked "Source needs checking" when old or broken; a shared step also saves its Questions answer; practice runs (`drill_runs`, `drill_steps`) with Continue later, practised and look-again dates and history; own words private, `travels = "never"`, never exported or shown to helpers | Accepted |
| [0109](0109-first-charts.md) | The first two charts, drawn on the server as SVG with an equal table: today's drinking water by item from the same `watch.supplies` result as Home (left-out items with their reason), and one pet's recorded weigh-ins as dots (a `chart` line in tables.toml); exact empty words, nothing private, no library | Accepted |
| [0110](0110-pet-feeding-log.md) | Pet feeding log switched on from Lane B's draft: food put out (not eaten), Add food from the pet's page, a generic `daily` declaration adding up accepted entries by the household's own day (the `household.timezone` setting; instants kept as sent) one total per unit, never inferring a missed meal; Home line, day page, a 14-day sheet that is complete or refused, possible-repeat warning on Review; every column travels, the sheet omits notes | Accepted |
| [0111](0111-vehicle-running-log.md) | Vehicle running log beside Vehicles from Lane B's draft: dated odometer readings (lower or mixed-unit ones ask Go back or Save as entered, never refuse; a dots chart in the latest unit) and dealer, independent or other estimates on a service's page, private amount and scope behind Show that never travel; no mileage due logic, the service date stays the only reminder; core gains `confirm`, chart `unit`/`latest`/`caveat`, labels `under` and `add_button`, and a household distance unit | Accepted |
| [0112](0112-done-history-and-move-in-guards.md) | One-press buttons (Garden Mark done, Mark returned, any one-step action) write a named history entry with the day pressed, so they count under Things to do's Done lists and This year and offer Undo straight after (optional `undo` words); move-in guards from Lane B's read-through: a new item's starting amount plus a Stock in for it gets a `may_count_twice` warning on Review and in the answer, a link sent as a name is refused with the exact full-path matches, and private text the household keeps is flagged on Review if copied into a suggestion, never repeated | Accepted |
| [0113](0113-readiness-asks-again-only-for-what-matters.md) | Readiness asks again only for what matters: each record-backed question and drill step lists `ask_again` fields and states in prompts.toml (schema 3, checked at load); a versioned field stamp of IDs and change counts, never values, replaces the revision fingerprint (narrows 0104 and 0108); module off and delete keep asking until answered; older answers upgraded without being re-asked; This year fits 320px | Accepted |
| [0114](0114-bundle-time-zone-data.md) | Ship `tzdata` (pinned and locked) so household days follow the household's time zone on Windows too; the CI Windows run had put pet feedings on the computer's day | Accepted |
| [0115](0115-optional-links-between-modules.md) | Optional links between modules: `optional_requires` in module.toml; a link into an optional module is nullable, hidden with household words while that module is off, kept by exact ID (guarded writes refuse any set, change or clear), neutral on lists, sheets, exports and helpers, a gone record is repair never a same-name guess; Utilities now needs only People, so an internet-only household can switch it on alone; Bills not promoted | Accepted |
| [0116](0116-helper-words-for-moving-in.md) | The helper's starting message, connector descriptions and OpenAPI no longer call an old tracker balance a purchase (it points to Count this batch), ask whether a receipt is already in the old count, say a Review-only price is not saved spending, and say when to refresh the guide and how to report sent, accepted, waiting and refused rows | Accepted |
| [0117](0117-bills-and-insurance.md) | Bills and insurance switched on from Lane B's draft beside Utilities (needs only People; Vehicles and Stock optional): private amount, cover, reference and notes that never travel; due words per row (`what_when`); one reminder per vehicle policy: nothing moves until the household chooses Keep, Review and move (row by row, by ID, after a backup; the old record kept read-only) or Decide later; Transfer back; sheets say when they are not complete | Accepted (User 1 to confirm the move choice) |
| [0118](0118-exit-sketch.md) | Our way-out sketch from Set up my home: a floor, sleeping and checked-window flag per room and a confirmed destination per door out (stock migration 0007), meeting place, help and building-plan answers in Settings; rooms as boxes and connections as lines drawn on the server in a steady grid, a complete text version with the same IDs, a sheet with legend and warnings on numbered continuation pages; only recorded possibilities and gaps, never a safe or independent route; no notes, codes or People details | Accepted |
| [0119](0119-calendars-and-trends.md) | Colour-coded month calendars from a generic `calendar` declaration (when, per, show one or all, a state's choices mapped to five fixed looks with symbol, colour and pattern, optional `due = true` from the linked reminder) by the household's own day; an HTML table with day names, today, hidden words, a legend and an equal day list; a blank day is never missed; Pet feeding per pet and a Things to do Calendar tab for Routines; dots charts gain range presets, change since the reading before and the range's start in words, an optional line broken across long gaps, and a fitted scale only when declared and labelled (pet weights keep zero) | Accepted |
| [0120](0120-medicine-doses.md) | Medicine doses from Lane B's draft, people only: one private entry per dose (who, which of their own medication details, when, who gave it, optional private amount); a generic `link_rule` (same person, kind = medication) checked on every save, restore and change to the linked detail; a generic `private = true` table kept off Home, sheets, export and helpers (needs `suggestions = false`); `daily` gains per-medicine `group` and a form repeat question (two hours); Show details is a pressed button; every column travels (0089); no missed-dose words; a calendar hook | Accepted |
| [0121](0121-dose-calendar-and-private-lists.md) | Every `private = true` list and record says only how many and "Private history — press Show to see it." until a pressed Show (a POST, never a link); no sort, scroll or suggestion addresses; a private record's name is its list and number; questions treat it as private; Medicine doses declares a per-person Dose calendar of ● and counts, with each day's lines only after Show, and a private calendar may not use a state, due dates or another look; the dose panel names the giver only after Show | Accepted |
| [0122](0122-more-lists-on-the-calendar.md) | Home care (Work done with `per = "job"`), Garden jobs, Vehicles (registration, insurance, services with `last_done`) and Bills and policies on month calendars; a `calendar` without `per` is of a table's own records: its own due date once (never a reminder moved elsewhere) and done from `when` or its Mark done presses in history; Things to do's Calendar tab shows every list in one month, each line labelled with its module, with a count per list and plain Show links per module; no amounts or private details | Accepted |
| [0123](0123-private-calendars-record-link-and-show-by-post.md) | A private table's calendar and day page say only "this person" and how many until Show (people listed by number); Record a dose carries only the person and the time, never the last medicine or giver; Show on one private detail is a POST with the session token (GET refused), works without a script, and is never cached | Accepted |
| [0124](0124-bars-over-time.md) | Bars over time from a generic `bars` declaration (count, or a sum of one number column in one unit at a time with the other units and missing amounts said, never converted; optional `where` and `group`) per day, week or month by the household's own day; server-drawn SVG rows from zero with every value in words, a striped "so far" bar and "nothing recorded", never missed, plus an equal table; Pet feeding food put out, Routines times done, Medicine doses counted with each medicine only after a pressed Show; no odometer distance (0111) | Accepted |
| [0125](0125-the-rest-of-the-dated-lists.md) | Documents, Medical kit checks, Home layout alarm tests and Things lent out on the Calendar tab (own-records or `per`); Home care work done per month as bars; Utilities, Vehicle past services, Garden bars and old Garden presses left out and why | Accepted |
| [0126](0126-one-timeline-on-a-records-page.md) | One timeline on a record's page ("What happened, newest first") from a generic `timeline` declaration (when, per with an optional one link inside the module, entry, words naming ordinary columns only, four fixed looks each with a symbol, `summarise = "day"`, `change` in one fixed unit); accepted undeleted entries by the household's own day under month headings, Earlier by day as server links, an exact empty state, the change since the weigh-in before in 0119's words; Pets weigh-ins, vet visits and treatments given, Pet feeding one line a day, Medicine doses counted per day with the medicine only after a pressed Show and never an amount or giver | Accepted |
| [0127](0127-lane-b-wording-and-phone-width-check.md) | Lane B's open findings on This year width, receipt group words and the Mac read-me were checked and already fixed (0113, 0097/0105, 0096); the browser check now sweeps the main pages of Smith, Garcia and Taylor at 320px and fails on any page wider than the screen | Accepted |
| [0128](0128-purchase-prices-and-spent-per-month.md) | What you paid on a bought Stock in (stock migration 0008, additive): a typed price that must say Total for these goods or Price for each one, a worked-out line total, a three-letter currency from Settings (never guessed); all private and `travels = "never"`, never from a receipt on Review, helpers refused; Spent per month on Household stock from 0124's bars (whole list, `item.category` groups, money in one currency at a time), counts until a pressed Show, unpriced Stock ins counted never zero, no refunds subtracted | Accepted |
| [0129](0129-earlier-done-days-from-history.md) | Earlier done days from a record's own saved history (`history = true` on an own calendar with `when`): a date counts when the next value saved is a later date, saved on a later day; a date typed back, cleared or changed the same day, an undone press and a deleted record never count; Vehicle services, alarm tests, loans returned and Garden jobs use it; Garden jobs gain an empty `done_on` set by Mark done (additive, never backfilled), and bars without `per` give Garden's Jobs done per month | Accepted |
| [0130](0130-more-on-the-timeline-vehicles-jobs-routines-dose-words.md) | The timeline now also on a vehicle's page (odometer readings with the change since the one before only in the same unit, never converted; estimates with no private value), a Home care job's page (work done), a routine's page (done or skipped); two small checked generic additions (`change_unit`, `per` through a link into a required module); dose words after Show read in the medicine's own words with no id, telling apart same-worded medicines as "1 of 2" | Accepted |
| [0131](0131-visual-check-of-0119-to-0130.md) | Hands-on browser check of the 0119-0130 pages in all three households (320 and 1280 px, light, dark, print): no overflow, contrast, legend or private-value faults; fixed a pet's long page (bars fold under a summary beside a calendar, opened for print), two different "This month" links, identical "Add to pets" buttons; Vehicle services get Services done per month bars | Accepted |
| [0132](0132-not-a-done-day.md) | Correcting earlier done days (resolves 0129's three downsides): **Not a done day — remove from the calendar** under each line read from history, a small POST form with the session token that adds one `not_done_day` history entry (day and operation only), with Undo and Put back on the calendar adding `done_day_back`; never the date kept now, never a revision change or sync line, no migration; a date cleared a day or more after it was typed counts (never a same-day clear or an Undo); an old press and the first date typed while its fields still hold count once, on that date | Accepted |
| [0133](0133-money-back-and-a-price-on-review.md) | Money back on a priced Stock in (stock migration 0009, one new table): a linked refund in the Stock in's own currency, never more than was paid unless the person ticks "This is more than was paid", private and `travels = "never"`, said as "less 3.00 refunded" beside Spent per month and never a negative bar; a refund never changes the stock, a person chooses a Stock out "Returned to the shop"; "Save a price with this Stock in?" on Review, typed by the person and saved with Accept, never the receipt's price; a read-only line total after Show | Accepted |
| [0134](0134-privacy-review-of-0119-to-0133.md) | Privacy and security review of 0119-0133, worst first: the dose bars name nobody before Show (this person, people by number) like the Dose calendar; a helper's batch never reads why a typed price was not saved; the checker refuses a private `when`, `per` or `group` on a calendar, bars or timeline; private fields say `autocomplete="off"`; a saved private number, choice, date or tick stays closed and kept until Show; far-back dates in an address are a page, not a crash; everything else held (addresses, history, export, change log, helpers, logs, no-store, POST with session token, queries, scripts); a Content-Security-Policy, whether a refund's existence travels and the dose bars wording left for User 1 | Accepted (three questions for User 1) |
| [0135](0135-accessible-names-and-a-folded-add-list.md) | Link names that include their record (Look at this, Fill this in, weigh-in Open links), way-out text "Door from Bedroom 2 to Hallway", more than four Add buttons folded under one details, an accessibility pass in three households and a browser-check guard | changing link names, the Add buttons on a record's page or the way-out text |
| [0136](0136-speed-with-years-of-records.md) | Staying quick with years of records: `tools/time_pages.py` builds an invented household of about 19,000 records (three pets fed twice a day for five years, daily doses, cars, 40 routines, 2,000 priced Stock ins) and times every 0119-0133 page; all were under 35 ms at five years, so only the two costs that grow with history were cut: timelines read just the newest rows (the same lines, paging and "since" words), and earlier done days skip records that never held a date in the period drawn; no migration, nothing stored | Accepted |
| [0137](0137-bring-in-earlier-entries.md) | Bring in earlier entries: a list opts in with `bring_in` (`when`, `per`; weigh-ins, feedings, medicine doses, odometer readings), the person's own CSV read in memory only, every row previewed with plain problems, names matched to existing records exactly or by the person's choice (never created; a medicine only among that person's own), repeats at the same time skipped unless ticked, Show first for a private list, then one transaction with a history entry each and one Undo for the whole bring-in; amends 0120 for the person only, never helpers | Accepted |
| [0138](0138-helper-guide-brought-up-to-date.md) | The helper guide, connector words and published API description brought up to date: which new lists (weigh-ins, feedings, odometer readings, routines, Garden jobs) a helper can fill with an example each, what is never for helpers (medicines, prices, money back, codes) and what the household does instead, units and the household's own day, and the double-count guards | changing what the guide says a helper may do |
| [0139](0139-content-security-policy.md) | A strict Content-Security-Policy on every response (scripts only from the program's own /static/ files, nothing third-party, no frames, no plugins); every inline script and on... handler moved into eight static files; styles keep inline because of 240 style attributes | changing the security headers or adding a script to a page |
| [0140](0140-sharing-permissions.md) | What your other computers get (core migration 0011): a consent-based sharing choice for every list (Shared, Shared but not the amount or private details, Only on this computer) and detail, starting from each module's `travels` rule so nothing changes until chosen; Money back starts kept here (`travels = "never"` on the table); `travels_fixed` codes never travel; keeping here is immediate and cleans the waiting change log, sharing something private asks first, counts from now on, is in history with Undo; enforced in `sync.record` and `sync.snapshot`; helpers stay separate | Accepted; amended by 0145 |
| [0141](0141-no-fraud-grade-details.md) | No fraud-grade details (User 1's rule): no module may declare a password, PIN, code, full card, bank, policy or ID number or a copy of ID (checked at load); Home layout's codes box, Utilities' account number and Bills' reference are retired for "who to ask or where it is kept" and the last 4 digits; a full card number in any text, helper send or spreadsheet is refused without echo; Tidy sensitive details lists what was saved before, hidden until tidied, with a backup, Undo and Forget | Accepted |
| [0142](0142-batch-22-checks-acted-on.md) | Batch 22 checks acted on: calendar day lists and the shown dose timeline print properly, private calendars say "Person 1" not a record number, loan and bar wording fixed, bars open on the subject with the latest entry, waiting suggestions are said not counted, and the Stock name hint and example no longer carry a medicine | changing print rules, private subject names, due words or bar defaults |
| [0143](0143-batch-23-privacy-checks-acted-on.md) | Batch 23 privacy checks acted on: a card number is found however it is spaced or typed (non-breaking or thin spaces, dots, slashes, line breaks, full-width digits) but never in a date, permanent ID or IMEI; a code after its word, a full bank account and a tax, social security or health card number are refused in every text and helper send, naming the entry and field (`never_kept`); the guide says the household's date order; Review checks a future Stock in; sharing says "(private)" once, with a jump list | Accepted |
| [0144](0144-batch-23-checks-acted-on.md) | Batch 23 checks acted on: Bring in refuses a blank or future date and reads "120g", record pages start at the top with Skip to links, read-me files stop overpromising, one agreed word per idea | Accepted |
| [0145](0145-health-lists-ask-first.md) | Health lists ask first (User 1): a `health = true` table (Medicine doses, Important details, a pet's treatments, doses given and vet visits) starts "not answered yet", kept here exactly like Only on this computer in the change log and first copy, until someone answers "Share them or keep them here?" on the sharing page; the answer goes through `apply` with history, Undo and the private confirmation; saved choices stay, households on the usual are asked; pairing must ask `unanswered()` first | Accepted |
| [0146](0146-no-id-numbers-a-calm-line-and-a-rule-for-helpers.md) | No field asks for an ID number (every column audited, none needed retiring beyond 0141); one calm line, from one partial, on every add form and beside notes boxes and a helper's notes on Review; the same rule (`NEVER_STORE`) in the MCP instructions, tool descriptions, guide and OpenAPI description; no pattern warnings for ID numbers (User 1) | Accepted |
| [0147](0147-money-stage-1.md) | Money, stage 1 (module `money`, off until chosen with a new `starts_on = false`): accounts with a kind, last 4 digits only, currency from Settings and a dated starting balance; transactions in whole cents with Money in or out, a stable category key from Lane B's 15 groups and 120 categories in AU, US or UK words (renamed or put away by key) and free tags typed with commas; a move between two same-currency accounts as one paired record, never spending or income; a generic checked `ledger` declaration; accounts, one account newest first with the balance after each, and a month by group and category with bars and an equal table, amounts only after a pressed Show; every list Only on this computer, no helper adds; Smith example; bank CSV import next | Accepted |
| [0148](0148-record-pages-read-first-on-a-wide-grid.md) | Record pages read first (User 1, 28 Nov): a summary of the list's own facts, latest measure with its change and what is coming up, then charts, calendars, timeline and linked lists as cards on a wide auto-fill grid (one column on a phone), Details and History last; the form opens with Edit (`?mode=edit`), each card keeps its own Add; no global Read/Write toggle | Accepted |
| [0149](0149-arrange-this-page.md) | Arrange this page (User 1, 28 Nov; stage 2 of 0148): core migration 0012 `core__page_layouts` keeps each list's card order, hidden cards and widths (1 to 3 columns) by stable card key, with a history line per change; Move earlier, Move later, Hide, Show and Width are plain CSRF forms that work with the keyboard and without scripts, in page order; unknown keys ignored and kept, new cards in their default place; Details warns when hidden and keeps "Not filled in yet" within reach; Put back as it was; Home and drag and drop later; stage 3 household-built views next | Accepted |
| [0150](0150-money-stage-2-bank-file.md) | Money, stage 2: Bring in from a bank file on an account's page, after Show; the CSV read in memory only (never a temporary file) and screened at once: card numbers and other long numbers cut to their last 4 digits, codes hidden, account, BSB, routing and card number columns dropped, only the screened sheet carried between steps; date, description and one signed or two in/out amount columns, date order and minus sign guessed and changed, remembered per account by heading in Money's `bank_layouts` (migration 0002, the ledger's optional `layouts`); every row previewed with likely repeats (same day, direction, amount, similar description or a recorded move) and rows before the starting date unticked, a category per row optional; ticked rows in one transaction with one history line and one Undo; 2 MB and 5,000 rows; OFX/QIF, merchant rules and move matching later | Accepted |
| [0151](0151-compare-food-and-weight.md) | Compare two things, first pair (User 1: "correlation between food eaten and weight loss?"): a pet's Food and weight card and page, food put out per week and recorded weights as two charts on one week axis, each in its own unit from zero, the same weeks in a table; a week counts only once a person presses Check as complete (`pet_feeding.complete_weeks`, module migration, no helper); "No entries" never zero, partial weeks striped and never compared; nothing side by side below Lane B's minimum (12 complete weeks, 6 weigh-ins over 12 weeks), no correlation number; generic checked `compare` declaration; Smith's Whiskers example | Accepted |
| [0152](0152-batch-25-checks-acted-on.md) | Batch 25 checks acted on: the 0146 notice once beside a helper suggestion or receipt line with only a source line, and "No sharing choices changed yet..." while health lists wait (0145) | changing those words |
| [0153](0153-arrange-home.md) | Arrange Home (User 1: "maximise the users screen size", sections they can move; 0149 point 7): Home as one list of cards on the record pages' wide grid with stable keys (`start-here`, `questions`, `things-to-do`, `daily:<list>`, `my-home`, `supplies:<list>`, `needs-attention`, `area:<module>`), today's order and words kept; Arrange Home with the same `core__page_layouts` table (page kind `home`, no migration) and shared plain CSRF forms; a card that comes and goes keeps its saved place (absent cards' places now saved too), a new card in its default place; hidden Needs attention keeps one line; the Tidy notice sits above the cards | Accepted |
| [0154](0154-money-stage-3-monthly-plans.md) | Money, stage 3: monthly plans per Money out group or category in one currency (Money's migration 0003 `budgets`, the ledger's optional `budgets`, Only on this computer, no helper); the Money plan page compares each with confirmed Money out, counted once, moves, Bills and Stock never counted, money back on its own line, entries outside every plan listed, days left; Lane B's calm words ("30.00 AUD more recorded than planned"); a group and its category never planned in the same months; unused amounts carried only when chosen, worked out again from the records, never a debt; change from a month keeps earlier months; a yearly cost spread over months, rounded up to the cent, saved as a carrying plan or one month; amounts and bars only after Show; month page's money back sentence (item 138); Smith example plans; month-complete mark later | Accepted |
| [0155](0155-my-views.md) | My views, stage 3 of the flexible grid: a household's own pages of up to 3 panels, each a declared chart, calendar, bars, timeline or food and weight for one subject and period, or a simple table of one list (up to 6 declared columns, one filter, one sort, no formulas); core migration 0013 `core__views` keeps the definition only, with the subject's permanent ID, history and Undo; checked against the declarations when saved and shown, with plain words for a switched-off part, a deleted record or a choice gone; private columns as Show buttons, a private list counted until a POSTed Show details (no-store), print closed; the name fraud-guarded; a card on Home; Smith example | Accepted |
| [0156](0156-record-pages-fit-the-screen.md) | Record pages fit the screen (batch 25 item 146): on a phone Edit and one-step buttons stay beside the name, other Add buttons and Arrange this page fold under More, Skip to shows when it has the keyboard; cards get server-worked spans for 2 to 8 columns (`page_layouts.fit`, `data-fit`, container queries) so no cell is blank before the last row, Summary one column beside the chart at 1280px; a pressed width is saved even when it is the card's own and kept; Home unchanged | Accepted |
| [0157](0157-summary-leads-with-measures-and-what-is-due.md) | The record Summary leads with what is checked most (User 1's pet weight feedback): latest measures, then the record's own watched dates, then Coming up, then the list's own facts under "About <name>"; generic by kind of line, no new key; Luna's weight at 320×640 ends at 488px instead of 734px, checked in the browser check | Accepted |
| [0158](0158-agent-api-catches-up-with-money-and-my-views.md) | The helper API catches up with Money, Money plans and My views: an audit of 0066-0069 and DESIGN 9 against what shipped; bank file layouts never a helper's (`helpers.machinery`, answers like a missing list); one set of refusal words in `core/helpers.py` (`NOT_SUGGESTED_MONEY`: "Helpers cannot add to Money ... Ask the household."); the guide's MONEY section and My views in Never for helpers; `NO_MONEY` word for word in MCP, tools and the published description; the `/guide` description written twice and other description fixes; tests that no helper reads a Money amount, layout, plan amount or view and that every documented route answers and no other route answers a key; Needs User 1: whether helpers should read Money at all |
| [0159](0159-batch-26-checks-acted-on.md) | Batch 26 checks acted on: a labelled short bank-file account number leaves its whole cell out, a dropped heading is one fixed notice and never carried raw (0150); a view with a private, off or newer panel is "Private view" everywhere (0155); Money plan cells keep their phone `data-label`, print drops controls (0154); the hidden Needs attention line sits above the Home cards (0153) | changing those rules |
| [0160](0160-lane-b-patches-dates-water-and-numbers.md) | Lane B's four patches reviewed: Stock out never uses a batch whose stock all came in later (`dated_by` in `adjusts`; a typed amount counts for any day; only checked when new or its day, batch or reason changes) adapted; water counted but with no place is named and linked on the Readiness question and drill, blank unit counts as litres, adapted; either Phone or Other phone answers Who to call, vet and roadside (`missing_all` gaps, both numbers printed) applied; Garden Done needs Done on (`required_when` on a yes/no column, older undated jobs stay editable) applied | Accepted |
| [0161](0161-linked-money-back.md) | Linked money back (Lane B batch 26 item 151): on a Money in's page a person links it to the earlier Money out it came back for, optionally one Stock money back record of the same amount and currency; Money's migration 0004 `money_back`, private, IDs only, one live link per Money in and Stock record, Only on this computer, no helper; Review after its own Show, Lane B's words, an independent "Yes, this is more than was paid"; gross Money out, plan Left and carry unchanged, linked money back a named part of Money in in its received month and a separate line beside a plan; linked entries can't be deleted or broken by a correction until Undo link, which removes only the link; Smith example | Accepted |
| [0162](0162-older-records-keep-their-meaning.md) | Older records keep their meaning (review 1 Dec 2026, priorities 2, 7, 8): Readiness answers and practice runs only through their own pages, generic Add, form, Save and Edit redirect and save nothing (`pages.guided`); changing a medicine's words while doses point at it asks "correction or different medicine" (labels `reworded`, `reworded_keep`), a correction shows with its date beside older doses; a checked feeding week whose entries changed after the check is "Needs checking again" (`bars_compare.CHANGED`, read from history, check kept); Review asks the same `confirm` checks as the form, Save as entered with tokens, Accept all and ticked hold the row | Accepted |
| [0163](0163-stock-unit-history-and-completion-evidence.md) | Stock unit history and completion evidence (review priorities 3 and 6): once an item has stock, its unit changes only through Change unit (convert by a stated factor or count each batch again, previewed, one save, Undo), batches and stock in and out keep the unit they were saved in (`unit_change`, Stock migration 0010), an old-unit entry can no longer change amounts; Medical Record a check and Pets Record it given record the event and ask for the next date in one save with Undo (`also_into`, `repeat.every`); Home care and Routines keep a typed Last done and say "not confirmed" when no entry backs it (`core/evidence.py`) | Accepted |
| [0164](0164-undo-on-review-and-checks-inside-the-save.md) | Undo on Review: after Accept, Accept all or Accept ticked one Undo deletes exactly the records that press created (read from its own history lines, `review_accept`) and puts the suggestions back as waiting, all at once or not at all; refused once a created record was edited, deleted, linked to or used (a Stock out from its batch); a second press changes nothing; Reject, Reject all and Reject ticked put back the same way; the odometer `confirm` checks read inside the add's own transaction (`core/proposals_undo.py`) | Accepted |
| [0165](0165-review-leftovers.md) | The review's smaller leftovers (1 Dec 2026): a repeat's number and unit together or neither (`goes_with`, older half-filled jobs stay editable); routine help says to keep health details in People's Important details, never blocks; a kit At home in a place left off the home's sketch, or a car kit in a room of it, asks once (`confirm` `when = "linked"`); pet weigh-ins keep kg or lb (Pets migration 0002, older ones kg, household `weight_unit`), chart, timeline, Food and weight and Bring in never convert; Things to do's Record a check and Record it given tested; Change unit in the 320px sweep | Accepted |
| [0166](0166-my-views-running-costs-and-due-this-month.md) | My views gains Running costs and Due in one month (Lane B's My views re-walk): an optional vehicle on a Money transaction (Money migration 0005, Vehicles optional), declared as the ledger's `costs` and checked; a `costs` panel adds one vehicle's confirmed Money out by category per currency over whole calendar months, a count until the view's Show details, never printed, generated title; a `due` panel lists every list's due dates (Things to do's) in this or next calendar month, soonest first, late ones as one line, private lists counted until Show; stale vehicle and switched-off words from 0155; Smith fuel lines name the car and a second view | Accepted |
| [0167](0167-money-import-helper-guide-and-money-back-fixes.md) | Money fixes from Lane B's batch 27 rechecks: a bank file cell with a short account number after a joined or hyphenated label, or after "IBAN", is left out whole, and an `Account#` heading is left out and never remembered (`left_out_heading`); the helper guide says only marked lists take suggestions and, with nothing to use, says why (never given or switched off) and keeps NEVER FOR HELPERS (`SUGGEST_WHERE`, `EMPTY_GUIDE`); a money-back link refuses records waiting on Review, a later Money out and clearing a linked Stock in's price | Accepted |
| [0168](0168-record-summary-fold-and-dense-linked-dates.md) | Record summaries after Lane B's re-walk: a record's own watched date is picked from all its dates so linked ones never crowd it out; Coming up lists the 3 soonest linked dates (the most urgent first) and says "and N more"; tighter Summary spacing under 30rem puts Garcia's due-today treatment and every example vehicle's first linked date on the first 320x640 screen, order from 0157 kept | Accepted |
| [0169](0169-area-outlines-on-home.md) | A small outline beside each area's name on Home: Lane B's 19 original outlines promoted into `web/icons/`, one per module ID, inlined at 24px by `module_icon` (checked plain shapes, `currentColor`, `aria-hidden`, no tab stop), names unchanged and still read alone; follows dark mode and forced colours, black in print; no Content-Security-Policy change; a module without one shows its name alone (`WITHOUT_ICON`); real Windows forced colours, Mac increased contrast and household recognition still to check with User 1 | Accepted |
| [0170](0170-bring-in-a-receipt.md) | Bring in a receipt: a household types or pastes one receipt with its shop and date; each line read into name, count or measure and price without working anything out, an unreadable line kept to fix, send or leave out; matched to a Stock item only by the same name, close items and catalogue goods offered, never chosen; sent as one receipt batch (`/typed-receipt`) through Review with its group rules, Choose item, repeat hold and Undo; payment, card and approval lines left out and long numbers masked (0141, 0150); the price shown for checking only and no Money entry made (a gap, noted); photos later | Accepted |
| [0171](0171-do-you-know-why-food-and-weight.md) | The first slice of the question loop, on Food and weight: above 0151's minimum, in checked complete weeks and one unit each, a change of 10% in average weekly food or 5% in weight is noticed with its records and limits, never a cause; one question, "Do you know why?" (Yes with a short note, No, Not sure, That doesn't look right to check the weeks); the answer kept as a dated Food and weight note (declared `ask`, Pet feeding migration 0003, `health = true`, `suggestions = false`) on the pet's timeline, card and page, with Change, Delete and Undo; answered weeks are not asked again; outcomes later | Accepted |
| [0172](0172-a-year-in-money.md) | A year in Money: a calendar year, a year from a month the household chooses (no country default) or its own dates, one currency; a count until Show, then Money out and Money in by category and by month, moves, pre-start, unsorted, unknown and other-direction entries named, linked money back kept in Money in; a temporary tax time list held only in the page, in Lane B's exact words, never labelled deductible; print as other Money pages; no export until User 1 answers five questions; Vision's phone and sync non-goals reworded to today's local-only release and the accepted member direction | Accepted |
| [0173](0173-helpers-suggest-changes.md) | Helpers suggest changes to records already there: one record per entry (`kind` "change", id, `revision` = its count of history lines, only the fields to change), a request of changes only; private, retired, file, worked-out, hidden-link and unknown fields, look-only lists, movements and batches refused before anything is kept, a stale revision 409 `record_changed`; Review shows Was and Suggested, applies it in one compare-and-set transaction only while the record is unchanged, otherwise Look again and Reject; the edit form's gentle checks with Save as entered; Accept all skips stale changes and says how many; Undo puts the earlier values back while nothing changed since; never deleting; a tenth connector tool; Change then accept, amend and withdraw left for later | Accepted |
| [0174](0174-collections-promoted.md) | Collections switched on: groups and items with condition, optional Stock place and status; bought for, your value now, sold for and notes private and Only on this computer; Sold needs a date, a blank sale price is fine; a sold item put back to Owned asks to clear or keep the sale, history keeps both; no value total (open question for User 1) | changing Collections or the reverted gentle check |
| [0175](0175-home-inventory-promoted.md) | Home inventory switched on: belongings placed at Household stock places; a complete sheet (no 200-row cap, grouped and sorted by full place path with the heading repeated per printed page, a count and the printed date) through new optional sheet section settings; serial, paid, evidence places and notes private, Only on this computer, and off the sheet, list, helper and ordinary export; private printed version and full private export left as questions for User 1 | Accepted |
| [0176](0176-site-plans-stage-a.md) | Site plans, stage (a): a new optional module of static records (things to keep working with a name only, situations, supplies, dependencies, chosen use rates, ways to get more, follow-ups), Stock and People links optional, every list Only on this computer, no safe, ready or covered words; a small general `more = true` label option puts optional fields behind a closed More details; calculation, dependency views and custom fields are later stages | planning stages b to e, or folding a form |
| [0177](0177-shopping-list.md) | The Shopping list: a core Stock page (one core table, no price) filled from Stock minimums in each item's own unit without duplicates, own-words lines, ticks that never change Stock, a printed one-page list, and We're home: bring these in through 0170's Review path with its repeat check and Undo; kept on this computer, helpers left out | changing the Shopping list |
| [0178](0178-grab-list-promoted.md) | Grab list switched on: what a household would take if it had to leave in a hurry, when, where it is and who carries it; optional links to a Stock item, a Document and a Person that never break a row; a private place and notes kept off every output; a complete three-section sheet with counts; no ready or safe words (open questions for User 1) | changing the Grab list |
| [0179](0179-this-week-at-a-glance.md) | This week at a glance: a Home card of today and the six days after, from dates Things to do and Needs attention already keep, each line a link to its record, empty days quiet, a words version that prints open, grouped This week and Next week by the household's week start; private lists left out with one sentence; after Needs attention, movable and hideable with Arrange Home; no new storage; open questions for User 1 | changing This week at a glance on Home |
| [0180](0180-import-dates-duplicates-and-unused-columns.md) | Import asks once per date column whether it is day first or month first when nothing in the column shows it (a day over 12 settles it and is said), replacing the one tick; same-name rows read "Already in your list"; unused columns are listed as "Not brought in", a forbidden heading counted generically and its preview values left out; add-only stated | Accepted |
| [0181](0181-person-visits-promoted.md) | Doctor and other visits switched on: Add a visit on a person's page with that person chosen, a private health list closed until Show on the list, timeline, title and sheets, no helpers or ordinary export, a Go back by date that reminds no one, and a record whose reason stays here still travels whole with the reason named as withheld | Accepted |
| [0182](0182-food-put-out-taken-from-stock.md) | Food put out taken from Stock, by choice: Pet feeding's new Food taken from Stock list (empty at first, people only, offered on a Stock item's page) says which Stock item a food comes from; saving food put out as a chosen food asks on the same save ("Take 0.12 kg off … in Stock?", Save and take or Save without taking), the same unit or g/kg and ml/l only, anything else refused in plain words; one Stock out per feeding (`takes_from`, Pet feeding migration 0004) on its own day by Stock's batch rules (0160), a day with no stock said; edit follows once, delete and Restore move it with the feeding, Undo puts it back once, a second press of Save takes nothing; open questions for User 1 | Accepted |
| [0183](0183-tell-me-if-the-weight-goes-below-or-above.md) | "Tell me if the weight goes below or above": a pet's own lower and upper weight in kg or lb (Pets migration 0003); when the latest accepted weigh-in is outside one, Needs attention and Home show one plain line with the real number, date and bound, one per crossing, cleared by a weigh-in back inside, stopped for that crossing with Undo; exact kg and lb comparison shown in both units, "cannot be compared" said plainly; a `weight_watch` declaration checked at load; ordinary like pet weights, no advice words, no counts; no rule builder or notifications | Accepted |
| [0184](0184-medicine-plan.md) | A medicine plan, as an option: a private health list of planned times of day, days and dates the household copies from the pack; the Dose calendar and its day page show them beside recorded doses as Not recorded yet, never missed, late or overdue, with a two-hour match and one dose to one time; closed until Show, off every helper, sheet and export, and nothing changes without a plan; open questions for User 1 | Accepted |
| [0185](0185-month-by-month-complete-through.md) | Month by month: Thrown away or expired (Stock), Home care jobs done and Garden jobs done by month, each month counted only when the household says every entry is in from a date through a date (core migration 0016, kept as history), otherwise "Not counted yet", never 0; Take back and Undo; entries read fresh, deleted ones left out; an `outcomes` declaration checked at load refuses private and health lists; people only, no helper address; one quiet line on Home; no scores or comparisons; open questions for User 1 | Accepted |
| [0186](0186-backup-copies-read-only-stage.md) | Your backup copies, read-only stage: Lane B's list and preview were already shipped by 0079, so a copy's time is now shown in the household's date order with the month in words, the 320px sweep opens the list and a preview, and tests prove a preview never changes the copy, shows only counts for private lists, never shows a folder path and is closed to helpers; no new restore; open questions for User 1 on the shipped restore and what comes next | Accepted |
| [0187](0187-my-views-use-by-dates-and-costs-by-month.md) | My views finishes Lane B's re-walk (0159 and 0166 had built the rest): the due table also lists the use-by dates Needs attention watches in the chosen calendar month (`watch.other_dates`, shared with This week at a glance; "passed", never "late"; private ones counted until Show); Running costs month by month for this month and the 11 before (`costs_by_month`, a count until Show, never printed, "Nothing recorded" for an empty month); a screen-reader caption no longer widens a 320px page; open questions for User 1 | Accepted |
| [0188](0188-seasonal-checklists.md) | Seasonal checklists promoted onto This month (building on 0107): lists in Routines' seasonal.toml chosen by the household's country, seasons swapped south of the equator, each off until switched on, shown only in its season, plain paraphrased items with national source links only (no state or regional names), Done for this season kept as history with Undo (core migration 0017), no helper address; open questions for User 1 | Accepted |
| [0189](0189-help-pages-in-the-app.md) | Help in the app: a Help link in the header and Settings opens nine short pages, one task each, rewritten from Lane B's guide drafts against today's screens; offline, 320px and print-clean; bold words are control names listed per page and a test proves each still exists in the templates, code or labels; open questions for User 1 | Accepted |
| [0190](0190-month-by-month-how-worked-out-print-export.md) | Month by month, 0185's follow-ups: How worked out lists a counted month's entries by the same rule as its number, each dated and linked; suggestions waiting on Review are said beside their month and never counted; entries whose date moved into or out of a counted month after the household's word are said, read from history; a printable view, one A4 or Letter page for six months with no buttons; the statements and take-backs in Export my records; no comparisons or baselines; open questions for User 1 | Accepted |
| [0191](0191-helper-api-audit-limits-refusals-and-outcomes.md) | The helper API audited again against 0066-0069 and DESIGN 9 (table of every promise, shipped or missing, with its test): one look-only sentence on `/tables` and a refused send; an address or method no route takes says so and points at `/api/v1/openapi.json`, never repeating the method; each suggestion in a batch gets an `outcome` sentence built from its own row; `/batches?state=waiting` (and the connector's `state`); limits in one DESIGN table and held to the code by tests, with every query value a route reads described; nothing widened; open questions for User 1 (amend or withdraw, private grant, single lists, refs across sends, Change then accept, saying undone, a reject note) | Accepted |
| [0192](0192-nguyen-example-household-with-years-of-records.md) | A fourth example household with years of records: Lane B's Nguyen draft promoted, made by `tools/make_demo_household.py` with a fixed seed (a test checks the file matches); up to date with today's modules (medicine plan, three years of visits, a weight range, a roadside contact; complete-through and checked weeks left out as the household's word, not records); no state, territory, capital or town, only published fiction mobiles and example.com, checked by a test; general example tests list the folder; not yet in screenshots or the browser check; open questions for User 1 | Accepted |
| [0193](0193-country-packs-shipped.md) | Country packs shipped (0025): data files for Australia, New Zealand, the UK and the US chosen by the household's country, national level only (a test keeps state, territory, region and city names and agencies out), each number, body and water amount link-first with its source and Lane B's check date (not re-checked: sites unreachable), ending with the local-authority question; "No country pack yet" elsewhere; "Due for a re-check" after the review date; the emergency sheets print the number (`country_pack = true`), drills and the way-out sketch use the pack first, Needs attention shows the pack's water amount without changing the working; Australia has no national 000 or water source yet; open questions for User 1 | Accepted |
| [0194](0194-help-pages-for-money-review-views-to-do-months-backups.md) | Six more Help pages in 0189's pattern (Money, helpers and Review, My views and arranging, Things to do with routines and seasonal checklists, Month by month, backups and restore), each written from today's screens with its bold control names listed in TOPICS and tested; a sensible index order, links between help pages checked, the 320px sweep limit raised to 76 | changing a Help page, its order or the sweep limit |
| [0195](0195-help-pages-stock-attention-records-emergencies.md) | Help, round 3: four more (stock and batches with the Shopping list and receipts, Needs attention with This week at a glance, records for people, pets and vehicles, getting ready for emergencies: calm and national-level only, checked by a test); the Help index grouped under five plain headings (low-risk and reversible), TOPICS in the same order; the sweep limit raised to 80; Needs attention's tab title fixed; open questions for User 1 | Accepted |
| [0196](0196-lane-b-findings-swept.md) | Every Lane B finding swept after its archiving: each report and STATUS message checked against today's code, in one table (fixed earlier, fixed now, needs User 1); fixed now: the shown Money plan prints on one A4 and one Letter page (browser check), "3 times recorded as done" and a plain done-day sentence on bars, the timeline's marks line, "Add an earlier time it was done" and "Add an earlier kit check", a long medicine cut to 60 characters with no record number in Bring in, and spreadsheet dates with a month name read while a date with no year says so; open questions for User 1 | changing those words, the plan's print rules or spreadsheet date reading |
| [0197](0197-compare-fuel-and-distance-by-month.md) | Compare two things, second pair: a new Fuel put in list (L, US or UK gal, no price; Vehicle running log migration 0002) and Fuel months checked complete (`suggestions = false`); the `compare` declaration gains `by = "month"` and `running = true`, checked at load (no private list or amount, units of a known exact size, no `ask`) and every compare sentence refused if it says what caused what; in a checked month with two odometer readings, fuel put in after the first reading through the last beside the distance between them, as L per 100 km or distance per gallon, converted exactly into the household's units (new "Fuel is usually put in" setting, `settings.EXACT_SIZES`); other months say why, "Not enough to compare yet" with counts, gaps never zero, no cause or advice; two charts on one month axis and an equal table; a card on the vehicle's page; bars say a unit's own label; Smith Family car example; a 320px browser step; no other shipped list makes an honest second pair (no watering or usage list); open questions for User 1 | Accepted |
| [0198](0198-one-wording-for-empty-lists-adding-and-sharing.md) | One wording per situation for every list (0196's open items): "Nothing in <List> yet." with the module's own words after it, "Add to <List>" or the module's `add_button` on the add link and the form's heading (Home care and Routines get "Add a time…"), "Nothing in <List> matches “…”." after a filter, and "Nothing due <when>, from the dates you recorded." on Things to do, views and Needs attention; the sharing confirmation names the household's things ("Rex's treatments and medicine", "Money back for Kidney beans", a private list only counted) and what stays here, with no change to what is shared; Home care's bars say "1 time recorded as done"; a test walks every shipped list; open questions for User 1 | Accepted |
| [0199](0199-reads-kept-for-one-page.md) | Reads kept for one page: a GET page's connection answers a repeated setting, record, count or named read once (dropped when anything is saved through it, never on a save or outside a page), a calendar and Things to do read the records they name in one go, bars ask every subject's latest entry at once; pages proven identical on all four example households; the vehicle page from 59 to 31 questions and its ceiling back to 45, 25 pages now with ceilings, before and after numbers; no open questions | changing kept reads or a page's query ceiling |
| [0200](0200-official-source-check.md) | Official source check (0025's promised check, never built): `tools/check_sources.py` lists every linked page in packs, readiness questions and drills, seasonal checklists and the Stock catalogue with its check date and place, lists those due for a re-check oldest first (review date, else 90 days), fails only on malformed entries (run offline from check_all.py), and with `--online`, run by a person because this network cannot reach the sites, opens each link without writing anything; the decisions index limit is now 300 lines; open questions for User 1 | Accepted |
| [0201](0201-accessibility-sweep-of-every-page.md) | Accessibility sweep of every page: the browser check reads every page it opens (about 370 a run, the 320px sweep then each page it went to again by address) in Playwright's light and dark colour schemes, with our own small code (`tools/browser_a11y.js` reads, `tools/a11y.py` judges; no axe-core): names on controls, text on pictures, words on links, one h1 and no skipped heading level, contrast 4.5:1 (3:1 large) from computed styles to the first opaque background, 24px targets with WCAG 2.2's inline, browser-drawn and spacing exceptions, and a focus outline or shadow on links and buttons; any fault fails the check with page, element and reason; four faults fixed (dark placeholder, sheet group count, dose day heading, Arrange Home width focus); not a person testing with a screen reader | Accepted |
| [0202](0202-a-speed-gate-for-a-large-household.md) | A speed gate for a large household: Lane B's invented fixture (600 places five deep, 2,000 supplies, 3,600 movements) is built in the test and loaded once; 19 pages with query ceilings and a loose time limit; fixed the Places list and place search stopping at 500, several-word search (a middle place name, "supply 1234"), Set up my home at 44 MB (shorter Inside lists above 150 places) and lists asking per row for each linked place (batches 408 to 12 questions, supplies sheet 712 to 18); pages proven identical; before and after numbers; no open questions | Accepted |
| [0203](0203-help-with-this-page.md) | Help with this page: one quiet link at the top right of every page, in main's top padding so nothing moves, left off in print, to the topic and section that fit, from one table in `help_page.py` (pages by endpoint, lists by table then module, sheets by module) with the Help index as the fallback; ids on help headings from their own words; a test walks every GET route | Accepted |
| [0204](0204-accessibility-round-two.md) | Accessibility round 2 (0201's "not covered" list): the browser check Tabs through the key journeys (order, reach, no trap, nothing unseen), checks every page starts with a skip link, Escape closes the name suggestions, Show leaves the keyboard on the words; one page of each kind at 1280, 640 (200%) and 320 (400%) pixels with the standard text spacing (no sideways scroll, nothing cut off) and with forced colours (edges, focus outlines, chart marks, calendar chips, pressed buttons); after every form sent the message is in a status or alert region and has the keyboard; fixed: keyboard put on the message after a send (`common.js`), button edges in forced colours, the header status line's Tab order on a phone, a standing Settings reminder marked as a note; what remains for a person with a screen reader | Accepted |
| [0205](0205-shipped-drafts-as-regression-checks.md) | Four shipped drafts (stock lots, stocktake corrections, Home care Mark done, shopping list) as regression checks: every acceptance check cited to a test or given a new one in two files; fixed a Stock in moved later, deleted or changed while an earlier use needed it (and a use restored before its stock), an amount on Review relabelled by a later unit change, and Things to do keeping the old day after a Work done date was corrected; differences from 0053, 0070, 0163 and 0177 listed; three questions for User 1 | Accepted |
| [0206](0206-four-shipped-drafts-as-regression-checks.md) | Four shipped drafts as regression checks (My views, helpers, spreadsheet import, restore): every Lane B acceptance criterion matched to its test or a new one, or marked as differing on purpose (with the decision) or a question for User 1; fixed: Change panel on a private view keeps its filter or record as "Keep …" without naming it, and import holds back a name repeated in the file or waiting on Review (Add anyway, as 0094); restore unchanged; questions listed | Accepted |
| [0207](0207-speed-gate-round-two-a-mixed-household.md) | Speed gate, round two: an invented household with three years of Money, medicine doses and plans, receipts through Review, feeding, routines, Home care and fuel is built in the test and loaded once; 36 pages with query ceilings that do not grow with the years; fixed a Money account after Show (693 to 20 questions), linking money back (599 to 16), Review (1,507 to 44), a car's page and Fuel and distance (124 and 105 to 34 and 15); pages proven identical; Set up my home over 150 places has a Change link per place opening its form in place or on its own page (3.7 MB to 379 KB), and that form offers every place | Accepted |
| [0208](0208-shipped-drafts-as-regression-checks-round-three.md) | Four more shipped drafts as regression checks (Week at a glance, Pet food from Stock, the pet weight rule, Money plans): every check cited to a test, a new test, a decision that differs on purpose or a question for User 1, in two new test files; fixed: a feeding moved to another pet kept the first pet in its Stock out, Undo after the feeding was deleted ended on an error page, and a stopped weight line came back after an earlier weigh-in of the same run was corrected or deleted; Money plans and Week at a glance needed no fix; five questions for User 1 | Accepted |
| [0209](0209-private-health-drafts-as-regression-checks.md) | The two private health drafts as regression checks (Medicine plan, Doctor and other visits): every check cited to a test, a new test, a decision that differs on purpose or "not built (0184)", in two new test files; the whole HTML of every page checked before Show, helpers, imports, the export and the sharing question; fixed: a dose near midnight met one planned time on the day page and another on the calendar, so every page now reads the days either side; nothing built; questions for User 1 | Accepted |
| [0210](0210-shipped-drafts-as-regression-checks-round-five.md) | Four more shipped drafts as regression checks (Collections, Home inventory, Grab list, Receipt entry): every check cited to a test, a new test, a decision that differs on purpose, "not built" or a question for User 1, in two new test files; the whole HTML of every page reachable from Home checked before Show for every private value in three written forms, with sheets, export, helpers and Home; fixed: a helper's change from Sold back to Owned asked on Review but could not clear the sale, and a multibuy price ("2 for $7.00") was read into the name; nothing built; six questions for User 1 | Accepted |
| [0211](0211-parallel-tests-and-faster-ci.md) | Tests run on several processes (tools/run_tests.py, split by measured time) and across 6 CI check jobs (2 Ubuntu, 4 Windows); CI runs once per pull request, with timeouts, a cancel-on-new-push group and a pip cache; same tests, same skips; the 15 slowest listed for later; three questions for User 1 | Accepted |
| [0214](0214-notes-on-charts.md) | Notes on charts, first stage of DESIGN 10.1 (effect `note` only): a module table declaring `chart_note` (a required link, a first day, an optional last day and the words, people only) is drawn on every dots chart of that record as a numbered dashed line or band and listed under it; Pets and Vehicle running log declare one; nothing says a note explains a reading | Accepted |
| [0215](0215-compare-two-measures.md) | Compare two measures, the first Analysis view of DESIGN 10.3: two day-by-day measures (bars or dots, never private, health, money, sensitive or a running total) lined up on the same day and up to 7 days later; Spearman with Pearson beside it, at least 20 days with both, Holm over the lags tested, "associated", never a cause; empty days left out unless the household says every entry is in | Accepted |
| [0216](0216-month-against-month.md) | Month by month, the first comparison of DESIGN 10.4: a whole counted month against the counted month just before it, in counts and "more"/"fewer" only, never a month still going on or across a gap; "Collecting your baseline" until two in a row are counted; the months drawn as bars, none for a month not counted yet, each a link to its line; the same sentence on the printed page | Accepted |
| [0217](0217-days-of-the-week.md) | Days of the week, from DESIGN 10.3: one measure Compare two measures offers, its average on each day of the week in the household's week order as bars and a table; nothing said until every day has at least 3 days and 20 in all; one Kruskal–Wallis test (no correction needed), naming the highest and lowest day only when clear; empty days as in 0215 | Accepted |
| [0218](0218-leave-days-out-of-analysis.md) | `exclude` notes (DESIGN 10.1, guardrail 6 of 10.3): a notes table may name a yes/no `leave_out` column that starts as no (Pets and Vehicle running log: "Leave these days out of Analysis", migrations pets 0005, vehicle_running 0004); Compare two measures and Days of the week skip that record's days inside such a note, never fill them with 0, and list each note; the list under a chart marks it | Accepted |
| [0219](0219-when-it-changed.md) | When it changed, DESIGN 10.3's change points: one measure's single most likely shift in level by Pettitt's test on ranks (one test, no correction), named only at p below 0.05 with at least 7 days each side, as the day and the middle value before and after; months as bars and a table; the household's notes within a week listed, never as a reason; same measures, dates, empty days and left-out days as 0215-0218 | Accepted |
| [0220](0220-chart-to-analysis.md) | From a chart to Analysis (DESIGN 10.2 and 10.3): a dots chart or bars over time that Analysis offers ends with "Look closer in Analysis: Days of the week · When it changed · Compare with something else" for its own measure and record; after a clear shift with no note within a week, When it changed asks "Do you know what happened around" that day and links to the note form with the record and day filled in, storing nothing for the question; a left-out note says "left out of Analysis" | Accepted |
| [0221](0221-noticed-in-your-records.md) | Noticed in your records (DESIGN 10.2 detect and ask): every measure Analysis offers, for every record, checked over the last year by Pettitt's test with Holm's correction over all checked; up to 3 clear shifts from the last 91 days with no note within a week, newest first, each asking "Do you know what happened around" with Add a note about; Not now kept in settings by measure, record and day, with Undo and Ask again; linked from Home and When it changed | Accepted |
| [0222](0222-what-our-records-did.md) | What our records did (DESIGN 10.4 wins recorded by the person): a module with Add a win (day, kind, what happened, which records helped, an optional amount in the household's own unit, never guessed, never added across units); helpers cannot suggest one; Month by month counts "Wins written down" once every win is in | changing how wins are written down or counted |
| [0223](0223-what-your-records-did.md) | What your records did (DESIGN 10.4 monthly screen): one month on one page, last month by default; the household's wins with amounts added only within the same unit; each Month by month count beside the month before once both are whole and counted; a link to Noticed; Was this useful, one answer a month kept on this computer | changing the monthly screen or its usefulness answers |
| [0224](0224-could-they-be-related.md) | Could they be related (DESIGN 10.2 ask and remember): Noticed asks about a note within a week of a clear shift, same record only, one note at a time; Yes (shown on When it changed), No, Not sure (once more after a month), That doesn't make sense (mutes that measure with that notes list for good), Undo; answers kept in settings | changing how a note near a shift is asked about or remembered |
| [0225](0225-noticed-on-home.md) | Noticed in your records on Home: a card after This week at a glance only while a shift waits to be asked about, up to 3 lines of record, measure and day linking to their questions, "asks about your note" where 0224 applies, never a reason; key `noticed` for Arrange Home | changing the Noticed card on Home |
| [0226](0226-used-by-its-date.md) | Used by its use-by date: a declared `in_time` (when, where, a `by` date here or through a link, entry) sets each of a month's entries against that date; Stock declares used against the batch's use-by, shown on What your records did under Worked out from your records with every entry listed, no-date entries said apart, no "every entry is in" needed, never a score | changing what is worked out from records on What your records did |
| [0227](0227-drag-to-arrange.md) | Drag a card into place on Arrange Home and Arrange this page: a drop sends the same form as the buttons with `do=place` and `before` (a card key, or nothing for the end), hidden and absent cards keep their places, a drop where it is saves nothing, script only in arrange mode, buttons unchanged | changing how cards are dragged or placed when arranging |
| [0228](0228-related-on-charts.md) | What the household said shows on its charts: a Yes from Could they be related is written under the note on the record's dots charts and in its mark, in their words, with a link to When it changed; Take back keeps it as a No never asked again, Undo the same day only, back to the same page on this program | changing how an answer about a note shows on a chart |
| [0229](0229-did-your-records-help.md) | Did your records help?: a declared `ask_win` (a date, an optional named link, entry words) asks on What your records did about each of the month's entries by kind, name and day only; Yes is kept and opens Add a win on that day empty but for the date, Not this time is kept, Ask again takes either back; Pets declares it for vet visits | changing which entries are asked about or what an answer does |
| [0230](0230-cover-on-month.md) | Days of cover today on What your records did: each supply's days beside its aim, the same sum as Home, linked to its working, said to be today's figure on every month because past totals are not kept, never called enough or short | changing how days of cover show on the monthly page |
| [0231](0231-usefulness-report.md) | Usefulness report in Settings: counts only of the household's answers (Was this page useful?, Did your records help?, Could they be related?, muted, set aside, waiting, share answered), shown in full on the page and saved as a text file only on a press; nothing is sent | changing what the report counts or how it is saved |
| [0232](0232-collecting-a-baseline.md) | Collecting a baseline on What your records did: a whole counted month whose month before is not counted says so and names that month, instead of a lone number; comparing still needs two whole counted months in a row | changing how a count without the month before reads |
| [TEMPLATE](TEMPLATE.md) | Blank record to copy for a new decision | recording a decision |

## docs/plans/  (summary: build plans for larger pieces of work, written before building)
| Entry | What it is | Open it when |
|---|---|---|
| agent-api-v1.md | The Agent API skeleton plan: helper keys, read routes, suggestions held for Review, security model, tests | building or reviewing the Agent API |
| household-sharing.md | Sharing with your household: three options (shared folder, home base on Wi-Fi, true sync), the mode label on every page, a recommendation and questions for User 1 | choosing or building household sharing |
| accounts-and-consent.md | Open discussion: individual and joint accounts, owners and administrators, one consent ledger for people and agents, with User 1's answers of 4 December 2026 | designing accounts, consent or agent access |

## docs/releases/  (summary: release checks, one file per milestone)
| Entry | What it is | Open it when |
|---|---|---|
| M1.md | The M1 checks: what passed, how it was checked, and what needs a person on Windows | judging whether M1 is ready |

## docs/screenshots/  (summary: generated screenshots of the example households)
Made by `python tools/make_screenshots.py`; shown in docs/EXAMPLES.md. Do not edit by hand.
| Entry | What it is | Open it when |
|---|---|---|
| smith/ | The Smith family at every stage | showing a busy family |
| garcia/ | The Garcia household at every stage | showing care needs |
| taylor/ | Sam Taylor at every stage | showing a first week |

## docs/screenshots/garcia/  (summary: screenshots of The Garcia household, made up)
Made by tools/make_screenshots.py from examples/households. Do not edit by hand.
| Entry | What it is | Open it when |
|---|---|---|
| *.png | Each stage of using the dashboard, in order: welcome to closing | showing The Garcia household |

## docs/screenshots/smith/  (summary: screenshots of The Smith family, made up)
Made by tools/make_screenshots.py from examples/households. Do not edit by hand.
| Entry | What it is | Open it when |
|---|---|---|
| *.png | Each stage of using the dashboard, in order: welcome to closing | showing The Smith family |

## docs/screenshots/taylor/  (summary: screenshots of Sam Taylor, made up)
Made by tools/make_screenshots.py from examples/households. Do not edit by hand.
| Entry | What it is | Open it when |
|---|---|---|
| *.png | Each stage of using the dashboard, in order: welcome to closing | showing Sam Taylor |

## examples/  (summary: optional worked examples, not installed modules)
| Entry | What it is | Open it when |
|---|---|---|
| households/ | Four made-up households (people, contacts, stock; one with years of records) for demos, screenshots and tests. | demonstrating the program |
| garden/ | A files-only vegetable garden module to copy and adapt. | learning to make a module |

## examples/garden/  (summary: vegetable garden worked example)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | The garden module's identity and version. | changing its identity |
| tables.toml | Beds, crops, plantings, harvests and jobs. | changing garden records |
| labels.toml | Friendly forms and list columns. | changing screen wording |
| sheets.toml | A printable garden plan. | changing the printed plan |
| migrations/ | Numbered database changes generated from tables. | checking the database shape |

## examples/garden/migrations/  (summary: generated garden database changes)
| Entry | What it is | Open it when |
|---|---|---|
| 0001_update_tables.sql | First garden tables, generated by make_migration.py. | checking the initial database shape |

## examples/households/  (summary: four made-up households for demos, screenshots and tests)
Every name, number and address is invented; phones use ranges set aside for fiction, emails use example.com.
Each file: `title`, `summary`, `[setup]` (the first-run answers), then records as `[[module.table]]` rows (or, for a long log, one inline row per line under `[module]`).
Links name the record they point at (person = "Mary Smith"). Dates may be "today", "today+12" or "today-3"; a date and time "today-1 09:00" or "today-1T07:15".
Stock amounts are what is on hand today, after the `[[stock.movements]]` rows, which are oldest first. A `[[stock.refunds]]` row names its Stock in by a few of its values (`movement = { item = "Rice", reason = "bought", happened_on = "today-6" }`).
A `[[my_views]]` row is a saved view (decision 0155): its name, `on_home` and up to three panels, each naming its `source` list ("pets.weigh_ins") and the record it is about. Load one with: `python tools/load_example.py smith --data <an empty folder>`.
| Entry | What it is | Open it when |
|---|---|---|
| smith.toml | The Smith family: two parents, two children, a dog and a cat (with months of feedings, checked weeks and weigh-ins for Food and weight, and one saved view on Home, a building-set collection with one sold item); Australia | showing a busy family |
| garcia.toml | The Garcia household: three generations, care needs, medication with two recorded doses, a cat; United States | showing care needs |
| taylor.toml | Sam Taylor: one person just starting, with gaps to fill; United Kingdom | showing a first week |
| nguyen.toml | The Nguyen household: four years of weigh-ins, feedings, doses, visits, routines, readings and prices for charts, calendars and timelines; Australia, no state or town; generated by tools/make_demo_household.py, so edit that, not this file (decision 0192) | showing years of records |

## modules/  (summary: optional features; each folder is one module, made of files only)
Each module has module.toml, tables.toml, labels.toml, optional sheets.toml, and numbered migrations. See docs/DESIGN.md section 6 for the module contract.

| Entry | What it is | Open it when |
|---|---|---|
| bills_insurance/ | Bills and insurance: dated bills and policies beside Utilities, provider from People, optional vehicle or place, private amount and cover; one reminder per vehicle policy by the household's choice; a dates sheet | changing bills or policies |
| documents/ | Where important papers are kept, whose they are and the review or renewal dates you choose; a review dates sheet | changing document records |
| g*/ | garden/: vegetable garden beds at your places, crops, plantings, harvests and jobs with a due date, a Garden plan sheet; grab_list/: what your household would take if it had to leave in a hurry, where it is and who carries it, a complete Grab list sheet, private place and notes kept private | changing garden records or the grab list |
| home_care/ | Jobs around the home, where each is, who usually does it, last done and do again by; work done; a Home care sheet | changing home care jobs |
| home_inventory/ | Home inventory: belongings placed at your Household stock places; a complete Home inventory sheet grouped by full place with a count; serial, price and where receipts are kept stay private | changing belongings |
| home_layout/ | Ways out, shut-offs, smoke alarms and safety equipment, meters, each at one of your places; an Our home sheet | changing home layout records |
| lent_out/ | Things lent out: what, to whom (one of your People), lent on, due back and returned on; a Things still lent out sheet | changing loans |
| medical/ | First aid kits and where they are, kit checks, first aid training renewals; a first aid sheet | changing first aid records |
| medicine_*/ | medicine_doses/: Medicine doses: each dose given to a person, chosen from their own medication details, who gave it and an optional private amount; counts and times until Show, never on Home, a sheet, a helper or the export; medicine_plan/: Medicine plan (decision 0184), optional planned times of day the household copied from the pack, shown on the Dose calendar beside doses as Not recorded yet, never missed, private until Show | changing dose records or plans |
| money/ | Money, stage 1 (decision 0147): your own accounts with starting balances, money in and out with starter categories in your country's words and free tags, moves between accounts that are never spending, a month summary; off until chosen, amounts after Show, every list kept on this computer | changing accounts, transactions, moves or categories |
| pe[or]*/ | people/: who lives here, who to call, important details, emergency sheets; person_visits/: doctor, dentist and other visits for a person, private until Show, added from the person's page, a Go back by date that reminds no one | changing people, contacts, the emergency sheet or visits |
| pet_feeding/ | Pet feeding log: each bowl, refill or treat as food put out (not eaten), honest daily totals by the household's day in matching units, fast Add food, a 14-day sheet | changing feeding records |
| pets/ | Pets, their vet, treatments and medicine with due dates, weigh-ins, vet visits; a pet details sheet | changing pets |
| readiness/ | "Have you thought about…?": 49 questions in seven groups with official sources, the household's answers, and what may already be recorded | changing readiness questions or answers |
| routines/ | Routines: your own repeating tasks with a repeat you choose (days to years), one next date at a time, and each time done or skipped; shown on Things to do | changing routines |
| site_capabilities/ | Site plans, stage (a): things to keep working (a name is enough), situations, supporting supplies, dependencies, chosen use rates, ways to get more and follow-ups, each with an optional link to Stock or People; no calculation, no safe or ready answer; an Our site plan sheet | changing site plan records |
| stock/ | Pantry, water, first aid, tools and hardware, with places (and which rooms connect), minimums and use-by dates | changing stock, running low or days of water |
| utilities/ | Utilities and accounts: each service, its provider, fault contact (from People) and meter (from Home layout, if it is on), a private account reference; a Utility contacts sheet | changing utility records |
| vehicle*/ | Vehicles: each vehicle, who to call if it breaks down, registration, insurance and service dates, a Vehicles sheet; and its running log of dated odometer readings, fuel put in with Fuel and distance month by month, and dealer or independent service estimates, amounts private | changing vehicle records, readings or estimates |
| [cw]*/ | collections/: what you collect and each item with condition, place and whether you still have it, money and notes private, a Collection list sheet; wine/: wines, bottle counts you type, a free-text place, tasting notes, a Wine collection sheet; wins/: What our records did (decision 0222): times keeping records helped, by kind, with an optional amount in a unit you type, counted month by month | changing collection, wine or win records |

## modules/bills_insurance/  (summary: the Bills and insurance module, files only; built on Lane B's draft, beside Utilities)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; requires People (provider); Vehicles and Household stock only optionally (decisions 0115, 0117) | changing the module's details |
| tables.toml | Bills and policies with private amount, cover, reference and notes that never travel; due words per kind; `takes_over` of Vehicle insurance; a `calendar` of check dates, never amounts (decision 0122) | adding a field or changing the reminder |
| labels.toml | Friendly labels and help, the optional vehicle and place words, and the household's words for moving a Vehicle insurance reminder | changing wording or order |
| sheets.toml | Bills and policies to check: names, kinds, providers and dates, nothing private | changing what prints |
| migrations/ | Numbered database changes | after changing tables.toml |

## modules/bills_insurance/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py bills_insurance --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_initial.sql | The commitments table and its link and date indexes, generated from tables.toml (optional links without a database rule) | checking how bills and policies are stored |
| 0002_last_four_digits.sql | Adds "Last 4 digits of the account or policy"; the old full reference is kept, unseen, until tidied (decision 0141) | checking the upgrade |

## modules/collections/  (summary: the Collections module, files only; built on Lane B's draft, linking to Household stock places)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; requires Household stock (for places) | changing the module's details |
| tables.toml | Collections and items; money and notes are private and stay on this computer; Sold needs a date; a sale reversal question | adding a field or a check |
| labels.toml | Friendly labels, help text, form and list order | changing wording or order |
| sheets.toml | Collection list sheet: name, condition, place and status, never money or notes | changing what prints |
| migrations/ | Numbered database changes | after changing tables.toml |

## modules/collections/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py collections --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_first_tables.sql | The module's first tables, generated from tables.toml | checking how the tables are stored |

## modules/documents/  (summary: the Important documents module, files only; built on Lane B's draft, linking to People and Household stock)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; requires People (whose paper) and Household stock (places) | changing the module's details |
| tables.toml | Where each paper is kept, whose it is, its review or renewal date and the places copies are also kept (copy_places), with one gap question; no document numbers | adding a field or a gap question |
| labels.toml | Friendly labels, help text, form and list order | changing wording or order |
| sheets.toml | Document review dates sheet: names, kinds, dates and where copies are kept; no original places or numbers | changing what prints |
| migrations/ | Numbered database changes | after changing tables.toml |

## modules/documents/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py documents --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_first_tables.sql | The module's first table, generated from tables.toml | checking how the table is stored |
| 0002_copies_also_kept.sql | Places copies are kept, and the link from each paper to them | checking how copies are stored |

## modules/garden/  (summary: the Vegetable garden module, files only; built on Lane B's draft, linking to Household stock)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; requires Household stock (places) | changing the module's details |
| tables.toml | Beds, crops, plantings, harvests and jobs; a job reminder only while not done; Done on set by Mark done; a Garden `calendar` of jobs done (with earlier days from history) and due, and Jobs done per month bars (decisions 0122, 0129) | adding a field or a gap question |
| labels.toml | Friendly labels, help text, form and list order, jobs main on home | changing wording or order |
| sheets.toml | Garden plan sheet: beds and where they are, plantings, jobs not yet done | changing what prints |
| migrations/ | Numbered database changes | after changing tables.toml |

## modules/garden/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py garden --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_first_tables.sql | The module's first tables, generated from tables.toml | checking how the tables are stored |
| 0002_done_on.sql | Adds the optional Done on date to jobs, empty for every job already there (never guessed, decision 0129) | checking how a job's done day is stored |

## modules/grab_list/  (summary: the Grab list module, files only; built on Lane B's draft, linking People and Household stock, and Documents optionally)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; requires People and Household stock; Documents only optionally (decision 0115) | changing the module's details |
| tables.toml | Things to take: priority, order, a place, a private place, links to a Stock item, a Document and who carries it; private place and notes stay on this computer | adding a field or a check |
| labels.toml | Friendly labels and help, and the words while Documents is off or a linked record is gone | changing wording or order |
| sheets.toml | Grab list sheet: three complete sections by priority, with name, place and carrier; never a private place or notes | changing what prints |
| migrations/ | Numbered database changes | after changing tables.toml |

## modules/grab_list/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py grab_list --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_first_tables.sql | The module's first table, generated from tables.toml | checking how the table is stored |

## modules/home_care/  (summary: the Home care module, files only; built on Lane B's draft, linking to People and Household stock)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; requires People (who does it) and Household stock (places) | changing the module's details |
| tables.toml | Home care jobs with a do-again-by date, an optional household repeat, Mark done and one gap question, and the work done on each; a Home care `calendar` of work done and do-again-by dates (decision 0122) | adding a field or a gap question |
| labels.toml | Friendly labels, help text, form and list order, which list is main on home | changing wording or order |
| sheets.toml | Home care sheet: each job, where, who usually does it and its dates, with no notes | changing what prints |
| migrations/ | Numbered database changes | after changing tables.toml |

## modules/home_care/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py home_care --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_first_tables.sql | The module's first tables, generated from tables.toml | checking how the tables are stored |
| 0002_repeat_choice.sql | Adds the optional household repeat (every N weeks, months or years) to jobs, unset for every job | checking how the repeat is stored |

## modules/home_inventory/  (summary: the Home inventory module, files only; belongings placed at your Stock places)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; needs Household stock for its places | changing the module's details |
| tables.toml | Belongings: where each is, how many, make or model, bought on; serial, paid, evidence locations and notes are private and start Only on this computer | adding a field or a gap question |
| labels.toml | Friendly labels, help text (says what a helper or the export can see), form and list order | changing wording or order |
| sheets.toml | Home inventory sheet: every belonging grouped by full place path, with a count; no private details | changing what prints |
| migrations/ | Numbered database changes | after changing tables.toml |

## modules/home_inventory/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py home_inventory --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_initial.sql | The module's first table, generated from tables.toml | checking how the table is stored |

## modules/home_layout/  (summary: the Home layout module, files only; built on Lane B's draft, using Household stock's places)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; requires Household stock (for places) | changing the module's details |
| tables.toml | Ways out, shut-offs, alarms and safety equipment, meters, with due checks and gap questions | adding a field or a gap question |
| labels.toml | Friendly labels, help text, form and list order | changing wording or order |
| sheets.toml | Our home sheet: ways out, shut-offs, alarms and meters with full place paths | changing what prints |
| migrations/ | Numbered database changes | after changing tables.toml |

## modules/home_layout/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py home_layout --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_first_tables.sql | The module's first tables, generated from tables.toml | checking how the tables are stored |
| 0002_private_access_details.sql | Adds a private codes-or-access-details box to ways out, shut-offs, alarms and meters | checking the upgrade |
| 0003_who_to_ask_instead_of_codes.sql | Adds "Who to ask, or where the code is kept" to ways out, shut-offs, alarms and meters; the old codes box is kept, unseen, until tidied (decision 0141) | checking the upgrade |

## modules/lent_out/  (summary: the Things lent out module, files only; built on Lane B's draft, linking to People and Household stock)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; requires People (the borrower) and Household stock (the item) | changing the module's details |
| tables.toml | Loans with a due-back reminder only while still out, a Mark returned button, and one question about reaching the borrower | adding a field or a gap question |
| labels.toml | Friendly labels, help text, form and list order, main list on home | changing wording or order |
| sheets.toml | Things still lent out sheet: what, who, their phone from People and the dates, with no notes | changing what prints |
| migrations/ | Numbered database changes | after changing tables.toml |

## modules/lent_out/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py lent_out --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_first_tables.sql | The module's first tables, generated from tables.toml | checking how the tables are stored |

## modules/medical/  (summary: the Medical readiness module, files only; promoted from Lane B's draft)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; requires People and Stock (for who and where) | changing the module's details |
| tables.toml | First aid kits, kit checks and first aid training, with due checks, renewals and gaps | adding a field or a gap question |
| labels.toml | Friendly labels, help text, form and list order | changing wording or order |
| sheets.toml | First aid at home sheet: where the kits are and who has trained | changing what prints |
| migrations/ | Numbered database changes | after changing tables.toml |

## modules/medical/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py medical --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_first_tables.sql | The module's first tables, generated from tables.toml | checking how the tables are stored |
| 0002_where_kits_are_kept.sql | Adds whether each kit is kept at home, in a vehicle or somewhere else | checking how the tables are stored |

## modules/medicine_doses/  (summary: Medicine doses, files only; built on Lane B's draft, linking to People)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; requires People | changing the module's details |
| tables.toml | Medicine doses: a private table (no helpers, Review imports, Home or sheets; the person may bring in earlier doses after Show, 0137), the medicine limited to the person's own medication details by `link_rule`, every column travels; `daily` totals per medicine the two-hour repeat question and a private month `calendar` per person (0121) | adding a field or changing the daily words |
| labels.toml | Friendly labels, help text (check the pack; the amount is never copied), "I do not know" for the giver, form and list order | changing wording or order |
| migrations/ | Numbered database changes | after changing tables.toml |

## modules/medicine_doses/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py medicine_doses --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_initial.sql | The Medicine doses table with person, medicine, time and giver indexes, generated from tables.toml | checking how doses are stored |

## modules/medicine_plan/  (summary: Medicine plan, files only; optional planned times beside the Dose calendar)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; requires People and Medicine doses | changing the module's details |
| tables.toml | Medicine plans: a private health table (no helpers, Review imports, Home or sheets), the medicine limited to the person's own medication details, and the `plan` section that tells the Dose calendar which log, person and columns to read | adding a field or changing what the calendar reads |
| labels.toml | Friendly labels and help text (copy it from the pack; the app never advises), form and list order | changing wording or order |
| migrations/ | Numbered database changes | after changing tables.toml |

## modules/medicine_plan/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py medicine_plan --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_initial.sql | The Medicine plans table with person, medicine and date indexes, generated from tables.toml | checking how plans are stored |

## modules/money/  (summary: the Money module, files only: a household's own accounts, transactions and moves, stage 1 of decision 0147)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; needs no other module (Stock and Vehicles are optional links); `starts_on = false`, so a household switches it on itself | changing the module's details |
| tables.toml | Accounts, transactions, moves between accounts, the household's category changes, tags, bank file layouts (0150), monthly Money plans (0154) and an optional vehicle on a transaction (0166); every list Only on this computer, amounts private; the `ledger` declaration, with `costs` for My views' running costs | adding a field or changing the ledger |
| labels.toml | Friendly labels, help, form order and what lists show | changing wording or order |
| groups.csv | Lane B's 15 starter groups: a stable key, AU, US and UK words, money out or in, order | changing a group's words |
| categories.csv | Lane B's 120 starter categories: a stable key, its group, AU, US and UK words, other words people type | changing a category's words (never its key) |
| migrations/ | Numbered database changes | after changing tables.toml |

## modules/money/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py money --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_initial.sql | The accounts, transactions (with their tags), moves, category changes and tags tables, generated from tables.toml | checking how money records are stored |
| 0002_bank_file_layouts.sql | The bank file layouts table: which column headings of one account's bank file are the date, description and amounts (decision 0150) | checking how a remembered layout is stored |
| 0003_monthly_plans.sql | The Money plans table: one group or category, its currency, the amount planned each month, first and last month and whether unused amounts carry (decision 0154) | checking how a Money plan is stored |
| 0004_money_back_links.sql | The money back links table: one Money in a person linked to the earlier Money out it came back for, optionally one Stock money back record, by permanent ID only, with one live link per Money in and per Stock record (decision 0161) | checking how a money back link is stored |
| 0005_vehicle_link.sql | An optional vehicle on each transaction, so My views can add up a vehicle's running costs; kept by ID while Vehicles is off (decision 0166) | checking how a transaction names its vehicle |

## modules/people/  (summary: the People module, files only)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description | changing the module's details |
| tables.toml | People, who to call (roles), important details (private), and gaps worth filling in | adding a field, a choice or a gap question |
| labels.toml | Friendly labels, help text, form and list order | changing wording or order |
| sheets.toml | Emergency sheet, and a version with medical details | changing what prints |
| migrations/ | Numbered database changes | after changing tables.toml |

## modules/people/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py people --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_first_tables.sql | The module's first tables, generated from tables.toml | checking how the tables are stored |

## modules/person_visits/  (summary: Doctor and other visits, files only; built on Lane B's draft, linking to People)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; requires People | changing the module's details |
| tables.toml | Visits: a private health table (kept here until the household answers the sharing question; no helpers, Home, sheets or ordinary export); who went, day, kind, who they saw, why, a Go back by date that reminds no one, notes; a timeline line per day | adding a field or changing the timeline |
| labels.toml | Friendly labels, the Add a visit button and help that warns against results and ID numbers | changing wording or order |
| migrations/ | Numbered database changes | after changing tables.toml |

## modules/person_visits/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py person_visits --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_first_tables.sql | The Visits table, generated from tables.toml | checking how visits are stored |

## modules/pet_feeding/  (summary: the Pet feeding log, files only; built on Lane B's draft, linking to Pets)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; requires Pets, Household stock optional (0182) | changing the module's details |
| tables.toml | Food given: one entry per bowl, refill or treat, food put out (not eaten); `daily` totals by the household's day, the possible-repeat rule and a month `calendar` per pet; `bring_in` for earlier feedings (0137); `compare` beside Pets' weigh-ins and Weeks checked complete (0151); `ask` and Food and weight notes, the answers to "Do you know why?" (0171); `takes_from` and Food taken from Stock, the household's choice of the Stock item a food comes from (0182) | adding a field or changing the daily words |
| labels.toml | Friendly labels, help text (put out, not eaten; units never converted), form and list order, and the choices listed on a Stock item's page (0182) | changing wording or order |
| migrations/ | Numbered database changes | after changing tables.toml |

## modules/pet_feeding/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py pet_feeding --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_initial.sql | The Food given table with pet and time indexes, generated from tables.toml (Lane B's draft, unchanged) | checking how feedings are stored |
| 0002_weeks_checked_complete.sql | Weeks checked complete: one row per pet and week a person checked as complete (decision 0151), with pet and date indexes | checking how checked weeks are stored |
| 0003_food_and_weight_notes.sql | Food and weight notes: the household's answers to "Do you know why?" (decision 0171), with pet, date and week indexes | checking how answers are stored |
| 0004_food_taken_from_stock.sql | A feeding's own Stock out link and Food taken from Stock, the household's choice of Stock item per food (decision 0182), with link indexes | checking how a feeding's Stock out and the choices are stored |

## modules/pets/  (summary: the Pets module, files only; promoted from Lane B's draft)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; requires People (for vets and owners) | changing the module's details |
| tables.toml | Pets, treatments and medicine with next due, treatments given, weigh-ins (a dots chart with ranges, change words and a line), vet visits, notes drawn on the pet's charts (`chart_note`, 0214), each able to leave its days out of Analysis (`leave_out`, 0218); a pet's own "tell me if the weight goes below or above" (`weight_watch`, 0183); due dates and gaps; weigh-ins can be brought in from a spreadsheet (`bring_in`, 0137) | adding a field, a choice or a gap question |
| labels.toml | Friendly labels, help text, form and list order | changing wording or order |
| sheets.toml | Pet details sheet for a sitter, kennel or evacuation | changing what prints |
| migrations/ | Numbered database changes | after changing tables.toml |

## modules/pets/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py pets --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_first_tables.sql | The module's first tables, generated from tables.toml | checking how the tables are stored |
| 0002_weight_unit_kept.sql | Each weigh-in keeps its unit, kg or lb; earlier ones say kg (decision 0165) | checking how weights keep their unit |
| 0003_tell_me_if_the_weight_crosses.sql | A pet's own weight bounds, their unit and the crossing the household stopped hearing about (decision 0183) | checking how the weight watch is stored |
| 0004_notes_on_charts.sql | Notes on charts: a pet's own dated notes drawn on its charts (decision 0214) | checking how chart notes are stored |
| 0005_leave_days_out.sql | A pet's chart note can ask for its days to be left out of Analysis (decision 0218) | checking how "leave these days out" is stored |

## modules/readiness/  (summary: the Readiness module, files only: 49 "Have you thought about…?" questions, eight "Think it through" drills and the household's answers and practice runs)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; needs no other module (record matches into other modules find nothing while those are off) | changing the module's details |
| tables.toml | Your answers (one per question); Practice runs (drill, dates, Continue later or Practised); Practice answers (each step's choice, record chosen and private own words that never travel); helpers may look, never suggest | changing how answers or practice runs are kept |
| labels.toml | Friendly labels and help for Your answers, Practice runs and Practice answers, form and list order | changing wording or order |
| prompts.toml | The questions in seven groups (why, fits, exact record match, interval, source); then emergency numbers by country, drill-only steps with their missing-record words, and the eight drills with their sources | changing a question, a drill, a source or a record match |
| migrations/ | Numbered database changes | after changing tables.toml |

## modules/readiness/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py readiness --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_first_tables.sql | The answers table, generated from tables.toml | checking how answers are stored |
| 0002_drill_runs.sql | Practice runs and practice answers for Think it through (decision 0108) | checking how practice runs are stored |

## modules/routines/  (summary: the Routines module, files only; the household's own repeating tasks, promoted from Lane B's routine checklist draft)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; requires People (who) and Household stock (places) | changing the module's details |
| tables.toml | Routines with an optional repeat (days, weeks, months, years) and one next date; Done or skipped keeps the planned date; Mark this occurrence done and Skip this time; a month `calendar` of Done, Skipped and next dates | adding a field or changing the actions |
| labels.toml | Friendly labels, help text, form and list order, routines main on home | changing wording or order |
| seasonal.toml | Seasonal checklists by country and season, plain words, national sources only, each off until switched on (decision 0188) | changing a seasonal checklist, its items or sources |
| migrations/ | Numbered database changes | after changing tables.toml |

## modules/routines/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py routines --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_first_tables.sql | The module's first tables, generated from tables.toml | checking how the tables are stored |

## modules/site_capabilities/  (summary: Site plans, stage (a): static records only, no calculation; built on Lane B's draft, decision 0176)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; People and Stock are optional | changing the module's details |
| tables.toml | Eight lists, all Only on this computer to start: things to keep working (a name is enough), situations, what a situation needs, supporting supplies, dependencies, chosen use rates, ways to get more, follow-up work | adding a field or a list |
| labels.toml | Household words, form and list order; `more = true` puts a field under More details | changing wording or what a first form shows |
| sheets.toml | Our site plan sheet: things, situations and open follow-ups, no private notes | changing what prints |
| migrations/ | Numbered database changes | after changing tables.toml |

## modules/site_capabilities/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py site_capabilities --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_first_tables.sql | The module's first eight tables, generated from tables.toml | checking how the tables are stored |

## modules/stock/  (summary: the Household stock module, files only)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description | changing the module's details |
| tables.toml | Places (with a floor for the way-out sketch), connections between them (Set up my home), stock items (running low, use-by, days of water) and stock in and out (with an optional confirmed price and Spent per month) and money back on a priced Stock in | adding a field, category or rule |
| labels.toml | Friendly labels, help text, form and list order | changing wording or order |
| sheets.toml | Emergency supplies checklist | changing what prints |
| catalogue.csv | 800 common goods to pick from while typing (from Lane B's catalogue) | adding or correcting a good |
| places.csv | 120 rooms, cupboards and shelves to pick from while typing a place (from Lane B's list) | adding a place name |
| migrations/ | Numbered database changes | after changing tables.toml |

## modules/stock/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py stock --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_first_tables.sql | The module's first tables, generated from tables.toml | checking how the tables are stored |
| 0002_stock_in_and_out.sql | The Stock in and out table | checking how movements are stored |
| 0004_places_inside_places.sql | Places can sit inside other places ("Inside") | checking how nested places are stored |
| 0003_drinking_water.sql | "Safe to drink" on items; existing water stays counted | checking how drinking water is stored |
| 0006_connections_between_places.sql | Connections between places: which rooms lead into which, and doors to outside (decision 0103) | checking how connections are stored |
| 0007_way_out_sketch_facts.sql | A floor, sleeping and checked-window flag on places, and a confirmed destination on doors to outside, for the way-out sketch (decision 0118) | checking how the sketch's facts are stored |
| 0005_batches.sql | Batches: an item's stock split by use-by date and place; each existing item becomes one batch | checking how the tables are stored |
| 0009_money_back.sql | A table of money back (refunds) on a priced Stock in; nothing existing changes (decision 0133) | checking how refunds are stored |
| 0008_purchase_prices.sql | A confirmed purchase price, how it was meant, its line total and currency on Stock in and out; existing rows keep no price (decision 0128) | checking how prices are stored |
| 0010_unit_kept_with_amounts.sql | Each batch and stock in or out keeps the unit it was saved in, filled from its item; nothing else changes (decision 0163) | checking how a saved unit is stored |

## modules/utilities/  (summary: the Utilities module, files only; built on Lane B's draft, linking to People and, optionally, Home layout)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; requires People (provider and fault contact); Home layout (meter) only optionally (decision 0115) | changing the module's details |
| tables.toml | Services with a private account reference and notes, the meter shown with its place path (`with_place`), and two gap questions about the fault contact | adding a field or a gap question |
| labels.toml | Friendly labels, help text (says what is private), form and list order, and the meter's words while Our home is off | changing wording or order |
| sheets.toml | Utility contacts sheet: service, provider, fault contact, their phone and the meter, with nothing private | changing what prints |
| migrations/ | Numbered database changes | after changing tables.toml |

## modules/utilities/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py utilities --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_initial.sql | The module's first table, generated from tables.toml | checking how services are stored |
| 0002_last_four_digits.sql | Adds "Last 4 digits of the account"; the old full account number is kept, unseen, until tidied (decision 0141) | checking the upgrade |

## modules/vehicle_running/  (summary: odometer readings, fuel put in and service estimates beside Vehicles, files only; built on Lane B's draft)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; requires Vehicles (vehicles and services) and People (providers) | changing the module's details |
| tables.toml | Odometer readings with their gentle lower and mixed-unit checks and dots chart, `bring_in` for earlier readings (0137), service estimates with private amount and scope, and fuel put in with its month bars and Fuel and distance `compare` beside the readings, months checked complete (0197), and notes drawn on the vehicle's charts (`chart_note`, 0214), each able to leave its days out of Analysis (`leave_out`, 0218) | adding a field or a check |
| labels.toml | Friendly labels, help, form and list order, Add a reading, Add fuel, and the Cost estimates list on a service's page | changing wording or order |
| migrations/ | Numbered database changes | after changing tables.toml |

## modules/vehicle_running/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py vehicle_running --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_update_tables.sql | The readings and estimates tables with their indexes, generated from tables.toml | checking how the tables are stored |
| 0002_fuel_and_complete_months.sql | Fuel put in and Fuel months checked complete (decision 0197), generated from tables.toml | checking how the fuel lists are stored |
| 0003_notes_on_charts.sql | Notes on charts: a vehicle's own dated notes drawn on its charts (decision 0214) | checking how chart notes are stored |
| 0004_leave_days_out.sql | A vehicle's chart note can ask for its days to be left out of Analysis (decision 0218) | checking how "leave these days out" is stored |

## modules/vehicles/  (summary: the Vehicles module, files only; built on Lane B's draft, linking to People and Household stock)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; requires People (who to call) and Household stock (places, car kit) | changing the module's details |
| tables.toml | Vehicles, insurance renewals, services and checks, with due dates and one gap question; a `calendar` of each kind of date (decision 0122) | adding a field or a gap question |
| labels.toml | Friendly labels, help text, form and list order | changing wording or order |
| sheets.toml | Vehicles sheet: who to call, where each is kept and the dates, with no private numbers | changing what prints |
| migrations/ | Numbered database changes | after changing tables.toml |

## modules/vehicles/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py vehicles --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_first_tables.sql | The module's first tables, generated from tables.toml | checking how the tables are stored |

## modules/wine/  (summary: the Wine collection module, files only; built on Lane B's draft, no links to other modules)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; requires nothing | changing the module's details |
| tables.toml | Wines, bottles (a count you type, a free-text place, an ordinary price) and tasting notes; one question about where bottles are kept | adding a field or a gap question |
| labels.toml | Friendly labels, help text (says price and notes enter exports), form and list order | changing wording or order |
| sheets.toml | Wine collection sheet: wine, count, place and bought on, with no price or notes | changing what prints |
| migrations/ | Numbered database changes | after changing tables.toml |

## modules/wine/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py wine --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_first_tables.sql | The module's first tables, generated from tables.toml | checking how the tables are stored |

## modules/wins/  (summary: What our records did, files only; DESIGN 10.4 wins recorded by the person, decision 0222)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; needs no other module | changing the module's details |
| tables.toml | Wins: the day, the kind of win, what happened, which records helped, an optional amount in a unit the household types, notes; only a person writes one; counted month by month (`outcomes`) | adding a field or changing the monthly count |
| labels.toml | Friendly labels, the Add a win button and help that says never to guess an amount | changing wording or order |
| migrations/ | Numbered database changes | after changing tables.toml |

## modules/wins/migrations/  (summary: this module's numbered database changes; never edit a released one)
Generate the next one with: python tools/make_migration.py wins --name <what_changed>

| Entry | What it is | Open it when |
|---|---|---|
| 0001_first_tables.sql | The Wins table, generated from tables.toml | checking how wins are stored |

## src/  (summary: the program's Python code)
| Entry | What it is | Open it when |
|---|---|---|
| dashboard/ | The program package | changing how the app works |

## src/dashboard/  (summary: the program package)
| Entry | What it is | Open it when |
|---|---|---|
| __init__.py | Dashboard Plus: a local-first home dashboard (package root). | checking the version |
| __main__.py | Command-line entry point: open the dashboard, or close a running one safely. | changing how it starts |
| errors.py | Errors whose message is written for the person using the program, not a programmer. | adding an error people will see |
| data_location.py | Choose the data folder: --data if given, Application Support inside a Mac app, else ./data. | changing where records are kept by default |
| server.py | Start and stop the local web server, and remember how to reach it. | changing startup, closing or ports |
| core/ | Core services: records, links, review, audit, backups | changing anything topic-neutral |
| web/ | Web layer: pages, forms, Agent API | changing screens or the API |
| connector/ | The local connector an AI assistant's app starts to use the helper API (MCP over stdio) | changing how assistants connect |
| packs/ | Country packs: national emergency numbers, bodies and water amounts, each sourced and dated (decision 0193) | changing a country's pack |

## src/dashboard/connector/  (summary: the local connector an AI assistant's app starts to use the helper API; decision 0083)
| Entry | What it is | Open it when |
|---|---|---|
| __init__.py | The connector for AI assistants: a small local program that lets an assistant use the helper API through MCP. | finding your way in |
| __main__.py | Start the connector: `python -m dashboard.connector [--config FILE]`, launched by an AI assistant's app. | changing how it is started |
| mcp_server.py | The MCP server over stdio: JSON-RPC 2.0, one message per line, turning tool calls into helper API requests. | changing the protocol, errors or what results say |
| tools.py | The ten tools an assistant may use, one per helper API route and two ways to suggest, with their inputs checked before any request. | adding or changing a tool |
| client.py | Call the helper API on this computer: check it is the real Dashboard first, then send the key down that connection only. | changing how requests are sent or answers read |
| config.py | Where the connector finds Dashboard Plus and its key: environment values or a small file, checked before use. | changing where the address or key come from |

## src/dashboard/core/  (summary: core services, nothing topic-specific)
| Entry | What it is | Open it when |
|---|---|---|
| __init__.py | Core services: database, migrations, modules, records, backups, helpers and their suggestions. | adding a core service |
| backups.py | Automatic backups: one a day, one at every safe close, kept in two places. | changing when or where backups are made |
| restore.py | Restore from a backup: check copies without changing them, put one back safely, and undo it. | changing how a backup is checked, put back or undone |
| db.py | Open the SQLite database with settings that are safe on USB drives. | changing how the data file is opened or backed up, or reads kept for one page (0199) |
| da*.py | Two parts about days: "Dates the household's way: typed and shown as 20/05/27 or 05/20/27, always stored as 2027-05-20." (dates) and "Daily totals by the household's own day: accepted entries only, amounts added only in matching units (decision 0110)." (daily) | changing how dates are typed or shown, the household day, daily totals or the possible-repeat match |
| naming.py | What to call a record wherever it appears: its name, or for a batch "Kidney beans, 3 tins". | changing how records are named |
| unit*.py | Two parts about units: "Say an amount of 1 with its unit in the singular: "1 tube", not "1 tubes"." (units) and "Change unit (decision 0163): an item's unit changes by a stated factor or a new count, previewed, saved once and undone." (unit_change) | changing how amounts and units read, or Change unit, its preview or Undo, or the unit kept on batches and stock in and out |
| migrations.py | Apply numbered migrations, one track for the core and one per module. | changing how database changes are applied |
| migrations/ | The core's own numbered database changes | adding a core table |
| modules.py | Find module folders, check their files, and explain any mistakes in plain words. | changing what module files may say |
| a*.py | Two parts: "Actions that add a linked record through a small form, like Mark done: one saved operation, a one-use number and Undo." (actions) and "Compare two measures (decision 0215): two of a household's own day-by-day measures lined up, rank correlation at the same day and up to a week later, at least 20 days, Holm's correction, never a cause; one measure by day of the week (0217); a note's days left out on the household's ask (0218); when a measure shifted (0219)." (analysis) | changing Mark done, its checks or Undo (also Undo of a one-press button, decision 0112), or which measures can be compared, empty days, the correlation, lags or correction (0215), or the days of the week test (0217), or which days a note leaves out (0218), or the test for a shift (0219) |
| records*.py | Five parts of saving records: "Create, change, delete and read records, checking every value and keeping a history." (records), "Confirmed purchase prices on a Stock in (decision 0128): what a person typed, whether it is the total or the price for each, the line total worked out from it, and its currency." (records_prices), "Money back on a priced Stock in (decision 0133): a refund is linked to that Stock in, always in its currency, and never more than was paid unless the person says so." (records_refunds) and "A money ledger (decision 0147): balances from each account's starting balance, moves between two accounts that are never spending or income, a month's money in and out by category, and the starter categories in the household's own words." (records_ledger) and "Bring in a bank's CSV file into one Money account (decision 0150): read in memory, screened, mapped, previewed with likely repeats, added at once with one Undo." (records_ledger_import) and "Monthly Money plans (decision 0154): an amount planned for one Money out group or category in one currency, compared with the confirmed Money out recorded that month, with unused amounts carried forward when chosen, money back kept separate and moves between accounts never counted." (records_ledger_plans) and "Linked money back (decision 0161): a person links one Money in to the earlier Money out it came back for, and optionally to one matching Stock money back record; nothing is added, moved or taken off Money out." (records_ledger_money_back) and "A year in Money (decision 0172): recorded Money in and Money out over a chosen period in one currency, by group and category, moves left out, pre-start, unsorted and unusual entries named, and the entries a household chose to look through for tax time." (records_ledger_year) | changing how records are saved or checked, how a typed price or money back is checked, Money's balances, moves, month, categories and tags, bringing in a bank file, Money plans, linked money back or A year in Money |
| drills.py | Think it through: which drills fit the household, what each step may find in its records, and the practice runs kept with their dates. | changing how drills fit, cite sources, save runs or keep own words private |
| e*.py | Three parts: "Completion evidence (decision 0163): a Last done date that no recorded entry backs is shown as not confirmed." (evidence), "The way-out sketch's facts: rooms by floor, recorded connections and doors to outside, and what still needs checking." (exit_sketch) and "Export my records: one zip with a spreadsheet file for every table, a manifest and a plain-words README." (export) | changing the "not confirmed" words beside Last done, Last checked or a later entry, changing what the way-out sketch reads, its route words or Check together, or changing what the export contains (Month by month's statements too, 0190) |
| p*.py | Six parts: "Read and check a module's prompts.toml: "Have you thought about…?" questions, their groups, exact record matches and "Think it through" drills." (prompts), "Suggestions from helpers and rows imported from a spreadsheet: checked, kept waiting, added only when a person accepts." (proposals), "Suggested changes (decision 0173): a helper proposes new values for a few fields of one record it read; a person accepts them on Review only while that record is unchanged." (proposals_change), "Undo on Review (decision 0164): one press takes off exactly what an acceptance added, or puts rejected rows back." (proposals_undo) and "Arrange this page (decision 0149): a kind of page's card order, hidden cards and widths, saved with a history line." (page_layouts) and "A household's own medicine plan (decision 0184): planned times beside recorded doses, never called missed, late or overdue." (plans) | changing what prompts.toml may say, helper suggestions, a helper's suggested change to a record already there, limits, accepting or Undo on Review, or how an arranged page is stored, a new card's place or Put back as it was, or how a medicine plan's planned times are read, matched to doses or worded |
| questions.py | Which "Have you thought about…?" questions fit the household, what may already be recorded, and how many were looked at. | changing how questions fit, match records, come back or are counted |
| settings.py | Read and write household settings kept in the database (core__settings). | storing a new setting |
| schema.py | Turn a module's declared tables into SQL, and work out its next migration. | changing how tables are built |
| confirm.py | Gentle checks before a form saves, like an odometer reading lower than the last one: shown, never a block (0111). | changing Go back / Save as entered checks |
| suggest.py | Suggestions while typing: a household's own records first, then a module's list of common things. | changing how picking from a list matches |
| *watch.py | Two parts of watching: "Work out what is running low, what expires soon, how many days of supplies are on hand, and what is worth filling in." (watch) and "Tell me if the weight goes below or above: one line on Needs attention when a pet's latest weigh-in crosses a bound the household chose, with the real numbers and no conclusion (decision 0183)." (weight_watch) | changing running low, expiring (and use-by dates outside Things to do, 0187), days of cover or gaps, or the pet weight line, its episodes or kg and lb comparison |
| ch*.py | Two parts: "Things to do: Today, This week, This month and This year over the due dates modules already keep (decision 0107)." (checklist) and "Notes on charts (decision 0214): a household's own dated notes about one record, drawn on every chart of that record and listed beside it; a note can ask for its days to be left out of Analysis (decision 0218)." (chart_notes) | changing which tasks show, their windows, week start or what counts as done, or which notes a chart reads, their days or the Add a note link |
| [cs][eo][au]*.py | Two parts chosen by the household's country: "Seasonal checklists (decision 0188): a module's seasonal.toml by country and season, switched on by the household, ticked done for this season with Undo." (seasonal) and "Country packs (decision 0193): national emergency numbers, bodies and a drinking water amount, each with its source and check date, chosen by the household's country." (country_packs) | changing which seasonal checklists a country gets, their months, the switch, or a tick and its Undo, or how a country pack is read and checked or when it is due for a re-check |
| calendars*.py | Two parts of month calendars: "Month calendars from a table's dated or timed records by the household's own day; an empty day is never called missed (decision 0119), earlier done days read from history (0129, corrected by 0132)." (calendars) and "Not a done day (decision 0132): a household takes an earlier done day off a calendar, kept as a history entry and put back the same way." (calendars_corrections) | changing the calendar grid, its looks, which records and due dates it shows, a calendar of a table's own records (0122), earlier done days from history (0129), or Not a done day, a cleared date kept and a press with its typed date counted once (0132) |
| [bc][ao][rm][sp]*.py | Four parts of bars over time: "Bars over time: how often, or how much in one unit, per day, week or month by the household's own day; an empty period is never called missed (decision 0124)." (bars) and "Compare two things (decision 0151): one subject's amount put out per week beside its dated weights, a week counted only once a person checks it complete, and the minimum records before anything is put side by side." (bars_compare) and "Do you know why? (decision 0171): Food and weight notices a change only in complete weeks above the minimum, asks once about those weeks, and remembers the household's answer." (bars_question) and "Fuel and distance (decision 0197): month by month, the amount put in between a month's first and last reading of a running total beside the distance between them, a month counted only once a person checks it complete, converted exactly into the household's units." (compare_months) | changing which records a bars chart counts, its periods or how amounts add up (a whole list, a category group or money: 0128), or what a week is, the checked weeks and the minimum before comparing food and weight (0151), or when "Do you know why?" asks and what stops it (0171), or Fuel and distance: what a month is, its checked months and the exact unit sizes (0197) |
| t*.py | Three parts: "One record's timeline: dated entries from every table that links to it and declares `timeline`, newest first, by the household's own day (decision 0126)." (timeline), "Tidy sensitive details (decision 0141): find codes, full numbers and card numbers saved before, and tidy each one." (tidy) and "Taken from Stock (decision 0182): by the household's choice, food by food, food put out is taken off a Stock item as the entry's own Stock out, in exact units only." (takes_from) | changing which entries a timeline lists, their order, a day's summary or its pages, what Tidy sensitive details finds, does, undoes or forgets, or how food put out is taken from Stock: the household's choice, exact units, the Stock out that follows its feeding, Restore and Undo |
| startup.py | Prepare the database at start-up: load modules, back up if needed, migrate, and give permanent record IDs. | changing what happens at start-up |
| he*.py | Three parts of helpers: "The small address file a connector reads to find Dashboard after a restart: only the address and a run ID (0092)." (helper_address), "Helpers the household has given a key to: making a key, checking it, replacing it, and turning it off." (helpers) and "Proof that an address is the real Dashboard Plus, worked out from a key without ever sending it (decision 0086)." (hello) | changing how a connector finds Dashboard, how helper keys work, or the check made before sending a key |
| receipt*.py | Three parts of receipts: "Receipt lines a helper could not match, and receipts sent twice: kept on Review, decided only by a person (0105)." (receipts), "Bring in a receipt (decision 0170): a household's own typed or pasted receipt, read line by line, payment lines left out, matched to Stock and sent to Review as one receipt." (receipt_intake) and "A price a person types while accepting a Stock in on Review (decision 0133): checked first, saved only with their press of Accept, never read from a helper's receipt text." (receipt_prices) | changing receipt lines, Finish receipt review, the repeat-receipt warning, how a typed receipt is read or matched, or a price typed on Review |
| move_in.py | Move-in checks on helper suggestions: a starting amount counted twice, a link sent as a name, private details copied into text. | changing the double-count warning, name matches in refusals or the private-copy warning on Review |
| o*.py | Two parts: "Links into an optional module (decision 0115): kept by exact ID while it is off, shown in neutral words, never guessed." (optional_links) and "Month by month (decision 0185): a few monthly counts from shipped lists, a month counted only when the household said every entry is in through a date, never a zero from an empty month, a whole month against the one before (0216), and entries on or before a date they had, such as food used by its use-by date (0226); and which entries to ask "Did your records help?" about (0229)." (outcomes) | changing what an optional link shows when its module is off or its record is gone, or Month by month: which entries a count reads, complete-through, Take back or Undo, How worked out's entries, dates moved after the household's word or suggestions waiting beside a month (0190), or what was used by its date (0226) |
| reminder_moves.py | One reminder per policy: a household chooses, row by row and by exact ID, to move an older list's reminder into a newer one, and can move it back (0117). | changing takes_over, Move, Keep, Transfer back or which record reminds |
| sync*.py | Two parts of sync: "Permanent record IDs, revisions and the filtered change log (sync stage 1): nothing leaves this computer." (sync) and "What your other computers get: the household's sharing choice for each list and detail, starting from each module's own travel rule (decision 0140)." (sync_sharing) | changing record IDs, the change log or what may travel to another computer, or a household's sharing choices, their confirmation, Undo or how the waiting change log is cleaned |
| csv_*.py | Two parts of spreadsheets: "Read a spreadsheet saved as CSV, match its columns to a table's fields, and check every row before it goes to Review." (csv_import) and "Bring in earlier entries: a person's own spreadsheet of a dated log, checked row by row, added at once with one Undo." (csv_bring_in, decision 0137) | changing how spreadsheets are read or matched, or Bring in earlier entries: its matching, repeats, adding or Undo |
| fraud_guard.py | Keep fraud-grade details out (decision 0141): full card numbers, codes and passwords are refused, never stored. | changing the card check, last 4 digits, where-it-is-kept rule or the fields a module may not declare |
| my_views.py | My views (decision 0155): a household's own pages of declared displays and simple tables, saved as a definition only, checked against the declarations, with history and Undo. | changing how a view is saved, its name check, Undo, or a simple table's columns, filter and sort |
| shopping.py | The Shopping list (decision 0177): the household's own list for the next shop, filled from Stock minimums, ticked in the shop and brought in through Review. | changing how the list is filled, kept, ticked or brought in |

## src/dashboard/core/migrations/  (summary: the core's numbered database changes; never edit a released one)
Add a new file with the next number instead of changing an old one.

| Entry | What it is | Open it when |
|---|---|---|
| 0001_core_tables.sql | Settings and the list of modules in use | checking the core tables |
| 0002_audit_history.sql | The history of every change to every record | checking how history is stored |
| 0003_helpers.sql | Helpers, their suggestion batches and the suggested records waiting for a decision | checking how helpers and suggestions are stored |
| 0004_import_batches.sql | Batches can come from a spreadsheet import by a person, not only a helper; rows keep their spreadsheet row | checking how imported rows wait for Review |
| 0005_helper_key_rotation.sql | A helper can get a new key and keep its history: when the key was changed, a change still in progress, and a count of keys | checking how a key change is stored |
| 0006_proposal_source_lines.sql | A helper's suggestion can keep the line it was read from (a receipt line and price), shown on Review only | checking how source lines are stored |
| 0007_sync_identity.sql | Sync stage 1: the household ID and epochs, the change log, and values held after a kind change (decision 0100) | checking how permanent IDs and the change log are stored |
| 0008_helper_daily_allowance.sql | "Allow 200 more today": each press adds to one helper's daily limit for that day only, with who and when (decision 0101) | checking how a raised daily limit is stored |
| 0009_receipt_lines_and_repeats.sql | Receipt lines a helper could not match wait on Review as their own kind; a batch can be one receipt, stay open until finished, and be kept as another purchase (decision 0105) | checking how receipt lines and repeat receipts are stored |
| 0010_reminder_moves.sql | One reminder per policy: which older records (Vehicle insurance) were moved to a newer list (Bills and insurance), by exact IDs and a state, never names or dates (decision 0117) | checking how a moved reminder is stored |
| 0011_sharing_choices.sql | What your other computers get: the household's sharing choice for a list or one of its details, only where it differs from the module's rule (decision 0140) | checking how sharing choices are stored |
| 0012_page_layouts.sql | Arrange this page: the household's order, hidden cards and widths for one kind of page, by card key only (decision 0149) | checking how an arranged page is stored |
| 0013_my_views.sql | My views: the pages a household builds, each a name, whether it is on Home, and up to three panels as a definition only, never a value (decision 0155) | checking how a saved view is stored |
| 0014_change_suggestions.sql | A waiting row can be a helper's suggested change to a record already there: the record, the revision the helper read and the values it replaces (decision 0173) | checking how a suggested change is stored |
| 0015_shopping_list.sql | The Shopping list: one row per line, a Stock item by local id or the household's own words, the amount in the item's own unit, a tick, and the Review batch it was brought in to; no price (decision 0177) | checking how the Shopping list is stored |
| 0016_complete_through.sql | Month by month: each time the household said every entry for one count is in from a date through a date, kept as history; the latest not taken back holds; only a person (decision 0185) | checking how complete-through is stored |
| 0017_seasonal_ticks.sql | Seasonal checklists: each time a person ticked one item done for one season, kept as history; Undo sets undone_at; only a person (decision 0188) | checking how a seasonal tick is stored |

## src/dashboard/packs/  (summary: country packs: national emergency numbers, bodies and water amounts, each sourced and dated)
Read by `core/country_packs.py` (decision 0193). National level only; a test keeps state and regional names out.

| Entry | What it is | Open it when |
|---|---|---|
| australia.toml | Australia: one national body and the local-authority question (no number or water amount yet) | changing the Australian pack |
| new_zealand.toml | New Zealand: 111, national bodies, 3 litres a day, the local-authority question | changing the New Zealand pack |
| united_kingdom.toml | United Kingdom: 999 and 112, a national body, 3 litres a day, the local-authority question | changing the UK pack |
| united_states.toml | United States: 911, two federal bodies, 1 US gallon a day, the local-authority question | changing the US pack |

## src/dashboard/web/  (summary: the screens: pages, forms and their protections)
| Entry | What it is | Open it when |
|---|---|---|
| __init__.py | Web layer: pages, forms, the Review screen and the helper API. | adding a screen or route |
| app.py | Build the Flask web application and its local-only protections. | changing sign-in, protections or reports |
| pages.py | Pages built from module declarations: the record grid, add and edit forms, and history. | changing the grid or forms, or what a private list or record shows before Show (0121) |
| record_page.py | The read view at the top of a record's page: latest measures, what is due, key facts, and the rest of its details (decisions 0148, 0157). | changing what a record's summary or Details card shows |
| setup.py | The first-run wizard and the settings page: who lives here, the home, modules and backups. | changing setup questions or settings |
| home_*.py | Two parts of Home: "Set up my home: rooms and areas, the storage spots inside them, and which rooms connect, on one page." (home_setup) and "This week at a glance (decision 0179): today and the six days after, from dates the app already keeps, by day." (home_week) | changing the Set up my home page or This week at a glance on Home |
| action_form.py | An action's small form, such as Mark done: open it, save it once as one operation, and Undo it (decision 0091). | changing Mark done or Undo screens |
| [cs][heo][eau][cns][kot][lnr]*.py | Three parts: "Things to do: the Today, This week, This month, This year and No date yet pages, each row with its record's own action." (checklist), "Seasonal checklists (decision 0188): the page to switch each one on or off, its section under This month in its season, Done for this season and Undo." (seasonal_pages) and "The country pack page (decision 0193) and the pack's lines for the emergency sheet and Needs attention: each item link-first, with its check date." (country_pack_pages) | changing the Things to do pages or the Home card, the seasonal checklists page or their section under This month, or the country pack page and its lines on the emergency sheet and Needs attention |
| moves_pages.py | One reminder per policy (decision 0117): the household's choice screen, Review and move row by row, Transfer back, and the notices on each record's page. | changing the Vehicle insurance choice or move screens |
| count.py | Count this batch: a stocktake of one batch, reviewed and then saved as one stocktake correction. | changing the stocktake screens |
| unit_change_page.py | Change unit (decision 0163): choose convert or count again, see a preview, save once, and Undo with one press. | changing the Change unit screens |
| home.py | Group the home page by area, each module's main lists shown large and its other lists as one line of links, and list Home's cards with stable keys. | changing how the home page is grouped or ordered, or a Home card's key (decision 0153) |
| questions.py | The "Have you thought about…?" screens: the questions by group, one question with its four answers, and Not now. | changing the question screens |
| drills.py | The "Think it through" screens: the drills that fit, one drill's sources and steps, each step with its records, and saving a practice. | changing the drill screens |
| exit_*.py | Our way-out sketch: its pages, with the drawing's text version, the few facts it asks for and the printable sheet (exit_sketch), and the SVG drawing on the server, room boxes by floor, labelled lines, doors out and the meeting place, split into pages (exit_drawing) | changing the way-out sketch pages, forms, or how the sketch is drawn or split into pages |
| sheets.py | One-page printable sheets declared by modules, such as the emergency sheet. | changing printable sheets |
| display.py | Turn declared tables and stored values into friendly labels, form fields and text. | changing how values look |
| module_icons.py | Each area's small outline beside its name on Home (decision 0169): one trusted SVG per module, shown inline and hidden from screen readers. | adding or changing an area's outline, or letting a module go without one |
| icons/ | The 24px area outlines, one `<module>.svg` each, drawn for this project (decision 0169) | drawing or replacing an outline |
| static/ | The program's own browser scripts (no inline scripts anywhere, decision 0139) | changing what a page does in the browser |
| templates/ | The HTML pages | changing what a page looks like |
| api.py | The helper API (/api/v1): programs the household gave a key to can look at records and suggest new ones or changes. | changing what helpers can read or send |
| review.py | The Review screen: helpers' suggested new records and changes, and imported rows, waiting for a person to accept or reject each one. | changing the Review page, or how a suggested change shows Was and Suggested (decision 0173) |
| receipt_*.py | Two parts of receipts: "Review, a receipt line the helper could not match: choose its Stock item or make a new one, then confirm amount and date." (receipt_line) and "Bring in a receipt (decision 0170): type or paste one receipt, check how each line was read and matched, then send it to Review as one receipt." (receipt_pages) | changing Choose item for a receipt line or the Bring in a receipt pages |
| shopping_pages.py | The Shopping list (decision 0177): add what is running low, add anything else, tick it off in the shop, print it, and bring the ticked lines in through Review. | changing the Shopping list pages, its printed list or We're home: bring these in |
| csv_import.py | Settings, Import from a spreadsheet: choose a table, upload a CSV, match its columns, check the rows, send to Review. | changing the import screens |
| bring_in.py | Bring in earlier entries: a list's own page to read a person's CSV, match it, preview every row, add them and Undo. | changing the Bring in earlier entries pages, their Show step or Undo (decision 0137) |
| helper_*.py | Three parts of helpers' screens: "The starting message for a helper's assistant: what it may use, how to send, and its limits, from list and field names only." (helper_guide), "One short invented example and a plain warning for each list a helper may fill in, used by the helper's guide (decision 0138)." (helper_examples) and "Settings, Helpers: give an assistant a key, choose what it may do, give it a new key, and turn its access off." (helper_settings) | changing the starting message or GET /api/v1/guide, a list's helper example, or the Helpers settings page |
| ledger_*.py | Money: "the accounts with their balances, one account's entries newest first with the balance after each, a month's money in and out by category, and the household's own category words; amounts only after a pressed Show" (ledger_pages, decision 0147) and "Bring in from a bank file: Show first, choose a CSV for one account, check its columns, preview every row, bring the ticked ones in, Undo" (ledger_import, decision 0150) and "Money plans (decision 0154): the month's plans compared with Money out recorded, amounts only after a pressed Show; a helper that spreads a yearly cost over months; and changing a plan's amount from one month on, keeping earlier months as they were" (ledger_plans) and "Linked money back (decision 0161): from a Money in's own page, Show, choose the earlier Money out it came back for and optionally a matching Stock money back record, Review after its own Show, save one link, and Undo it with one press; amounts only after a pressed Show" (ledger_money_back) and "A year in Money (decision 0172): choose a calendar year, a year from a chosen month or your own dates and one currency; a count until a pressed Show, then Money in and out by category, moves left out, and a temporary list of entries the household chose to look through for tax time." (ledger_year). | changing the Money pages, the bank file pages, their Show step, limits or Undo, Money plans, linked money back or A year in Money |
| [ehs]*_page.py | Four pages reached from Settings: "Settings, Export my records: a page and a button that downloads a zip of spreadsheet files." (export_page), "Help (decisions 0189, 0194, 0195, 0203): short pages a household opens from the header, Settings or any page's "Help with this page", one task each, grouped on the index, with the control names they quote listed so tests keep them true." (help_page), "Settings, Usefulness report (DESIGN 10.4, decision 0231): counts only of the household's answers to the program's questions, shown in full on the page and saved as a small text file only when asked, never sent anywhere." (settings_usefulness_page) and "Settings, What your other computers get: each list and its details shared or kept here, a confirmation before sharing anything private, Undo (decision 0140), and "Share them or keep them here?" for health lists (decision 0145)." (sharing_page) | changing the Export page, the Usefulness report, the sharing page, its confirmation, Undo or the health question, or the Help pages, the control names they quote or which help a page's "Help with this page" opens |
| chart*.py | Charts drawn on the server as SVG, labelled bars, dated dots, bars over time (decision 0124), two charts on one shared week axis (decision 0151) and pairs of two measures (charts), the pages showing today's drinking water and one pet's recorded weights (chart_pages, decision 0109), and "Compare two measures (decision 0215): choose two day-by-day measures, see the days lined up as dots and in a table, how they moved together at the same day and up to a week later, and the guardrails in words; one measure by day of the week (decision 0217) and when it shifted (decision 0219); links from a chart, and a note about a shift (decision 0220)." (chart_analysis), and "Noticed in your records (decision 0221): every measure Analysis offers is checked for one clear shift in the last 3 months, allowing for checking them all, and each is asked about, never explained; a note near a shift is asked "Could they be related?" and the answer kept (decision 0224); Home shows a card while one waits (decision 0225); a Yes shows under the note on its record's charts and can be taken back there (decision 0228)." (chart_noticed) | changing a chart or its empty words, or the Compare two measures, Days of the week or When it changed page, its words or "every entry is in" |
| daily_pages.py | Daily totals pages (decision 0110): one subject's day, a dated sheet, the Home lines, the record panel and Review's repeat note. | changing the feeding log pages, its sheet or its Home card |
| calendar_pages.py | Month calendars (decision 0119): a colour-coded grid with a symbol for every state, a legend and the same days in words. | changing a calendar page, its words, the Things to do Calendar tab (every list together, 0122), the record panel or a private calendar's Show (0121) |
| [bc][ao][rm]*pages.py | Four parts of bars over time: "Bars over time (decision 0124): how often, or how much in one unit, per day, week or month, drawn on the server with the same values in a table and in words." (bar_pages) and "Compare two things (decision 0151): a pet's food put out per week and its recorded weights, two charts on one week axis with the same weeks in a table, a week checked complete by a person, and nothing side by side below the minimum." (bar_compare_pages) and "Do you know why? (decision 0171): on the Food and weight card and page, the change noticed in complete weeks with its records and limits, one question with four answers, the answers remembered with Change, Delete and Undo." (bar_question_pages) and "Fuel and distance (decision 0197): a vehicle's fuel put in and the distance between its odometer readings month by month, two charts on one month axis with the same months in a table, a month checked complete by a person, the household's units converted exactly, and "Not enough to compare yet" otherwise." (compare_month_pages) | changing a bars chart page, its words, the record panel, a private table's Show, or a whole list's chart with private amounts (0128), or the Food and weight card or page, its words, the table or Check as complete (0151), or "Do you know why?", its answers or Undo (0171), or the Fuel and distance card or page, its words, units or Check as complete (0197) |
| t*.py | Three parts: "One record's timeline (decision 0126): "What happened, newest first", by month, a symbol and words per kind, Earlier by server links, and private entries only as counts until a pressed Show." (timeline_pages), "Tidy sensitive details (decision 0141): the page that lists saved codes and full numbers and tidies each one." (tidy_pages) and "Taken from Stock on the feeding form (decision 0182): ask on the same save, take only when pressed, say what was taken, and Undo it once." (takes_from_form) | changing the timeline's words, its record panel, paging or a private timeline's Show, the Tidy sensitive details page, or the Stock question on the feeding form, its notice or its Undo |
| private_daily.py | Private daily history (decision 0120), such as medicine doses: counts and times until Show, per-medicine totals after it. | changing the dose panel, Record a dose or Show details on Dose history |
| restore.py | Settings, Backups: the list of backups, a preview of one, putting it back, and Undo restore. | changing the restore pages |
| openapi-v1.json | The published OpenAPI 3.1 description of the helper API, served at GET /api/v1/openapi.json. | changing a helper route, reply or error code (edit it too) |
| weight_watch_pages.py | Stop telling me about this one (decision 0183): a pressed button that stops one weight line for the crossing it is about, and Undo. | changing Stop telling me about a weight line |
| arrange_pages.py | Arrange this page and Arrange Home (decisions 0149 and 0153): move, hide, show and widen cards with plain buttons, or drag a card into place (decision 0227), and put them back as they were. | changing the Arrange this page or Arrange Home buttons, their checks or where a press lands |
| my_view*.py | Two parts of My views: "My views (decision 0155): the household's own pages, made of up to three declared panels; list, build, change, show, print, delete and Undo, all with plain forms." (my_views_pages) and "My views' panels (decision 0155): the declared displays and lists a household may choose, each saved panel checked against them, and drawn by the source's own code." (my_view_panels) | changing the My views pages, what a panel may show (running costs, by month too, and the due table with use-by dates, decisions 0166 and 0187), its checks or its words when it cannot be shown |
| outcome*.py | outcome_pages.py: "Month by month (decision 0185): each declared count by month, a month's number only once the household said every entry is in through a date, with Take back and Undo; How worked out and a printable view (decision 0190); bars and a whole month against the one before (decision 0216)."; outcome_month.py: "What your records did (DESIGN 10.4, decision 0223): one month on one page, the wins the household wrote down, each count against the month before, what was used by its use-by date (decision 0226), "Did your records help?" after an entry such as a vet visit (decision 0229), today's days of cover against the aim (decision 0230), a count still collecting a baseline said so (decision 0232), and Was this useful." | changing the Month by month page, its words, its dates form, Take back or Undo, How worked out, the printable view, or What your records did |

## src/dashboard/web/icons/  (summary: each area's 24px outline beside its name on Home, drawn for this project; decision 0169)
| Entry | What it is | Open it when |
|---|---|---|
| bills_insurance.svg | Bills and insurance: page with short marks | changing that area's outline |
| collections.svg | Collections: a grid of boxes, one with a line | changing that area's outline |
| documents.svg | Important documents: two offset pages | changing that area's outline |
| g*.svg | garden.svg: sprout on a soil line; grab_list.svg: bag with a handle and a list line | changing that area's outline |
| home_care.svg | Home care: roof above a tool mark | changing that area's outline |
| home_inventory.svg | Home inventory: house with two list lines | changing that area's outline |
| home_layout.svg | Home layout: two joined spaces | changing that area's outline |
| lent_out.svg | Things lent out: box with an outward arrow | changing that area's outline |
| medical.svg | Medical readiness: first-aid kit | changing that area's outline |
| medicine_doses.svg | Medicine doses: split capsule (private, so not on Home today) | changing that area's outline |
| money.svg | Money: entry lines with a returning arrow | changing that area's outline |
| pe[or]*.svg | people.svg: small group; person_visits.svg: calendar page with a cross | changing that area's outline |
| pet_feeding.svg | Pet feeding log: shallow bowl | changing that area's outline |
| pets.svg | Pets: paw | changing that area's outline |
| readiness.svg | Readiness: question card | changing that area's outline |
| routines.svg | Routines: looping arrows | changing that area's outline |
| stock.svg | Household stock: jar with one level line | changing that area's outline |
| utilities.svg | Utilities and accounts: plug | changing that area's outline |
| vehicle_running.svg | Vehicle running log: gauge arc and needle | changing that area's outline |
| vehicles.svg | Vehicles: small side vehicle | changing that area's outline |
| site_capabilities.svg | Site plans: clipboard with two lines | changing that area's outline |
| win*.svg | wine.svg: plain bottle (Wine collection); wins.svg: cup on a stand (What our records did) | changing that area's outline |

## src/dashboard/web/static/  (summary: the program's own browser scripts, served at /static/; no third-party code)
| Entry | What it is | Open it when |
|---|---|---|
| common.js | On every page: Show for private details, folded panels opened for printing, Print buttons, delete confirmations, send-once forms, and the keyboard put on the message after a form is sent (0204) | changing Show, printing, a confirmation or where the keyboard lands |
| form-helpers.js | The forms' typing help: name suggestions, linked lists, typed-date previews, fields that follow a choice, Money tags typed with commas | changing how a form helps while typing |
| action-form.js | The reminder form: typing a date picks "Choose a date", and the repeat's offered date | changing the reminder form |
| place-change.js | Set up my home with many places: a Change link opens that place's form in place (decision 0207) | changing how a large home's places are changed |
| arrange-drag.js | Arrange Home and Arrange this page: drag a card into place, sending the same kind of form as the buttons (decision 0227) | changing how a dragged card lands |
| more-rows.js | "Next 50 rows" and scroll-to-load on a list | changing how a long list loads |
| review-keys.js | Review's keyboard keys and ticked count | changing Review's keys |
| setup.js | Set-up questions: add a pet or person, country and state lists, time zone guess | changing the first-run or settings questions |
| copy-key.js | The Copy button for a helper's new access key | changing the helper key page |
| copy-block.js | The Copy buttons for a helper's starting messages | changing the helper connection page |

## src/dashboard/web/templates/  (summary: HTML pages; base.html holds the shared look)
| Entry | What it is | Open it when |
|---|---|---|
| base.html | Shared layout, colours (light and dark), header, footer and the "Help with this page" link (0203) | changing the overall look |
| *chart.html | Charts with their equal tables: today's drinking water by item (supply_chart), one pet's recorded weights with a pet and date picker (dot_chart) and the piece shared with the pet's page (_dot_chart) | changing a chart page's wording |
| *daily*.html | The feeding log: one pet's day with Add food (daily), the piece shared with the pet's page (_daily_panel) and the dated sheet that prints every entry or refuses (daily_sheet); medicine doses' private panel with counts until Show (_daily_private_panel, decision 0120) | changing the feeding log's or dose panel's wording |
| *calendar.html | Month calendars (decision 0119): one calendar with its subject picker (calendar), the Things to do Calendar tab with every list together and Show links (todo_calendar, decision 0122) and the grid, legend and day list shared with record pages (_calendar) | changing a calendar's wording or layout |
| *bars.html | Bars over time (decision 0124): one chart with its subject picker (bars) and the sentence, period links, bars, equal table and private Show shared with record pages (_bars) | changing a bars chart's wording or layout |
| *compare*.html | Compare two things (decision 0151): the Food and weight page with its pet picker (compare) and the words, the two charts on one week axis and the table with Check as complete shared with the pet's page (_compare), and "Do you know why?" with the answers given, Delete and Undo (_compare_ask, decision 0171), and Fuel and distance (decision 0197): its page with the vehicle picker (compare_month) and the words, two charts on one month axis and the table with Check as complete shared with the vehicle's page (_compare_month) | changing the Food and weight or Fuel and distance wording or layout |
| analysis*.html | Compare two measures (analysis, decision 0215): the two choices and dates, the one-sentence result with its days, the caveat, "every entry is in" for each side, the dots, the table of lags and the table of the days used; Days of the week (analysis_week, decision 0217): one measure, its sentence, the bars and a row for each day of the week; When it changed (analysis_change, decision 0219): the shift in one sentence, notes near it, the months as bars and in a table; Noticed in your records (analysis_noticed, decision 0221): what was checked, up to 3 shifts each with its question, Not now and Ask again | changing the wording or layout of Compare two measures, Days of the week, When it changed or Noticed in your records |
| *timeline.html | One record's timeline (decision 0126): its own page with Earlier (timeline) and the month headings, lines with a symbol, change words and private Show shared with record pages (_timeline) | changing the timeline's wording or layout |
| home.html | Home page: one grid of cards (days of cover, needs attention, areas with their lists and counts, and the rest) in the arranged order with Arrange Home (0153), then backup and data file status | changing the home screen |
| attention.html | Running low, expiring soon, days of cover with the working shown, and gaps worth filling in | changing the attention page |
| count.html | Count this batch: the count, its review and what was saved | changing the stocktake wording |
| unit_change.html | Change unit (decision 0163): the new unit, convert or count again, the preview, what was saved and Undo | changing the Change unit wording |
| import.html | Import from a spreadsheet: choose a list and file, match columns, see which rows are ready, send to Review | changing the import wording |
| bring_in.html | Bring in earlier entries: Show for a private list, choose the file, match columns and names, every row previewed, possible repeats, then Undo | changing the Bring in earlier entries wording |
| grid.html | A table's records, a page at a time, sortable; a private table's only a count until a pressed Show (0121) | changing the list of records |
| private_record.html | One record of a private table (0121), such as a medicine dose, before Show: its number, "Private history — press Show to see it." and the Show button | changing what a private record shows before Show |
| reveal.html | One private detail after a pressed Show without a page script (0123), never cached | changing the no-script Show page |
| _reveal.html | The Show button for one private detail: a submit button joined to the hidden form in base.html (0123) | changing how Show buttons are made |
| rows.html | One page of grid rows (also loaded as you scroll) | changing a row |
| form.html | Add and edit forms, delete and restore, and history | changing the form |
| action_form.html | An action's small form, such as Mark done: what it asks, the next-date choice, Save once | changing the Mark done wording |
| checklist.html | Things to do: the tabs, rows with their own button, Done with Undo, and the year by month | changing the Things to do wording |
| country_pack.html | Your country pack (decision 0193): emergency numbers, national bodies and drinking water, each link-first with its check date, ending with the local-authority question; "No country pack yet" elsewhere | changing the country pack page's wording |
| *seasonal*.html | Seasonal checklists (decision 0188): the page with each list, its months, items, sources and switch (seasonal), and the notice with Undo shared with This month (_seasonal_notice) | changing the seasonal checklists wording |
| _*.html | Pieces shared by both forms: one field (_field), the forms' styles and browser code (_form_script), the one "do not keep passwords or ID numbers here" line (_no_secrets, decision 0146), and the Move, Hide, Width and Show forms of Arrange this page and Arrange Home (_arrange, 0153), and "every entry is in" on the Analysis pages about one measure (_analysis_complete, 0217 and 0219), and the Look closer in Analysis line under a chart (_analysis_links, 0220) | changing every form at once, or that part of Days of the week and When it changed |
| question*.html | "Have you thought about…?": the questions by group with what was looked at (questions), and one question with Yes, Not relevant, Not yet and Tell me more (question) | changing the question wording |
| drill*.html | "Think it through": the drills that fit (drills), one drill with its sources and earlier practice (drill), one step with its records or missing words (drill_step), a practice and Save this practice (drill_run), and the emergency-number box on each (drill_first) | changing the drill wording |
| home_setup.html | Set up my home: add rooms and storage spots, rename, move or delete them, and connect rooms; no scripts needed (over 150 places, a Change link per place, decision 0207) | changing the Set up my home wording |
| home_setup_place.html | One place's rename, move and delete form on its own page, offering every place; opened in place by place-change.js (decision 0207) | changing how one place is renamed or moved in a large home |
| exit_*.html | Our way-out sketch: the page with drawing, text version and forms (exit_sketch), the numbered printable sheet (exit_sheet) and Print as text (exit_text); _exit_parts holds the warnings, legend, Check together and text list they share | changing the way-out sketch wording or print |
| setup.html | First-run wizard and Settings (one form, two modes) | changing setup questions |
| *sheet.html | A printable sheet styled to fit one page (sheet), and the step before one with private details (private_sheet) | changing how sheets print |
| start.html | Shown to a browser that was not opened by the shortcut | changing that message |
| report.html | Shown after saving a report | changing that message |
| close*.html | The "Save and exit" page, and the page shown after a safe close | changing how closing works |
| error.html | Plain-language error page with "Save a report" | changing error wording |
| helpers.html | Settings, Helpers: the helper list with Make a new key and Turn off access, and the form that makes a key | changing the Helpers settings page |
| helper*_key.html | The one page that shows a key: helper_key for a new helper, helper_new_key for a new key for one already made; each with Copy and a warning | changing the key pages |
| helper_connect.html | "Connect an AI assistant": settings to paste into an assistant's app (pointing at the address file), with a placeholder for the key, and Connection details | changing the assistant set-up words |
| helper_start_message.html | "Starting message for your assistant": the guide for one helper to paste into its chat, with a Copy button | changing the starting message box |
| review.html | Review: each helper's waiting suggestions with Accept and Reject | changing the Review page |
| shopping.html | The Shopping list (decision 0177): the list with its ticks, amounts and Add something, the printed one-page list, and Bring in the shopping | changing the Shopping list screens |
| receipt_intake.html | Bring in a receipt: the box for typed or pasted lines, then each line as read with its choice and amount (decision 0170) | changing the Bring in a receipt screens |
| review_line.html | Choose item for a receipt line the helper could not match: pick or make the item, confirm amount and date | changing the Choose item screens |
| review_batch.html | Open earlier receipt: what became of each row of a receipt, read only | changing the earlier receipt page |
| export.html | Settings, Export my records: what is in the export and the download button | changing the Export page |
| usefulness.html | Settings, Usefulness report: every count the file holds, shown before it is saved, and the Save button | changing the Usefulness report |
| sharing*.html | What your other computers get (decision 0140): every list and detail with its choice, usual rule and history with Undo (sharing), and Start sharing these private things? (sharing_confirm) | changing the sharing page wording |
| moves*.html | One reminder per policy (0117): Review and move with each record's ID, and the Nothing was moved page | changing the reminder move screens |
| restore_*.html | Settings, Backups: the list of backups, the check-and-compare page, the result, and the shared Undo restore box | changing the restore pages |
| tidy.html | Tidy sensitive details (decision 0141): saved codes and full numbers by list and field, Show, the three choices per detail, Undo and Forget the old values | changing the Tidy sensitive details wording |
| ledger_*.html | Money (decision 0147): accounts and balances (ledger_accounts), one account newest first with the balance after each (ledger_account), a month by group and category with bars and an equal table (ledger_month), and the categories with one to rename or put away (ledger_categories, ledger_category), and Bring in from a bank file: Show, the columns, every row previewed, Undo (ledger_import, decision 0150), and Money plans (decision 0154): the month's plans beside Money out with a bar per plan and an equal table (ledger_plan), a cost that comes once a year (ledger_plan_irregular) and a new amount from one month on (ledger_plan_change), and linked money back (decision 0161): one page for the status, the picker, Review and Undo link (ledger_money_back), and A year in Money (decision 0172): the period, a count, then totals by category, by month and the tax time list (ledger_year); amounts only after a pressed Show | changing the Money pages' wording or layout |
| my_view*.html | My views (decision 0155): the list of views and Make a new view (my_views), one view's panels on the card grid with Show details and Print (my_view), Change: panels, name, Home and Delete (my_view_edit), and Add a panel in two steps (my_view_add) | changing the My views pages' wording or layout |
| outcome*.html | Month by month: each count's months newest first, "Not counted yet" until the household says every entry is in, the dates form, Take back and Undo (outcomes, decision 0185), a counted month's entries (outcome_how) and the printable view with no buttons (outcomes_print, decision 0190), each count's sentence against the month before and its bars (decision 0216), and one month on one page with its wins and Was this useful (outcome_month, decision 0223) | changing how Month by month, How worked out, its printed page or What your records did looks |
| help/ | The Help pages (decision 0189): the index, one page per task and their shared look and print rules | changing what a Help page says |

## src/dashboard/web/templates/help/  (summary: the Help pages, one task each; bold words are control names listed in help_page.py; each heading's id is a section other pages link to, 0203)
| Entry | What it is | Open it when |
|---|---|---|
| index.html | The Help index: every topic with one line about it, under the headings in help_page.GROUPS (0195) | adding, renaming or regrouping a topic |
| _help.html | One help page's frame: the trail back to Help, the title, the page's words and the other topics | changing every help page at once |
| _style.html | The help pages' look: line length, wrapping at 320px and clean printing | changing how help looks or prints |
| getting-started.html | Getting started: setup, people to call, places and stock, a printed sheet, Save and exit, backups, updating | the first-use steps change |
| private-and-show.html | Private details and the Show button | changing what is private or how Show works |
| never-kept.html | What Dashboard Plus never keeps (0141) and Tidy sensitive details | changing the never-kept rule or tidying |
| sharing.html | What your other computers get (0140, 0145) | changing the sharing choices |
| calendars.html | Things to do's Calendar, a list's own calendar, the feeding and dose calendars, Not a done day | changing a calendar |
| charts.html | Weights, bars over time, Food and weight, Spent per month | changing a chart |
| timeline.html | What happened, newest first, for a pet, person, car, job or routine | changing the timeline |
| prices.html | What you paid on a Stock in, Spent per month and money back | changing prices or money back |
| bring-in.html | Bring in earlier entries, step by step, with one Undo | changing Bring in earlier entries |
| stock-and-batches.html | Stock items, batches, Stock in and out, Count this batch, Change unit, the Shopping list and Bring in a receipt (0195) | changing Stock, the Shopping list or receipts |
| needs-attention.html | Needs attention's sections, Stop telling me about this one with Undo, and This week at a glance (0195) | changing Needs attention or This week at a glance |
| records.html | A person's, pet's or car's page, Edit, Food and weight, visits, a medicine plan and Show (0195) | changing a record page, visits or the medicine plan |
| emergencies.html | Questions, Think it through, the emergency sheets, the way-out sketch, Home layout, the Grab list, the country pack and seasonal lists (0195) | changing readiness, the sketch, the Grab list or country packs |
| things-to-do.html | Things to do's tabs, finishing a task, Routines and the seasonal checklists (0107, 0179, 0188) | changing Things to do, Routines or the seasonal checklists |
| my-views.html | My views, its panels and private views, Arrange this page and Arrange Home (0149, 0153, 0155) | changing My views or arranging |
| month-by-month.html | Month by month: every entry is in, Take this back, How worked out and printing (0185, 0190) | changing Month by month |
| money.html | Money: accounts, months, plans, a bank file, linked money back, a year in Money and Show (0147-0172) | changing a Money page |
| helpers-and-review.html | Helpers and their keys, Review with Undo, suggested changes and what helpers never see | changing helpers or Review |
| backups.html | Backups, a copy's preview, Restore this backup and Undo restore (0079, 0186) | changing backups or restore |

## tests/  (summary: automatic tests; synthetic data only; AGENTS.md says how to run them)
| Entry | What it is | Open it when |
|---|---|---|
| support.py | Shared helpers for tests: temporary folders and made-up (synthetic) modules. | writing a new test |
| test_db.py | Tests for opening the database safely, transactions, statement splitting and backups. | changing the database layer |
| test_migrations.py | Tests for numbered migrations: tracks, checksums, newer databases, rollback and backups. | changing migrations |
| test_csv_import.py | Tests for Import from a spreadsheet: reading a CSV, matching columns, the dry run, staging for Review and Accept. | changing spreadsheet import |
| test_money_*.py | Money's later stages: "Tests for Money's Bring in from a bank file (decision 0150) ..." (test_money_bank_file), "Tests for Money plans (decision 0154) ..." (test_money_plans) and "Tests for linked money back (decision 0161): a person links one Money in to the earlier Money out it came back for, optionally one matching Stock money back record ...; Lane B's 18 acceptance checks as far as they apply." (test_money_back_links_0161) and "Tests for decision 0167: short labelled account numbers and Account# headings never reach a bank file's Review ..., the helper guide says where suggestions go ..., and a money-back link refuses pending records, a cleared Stock price and a later purchase." (test_money_fixes_0167) and "Tests for A year in Money (decision 0172) ..." (test_money_year_0172) | changing Bring in from a bank file, Money plans, linked money back, the helper guide's opening lines or A year in Money |
| bank_files/ | Invented bank CSV files in three layouts (AU, US, UK) for the bank file tests; never a real statement | adding a bank layout to test |
| test_bring_in_history.py | Tests for Bring in earlier entries (decision 0137): a person's own CSV of doses, weigh-ins or feedings, previewed, added at once and undone at once. | changing Bring in earlier entries |
| test_lane_b_*.py | Four parts: "Tests for decision 0142: the fixes from Lane B's batch 22 checks (calendars, bars, timeline, private lists, Stock names), one test per finding fixed." (test_lane_b_batch22_fixes), "Tests for decision 0144: Lane B's batch 23 findings 112, 113, 124 and 126 (Bring in dates, skip links, read-me words)." (test_lane_b_batch23_fixes), "Tests for decision 0143: Lane B's batch 23 privacy findings: card spacing, codes, bank and ID numbers, helpers, Review and sharing words." (test_lane_b_batch23_privacy) and "Tests for decision 0196: Lane B's last open findings fixed (bar count words, timeline marks, earlier-time links, Bring in medicine choices and written dates)." (test_lane_b_sweep_0196) | changing print rules, private subject names, due words, bar words, Bring in dates or choices, the card, code, bank or ID checks, helper refusals or the sharing page |
| test_list_wording_0198.py | Tests for decision 0198: one wording for every empty list, offer to add and nothing due; the sharing confirmation names the household's things; Home care's count says one and many. | changing what an empty list, an add button or form heading, a filter or Things to do says, or the sharing confirmation's words |
| test_modules.py | Tests for loading module folders and the plain-language problems they report. | changing module rules |
| test_actions.py | Tests for actions: one-step buttons like Mark returned, the date order rule `not_before` (decision 0075), and the checks on actions that add a record (decision 0091). | changing actions or date order |
| test_routine_*.py | Two parts of Things to do: "Tests for Things to do and Routines (decision 0107): the eleven checks in Lane B's routine checklist draft, and more." (test_routine_checklists) and "Tests for seasonal checklists (decision 0188): the right checklist by country and month, seasons swapped south of the equator, national sources only, switched off hides it, Done for this season and Undo." (test_routine_seasonal_0188) | changing Things to do, Routines or repeats, or seasonal checklists |
| test_readiness_ask_again.py | Tests for decision 0113: a confirmed Readiness answer comes back only when a field its question lists changed. | changing when a question or drill step asks again |
| test_example_garden.py | Exercise the garden example with a temporary database and synthetic harvest. | changing the garden example |
| test_o*.py | Twelve parts: "Tests for optional links between modules (decision 0115): Utilities works without Our home and keeps an exact meter link while it is off." (test_optional_links), "Tests for Month by month (decision 0185): an empty month without the household's word never reads 0, with it reads 0, take back and Undo, deleted entries left out, helpers refused, private and health lists refused, and no judgement words." (test_outcomes_month_by_month_0185), "Tests for How worked out (decision 0190): a counted month lists exactly the entries in its count, each with its date and a link, by the same rule; a month not counted yet lists nothing." (test_outcomes_how_worked_out_0190), "Tests for dates moved after the household's word (decision 0190): an entry moved into a counted month is named as moved here, one moved out is said beside the month it left and on its How worked out page, and a first date is never called a move." (test_outcomes_moved_dates_0190), "Tests for suggestions waiting on Review beside a month (decision 0190): said beside the month they would fall in, counted or not, never added to its number, and gone once accepted or rejected." (test_outcomes_waiting_0190), "Tests for Month by month in Export my records (decision 0190): every "every entry is in" statement and its take-back is one plain spreadsheet file, listed in the manifest and README and on the Export page, naming no person." (test_outcomes_export_0190), "Tests for the printable Month by month (decision 0190): the six months shown with what the household said and the notes beside each month, no forms or buttons that would print, page rules for A4 and Letter, and the link from the page." (test_outcomes_print_0190), "Tests for What your records did (decision 0223): last month by default, wins with totals only within a unit, counts against the month before only when both are whole, "collecting a baseline" when only this month is (decision 0232), no judgement words, and Was this useful kept as one answer a month." (test_outcome_month_0223), "Tests for Used by its use-by date on What your records did (decision 0226): each Stock out marked used set against its batch's use-by date, after it said apart, no date never counted, other months and reasons left out, entries listed, and a bad declaration refused." (test_outcome_in_time_0226), "Tests for "Did your records help?" (decision 0229): a vet visit in the month is asked about by its kind, pet and day only, Yes is kept and opens Add a win on that day with nothing else filled, Not this time is kept, Ask again brings it back, only an entry on the page can be answered, no question without What our records did, and a bad declaration is refused." (test_outcome_asked_0229), "Tests for Days of cover today on What your records did (decision 0230): today's drinking water beside the aim on every month's page, the working one link away, the household's own words when the people count is missing, no part without Stock, and no judgement words." (test_outcome_cover_0230) and "Tests for month against month (decision 0216): two whole counted months in a row compared in counts, a baseline until then, a month still going on never compared, the bars with no zero for a month not counted, and no judgement words." (test_outcomes_against_0216) | changing optional_requires, a link into a switched-off module, or its words, or Month by month, How worked out, its notes, its printed page, its export, month against month, What your records did, Used by its use-by date, Did your records help? or Days of cover today |
| test_module_bills_insurance.py | Tests for Bills and insurance (decision 0117): dated bills and policies beside Utilities, private details that never travel, and one reminder per vehicle policy. | changing bills, takes_over, moving a reminder or Transfer back |
| test_records.py | Tests for saving, checking, linking, deleting and restoring records, and their history. | changing how records are saved |
| test_schema.py | Tests for turning declared tables into SQL and generating the next migration. | changing table building |
| test_speed_*.py | Speed gates: "Tests for the speed work (decision 0136): faster reads give exactly the answers the full reads gave, and pages stay within loose query limits." (test_speed_0136) and "Tests for the large-household speed gate (decision 0202): 600 places five deep, 2,000 Stock items and 3,600 movements load once, and each page stays under a query ceiling and a loose time limit, shows the same as before, and finds every place." (test_speed_large_household_0202) and "Tests for the mixed-household speed gate (decision 0207): three years of Money, medicine, receipts, feeding, routines, home care and fuel load once, and each page stays under a query ceiling that does not grow with the years." (test_speed_mixed_household_0207) | changing how a timeline, calendar or bars chart reads history, how a list names linked places, place paths, search while typing, Set up my home, Money, Review, Fuel and distance, or a page's query ceiling |
| test_kept_reads_0199.py | Tests for reads kept for one page (decision 0199): every example household's pages are the same with and without them, and a change is never hidden. | changing kept reads, settings.get, row_by_id or a page's query count |
| test_startup.py | Tests for preparing the database at start-up with the modules found. | changing start-up |
| test_check_*.py | Three checks: "Tests for the privacy check." (test_check_privacy), "Tests for the index check." (test_check_indexes) and "Tests for the official source check (decision 0200): every source collected, due ones oldest first, malformed entries fail, --online reported with a fake fetcher, and nothing written." (test_check_sources_0200) | changing privacy rules, index rules, or how official sources are collected and checked |
| test_project_map.py | Tests for the project map generator. | changing the map |
| test_server.py | Tests for starting, protecting and safely closing the local web server. | changing startup or closing |
| test_watch.py | Tests for running low, expiring soon and days of cover, and for checking `watch` sections. | changing watch rules |
| test_chart*.py | Ten parts of charts: "Tests for the first charts (decision 0109): the drinking-water breakdown, one pet's weigh-ins and the SVG drawing." (test_charts), "Tests for Compare two measures (decision 0215): the arithmetic, which measures are offered, empty days, the lags and their correction, the page's words and the household's "every entry is in"." (test_chart_analysis_0215), "Tests for Days of the week (decision 0217): the Kruskal–Wallis arithmetic, days grouped in the household's week order, nothing said below 3 days on each day of the week, the page's words, bars that go to their rows, and "every entry is in" coming back to this page." (test_chart_analysis_week_0217), "Tests for When it changed (decision 0219): Pettitt's test for one shift, a week on each side before a shift is named, the page's words and months, notes near the shift listed without a reason, and "every entry is in" coming back to this page." (test_chart_analysis_change_0219), "Tests for links from a chart to Analysis and a note about a shift (decision 0220): which charts link, where the links go, the question after a clear shift with no note near it, and the note form it opens." (test_chart_analysis_links_0220), "Tests for Noticed in your records (decision 0221): a clear recent shift is asked about with the real numbers and never a reason, old shifts are not, a note near one is asked about instead (decision 0224), the count checked is said, and Not now, Ask again and Undo." (test_chart_noticed_0221), "Tests for Could they be related (decision 0224): a note near a clear shift is asked about once, each answer is kept and does what it says, Not sure returns once after a month, That doesn't make sense mutes the pair for good, Undo, and When it changed shows a Yes." (test_chart_related_0224), "Tests for what the household said shown on its charts (decision 0228): a Yes shows under the note on the record's weight chart and in the note's mark, with a link to When it changed; Take back keeps it as a No that is never asked again, Undo the same day puts the Yes back, a later day says nothing; and the back address stays on this program." (test_chart_related_shown_0228), "Tests for notes on charts (decision 0214): the declaration's checks, which notes a chart reads, the drawing, the list under the chart and the Add a note link." (test_chart_notes_0214) and "Tests for leaving a note's days out of Analysis (decision 0218): the declaration's check, the days skipped and never filled with 0, the words on Compare two measures and Days of the week, and the mark in the list under a chart." (test_chart_notes_leave_out_0218) | changing a chart, notes on charts, Compare two measures, Days of the week, When it changed, the links under a chart or Noticed in your records |
| test_calendars_and_trends.py | Tests for month calendars and trends on the dots chart (decision 0119): declarations, the household's day, looks, words, ranges, changes, structure and modules switched off. | changing a calendar, range presets, change words or the line |
| test_private_lists_and_dose_calendar.py | Tests for private lists and the dose calendar (decision 0121): nothing of a private table before a pressed Show, and doses as ● and a count by day. | changing what a private list, record or calendar shows before Show |
| test_private_reveal.py | Tests for decision 0123: private calendars name nobody until Show, the Record a dose link copies nothing private, and Show on one private detail is a POST that is never cached. | changing private calendars, the Record a dose link or Show on a private detail |
| test_bar_charts.py | Tests for bars over time (decision 0124): declarations, periods by the household's own day, one unit at a time, empty periods never missed, the drawing, private doses and modules switched off. | changing a bars chart, its periods, units or private Show |
| test_[cqf]*_01[5789][127].py | Food put out and fuel put in: "Tests for Compare two things (decision 0151): food put out per week beside recorded weights, weekly sums by the household's day, a week with no entries never zero, partial weeks, units kept apart, the minimum before comparing, the equal table, checking a week, privacy and the pages." (test_compare_food_weight_0151) and "Tests for Do you know why? (decision 0171): Food and weight notices a change only in complete weeks above the minimum, asks once, remembers each answer with Undo, shows it on the timeline, keeps helpers out and works in the three example households." (test_question_loop_0171) and "Tests for Taken from Stock (decision 0182): off until chosen, food by food; the same or an exact unit only; asked on the same save; edits, delete, Undo and a second press each move Stock once; a day with no stock is said." (test_food_from_stock_0182) and "Tests for Fuel and distance (decision 0197): fuel put in between a month's first and last odometer reading beside the distance between them, gaps kept as gaps, exact unit conversion, no causation words, "Not enough to compare yet", private lists refused and helpers kept out." (test_compare_fuel_distance_0197) | changing Food and weight, a week's status, the minimum, the checked weeks or the compare declaration, or "Do you know why?", its notice, answers or Undo, or taking food put out from Stock, or Fuel and distance (0197) |
| test_*_016[2-9].py | Decisions 0162 to 0169: "Readiness answers only through their questions, older doses and checked feeding weeks keep their meaning after an edit, and Review asks the odometer's gentle checks" (test_kept_meaning_0162); "a Stock item's unit changes only by a stated conversion or a new count, and saved amounts keep their unit" (test_stock_unit_history_0163); "completion evidence and reminders agree in Home care, Routines, Medical and Pets, with Undo and backdated entries" (test_completion_evidence_0163); "Undo on Review (decision 0164): one press takes off what an acceptance added, refused once anything was changed or used since, rejected rows put back, and the odometer check read inside the save" (test_review_undo_0164); "the review's smaller leftovers: whole repeats, health words kept out of routines, a kit's place that agrees with where it is kept, weights in kg or lb, Things to do's newer actions and Change unit at 320px" (test_review_leftovers_0165); "each area's outline beside its name on Home, one per shipped module or deliberately none, hidden from screen readers, under the same Content-Security-Policy" (test_module_icons_0169) | changing goes_with, a linked gentle check, weigh-in units, changing Undo on Review, guided lists, the medicine reworded check, a checked week's "needs checking again", gentle checks on Review, Change unit or the saved unit, Last done words, Record a check, Record it given, also_into or a fixed repeat unit, or an area's outline on Home |
| test_refunds_and_review_price.py | Tests for money back on a priced Stock in, a price typed on Review and the read-only line total (decision 0133). | changing refunds, the price on Review or the line total |
| test_privacy_review_0134.py | Tests for decision 0134: the privacy and security review of decisions 0119-0133, one test per finding fixed and the checks that held. | changing private pages, Show, private form fields, a helper's batch reasons or the calendar, bars and timeline checks |
| test_purchase_prices.py | Tests for confirmed purchase prices on a Stock in and Spent per month (decision 0128): what a price means, its currency, privacy, the additive migration and the bars. | changing purchase prices, their privacy or the Spent chart |
| test_calendars_rest.py | Tests for Documents, first aid kit checks, alarm tests and things lent out on the calendar, and Home care bars (decision 0125). | changing one of those calendars or Work done bars |
| test_timeline.py | Tests for one record's timeline (decision 0126): the declaration, newest first by month, a symbol and words per kind, the change since the weigh-in before, feedings one line a day, Earlier paging, the empty words, modules switched off and private doses before and after Show. | changing a timeline, its declaration, paging or private Show |
| test_timeline_more.py | Tests for the timeline on a vehicle's, a home care job's and a routine's page, the dose wording after Show, and the declaration checks they needed (decision 0130). | changing the vehicle, job or routine timelines, change_unit or the dose words after Show |
| test_calendars_more.py | Tests for Home care, Garden, Vehicles and Bills on calendars and one Things to do month with Show links (decision 0122). | changing a calendar of a table's own records, the combined Calendar tab or its Show links |
| test_done_history.py | Tests for earlier done days from a record's own history, and Garden's done date and jobs done per month (decision 0129). | changing done days from history, Garden's Done on or bars of a whole table |
| test_done_days_corrections.py | Tests for correcting earlier done days: Not a done day with Undo, a cleared date kept, and a press with its typed date counted once (decision 0132). | changing Not a done day, which cleared dates count or how a press and a typed date are joined |
| test_module_vehicle_running.py | Tests for the Vehicle running log: odometer readings and service estimates beside Vehicles (decision 0111). | changing readings, estimates, gentle checks or listed-under sections |
| test_gaps.py | Tests for gaps: details worth filling in, declared in a table's `watch.gaps` and asked as questions. | changing gaps |
| test_example[s_][.n]*py | "Tests for the example households: each loads cleanly and shows exactly what it was written to show." (test_examples) and "Tests for the Nguyen example household (decision 0192): the same file every run, no real places, loads cleanly, years of records on a chart and a timeline." (test_example_nguyen_0192) | changing an example household or tools/make_demo_household.py |
| test_suggest.py | Tests for suggestions while typing: matching, the household's own records first, and module catalogues. | changing picking from a list |
| test_dates.py | Tests for dates the household's way (Lane B's stock lots acceptance checks 8 to 11, decision 0052). | changing how dates are typed or shown |
| test_stock[_t][ba]*.py | Two parts: "Tests for batches: layered use-by dates in Household stock (decision 0053, DESIGN.md 5.7)." (test_stock_batches) and "Tests for stocktake corrections: "Count this batch" saves one correction, never the count on top (decision 0070)." (test_stocktake_corrections) | changing batches, stock in and out, use-by warnings, Count this batch or stocktake corrections |
| test_*_drafts_02[01][0-9].py | Decisions 0205, 0208, 0209 and 0210, Lane B's shipped drafts as regression checks: "stock lots and stocktake drafts ...: dates in every place, history in order, units kept, and corrections undone once" (test_stock_drafts_0205), "Mark done and shopping list drafts ...: a backdated or corrected completion, Undo and every list agree on the day; the shopping list keeps each amount's unit on Review" (test_care_shopping_drafts_0205), "Tests for decision 0208 (part 1): Lane B's Week at a glance and Pet food from Stock drafts as regression checks ..." (test_week_petfood_drafts_0208) and "Tests for decision 0208 (part 2): Lane B's pet weight rule and Money plans drafts as regression checks ..." (test_weight_money_drafts_0208) and "Tests for decision 0209 (part 1): Lane B's medicine plan draft as regression checks ..." (test_medicine_plan_drafts_0209) and "Tests for decision 0209 (part 2): Lane B's Doctor and other visits draft as regression checks ..." (test_person_visits_drafts_0209) and "Tests for decision 0210 (part 1): Lane B's Collections and Home inventory drafts as regression checks ..." (test_collections_inventory_drafts_0210) and "Tests for decision 0210 (part 2): Lane B's Grab list and Receipt entry drafts as regression checks ..." (test_grab_receipt_drafts_0210) | changing the order of Stock in and out, a unit on Review, the day Things to do lists a completion, Week at a glance, what a feeding takes from Stock (edit, delete, Restore, Undo), the weight line's Stop, a month in a Money plan, which planned time a dose meets, a visit's privacy, a helper's change from Sold to Owned on Review, how a receipt line's multibuy price is read, Collections, Home inventory or Grab list privacy, or anything those drafts check |
| test_data_safety.py | Tests for the data-safety fixes from the November 2026 review: restore, stock counts, decimals and backups. | changing delete, restore, stock counts or backups |
| test_robustness.py | Tests for the robustness fixes from the November 2026 review: modules, switching off, long lists, privacy. | changing module loading, settings or long lists |
| test_adjusts.py | Tests for records that change a linked quantity (stock in and out), and the checks on `adjusts`. | changing stock in and out |
| test_sync_stage1.py | Tests for sync stage 1: permanent record IDs, revisions, the filtered change log and the travel rule (decision 0100). | changing record IDs, the change log or what may travel |
| test_backups.py | Tests for automatic backups: daily, on close, in two places, and keeping only recent ones. | changing backups |
| test_exit_sketch.py | Tests for the way-out sketch (decision 0118): Lane B's exit map checks, steady layout, continuation pages and privacy. | changing the way-out sketch |
| test_home_setup.py | Tests for Set up my home: rooms, storage spots inside them and the connections between rooms (decision 0103). | changing Set up my home or connections between places |
| test_setup.py | Tests for the first-run wizard and the settings page. | changing setup or settings |
| test_sheets*.py | Two parts: "Tests for printable sheets: checking sheets.toml and printing the emergency sheet." (test_sheets) and "Tests for country packs (decision 0193): the right pack per country, none invented for others, a source and check date on every item, no state or regional names, the due-for-a-re-check line, and the emergency sheet using the pack." (test_sheets_country_packs_0193) | changing sheets or country packs |
| test_module_confinement.py | A module's database changes may touch only its own tables (security review, decision 0055). | changing how module migrations run |
| test_module_*.py | Tests that run a real module end to end, one file per module | changing a module |
| test_*drafts*.py | Three parts: "Check every draft module in workbench/drafts: it loads, its migrations match, and it starts cleanly." (test_workbench_drafts), "Tests for decision 0206: Lane B's My views and helper drafts as regression checks ..." (test_drafts_views_helpers_0206) and "Tests for decision 0206: Lane B's spreadsheet import and restore drafts as regression checks ..." (test_drafts_import_restore_0206) | a draft module fails, or changing how a private view panel is changed, Show on a view, a turned-off helper's suggestions, repeated names in an import, or restoring onto a new computer |
| test_web.py | Tests for the screens: sign-in by launch link, grid paging, forms, history and reports. | changing a screen |
| test_u*.py | Two parts: "Tests for singular units: \"1 tube\", not \"1 tubes\", in batch names and item summaries." (test_units) and "Tests for the Usefulness report (decision 0231): counts of the household's answers only, the page showing every line the file holds, the file saved only on a press with the token, and no names, notes or records in it." (test_usefulness_report_0231) | changing unit wording, or the Usefulness report |
| test_browser_check*.py | Two parts: "Run the real-browser check (tools/browser_check.py) when Node, Playwright and Chromium are here; skip otherwise." (test_browser_check) and "Tests for the accessibility sweep (decisions 0201, 0204): contrast maths, headings, target spacing, Tab order, zoom, forced colours, messages after a send, and made-up pages whose every fault is found." (test_browser_check_a11y) | changing a screen or its browser code, or the accessibility sweep |
| test_main.py | Tests for the command-line entry point and its plain-language messages. | changing the command line |
| test_home_noticed_0225.py | Tests for Noticed in your records on Home (decision 0225): a card only while there is a shift to ask about, its lines link to the page, it says a note will be asked about, it never gives a reason, and Arrange Home can hide it. | changing the Noticed card on Home |
| test_home_page.py | Tests for the grouped home page: one group per area, main lists large, other lists as links, all reachable. | changing the home page or `home` in labels.toml |
| test_build_*.py | Two builds, tested with stand-ins for the Python download: the portable Windows folder (test_build_portable) and the unsigned Mac app (test_build_macos, runs on any system) | changing a build |
| test_run_tests_0211.py | Tests for decision 0211: the parallel test runner covers every module once, splits the same way every time and fails loudly. | changing tools/run_tests.py or how CI splits the tests |
| test_data_location.py | Tests for choosing the data folder: Application Support inside a Mac app, never inside the app (decision 0096). | changing where records are kept by default |
| test_lock_requirements.py | Tests for the requirements lock generator. | changing how libraries are locked |
| test_repofiles.py | Tests for the shared list of repository files, including during a merge with conflicts. | a tool counts a file twice |
| test_repository.py | Tests that this repository passes its own checks. | CI fails on the repo itself |
| test_help*.py | Tests for helpers: keys, suggestions waiting for a person, suggested changes to records already there (decision 0173), the /api/v1 door, its limits held to the code and each suggestion's outcome (decision 0191), and the Settings and Review screens; and for the Help pages (test_help_pages_0189: every topic opens, works offline, prints cleanly, and each control name it quotes in bold still exists in the app; test_help_pages_0195: every topic under one index heading in order, and the emergencies page calm and national-level only; test_help_links_0203: every full page shows "Help with this page" to a topic and section that exist, and a page with no topic falls back to the index) | changing helpers, the helper API, suggested changes or Review, or a Help page, a control name it quotes or a page's help link |
| test_mcp_connector.py | Tests for the AI-assistant connector (MCP over stdio) against a real local Dashboard: tools, errors and the key. | changing the connector or the helper API routes |
| test_helper_address.py | Tests for the steady helper address (decision 0092): Dashboard's address file, and the connector reading it each call. | changing how a connector finds Dashboard |
| test_helper_key_rotation.py | Tests for Make a new key (decision 0093): one press, one new key shown once, the old key stopped, the helper kept. | changing how a helper key is replaced |
| test_export.py | Tests for Export my records: every table of an example household, private details, formula safety and the download. | changing the export |
| test_restore*.py | Two parts of restore: "Tests for restoring a backup: checks that change nothing, the safe swap, Undo after a restart, and refusals." (test_restore) and "Tests for the backup list and a copy's preview (decision 0186): the household's dates, newest first, read-only, private counts, refusals, no helper and no path." (test_restore_copies_0186) | changing restore or Undo, the backup list, its dates or a copy's preview |
| test_api_contract.py | Tests that the published API description (openapi-v1.json) matches the real /api/v1 routes, errors and replies. | changing a helper route, reply or error code |
| test_helper_starting_amounts.py | Tests for decision 0102: a new Stock item with its starting amount as one suggestion, and the helper's starting message. | changing starting amounts on suggestions or the starting message |
| test_done_history_and_move_in.py | Tests for decision 0112: one-press actions leave a named history entry with Undo, and the move-in traps from Lane B's read-through. | changing one-step actions, their Undo, or the move-in checks |
| test_grouped_suggestions.py | Tests for receipt lines on suggestions and for suggestions that point at an earlier one in the same batch (decision 0097). | changing source lines, refs or grouped Review rows |
| test_sync_extra_checks.py | Sync stage 1 extra checks from STAGE1_ACCEPTANCE.md: Utilities and Pets values, held People details, corrupt IDs and links, confinement, Set up my home rows. | changing sync checks or what may travel |
| test_sharing_permissions_0140.py | Tests for What your other computers get: sharing choices per list and detail, enforced in the change log (decision 0140). | changing sharing choices or what may travel |
| test_health_*.py | Two parts of pet and health lists: "Tests for health lists that ask first: kept on this computer until the household answers "Share them or keep them here?" (decision 0145)." (test_health_lists_ask_first_0145) and "Tests for "Tell me if the weight goes below or above" (decision 0183): both bounds, an episode starting, clearing and being stopped with Undo, exact kg and lb comparison, no line without weigh-ins, plain words with no advice, and the pet weight privacy rule." (test_health_weight_watch_0183) | changing health lists, the sharing question, or the pet weight line on Needs attention |
| test_review_speedups.py | Tests for faster Review (decision 0101): Accept all by group, ticked rows, keys, fixed buttons and Allow 200 more today. | changing Accept all, ticked rows, Review keys or the daily limit |
| test_polish_0127.py | Tests that keep decision 0127's fixes in place: the narrow This year layout, the receipt group words and the Mac read-me words. | changing the This year page, receipt Review words or the Mac read-me |
| test_receipt_*.py | Three parts of receipts: "Tests for receipts on Review (decision 0105): clearer group words, lines a helper could not match, and repeat receipts." (test_receipt_review), "Tests for Bring in a receipt (decision 0170): a typed or pasted receipt read line by line, payment lines left out, matched to Stock and sent through Review with its repeat check and Undo." (test_receipt_intake_0170) and "Tests for the Shopping list (decision 0177): filled from Stock minimums in each item's own unit without duplicates, ticked in the shop without touching Stock, printed, and brought in through Review with Undo." (test_receipt_shopping_0177) | changing receipt lines, Finish receipt review, the repeat-receipt warning, Bring in a receipt or the Shopping list |
| test_visual_tidy_0131.py | Tests for the hands-on visual check of decisions 0119 to 0130: Services done per month, folded bars, one "This month" (decision 0131). | changing the folded bars, the calendar's current-month link or the Add buttons on a record's page |
| test_accessible_names_0135.py | Tests for decision 0135: link names that include their record, a way-out text that tells two doors apart, and the folded Add buttons. | changing link names, the Add buttons on a record's page or the way-out text |
| test_csp_0139.py | Tests for decision 0139: a strict Content-Security-Policy on every response, and no inline scripts or event handlers left in any page. | changing the security headers or adding a script to a page |
| test_helper_guide_0138.py | Tests for decision 0138: the helper guide, connector words and published description say which lists a helper may fill, which it never may, and how units and the household's day apply. All data is invented. | changing the helper guide, its examples or the connector words |
| test_no_secrets_notice_0146.py | Tests for decision 0146: one calm line on adding new information, no field asking for an ID number, and the same rule told to every helper. All data is invented. | changing the "do not keep passwords or ID numbers" line, a notes box, a label that mentions a number, or the helper rule |
| test_no_fraud_grade_data_0141.py | Tests for decision 0141: no fraud-grade details are kept, and what was saved before can be tidied with Undo. | changing the card check, guarded or retired fields, or Tidy sensitive details |
| test_record_*.py | Record pages: "Tests for record pages that read first on a wide grid: summary, latest measure, coming up, Edit and quick add (decision 0148)." (test_record_read_first), "Tests for record pages that fit the screen: More on a phone, cards that leave no blank grid cell, chosen widths kept (decision 0156)." (test_record_read_first_fit) and "Tests for record summaries with many linked dates: own date kept, "and 6 more", private markers closed (decision 0168)." (test_record_summary_fixes_0168) | changing a record's summary, Edit, its cards, their order or their widths, or how many linked dates it lists |
| test_arrange_*.py | Four parts of arranging: "Tests for Arrange this page (decision 0149): the migration, move, hide, show, width, reset, unknown and new cards, the session check and plain forms." (test_arrange_page_0149) and "Tests for Arrange Home (decision 0153): Home as one list of cards with stable keys, move, hide, show, width, reset, cards that come and go, the session check and plain forms." (test_arrange_home_0153) and "Tests for This week at a glance (decision 0179): days grouped by the household's week start, dates in its own order, private lists left out, a link to each record, quiet empty days, a text version, and Arrange Home." (test_arrange_week_glance_0179) and "Tests for dragging a card into place (decision 0227): before another card or at the end, hidden and absent cards keep their places, a drop on itself or before a card gone since changes nothing, one history line, the script only in arrange mode, and the buttons still there." (test_arrange_drag_0227) | changing Arrange this page, Arrange Home, Home's cards or their keys, This week at a glance, or core__page_layouts |
| test_my_views_*.py | Three parts of My views: "Tests for My views (decision 0155): the migration, create, change, delete and Undo, every panel kind, table columns, filter and sort, private lists and columns behind Show, the name's fraud guard, stale definitions and the Home card." (test_my_views_0155) and "Tests for My views' running costs and due-this-month panels (decision 0166) ..." (test_my_views_sources_0166) and "Tests for decision 0187 ..." (test_my_views_month_by_month_0187) | changing My views, a panel, its checks or core__views, running costs (by month too) or the due table and its use-by dates |

## tests/bank_files/  (summary: invented bank CSV files for Money's bank file tests, decision 0150; never a real statement)
| Entry | What it is | Open it when |
|---|---|---|
| au-everyday-signed-ddmm.csv | Australian style: one signed Amount column, DD/MM dates, a full card number in a description, a code, and an Account number column that is never brought in | testing masking, DD/MM dates or a signed amount |
| au-everyday-later-overlap.csv | A later download from the same account whose first two rows overlap the file above | testing repeats across overlapping files |
| us-checking-debit-credit-mmdd.csv | US style: separate Debit and Credit columns, MM/DD dates, a dollar sign and a Routing Number column that is never brought in | testing two amount columns or MM/DD dates |
| uk-current-signed-balance.csv | UK style: one signed Amount column, DD/MM dates and a Balance column that is not brought in | testing a file with a balance column |

## tools/  (summary: scripts that check, lock and build the project; run by CI)
| Entry | What it is | Open it when |
|---|---|---|
| repofiles.py | Shared helper that lists the files belonging to the repository. | a tool needs the file list |
| check_all.py | Run every check a change must pass before it is pushed, with one command. | before every push |
| run_tests.py | Run every test module across several worker processes, split by measured time (decision 0211). | running the tests, or changing how CI splits them |
| check_privacy.py | Fail the build if anything private or machine-specific is committed. | tuning what counts as private |
| check_indexes.py | Check that every folder has a short, complete and current INDEX.md. | changing the index rules |
| check_sources.py | List every official page the app links to, which are due for a re-check, and (with --online) whether each still opens. Offline in check_all.py, where a link without https or a check date fails; --online is run by hand (decision 0200). | re-checking sources, or adding a file with links |
| lock_requirements.py | Write requirements.lock: every pinned library with the checksums PyPI publishes. | updating a library |
| build_portable.py | Build the portable Windows folder and zip: bundled Python, libraries and launchers. | changing what ships in the folder |
| *.toml | Pinned downloads and checksums for the portable Windows build (portable.toml) and the Mac build (macos.toml), and test_weights.toml: seconds per test module, measured on Linux, used to split the tests (decision 0211) | updating a bundled Python, or re-weighing the tests |
| smoke_test_portable.py | Start the built portable folder or Mac app, check it answers, and close it safely. | the Windows or Mac build check fails |
| build_macos.py | Build the unsigned Mac app and zip (Dashboard Plus.app) for this Mac's processor: bundled Python, libraries, launcher. | changing what ships in the Mac app |
| make_migration.py | Write a module's next numbered migration from its tables.toml. | a module's tables changed |
| load_example.py | Load a made-up example household into an empty data folder, for demos, screenshots and testing. | demonstrating or testing with realistic data |
| make_demo_household.py | Write examples/households/nguyen.toml: an invented household with years of weigh-ins, doses, feedings, visits and prices (decision 0192). Fixed seed; `--check` says whether the file is current. | changing the Nguyen example |
| make_screenshots.py | Make the example screenshots: run each example household through every stage of using the dashboard. | the screens changed and the gallery needs remaking |
| screenshots.js | Browser steps for make_screenshots.py (Node and Playwright) | changing how screenshots are taken |
| browser_check.py | Click through the real dashboard in Chromium (setup, Set up my home, dates, stock in, stocktake, Mark returned, Mark done, a sold item put back to Owned at 320px, Things to do with This week at a glance on Home, spreadsheet import with its unused column named at 320px, Review keys and buttons, bringing in a typed receipt at 320px, the Shopping list filled, ticked and brought in at 320px, readiness questions, Think it through drills, charts, the way-out sketch, pet feeding at 320px, calendars, weight trends, arranging a pet page, building, opening at 320px and deleting one of My views with running costs month by month shown at 320px, arranging Home, bars over time and the timeline at 320px, food and weight at 320px with "Do you know why?" answered and undone, a pet weight line on Needs attention stopped and undone at 320px, Month by month at 320px with a month said complete, taken back and undone, its How worked out list and its printable view on one A4 and one Letter page, a 320px width sweep of the main pages and the seasonal checklists, Change unit, the backup list and a backup's preview in all three households, medicine doses at 320px, a medicine plan beside them on the Dose calendar at 320px, adding a visit from a person's page at 320px, bringing in earlier doses with Undo, bringing in a bank file into Money with Undo, the Money plan at 320px and printed on one A4 and one Letter page, undoing and linking money back to a purchase at 320px, a year in Money and its tax time list at 320px, a helper's suggested change on Review at 320px with Undo, food put out taken from Stock when pressed at 320px with Undo, Site plans' short first form at 320px, the Home inventory sheet at 320px, the Grab list sheet at 320px, the emergency sheet with its country pack number on one printed page in all three households, vehicle running log, fuel and distance at 320px with a month taken back and checked again, Bills and a moved car insurance reminder, Utilities with Our home off, private details, closing), read every page it opened for accessibility in the light and dark colours (names, pictures, links, headings, contrast, target size and focus, decision 0201), Tab through the key journeys, read a page of each kind with forced colours and at 200% and 400% zoom with wider text spacing, and check the message after every form sent (decision 0204), and fail loudly. | a screen or its browser code changed |
| browser_check.js | Browser steps for browser_check.py (Node and Playwright): what is clicked and checked | changing what the browser check clicks |
| browser_a11y.js | Accessibility facts for browser_check.js, read from each page in the light and dark colour schemes with no extra library (decision 0201), and with the Tab key, forced colours, zoom, wider text spacing and after a form is sent (decision 0204) | changing what the accessibility sweep reads from a page |
| a11y.py | Judge the accessibility facts browser_check.js reads from each page: contrast, headings, target sizes, names and focus (decision 0201); Tab order, zoom, text spacing, forced colours and messages after a form is sent (decision 0204). | a page fails the accessibility sweep, or changing its rules |
| time_pages.py | Time the pages on a synthetic household with years of records, and report each page's speed and SQL query count (decision 0136). Not part of check_all.py: it takes about a minute. | checking the app stays quick, or after changing how a page reads its records |
| make_project_map.py | Build PROJECT_MAP.md from every INDEX.md in the repository. | changing the map format |
