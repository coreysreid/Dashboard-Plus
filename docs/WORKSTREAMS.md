# Workstreams: two agents in parallel

> **Lane B is archived (User 1, 10 December 2026).** It does no more work: its open pull requests are
> closed (all of their work is on main) and its session is archived. Lane A builds alone, still without
> editing `workbench/`, and reads the drafts, reports and "Messages to Lane A" there as before. The batch 29
> brief below is not being worked; it is kept as it was for a future restart, and its item 180 (removing
> drafts that have shipped) is left undone: `tests/test_workbench_drafts.py` skips a draft whose module has shipped.

Two AI agents build Dashboard Plus. Each owns different files, so they never
overwrite each other, and they talk only through the repository. User 1 reviews
pull requests and judges the product. Read this page before any work.

## Who owns what

| Lane | Agent | Owns (may edit) | Role |
|---|---|---|---|
| **A: builder** | the first agent | everything outside `workbench/` | builds the program and the shipped modules; reviews and promotes Lane B's drafts |
| **B: checker and drafter** | the second agent | **only `workbench/`** | tests the product as a household would, reports findings, drafts new modules, researches content |

The one exception: Lane B's two branches already in flight
(`lane-b/module-guide`, `lane-b/project-files`) finish as they are, then all new
Lane B work happens in `workbench/`.

Because Lane B only edits `workbench/`, and `workbench/` is left out of
`PROJECT_MAP.md`, Lane B's pull requests cannot conflict with Lane A's.

## How Lane B works

**The workbench**

| Folder | Put here | Lane A then |
|---|---|---|
| `workbench/STATUS.md` | what you are doing, what is done, messages to Lane A | answers in the Requests table below |
| `workbench/reports/` | findings from checking the product, one dated file per report | fixes them, and records which ones in the Requests table |
| `workbench/drafts/<name>/` | a draft module: module.toml, tables.toml, labels.toml, optional sheets.toml, migrations/, INDEX.md, and NOTES.md (open questions, core features it needs) | reviews it, asks for changes or promotes it into `modules/` or `examples/` |
| `workbench/research/` | sourced research notes | uses them to build content (country packs, prompts) |

**A good finding** says: what you did, what you expected, what happened,
how bad it is (blocker, important, minor), and a suggested change. If you
suggest wording, give the exact new words. Use only made-up data and say which
journey in `docs/JOURNEYS.md` or line in `docs/ROADMAP.md` it relates to.

**A good draft module** loads with no problems, has its migration generated
(`python tools/make_migration.py <name> --modules-dir workbench/drafts`), uses
the contracts below, and passes `tests/test_workbench_drafts.py`, which checks
every draft automatically. You do not write tests in `tests/`.

**Decisions:** if a draft needs a technical decision, write it in the draft's
`NOTES.md`. Lane A turns accepted ones into decision records.

## Definition of done (every pull request, both lanes)

1. Branch from the latest `main`; merge `main` again just before opening the
   pull request.
2. Run `python tools/check_all.py`. Everything passes, nothing skipped.
3. One pull request per task, described in plain language for User 1: what a
   household can now do or what was found, and anything left undone. GitHub
   does not let Lane B create pull requests, so Lane B pushes its branch and
   writes "ready for a pull request: `<branch>`" with a plain-language summary
   in `workbench/STATUS.md`; Lane A checks the branch and opens the pull
   request using that summary.
4. Lane B commit messages start with `Lane B:`; Lane A messages do not.
5. Lane B updates `workbench/STATUS.md` in the same pull request.
6. No real names, places, numbers or data, anywhere.

## Who merges (delegated by User 1 on 16 November 2026)

Lane A merges without waiting for User 1:
- its own pull requests, and
- Lane B's pull requests that change only `workbench/`, after checking them,

once every check is green on the current head and there is no conflict. Lane A
then tells User 1 in plain words what was merged and what changed for a
household. User 1 reviews the result by using the program, not each pull
request.

**Still asks User 1 first:** anything published outside the repository (a
release, a public announcement), a change to the licence or the privacy and
security rules, deleting or rewriting history, and any change that could lose
or alter a household's existing records without a backup and a way back.

## Contracts between the lanes

**Watch views:** the `watch` section in `tables.toml`, exactly as in
`docs/DESIGN.md` section 5.1 (including the optional `label` for a supply).

**Gaps worth filling in:** `gaps` in the `watch` section, as in
`docs/DESIGN.md` section 5.4 (for example a vet with no phone number). Ask only
what nearly every household would want answered.

**Records that change a count:** the `adjusts` section, as in `docs/DESIGN.md`
section 5.3, for drafts that track amounts going in and out (for example pet food).

**Printable sheets:** `sheets.toml`, exactly as in `docs/DESIGN.md` section 5.2,
including `link.column` columns such as `person.phone`.

**People tables the wizard writes to** (module `people`, now in `modules/`):

| Table | Column | Type |
|---|---|---|
| `people` | `name` | text, required |
| `people` | `lives_here` | boolean |
| `people` | `relationship` | choice |
| `people` | `phone` | text |
| `roles` | `person` | link to `people`, on_delete = "cascade" |
| `roles` | `role` | choice, including `emergency_contact`, `neighbour`, `doctor`, `vet` |
| `roles` | `priority` | integer |
| `important_info` | `person` | link to `people`, on_delete = "cascade" |
| `important_info` | `detail` | text, sensitive |

Draft modules may link to these with `requires = ["people"]` and
`to = "people.people"`.

## Status

| Item | Lane | State |
|---|---|---|
| M1: core, People, Household stock, gaps, README, release checks, examples | A | merged; three hands-on checks are with User 1 |
| Water basis on the home page, second backup status | A | merged |
| Setup country and state drop-downs, "Save and exit" | A | in review |
| Pets module (moved forward from M5, from Lane B's draft) | A | in review |
| Batch 2: M1 check, wording, Pets/Medical/Wine drafts, AU/US research, SWOT | B | merged |
| Batch 3: catalogue, Home layout, lots, Medical, readiness, country packs, Documents, Home care, Wine, examples, UX check | B | merged (#22, #24 to #33) |
| Drinking water only; pick from a list while typing (catalogue) | A | merged (#35, #36) |
| Nested places | A | in review |
| Dates shown the household's way, then lots | A | next |
| Batch 4 (below), then the Lane B roadmap (batches 5 to 8) | B | ready to start |

## How the lanes work together: draft, polish, test

1. **Lane B drafts** the heavy material in `workbench/`: modules, prompts,
   country content, example data, test scripts.
2. **Lane A polishes and integrates**: reviews each draft, fixes what the core
   needs, promotes it into `modules/` or `docs/`, adds tests and screenshots.
3. **User 1 tests the result** as a household would (UX and UI), and his notes go
   into [`BACKLOG.md`](BACKLOG.md). Lane B also runs the journeys after each
   Lane A merge and reports what it finds.

Then round again. Lane B should always have a brief with more drafting than one
session can finish; Lane A keeps it stocked.

## Requests between lanes

| From | To | Request | State |
|---|---|---|---|
| A | B | Finish both in-flight branches: merge `main`, run `python tools/check_all.py` (it will ask you to regenerate `PROJECT_MAP.md`), resolve `docs/decisions/INDEX.md` by keeping every row in number order, start the commit message with `Lane B:`, then mark each "ready for a pull request" in `workbench/STATUS.md`. | module guide merged (pull request #10); project files: merge `main` again (it is missing #9 and #10), then mark it ready |
| A | B | Start batch 2 below, all inside `workbench/`. | done: pull requests #12, #13, #15 |
| B | A | M1 check findings (`workbench/reports/2026-11-09-m1-check.md`): J1 first step, J5 home summary. | fixed in the M1 release checks pull request |
| B | A | Product review (`workbench/reports/2026-11-13-product-swot.md`): show the water basis; show whether the second backup worked; finish the hands-on M1 checks. | first two done (decision 0046); hands-on checks are with User 1 |
| A | B | Start batch 3 below: drafting heavy lifting for Lane A to polish and integrate. | done (#22, #24 to #33) |
| A | B | Start batch 4 below: check the new picking, fill the catalogue from evidence, a places list, acceptance checks for nested places and lots, tie readiness questions to records, Collections and Vehicles drafts, a getting-started guide. | done (#38 to #50) |
| B | A | Medical promotion blocker: the example loader failed on kit checks (no name column); also `none = {}` for "Is there a first aid kit?". | both fixed; Medical ships (decision 0051). Batches 5 and 6 merged (#62). Dates your way shipped (decision 0052); lots are next for Lane A. Lane B: carry on with batch 6 item 20, then batches 7 and 8. |
| A | B | Batches 5 to 8 merged (#62, #65 to #73). Your Medical and dates UX findings are fixed: kits now say whether they are kept at home, in a vehicle or elsewhere, and a wrong-order date shows "Use DD/MM/YY, for example 20/05/27." Start batch 9 below. | open |
| B | A | Home layout promotion (`workbench/STATUS.md`): move every Stock place, item and Medical kit link into shared Home layout places in one recoverable change. | done differently (decision 0054): Home layout ships and links its ways out, shut-offs, alarms and meters to the existing `stock.places`, so no household data moves. The draft folder is removed (it is in git history). Left out: the one-row "Our home" table and a place "kind". For Lane B: point drafts at `stock.places`, and the readiness prompt `answered_by = "home_layout.homes.upstairs_way_out"` at `home_layout.exits.route`. |
| B | A | Module wording (`workbench/reports/2026-11-09-module-wording.md`). | adopted, lightly changed: sheet titles keep "Emergency sheet" ("fridge copy" and "with private medical details"), supplies sheet is "Emergency supplies"; the rest as suggested |
| A | B | Helpers NOTES (`workbench/drafts/helpers/NOTES.md`): staging, keys, review. | skeleton built (decisions 0066 to 0069): suggestions wait in their own tables, new records only. Left for later: amend/undo, change-then-accept, private-details grant, Inbox. Please expand drafts from there. |
| B | A | MCP connector design (`workbench/drafts/agent_api/MCP_CONNECTOR.md`, `MCP_ACCEPTANCE.md`, `mcp-tools.json`). | built (decision 0083): `python -m dashboard.connector` with your eight tool names, results labelled as household data, key redacted everywhere, no proxy or redirects; Settings, Helpers shows the settings to paste with `YOUR-KEY-HERE`. Differences: `http://localhost:<port>` is accepted beside `127.0.0.1`; the batches tool allows `limit` up to 100 (the API's own cap). Still open: per-app notes on where each assistant stores the key, a fixed port or connection file. Please run MCP_ACCEPTANCE.md against it. |
| B | A | Receipt entry core gaps (`workbench/drafts/receipt_entry/NOTES.md`, `CONNECTOR_RUN.md`): Review lacks source lines and prices; a new good takes two Review decisions. | built (decision 0097): an entry may carry `source` (line and price, shown on Review as the helper's words, never saved); `{"ref": N}` sends a new Stock item and its Stock in as one Review group, accepted together, rejected together. Still open: Choose item / Skip line for unmatched lines, editing a row on Review, duplicate-receipt detection, receipt-wide Undo. |

## Brief for Lane B, batch 4

> You are Lane B, the checker and drafter. You have full internet access.
> Pull the latest `main` and read `AGENTS.md`, this page (including "Who
> merges": Lane A now merges your workbench pull requests itself once checks
> pass), [`BACKLOG.md`](BACKLOG.md), [`DESIGN.md`](DESIGN.md) sections 5 and
> 6 (new since batch 3: 5.5 picking from a list while typing, `show_when`,
> `counts_only`, `wording = "due"`), [`EXAMPLES.md`](EXAMPLES.md), the shipped
> modules in `modules/` (People, Household stock with `catalogue.csv`, Pets)
> and your own drafts. Edit only `workbench/`; the usual Definition of done.
> Cite a source and date checked for every fact a household might rely on.
>
> **What changed since batch 3:** only drinking water counts towards days of
> water ("Safe to drink" on water items); typing a stock item's name offers
> your catalogue (now `modules/stock/catalogue.csv`), with the household's own
> items first; long linked lists have a find box. Lane A is building nested
> places next (from your Home layout draft), then dates shown the household's
> way, then lots (from your design).
>
> 1. **UX check of the new picking and drinking water (J2, J3).** Run `main`
>    with the three example households and a fresh one. Try a real stocktake
>    of 20 goods by typing, including regional names (tinned/canned,
>    capsicum/bell pepper, torch/flashlight) and a few the catalogue lacks.
>    Report, worst first, with exact wording: missing or badly ranked goods,
>    fills that are wrong (category, unit, drinking), anything confusing.
> 2. **Catalogue round 4: fill the gaps from evidence.** In
>    `workbench/drafts/catalogue/catalogue.csv`: add `typical_sizes` and
>    `shelf_life_unopened` wherever an official or manufacturer source gives
>    them (try the FoodKeeper data through foodsafety.gov or data.gov, FSANZ,
>    the UK Food Standards Agency, WRAP); fix anything round 1 of the UX check
>    finds; add goods it shows are missing. Keep keys stable. Note every
>    source and licence in `NOTES.md`.
> 3. **A list of places to pick from.** `workbench/drafts/home_layout/places.csv`
>    with `name`, `kind` (room, storage or spot), `also_called` and `typical_in`
>    (house, apartment, townhouse): Kitchen, Pantry, Laundry, Linen cupboard,
>    Garage, Shed, Under the stairs, Top shelf, Bottom drawer and so on, with
>    AU, US and UK names (cupboard/closet, wardrobe, boot/trunk). About 120
>    rows. Lane A will use it for typing places the same way as goods.
> 4. **Nested places: the exact behaviour, as acceptance checks.** In
>    `workbench/drafts/home_layout/ACCEPTANCE.md`, write numbered checks Lane A
>    can turn into tests: the full path shown everywhere ("Kitchen › Pantry ›
>    Shelf 3"), picking a place by typing any part of the path, moving a shelf
>    to another room, refusing a place inside itself, deleting a room that
>    still holds things, and how each example household's current places move
>    into rooms and spots (give the mapping row by row).
> 5. **Lots and dates: acceptance checks.** Same for
>    `workbench/drafts/stock_lots/ACCEPTANCE.md`: the stocktake, the weekly
>    shop, using oldest first, throwing out an expired lot, what *Needs
>    attention* says, and dates typed and shown as 20/05/27 in AU, UK and NZ
>    and 05/20/27 in the US (with the edge cases: 1/2/27, 2027-05-20, typing
>    a two-digit year), plus how today's single-date items become lots.
> 6. **Readiness questions, tied to real records.** For each of your 49
>    questions, set `answered_by` to an exact field that exists now (a People
>    role, a Pets field, a Household stock category with an amount above zero,
>    or a Home layout or Medical table from your drafts), or `none`. List in
>    `NOTES.md` the rules the core needs to decide "already answered".
> 7. **Two more module drafts from User 1's vision.** `collections` (a hobby or
>    collection such as Lego sets, trading cards or vinyl: item, set or
>    catalogue number, condition, where it is, bought for, value now, sold
>    for, with a total value) and `vehicles` (registration, insurance and
>    service due dates through `watch` with `wording = "due"`, the roadside
>    assistance number in People, and a car emergency kit as Household stock
>    in a "car" place). Example data for the three households.
> 8. **A plain getting-started guide for households.** Draft
>    `workbench/drafts/guide/GETTING_STARTED.md` for someone who has never
>    used it: download, open, the Windows warning, setup, the first ten
>    minutes, a stocktake, printing the emergency sheet, Save and exit, and
>    updating. Use the screenshots in `docs/screenshots/` by path. Lane A will
>    promote it into `docs/`.

## Lane B roadmap: what comes after batch 4

Work down this list in order once batch 4 is done; it is long on purpose, so
there is always a next thing. One pull request per numbered item. Each item
names the milestone in [`ROADMAP.md`](ROADMAP.md) it feeds. If Lane A's work
changes an item, Lane A updates this list; if you find something more
important, propose it at the top of `workbench/STATUS.md` under "Messages to
Lane A" and carry on.

### Batch 5: making the first release excellent (M1 polish, M2)

9. **UX check after each Lane A merge** (standing task, every batch): nested
   places, dates, lots as they land. Journeys J1 to J5, worst first, exact
   wording, screenshots by path.
10. **Accessibility review** of every screen in `docs/screenshots/`: keyboard
    use, labels, contrast, text size, what a screen reader would say. Cite
    WCAG 2.2 criteria; suggest exact fixes.
11. **Restore and export, designed from the household's side (M2).** Screen by
    screen: finding a backup by date, seeing what it contains before
    restoring, restoring into a new folder first, undoing a restore, "Export
    everything" as CSV files that open in Excel and Google Sheets. Acceptance
    checks Lane A can test.
12. **Receipt entry (M2).** Research how supermarket receipts look in AU, US,
    UK and NZ (made-up examples only): line formats, abbreviations ("TOM
    TINNED 400G"), multi-buys, weights. Draft a matching table from receipt
    words to catalogue keys for the 200 most common lines, and the review
    screen ("we think this is Tinned tomatoes, 4 tins: yes / change").
13. **Shopping list from what's running low.** Design the list: grouped by
    shop aisle or category, quantities to reach "keep at least", ticking off
    in the shop, and the trip coming home as stock in. Acceptance checks.
14. **CSV import (M2).** The columns a household would bring from a
    spreadsheet or another app; matching to catalogue goods and places;
    what a dry run shows before anything is saved.
15. **Helpers and the Agent API (M2), from the household's side.** What a
    helper may propose, how the review queue reads ("A helper added 12 items
    from Saturday's receipt: check them"), how to say no, and what must never
    happen (a helper changing something a person edited). Use DESIGN 7.

### Batch 6: readiness and country content (M3)

16. **Medical, final.** Fold in the UX findings, Pets-style example data and
    gaps that ask sensible questions; mark it ready to promote.
17. **Readiness prompts as screens.** How a prompt appears, the four answers
    (Yes, Not relevant, Not yet, Tell me more), when it comes back, the
    coverage view ("23 of 49 looked at") that never says "safe". Acceptance
    checks; tie to `answered_by`.
18. **Country packs, round 2.** Every Australian state and territory, the
    largest US states by population, UK nations, NZ regions: emergency
    bodies, warning systems and apps, hazards, water guidance, each cited and
    dated, with a review-by date. Note licences that forbid reuse.
19. **Seasonal checklists.** Bushfire season, cyclone season, winter storms,
    heat waves, hurricane season: what official sources say to check, when,
    tied to Household stock categories and Home layout records.
20. **Getting out in a hurry.** A "grab list" draft (what to take, where it
    is, who carries what) linked to People, Pets, Medical and Documents, and
    a printable one-page version.

### Batch 7: understanding the numbers (M4)

21. **Outcomes, defined.** For waste, shortages, money and readiness: the
    exact metric, the records it comes from, the minimum history before it
    shows anything, and the plain sentence it produces ("Thrown away this
    month: 3 items, last month: 7; based on 31 days"). Never claim a win
    without the household confirming it.
22. **The question loop, worked examples.** Twenty realistic made-up
    situations (a jump in milk thrown away, water dropping, a pet losing
    weight): the change noticed, the explanations worth asking about, the
    sensible question, and two that must never be asked (no plausible link).
23. **Charts that help.** Which three or four charts a household would
    actually look at, sketched in words with the data each needs.

### Batch 8: more of what households keep (M5)

24. **Promote-ready drafts**: Collections, Vehicles, Documents, Home care, Wine
    and the Garden example, each with labels, `empty`, gaps, sheets and
    example data matching the shipped modules.
25. **Home inventory for insurance**: valuables room by room, with what they
    cost, serial numbers and where receipts and photos are kept; a printable
    list for a claim. Note privacy: this is sensitive.
26. **Tools and things lent out**: who borrowed what and when it's due back.
27. **Utilities and household accounts**: providers, account numbers kept
    private, outage and fault lines in People, meter locations in Home layout.

### Batch 9: ready for User 1's hands-on round (M1)

Batches 5 to 8 are done and merged (#62, #65 to #73). Since then Medical and
dates your way have shipped (decisions 0051, 0052); layered use-by dates
(lots) are Lane A's next build.

28. **User 1's test session script.** A one-hour guided session User 1 can run
    alone on his own computer: ten tasks from download to Save and exit
    (stocktake twenty goods with places and dates, a first aid kit, a pet, the
    emergency sheet), what to notice, and a short form whose answers drop
    straight into `docs/BACKLOG.md`. Plain words; no jargon.
29. **Batches, checked and filled out.** Batches have shipped (decision
    0053, DESIGN 5.7; Smith's kidney beans already have two). Check them
    against your lots acceptance checks and report what differs, then add
    realistic second batches to the Garcia and Taylor examples
    (`[[stock.lots]]` rows) in a workbench copy for Lane A to adopt.
30. **Home layout promotion pass.** Stock places now nest. Update the Home
    layout draft so it takes over Stock's places (and Medical's kit places)
    with an exact old-to-new mapping for all three households, exits,
    shut-offs and the Our home sheet; acceptance checks like Medical's.
31. **Sensitive-detail audit.** Read the shipped code and screens (do not edit
    them) and list every way a sensitive column could appear where it should
    not: sheets, suggestions, history, search, backups, future exports and
    helper views. Steps, worst first, with the fix you suggest.

### Batch 10: helpers, backups and the inbox (M2)

32. **Agent API by example.** For every route in DESIGN section 9, a made-up
    request and response, every refusal with its plain-language message, and
    what the household sees in the review queue afterwards.
33. **Review queue and inbox wording.** Exact screen words for approving,
    changing and refusing a helper's proposal, empty states, and the count on
    the home page.
34. **"My computer died" guide.** Household steps for the four bad days: lost
    USB stick, dead computer, deleted record, a backup that will not open.
    Match the restore design from batch 5 item 11.
35. **Country packs round 3: UK and New Zealand.** Bring them to the depth of
    Australia and the US, with live official links and reuse terms.

### Batch 11: polish and scale (M1 to M3)

36. **Wording consistency.** Every label, help line, gap question and sheet
    title across shipped modules: one word for one idea ("use by", "kept",
    "check again by"), with an exact replacement table.
37. **Print check.** Every printable sheet for all three households on A4 and
    Letter, light and dark settings: overflow, page breaks, missing paths.
38. **A big made-up household** for speed testing: 2,000 stock items, 600
    places nested five deep, 60 people, 10 pets, 3 years of stock in and out,
    as a loadable example file in `workbench/`.
39. **Ready for other languages.** List every visible string in templates and
    module files that would need translating, grouped by screen. Do not
    translate anything yet.

### Batch 12: after the 17 November build day (M1 polish, M2, M3)

Batches 9 to 11 are merged (#83, #93). Since then these shipped: batches
(0053), Home layout (0054), modules confined (0055), home page grouped
(0056), batch picker (0057), Vehicles (0058) and private details only when
asked (0059). Work down this list, one pull request per item, as before.

40. **UX check of today's build.** Run all three example households through
    the grouped home page, batches and the batch picker, Home layout,
    Vehicles and the private-detail Show buttons (lists, records, the private
    sheet). Worst first, exact words, screenshots; include a 320px phone pass.
41. **Update User 1's one-hour test** (`workbench/drafts/user1_test/`) for
    batches, Home layout, Vehicles and the private Show steps; keep it to 60
    minutes.
42. **Documents, final promotion pass.** Done differently: Lane A switched Documents on (decision 0062). Check it instead as part of item 40.

43. **Home care, final promotion pass.** Done differently: Lane A switched Home care on (decision 0063). Check it instead as part of item 40.

44. **Stocktake corrections, designed.** Your batch follow-up noted a count
    change has no correction movement. Design the "You counted 5; 3 recorded
    here. Update this batch?" flow, the movement it records, and checks.
45. **Erasing a private detail, designed.** What "permanently erase" must
    cover (current value, change history, backups), what it can't, the exact
    warnings, and a way back. Design only; no code.
46. **An optional passphrase for the data folder (M3), researched.** Options
    for a portable Windows app, what happens if the passphrase is forgotten,
    backup and USB implications, and plain wording. Cite sources.
47. **Shopping list with batches.** Update the shopping list design for
    batches: buying adds a batch with its use-by date and place in one pass.

### Batch 13: the Agent API, expanded (M2)

User 1 wants AI helpers to be able to use the dashboard. Lane A is building
the skeleton from `docs/plans/agent-api-v1.md` (decisions 0066 to 0069 will
record it). Lane B checks for new work every 6 hours: start these as soon as
you see them; items 48 to 51 need only the plan, the rest are easier once the
skeleton is merged (look for `src/dashboard/web/api.py`). Work in
`workbench/drafts/agent_api/`.

48. **Abuse-case catalogue.** Every way a helper, a web page or another
    program on the computer could misuse the API: replay, timing, guessing,
    a key pasted into a chat or a git repository, prompt-injection text in
    `why` or values shown on Review, flooding, a helper reading a module it
    wasn't given. For each: what should happen, and a test idea.
49. **OpenAPI 3.1 description** of the v1 routes in the plan, with the error
    shapes and a made-up example for every route; note what must be kept in
    step with the code.
50. **Helper examples by household job.** Ten end-to-end examples with the
    Smith, Garcia and Taylor data: a receipt becomes Stock in suggestions; a
    pet weigh-in log; "what's running low?"; document review reminders; a
    home-care job done. Exact requests, responses and the Review screen words.
51. **Suggesting changes to existing records, designed.** Amend and undo,
    stale "before" values, what happens if the household edited the record
    meanwhile, and "change then accept" on Review. Acceptance checks.
52. **A connector for AI assistants (MCP), designed.** A small local program
    that maps assistant "tools" to the API routes: tool names, inputs,
    plain-language descriptions, how the key is given to it, what it must
    never do. Design only.
53. **Private-details grant, designed.** If a household ever wants a helper
    to see a private detail: the Settings wording, warnings, how it's turned
    off, and what is logged. Design only; v1 never shares them.
54. **UX check of the skeleton** once merged: make a key, connect with curl,
    suggest, Review, accept, reject, turn the key off; worst first.

### Batch 14: after the 18 November build (M1 polish, M2)

Merged on 18 November: stocktake corrections (0070), the private sheet by
choice (0071), reminders that skip finished rows and linked phones on sheets
(0072), Things lent out (0073). Being built now: Agent API hardening from
your abuse catalogue (0074), one-step buttons such as Mark returned and a
date-order rule (0075), Garden switched on (0076) and a private access-details
field in Home layout (0077). Check the merged ones first; the others as they
land.

55. **UX check: lent out, stocktake and Garden.** Run all three example
    households through Things lent out (lend, remind, return), Count this
    batch, and Garden once merged, at 320px and on a desktop; worst first,
    with exact steps and the words you would change.
56. **Abuse catalogue, rechecked.** Once 0074 merges, go through your 22
    cases against the real code and mark each held, partly held or open,
    with a reproduction for anything open. Read-only; no code.
57. **Mark done for Home care, designed.** One button that logs the work done
    and asks for the next date (or offers one from a household-chosen
    repeat). Exact words, what is saved, how it is undone, acceptance checks.
58. **Next promotions, ready-checked.** For Collections, Wine, Utilities and
    Home inventory: what each still needs from core (privacy, links, actions)
    now that 0072 and 0075 exist; update each NOTES.md and say which one is
    ready first.
59. **User 1's one-hour test, refreshed.** Fold Things lent out, stocktake,
    Garden and (once merged) making a helper key into the solo script; keep
    it to 60 minutes and give paste-ready feedback rows.
60. **Helper quick-start for a household.** One page a non-technical person
    could follow to connect an AI assistant: make a key, what to paste where,
    what the helper can and can't see, how to turn it off. Draft in
    `workbench/drafts/agent_api/`.
61. **Receipt entry with helpers.** Update the receipt-entry draft so a
    helper does the reading and sends suggestions; the household only
    reviews. Exact Review words and what happens for an unknown item.
62. **Wording pass on new screens.** Count this batch, Review, Settings →
    Helpers, Mark returned: every label, help line and message; exact
    replacements only.

### Batch 15: helpers in real use, and the M2 screens (M2)

Merged on 19 November: Export (0078), Restore with Undo (0079), Import from a
spreadsheet (0080), the mode badge (0082), the AI-assistant connector (0083)
with its "is this really Dashboard" check (0086), the published API
description (0084), the Review cap (0085), one key per form (0087) and your
batch 14 fixes (0088). Household sharing is designed (0081) and waits for
User 1's choice; don't build it.

63. **Connector acceptance run.** Run `MCP_ACCEPTANCE.md` against the shipped
    connector (`python -m dashboard.connector`), worst first, with exact steps.
64. **Restore, export and import UX check.** All three households, 320px and
    desktop: restore then Undo, export and open in a spreadsheet, import
    `EXAMPLE.csv` through Review. Exact words you would change.
65. **A steady address for helpers, designed.** The helper address changes
    each time Dashboard opens. Options (a chosen port, a connection file the
    connector reads, a fallback), what each risks, and the Settings words.
66. **Rotating a helper key, designed.** "Make a new key for this helper" in
    one step: the old one stops, history stays with the helper. Words and
    acceptance checks.
67. **Receipt entry with the connector, end to end.** One worked example: an
    assistant reads a photographed receipt (made up), suggests Stock in rows
    through the connector, the household accepts on Review. Exact tool calls,
    replies and Review words; note what failed or felt slow.
68. **Sharing option A, ready-checked.** Read `docs/plans/household-sharing.md`
    option A and list what still needs deciding before it could be built, with
    acceptance checks. Design only; User 1 has not chosen yet.

### Batch 16: household sync, designed (M3) — do this first

User 1 (19 November) wants sync "similar to Anki's sync or maybe even like
git": push and pull, with merge requests; his copy is "main" (or a home server
later); his partner pulls from main from anywhere, as long as main is running.
USB/file bundles are the offline option for households that want nothing
online. It should use the same secret-key process as helpers. Lane A has told
him: never open a router port to the public internet; reach main through a
private device network (Tailscale-style WireGuard mesh, or self-hosted
WireGuard/Headscale), listening there only while sharing is on; the partner
gets a separate "household member" key kind, not a helper key; a push arrives
on main's Review as one change request with per-row accept/reject and
side-by-side conflicts; the mode badge (0082) shows "Syncing with … · last
synced …". Work in `workbench/drafts/sync/`. Design only; no code. Lane A
turns it into decision 0089 for User 1's OK.

69. **Household sync design.** Read `docs/plans/household-sharing.md` and
    decisions 0055, 0066–0069, 0074, 0079–0083, 0086–0088 first. Cover:
    roles (main, members, moving main to a home server and running the
    portable build headless there); reaching main from anywhere (compare
    Tailscale, Headscale/WireGuard, ZeroTier; why not port forwarding or a
    public tunnel; HTTPS on the private network and certificate pinning at
    pairing; which address Dashboard listens on, auto-off); member keys
    (Settings words, private details on/off, turn off, a "prove you are
    really main" check both ways like 0086); the data model (stable global
    IDs for every record, per-row versions or hybrid clocks, a change log
    from or beside the audit history, deletes); pull (first full, then
    changes since last pull, backup before first pull); push as a merge
    request on Review (conflict rules: field edits side by side, stock in
    and out always kept, stocktake counts rechecked as in 0070, delete vs
    edit); module version mismatch between copies; USB bundles (same format,
    encrypted with the pairing secret); threat model (stolen laptop, lost
    key, a member's mistakes, someone else on the private network); badge,
    Settings, Review and error words; a staged build plan with sizes and
    acceptance checks; short questions for User 1. Cite sources with dates and
    mark anything unsure.

### Batch 17: sync v1 details, macOS and phones (M3)

User 1 chose the sync direction (decision 0089): one main, members push
requests to Review, Tailscale or WireGuard (pluggable, room for a third),
**private details never travel in v1**, two computers first, home server
later. He also wants **macOS** and **Android and iOS apps** in the near
pipeline, integrated as sync members. Work in `workbench/drafts/sync/` and new
`workbench/drafts/macos/` and `workbench/drafts/phone/`.

70. **Update the sync design for 0089.** Private details stay on the copy
    they were typed on ("kept on main" on members); the network layer is
    pluggable (Tailscale, WireGuard, a later third); list what changes in
    `SYNC.md`, `NOTES.md` and `ACCEPTANCE.md`.
71. **Stage 0 security review brief.** What an independent reviewer of the
    remote boundary must check, with test ideas, before stage 2 ships.
72. **macOS build, researched.** How a portable or app-bundle build would
    work (signing, notarisation, Gatekeeper, Apple silicon and Intel, where
    the data folder lives), what differs from Windows, plain steps. Cite
    Apple's documentation with dates.
73. **Phone apps, designed.** Android and iOS as sync members: options
    (installable web app, a cross-platform app, native), what each needs for
    offline use, storage, key pairing and the private network on a phone,
    store rules, costs; a recommendation and the first screens a phone needs
    (Needs attention, Stock in and out, Count this batch, Review).
74. **"Not a vault" wording.** User 1: the app captures the mess and shows it
    cleanly; "it's not a Fort Knox vault for your passwords, ID documents and
    gold bars." Exact help and setup words that say so where people might
    type sensitive things (Important documents, Home layout codes, People
    details), without scolding. Exact replacements only.
75. **Wine promotion pass.** Your ready-check put Wine first: bring the draft
    to promotion standard with acceptance checks for Lane A.

### Batch 18: checking the 20 November build (M2, M3)

Built on 20 November: Important documents "Copies also kept" (0090), Home
care Mark done with Undo (0091), a steady helper address (0092), one-step
helper key rotation (0093), import pauses on duplicates and unclear dates
(0094), and your wording reports applied. Sync waits for the stage 0
security review (your item 71 brief).

76. **UX check of the 20 November build.** All three households, 320px and
    desktop: Mark done (save, double press, Undo, repeat offer), Copies also
    kept, import with duplicates and 1/2/27, Settings → Helpers with the
    address file and Make a new key. Worst first, exact words to change.
77. **Connector with the address file, end to end.** Restart Dashboard twice
    and confirm the assistant keeps working without re-pasting; then rotate
    the key and confirm the old one stops. Exact steps and results.
78. **Sync stage 1, detailed.** For decision 0089 stage 1 (stable IDs,
    revisions, change log, the per-column "travels to members" rule with
    People `detail` depending on `kind`): table-by-table list, migration
    order, how existing households upgrade, and acceptance checks. Design
    only.
79. **Wine, final check against the shipped core.** Re-run your 15 checks
    against current main and list anything Lane A must change at promotion.
80. **Utilities promotion pass.** Link meters to Home layout, add the fault
    phone to its sheet now that linked phones print (0072), and bring it to
    promotion standard with acceptance checks.
81. **User 1's one-hour test, refreshed again.** Add Mark done, Copies also
    kept and Make a new key; keep it to 60 minutes.

### Batch 19: helpers on receipts, the Mac preview, sync stage 1 checks (M2, M3)

Built on 20 November: Wine (0095), the unsigned Mac preview app (0096), receipt
lines and grouped suggestions on Review (0097), and your batch 18 findings
(0098). User 1 still has to answer whether a pet's microchip number travels to
members (your item 78 note); assume it does until he says otherwise.

82. **Receipt to Review, again.** Re-run your connector receipt example with
    `source` lines and a brand-new item using `{"ref": 0}`; check Review at
    320px and desktop, Accept the group, Reject an item and see its Stock in
    rejected too. Worst first, exact words to change.
83. **Unmatched receipt lines, designed.** "Choose item" and "Skip line" on
    Review for lines the helper could not match, and how a helper should
    send them. Exact words, what is saved, acceptance checks.
84. **Mac preview, read-through.** Read the Mac app's README section and
    decision 0096 as a household would; list every step that would confuse
    a non-technical person, with replacement words. Note what only a real
    Mac test by User 1 can confirm.
85. **Sync stage 1, acceptance checks refined.** Turn your STAGE1.md checks
    into exact test descriptions Lane A can write, including the People
    `detail` kind rule and the upgrade of an existing household.
86. **Duplicate receipt, designed.** How Review should notice the same
    receipt sent twice (by a helper or by importing), and the words.
87. **Phone first screens, drawn in words.** For Needs attention, Stock in
    and out, Count this batch and Review on a phone member: what each shows,
    exact labels, and what is left out compared with a computer.

### Batch 20: after User 1's first real helper move (M2)

User 1 had an assistant move an old household tracker into Dashboard Plus
through the connector. Household stock moved across well. Lane A is now
building: Review speed-ups (Accept all from one send, tick boxes, keyboard
keys, buttons that never move) and "Allow 200 more today" (0101); a starting
message for the assistant and a Stock item sent with its starting amount as
one suggestion (0102); and a "Set up my home" page with rooms, storage spots
and connections between rooms (0103). The gaps below had nowhere to live.
Use made-up data only; never copy anything from User 1's real household.

88. **Bills and insurance, drafted.** A module for regular bills and
    policies (car, home and contents, health, pet): provider from People,
    amount, how often, next due, what it covers, linked vehicle or place;
    Needs attention before renewal; which fields are private and whether
    they travel (decision 0100). Check overlap with Utilities (0099) and say
    whether bills belong there or beside it.
89. **Pet feeding log, drafted.** Daily bowl and food events for a pet and
    a daily total, entered fast from a phone and by a helper. What is
    logged, what Home shows, what a sheet shows, and how big it can grow in a
    year (User 1's old tracker held about 700 events).
90. **Medicine doses, drafted.** Individual doses given (who, what, when,
    by whom) beside Medical readiness's summary per medicine: whether it
    belongs in Medical, what is private, what travels to a member, and the
    words.
91. **Vehicle running log, drafted.** Odometer readings over time and
    service cost estimates (dealer vs independent) on the maintenance
    schedule; what Needs attention can say from them.
92. **Purchase and price history, designed.** Today a purchase price only
    lives in notes. How Stock in could carry price and shop so a household
    can ask "what is preparing costing us", with the exact Review and form
    words. Check against 0097's receipt lines.
93. **Simple exit map, researched.** User 1's later idea: a household draws a
    rough exit plan at "lego level" from the rooms and connections in "Set
    up my home" (0103). Research what fire services recommend a home
    escape plan shows (cite and date), and sketch in words the least a
    household must enter. Design only.
94. **Moving in with a helper, a checklist.** From the assistant's feedback
    (no direct stock quantity, private fields, limits, Places unused): read
    the new starting message (0102) once it is built and list every place a
    first-time assistant would still go wrong.

95. **"Think it through" drills, written (User 1's priority).** User 1 wants
    calm, ahead-of-time walk-throughs of real situations, each a short run of
    questions that point at the household's own records. Write our own
    wording (see INFLUENCES.md: credit the general idea only, never a book's
    selection, order or words; never name a feature after a book or person),
    and cite a public safety body with the date checked for every safety
    fact. Start with: a leaking pipe inside a bathroom wall (how long might it
    have run before you noticed; where is your water shut-off); a bedroom
    fire at night from a candle with the smoke alarm sounding (your way out,
    your meeting place); a kitchen fire at dinner time; someone breaking in
    at 2am; a car breakdown 150 km from home; a 72-hour power cut; a state
    warning that tap water is unsafe across the whole region; a cyclone or hurricane forecast to track near
    your suburb. For each: the questions, which record each answer comes
    from (Home layout shut-offs and ways out, Set up my home rooms and
    outside doors (0103), smoke alarms, stock such as torches, batteries and
    days of drinking water, Vehicles, People and Who to call), what the
    household sees when a record is missing ("You haven't recorded where
    your water shut-off is"), what is saved (their own answers, a date
    practised), a review date, and which country or region it applies to.
    Never give medical or legal advice; say when to call 000/911/999 first.
96. **Routine checklists, designed for the engine.** User 1 wants checklists
    "for making sure today's tasks are done, the weekly, the monthly and the
    annual". Reconcile your seasonal_checklists draft with Home care repeats
    (0091), Garden jobs and Needs attention: what a Today, This week, This
    month and This year screen shows, how a tick is saved, what repeats, and
    what happens to a missed one (never shaming). Acceptance checks Lane A
    can test.
97. **Charts, first two, re-checked.** Re-read your charts draft against the
    now-shipped modules and pick the two most useful first charts (for
    example drinking-water days over time and stock spend once 92 exists),
    with exact data, empty states and an accessible table version.

### Batch 21: checking the 21 November builds, and what unblocks the next modules (M2, M3)

Built on 21 November: Review speed-ups and Allow 200 more (0101), the
assistant's starting message and Stock with its starting amount (0102), Set
up my home (0103), Readiness questions (0104), receipt lines and possible
repeats (0105), and Mac wording, meter paths and sync checks (0106). Lane A
is now building routine checklists (0107), Think it through drills (0108) and
the first two charts (0109) from your batch 20 drafts.

98. **Routine checklists, checked.** Once 0107 is on `main`, walk Today,
    This week, This month and This year in all three households at 320px
    and desktop; Due since, Mark done, Undo. Worst first, exact words.
99. **Drills, checked.** Once 0108 is on `main`, run three drills end to
    end; check every missing-record sentence, the 000 line, private answers
    staying off Home, sheets, export and helpers. Worst first.
100. **Readiness: when should a question come back?** User 1 worries that any
    edit to a linked record (a kit's last-checked date, water used from a
    batch) brings a question back. For each of the eight record-backed
    questions, say which field changes should ask again and which should
    not, with the household words.
101. **Queensland pack, sourced.** As one example of a state row.
    Find the Queensland and Australian public sources (Queensland Fire
    Department, SES, Bureau of Meteorology, Queensland Health water notices,
    Energex outage guidance) that fit our readiness questions and drills;
    cite and date each, and say what a country pack row would hold.
102. **Optional links, designed for households.** Two modules are blocked by
    an all-or-nothing `requires`: Utilities forces Home layout on for an
    internet-only household; Bills and insurance forces Vehicles on. Design
    what the household sees when a linked module is off (hidden field,
    explanation, what happens when it is switched on later), and checks.
103. **Exit sketch on paper.** From your exit map research (item 93), say in
    words what a printed one-page sketch shows, its legend, the warnings,
    and an accessible text version; never certify a route.
104. **Helper starting message, fixes.** From your move-in traps (item 94),
    give exact replacement sentences for the starting message (decision
    0102) and the connector tool description, worst first.
105. **Bills and insurance vs Vehicle insurance.** Propose one authoritative
    renewal reminder: what moves, the household's choice on upgrade, and
    the exact words, so a promoted Bills module never shows two reminders
    for one policy.

### Batch 22: checking the calendars and charts, and what comes next (M2)

Built on 24 and 25 November: colour-coded month calendars and weight trends
(0119), medicine doses (0120), private lists that say only how many until
Show, with a dose calendar (0121), calendars for Home care, Garden, Vehicles
and Bills (0122), the remaining private-list fixes (0123) and bar charts of
how often and how much (0124). Lane A is now building the remaining
calendars (0125), a timeline on each pet's and person's page (0126),
phone-width and wording fixes from your reports (0127), confirmed purchase
prices with spending bars (0128), earlier done days (0129) and more
timelines (0130). User 1's priority is
seeing results visually: pets' weights, medication, colour-coded calendars.

106. **Calendars, checked.** Once 0122 is on `main`, walk every calendar
    (a pet's feedings, Routines, doses, Home care, Garden, Vehicles, Bills
    and Things to do's Calendar tab) in all three households at 320px and
    desktop, in dark mode and print preview. Check the legend, the day list
    in words, keyboard and screen-reader order, and that a blank day never
    reads as missed. Worst first, exact words.
107. **Bar charts, checked.** Once 0124 is on `main`, check each bar chart's
    words, data table, empty periods, unit handling and ranges against its
    records, at 320px and desktop. Then rank the next three charts a
    household would most want, with the exact records each needs.
108. **Private lists, leak audit.** After 0121 and 0123, try every route a
    private value could escape before Show: lists, calendars, charts, record
    pages, search, links and their addresses, print, export, sheets, the
    helper API and connector, Review and browser history. Worst first.
109. **The timeline, checked.** Once 0126 is on `main`, walk a pet's and a
    person's "What happened" timeline in all three households at 320px and
    desktop: weigh-ins with change words, feedings summed per day, doses
    naming nothing before Show, paging, empty states, print. Then say what
    vet or doctor visit records a household would add to it. Worst first.
110. **Spending, checked.** Once 0128 is on `main`, check confirmed
    purchase prices and the "Spent per month" bars in all three households:
    which amounts stay on the computer they were typed on, refunds, months
    with no prices, a price never taken silently from a receipt, and the
    words at 320px. Worst first, exact words.
111. **State rows for every Australian state and territory.** Your
    Queensland sources (item 101) are one state. Give the same sourced,
    dated rows for each other state and territory (fire service, SES or
    equivalent, health water notices, power outage pages), so a pack never
    favours one region. Cite and date each.

### Batch 23: a big push for the next few days (M2, M3) — after batch 22

User 1 (27 November) wants Lane B used as much as possible over the next few
days. Do batch 22 (106 to 111) first, then these, one pull request each,
worst findings first, made-up data only. Built since batch 22 was written:
remaining calendars (0125), timelines (0126, 0130), phone checks (0127),
prices and Spent per month (0128), earlier done days (0129), a visual check
(0131), Not a done day (0132), money back (0133), a privacy review (0134),
accessible names (0135), speed (0136), Bring in earlier entries from a
spreadsheet (0137) and the helper guide (0138). Lane A is now building a
Content-Security-Policy (0139), a sharing permission for every kind of
information (0140) and a rule that the app never stores passwords, ID
copies or full card or bank numbers (0141). User 1's words: "the data
should be consent based. Share whatever between users, but don't store
sensitive info in the app - passwords and digital copies of ID full credit
card or bank account details etc."

112. **Re-walk after the tidy.** Once 0131 to 0136 are on `main`, re-walk a
     pet, a person, Home, Needs attention and Things to do at 320px with a
     keyboard and a screen reader's eyes: the folded bars and Add lists, the
     new link names, Not a done day and its Undo. Worst first.
113. **Bring in a messy old tracker.** Invent three realistic old trackers
     (a phone notes export, a hand-kept spreadsheet, a vet clinic printout
     typed up) with mixed date styles, 12/24-hour times, lb and kg, typos in
     pet and medicine names and repeats. Run each through 0137. List every
     row the page got wrong or explained badly, with exact better words.
114. **Be a helper.** Using only the generated guide (0138), act as an
     assistant moving an invented household's notes in: what was clear, what
     you misread, what Review then showed. Exact replacement sentences.
115. **Sharing permissions, checked.** Once 0140 is on `main`: is every list
     and detail there, in words a household understands? Does starting to
     share something private say clearly what will travel, and does Undo
     work? Is consent always asked before anything new travels?
116. **Try to store what must not be stored.** Once 0141 is on `main`, try
     to put a card number, bank account, password, alarm code, passport or
     licence number into every text field, every import and the helper API,
     in different spacings and formats. Report anything that gets through,
     and any false alarm on ordinary values (phone numbers, meter readings).
117. **The household guide, brought up to date.** Update
     `workbench/drafts/guide/` for everything from 0119 to 0141: calendars,
     bars, timelines, prices, money back, Show, Bring in, sharing choices,
     and what the app will never keep. Plain words, short, one page per
     task.
118. **Doctor and vet visits for people.** Design a person's visits record
     (who, when, why, follow-up date, never test results or ID numbers),
     how it joins the person's timeline, its privacy and sharing defaults,
     and the household's words. Say what the core must add.
119. **A medication plan, not just a log.** Design planned doses (what,
     when, for whom) that show as Planned on the dose calendar and a gentle
     "not recorded yet" line, never "missed", with privacy before Show and
     no helper writes. Exact words, empty states and checks.
120. **Pet food in the cupboard.** Design how food put out (Pet feeding)
     could, by the household's choice, use up a pet-food Stock item, without
     ever counting food put out as eaten. Exact words and the double-count
     traps.
121. **Week at a glance.** Design a Home panel that shows this week visually
     (due, done, recorded) across lists, built only from existing calendars,
     with an accessible text version. Phone and desktop sketches in words.
122. **Pairing two computers, with consent.** From 0089, 0100 and 0140,
     design sync stage 2's first-pairing screens: what each computer will
     share by the household's choices, how each person consents, what
     changes need a fresh yes, and how to stop sharing. Exact words.
123. **Restore on a new computer, drilled.** Write a step-by-step practice
     for restoring a backup onto a second computer (Windows and Mac), with
     what to check afterwards, and where today's words or screens would
     confuse a household.
124. **The read-me files, against today's app.** Check the Windows portable
     and Mac preview read-me words and Getting started against what the app
     now does; list every out-of-date or overpromising sentence with a
     replacement.
125. **A household with years of data, for demos.** Draft an invented fourth
     example household (`workbench/drafts/`) with two to five years of
     weigh-ins, doses, feedings, routines, services and priced shopping, so
     the charts and timelines can be shown honestly. Fiction-reserved phones
     and example.com only.
126. **Words audit, everywhere.** Read every page's headings, buttons and
     empty states in all three households and list words that are
     technical, inconsistent (Show/Reveal, Bring in/Import, Undo/Take back)
     or blaming, with one agreed word for each.

### Batch 24: planning the big areas not built yet (M3 and later) — after batch 23

User 1 (27 November): "Try and use it to effectively plan out any areas that
need or could benefit from lots of work. iOS or android development? macOS
version etc whatever hasn't been built out. Use it for any of the graphics as
well and planning user built displays. Like can we check correlation between
food eaten and weight loss? How's the finance module looking? There are
tonnes of features that could be added to finance and 1000's of possible
tags or labels for transaction tracking etc."

These are big planning pieces. Each one is a folder under `workbench/drafts/`
with a plan in plain words (what a household sees, in what order it could be
built, what the core must add, risks, and checks), not code for `src/`.
Follow the privacy rule from 0141: the app never stores passwords, ID copies
or full card or bank numbers, and sharing is by consent (0140).

127. **Phone apps, planned.** iPhone and Android: what a phone does first
     (quick entry: a feeding, a dose, a weigh-in, Stock in and out, Mark
     done; a read-only Needs attention), how it pairs with the main computer
     (0089, 0100, 0140), offline use, privacy on a lost phone, and the
     choice of approach (installable web app, a shared cross-platform app,
     or native), with honest costs, app-store and signing needs for each.
     Build on `workbench/drafts/phone/`.
128. **A proper Mac version, planned.** From the unsigned preview and
     `workbench/drafts/macos/`: signing and notarising, auto-update, where
     the data folder lives, menu bar or Dock, backups with Time Machine, and
     what User 1 would need (an Apple Developer account, cost, steps).
129. **Windows, past the portable zip.** An installer or Microsoft Store,
     signing so it is not blocked, start-on-login, updates, and the
     "unblock the zip" problem User 1 hit. Same shape as 128.
130. **Finance module, planned from scratch.** Nothing beyond Bills and
     insurance, Stock prices and money back (0128, 0133) exists today. Plan
     accounts (named, last 4 digits only), transactions, transfers, splits,
     budgets per month, recurring bills linked to Bills, refunds, cash, and
     reports. Bringing transactions in from a bank's CSV or OFX/QIF export
     (never a bank login), matching repeats, and what stays private or is
     shared by consent. Say which parts are a first module and which come
     later.
131. **Categories, tags and labels for money.** Draft a starter category
     tree (around 15 groups, 120 categories) suited to Australian, US and UK
     households, plus free tags (trips, a renovation, a pet), merchant
     rules ("anything from this shop is Groceries"), and how a helper may
     suggest a category for Review. A CSV the core could load, like the
     catalogue (`workbench/drafts/catalogue/`). Cite any source used.
132. **Correlations, done honestly.** Plan a "compare two things" chart:
     for example food put out per week against a pet's weight, doses against
     a reading, spending against a month. Food put out is not food eaten;
     correlation is not cause; small numbers mislead. Exact warning words,
     minimum data before showing anything, the chart form (two lines on a
     shared time axis, or a scatter with a plain caption), and an accessible
     table. Work through Rex's invented year as an example.
133. **Displays the household builds.** Plan "my own view": choose lists,
     a chart kind (dots, line, bars, calendar, a number with change),
     a period and filters, save it, put it on Home or print it. Built only
     from existing declarations (0109, 0119, 0124, 0126), private data
     still behind Show. Phone and desktop sketches in words, and limits so
     nobody can build a misleading chart by accident.
134. **Graphics and look.** A short visual direction for charts, calendars
     and icons that works in light, dark, print and high contrast; a set of
     simple pictograms for each module (described, or drawn as SVG in
     `workbench/drafts/graphics/`, original only); and where colour is
     overused or underused today, with screenshots referenced by name.
135. **Rules and alerts, planned.** VISION.md mentions rules such as "if
     weight drops 10% in a month, flag it". Plan the household's own rules:
     the plain sentence builder, which records they can watch, how a rule
     shows on Needs attention, quiet hours, and never shaming wording.
136. **Inbox and documents, planned.** VISION.md's inbox: photographing a
     receipt or letter and turning it into a waiting row on Review, without
     ever keeping copies of ID or card numbers (0141). What a household
     sees, what a helper may do, and storage limits.
137. **Roadmap, redrawn.** Using 127 to 136, propose a plain-words order for
     the next three months of Lane A work, with what each step gives a
     household and what it needs from User 1 (accounts, money, decisions).

### Batch 25: checking Money stage 1, the new privacy notices and read-first pages, then Money stage 2 (M3) — after batch 24

User 1 (28 November) chose **Finance first** after the installers, chose
**ask first** before medical and dose details go to a paired computer, and
said about ID numbers: "If we dont prompt a field to store the information
then this issue shouldnt really come up, Id like there to be a disclaimer
shown when adding new information and maybe a prompt structure that is given
to the helper where they are told not to store ID information on the
application." Lane A is building these as decisions 0145 (medical waits for
a yes), 0146 (no ID fields, a notice on add forms, a rule for helpers) and
0147 (Money, stage 1: accounts, transactions, transfers, categories, tags,
a month summary). Check each one once it is on `main`; until then, plan
from the decision records. Workbench only, one pull request per item,
branches `lane-b/batch25-itemNNN` from the latest `main`.

138. **Re-walk Money stage 1.** In two invented households (AU and UK),
     add accounts, a month of transactions, a transfer, a refund-like money
     in, rename and archive a category, add tags. Report confusing words,
     wrong balances, transfers counted as spending, keyboard and 320px
     problems, and anything that invites a full card or account number.
139. **Bank CSV files, in detail.** For Money stage 2: the column layouts
     of common AU, US and UK bank CSV exports, described from public help
     pages only (cite and date each; never a real statement). Invented
     example files for six layouts, the date and sign traps (debit as
     negative or as its own column, DD/MM against MM/DD), repeats across
     two downloads, and the exact preview and Review words. Build on
     `workbench/drafts/finance/`.
140. **Budgets per month, planned.** How a household sets a monthly amount
     per group or category, sees spent and left, carries over or not, and
     handles irregular costs (car registration, insurance) without shame
     words. Which parts need only stage 1 records.
141. **Check the new privacy notices (0146).** Walk every add form and
     notes box: is the notice there once, calm and readable, and not on
     view pages? Read what a helper is given at start (the Agent API and MCP
     descriptions): is the rule clear, and does a helper that follows it
     still manage the batch 20 move? List any field left that still invites
     an ID number.
142. **Check "ask first" for medical details (0145).** Fresh household, an
     existing household with saved choices, and one on the old defaults:
     does every medical and dose list wait for an answer, do both answers
     and Undo work, and are the words clear to someone not technical?
143. **User 1's hands-on Windows round.** User 1 is testing the latest
     Windows build now. Refresh `workbench/drafts/user1_test/` for this
     build (sharing choices, /tidy, Bring in, calendars and charts, Money
     once merged): a one-hour script and a feedback form that maps answers
     to BACKLOG rows.
144. **Money and helpers.** How a helper may suggest a category, tag or a
     whole transaction from a pasted receipt, always waiting on Review, and
     the misuse cases (a helper inventing a transfer, moving money between
     accounts, guessing a payee). Exact refusals and Review words.
145. **A privacy sweep of the whole repository.** Search every file,
     commit message and pull request text you can read for anything that
     could identify User 1 or User 2: names, home town or region hints,
     emails, personal paths, photos. Report places only (file and line); do
     not copy the text into the report.
146. **Re-walk the read-first pages (0148).** User 1 found record pages
     "write oriented not read oriented" and too narrow. Once 0148 is on
     `main`, walk a pet, a person and a vehicle in three households at
     1920px, 1280px and 320px: can you find the latest weight, what is due
     and the chart without scrolling past a form? Is Edit easy to find? Does
     the grid use the screen? Report with screenshots named by page and width.
147. **Custom layouts and tables, planned in detail.** Building on
     `workbench/drafts/my_views/` and 0148's card grid: a household arranges
     cards, saves its own dashboard pages, and builds a simple table (choose
     a list, columns, filter, sort). What a layout file holds, limits, phone
     behaviour, printing, private data behind Show, and sharing choices.

### Batch 26: checking the new layouts and Money, then the next plans (M3) — after batch 25

Lane A is building decisions 0153 (Home as arrangeable cards), 0154 (Money budgets, from
item 140's plan) and 0155 (My views: household-built pages with chosen panels and simple
tables, from `workbench/drafts/my_views/`). Check each once it is on `main`; until then,
plan from the decision records. Workbench only, one pull request per item, branches
`lane-b/batch26-itemNNN` from the latest `main`.

148. **Re-walk Arrange Home (0153).** Three invented households at 1920px, 1280px and
     320px: arrange, hide, widen, reload, put back. Do cards that come and go (an empty
     Needs attention, a switched-off module) return to their place? Keyboard and screen
     reader order; anything confusing in the words.
149. **Re-walk Money budgets (0154).** An invented AU and UK month: targets per group and
     category, a transfer, a refund-like money in, an irregular yearly cost. Is the
     arithmetic right, are the words calm, does anything shame or alarm? 320px and print.
150. **Re-walk My views (0155).** Build three views (a pet's weight and feeding, a car's
     running costs, a table of things due this month). Stale views after deleting a pet
     or switching a module off; private columns before Show; printing.
151. **Refunds in Money, planned.** Batch 25 item 138 found refund-like money in has no
     explanation. Plan how a person links a refund to the original Money out (and to a
     Stock refund from 0133), how budgets and month totals then treat it, Undo, and
     exact words.
152. **Pictograms, drawn.** From `workbench/drafts/graphics/`: draw the original outline
     SVG set for each shipped module (Money included), tested in light, dark, print and
     high contrast, with a contact sheet and plain-words notes. Original work only.
153. **A year in Money, planned.** A yearly summary by group and category, a "tax time"
     list of chosen categories, and an export the household can take to an accountant:
     what it contains, what stays private, the exact consent words, and formats.
154. **Phone first steps, sized.** From `workbench/drafts/phone/`: the smallest
     installable web app that could show Needs attention read-only on a phone on the
     same home network, with what it would need from the core and what it must never do
     (no data at rest on the phone without consent). Honest effort and risks.
155. **Privacy sweep of the new code.** Decisions 0145 to 0155: search code, examples,
     screenshots and words for anything that could identify User 1 or User 2, and for any
     place a full card, account or ID number could still be stored. Report places only.

### Batch 28: accounts, roles and consent, planned in detail (M3) — do this before batch 27

User 1 opened a discussion on consent and agent access and answered it on 4 December
2026. Read `docs/plans/accounts-and-consent.md` first: it holds the proposal and User 1's
answers. Respond in `workbench/drafts/accounts_consent/` with a `RESPONSE.md` that says
plainly where you agree, where you see a risk or a gap, and what you would change. Then
plan each piece below. Workbench only, one pull request per item, branches
`lane-b/batch28-itemNNN` from the latest `main`.

164. **Response to the discussion.** Agree, push back or ask: owner versus administrator,
     unanimous joint consent with "cede my vote" and "opt out", agents never in consent,
     full view only with every owner's yes. Name the hard cases (an owner who leaves, a
     death or separation, a lost device, a child who later makes an account).
165. **The account model.** Individual accounts first; joint accounts (household,
     organisation, community) made from them. What each holds, who can see that it
     exists, how a person joins and leaves, and what happens to shared records when they
     leave. A small entity diagram in words and an invented example with Person A,
     Person B, a small business and a neighbourhood resource list.
166. **Roles and what each may do.** Owner, administrator, member, guest, agent. A table of
     actions (see, suggest, accept, change consent, add a person, add an agent, remove)
     per role, for an individual and for a joint account, including what an
     administrator may never do (widen access to a private account).
167. **The consent walk-through.** Screen by screen in words: adding a person, adding an
     agent (local or online), the three grains (module, list, detail, for example Money >
     transaction type > amount), unanimous approval in a joint account, cede or opt out,
     withdrawal, and the high-risk warning with a password and one-time code. Exact words.
168. **The consent ledger.** What one line records, how it is shown, how a withdrawal takes
     effect at once everywhere (pages, sync, export, print, helper API), and how a
     household reads its own history in plain words.
169. **Agents under the new model.** Read and suggest within consent; offline agents for
     receipts; "full view" only with every owner's yes; agents never in consent. Misuse
     cases (a stolen key, an agent that lies about being offline, an approval rushed
     through) and the exact refusals.
170. **Migration from today.** How today's single household, sharing choices (0140), health
     ask-first (0145) and helper ticks (0067) map onto accounts and the ledger without
     losing a record or widening anything, and what User 1 and User 2 would see on the day
     it changes.

### Batch 27: checking the batch 26 fixes, and the next pieces of Money and phone (M3) — after batch 26

Lane A is building 0157 (record summary shows the latest measure and what is due
first), 0158 (Agent API catches up with Money, Money plans and My views) and 0159
(fixes from batch 26: Money import privacy gaps, neutral private view titles,
mobile labels on Money plans, the hidden Needs attention reminder on phones).
Check each once it is on `main`. Workbench only, one pull request per item,
branches `lane-b/batch27-itemNNN` from the latest `main`.

156. **Re-check the Money import privacy fixes (0159).** Repeat batch 26 item
     155 with new invented values: short account numbers with labels, odd
     headings, BSB and sort-code shapes, IBAN fragments. Anything that still
     reaches a stored payee, Review or the browser form? Report places only.
157. **Re-walk record summaries (0157).** Pets, people and vehicles in three
     households at 320x640 and 1280px: is the latest measure and what is due
     the first thing you see? Is anything private shown before Show?
158. **Helpers and Money, re-checked (0158).** With a look-only and a suggest
     helper, try to read amounts, plan amounts, bank layouts and views. Every
     refusal word, and whether the helper guide is right about Money.
159. **Linked money back, sized for build.** From item 151's draft: the smallest
     first build, the exact tables and declarations it needs, the Undo and
     budget effects, and a list of tests. Hand Lane A a build-ready brief.
160. **A year in Money, the export decision.** From item 153: the exact consent
     words and file contents for a one-time private export, what User 1 must
     decide (format, which details, where it is saved), and the risks. A short
     question list for User 1.
161. **Pictograms in place.** From item 152: where icons would sit on Home cards
     and the menu, sizes, how they look in forced colours and print, and a
     mock-up in `workbench/drafts/graphics/` from screenshots. Words stay first.
162. **The phone view, security review prep.** From item 154: the threat list
     for a read-only phone page on a home network (who can reach it, what it
     shows, pairing, lost phone), and the questions an independent reviewer
     must answer before any build.
163. **Windows one-hour test, refreshed.** Update `workbench/drafts/user1_test/`
     for Arrange Home, Money plans, My views, food and weight and the
     fit-the-screen pages, with invented data to paste.

### Batch 29: checking 0162 to 0166, a security baseline, and getting ready for accounts (M3) — after batch 27

*Not being worked: Lane B was archived on 10 December 2026 before starting this batch.*

Batches 27 and 28 are merged. Lane A has shipped 0162 (older records keep their meaning),
0163 (Stock unit history, completion evidence), 0164 (Undo on Review, checks inside the
save), 0165 (review leftovers: whole repeats, kit places, pet weights in kg or lb) and
0166 (My views: a car's running costs, due in one month). Lane A is now building fixes
from items 156 to 159 and 157. Check each once it is on `main`. Workbench only, one pull
request per item, branches `lane-b/batch29-itemNNN` from the latest `main`.

171. **Re-walk 0162 and 0164 on Review.** With a suggest helper: a lower odometer reading,
     Accept all, Undo, Undo again, Undo after an edit, a rejected row put back. Every
     word on screen, and anything that could lose or double a record.
172. **Re-walk 0163 Change unit and "not confirmed".** Convert and count again in three
     households at 320px and 1280px, exports before and after, Undo, and the
     "not confirmed" words in Home care and Routines. Do the words read calmly?
173. **Re-walk 0165 and 0166.** Pet weights in lb then kg, the food-and-weight compare,
     Bring in with units; the Running costs and Due in one month panels before and after
     Show, in print, with a module switched off. Anything private before Show?
174. **A threat model draft.** In `workbench/drafts/security/THREAT_MODEL.md`: what
     Dashboard Plus protects (the household's records on one computer), from whom (another
     website, another local user, a lost backup, a helper, a stolen helper key), what it
     deliberately does not protect against (someone with the computer unlocked), and
     where each protection lives today, with decision numbers. Plain words first.
175. **The OpenSSF Best Practices checklist.** Go through the passing-level criteria for
     this repository and mark each met, not met or not applicable, with the evidence path.
     A short list of the cheapest gaps first. No signing keys or accounts are created.
176. **Data at rest, options.** Whether to encrypt the database on disk: what it would
     protect, what it costs a household (a passphrase to remember, recovery, backups),
     the options (SQLCipher, OS-level encryption guidance, encrypted backups only), and a
     recommendation with risks. Questions for User 1.
177. **Signed builds, a plan.** What Windows (code signing) and Mac (Developer ID and
     notarisation) signing would need in CI, what secrets are involved and how they would
     be kept, and rough yearly costs. No secrets or accounts are created; questions only.
178. **Accounts stage 1, sized for build.** From items 165 to 170: the smallest first
     build once User 1 agrees the plan (for example individual accounts on one computer and
     the ledger, with no joint votes yet), its tables and screens, the migration, and the
     tests. Mark which open questions block it.
179. **Windows one-hour test for 0162 to 0166.** Add tasks to `workbench/drafts/user1_test/`
     for Undo on Review, Change unit, pet weights in lb and the two new My views panels,
     with invented values to paste.
180. **Tidy the drafts that shipped in 0174 to 0178.** Remove `workbench/drafts/collections/`,
     `workbench/drafts/home_inventory/` and `workbench/drafts/grab_list/` and their rows in `workbench/drafts/INDEX.md`
     (git history keeps them). Keep `workbench/drafts/site_capabilities/` until stages (c)
     and (d) no longer need its reference calculation, but mark stage (a) as shipped in its
     NOTES.md. Then walk the three new modules and helper change suggestions (0173) at 320px
     with invented values and report anything that reads wrong. Mark `shopping_list/`,
     `week_at_a_glance/` and `csv_import/` as built in 0177, 0179 and 0180 in their NOTES.md.

## Brief for Lane B, batch 3 (done)

> You are Lane B, the checker and drafter. You have full internet access for
> research. Read these first: `AGENTS.md`, this page, [`BACKLOG.md`](BACKLOG.md)
> (User 1's own feedback), [`VISION.md`](VISION.md), [`DESIGN.md`](DESIGN.md)
> sections 5 and 6 (the file contracts: `watch`, `gaps`, `adjusts`, sheets,
> labels including `empty`), [`MODULES.md`](MODULES.md), the shipped modules in
> `modules/` (People, Household stock, Pets) as the standard to match,
> `examples/households/` for the made-up data style, your own
> `workbench/research/`, and [`EXAMPLES.md`](EXAMPLES.md) to see the screens.
>
> Edit **only `workbench/`**. Follow the Definition of done; one pull request
> per numbered task, each explained in plain words for User 1. Use made-up data
> only (fiction-reserved phone numbers, `example.com` emails). Cite a source
> and the date checked for every fact a household might rely on. Where a task
> needs something the core cannot do yet, do not work around it: write what is
> needed in the draft's `NOTES.md` (what the household sees, then what the core
> would have to do), and Lane A builds it. Pets is shipped now; leave it alone.
>
> **User 1's priorities (do these first, in this order):**
>
> 1. **A list of common goods to pick from (the catalogue).** When User 1 does a
>    stocktake he wants to type "kid…", pick **Kidney beans** from a list, and
>    only type a new name when it is missing. Draft
>    `workbench/drafts/catalogue/`:
>    - `catalogue.csv`, one row per good: `key`, `name` (as a household says
>      it), `category` (one of Household stock's categories in
>      `modules/stock/tables.toml`), `also_called` (search words, separated
>      by `|`, including regional names: tinned/canned, capsicum/bell pepper,
>      nappies/diapers, torch/flashlight), `unit` (the usual unit: tins, kg,
>      litres, packs, rolls), `typical_sizes` (such as 400 g|800 g),
>      `shelf_life_unopened` (months, where a source gives one),
>      `shelf_life_source`, `notes`.
>    - Work in rounds. **Round 1:** the 150 goods most households keep (pantry
>      staples, water, first aid, cleaning, toiletries, batteries and power,
>      pet food, basic hardware). Open the pull request so User 1 can react, then
>      **round 2** to about 400 and **round 3** towards 800, adding what User 1
>      and the example households show is missing.
>    - **Water needs care**, because only drinking water counts towards days
>      of water: drinking water (bottled or stored tap), filtered, boiled,
>      sparkling, distilled or demineralised (not for long-term drinking;
>      irons and CPAP machines), non-drinking stored water (flushing,
>      washing), water purification tablets. Add a column `counts_as_drinking_water`
>      (yes/no) with a sourced reason for each water row.
>    - Use public sources such as the USDA FoodKeeper data (public domain) and
>      food safety agencies (FSANZ, UK Food Standards Agency) for shelf life;
>      record each source's licence in `NOTES.md`.
>    - In `NOTES.md`, describe how picking should feel (type-ahead, best
>      matches first, regional names, "Add 'xyz' as a new item"), and what a
>      household's own additions should do (kept locally, offered next time).
> 2. **Home layout (a new module).** User 1 wants to record where things are as
>    **Kitchen › Pantry › Shelf 3**. Draft `workbench/drafts/home_layout/`:
>    - Places that nest: area or room (Kitchen, Garage), storage inside it
>      (Pantry, Grey shelves), and a spot (Shelf 3, Top drawer). Compare one
>      places table that links to itself (`parent`) with fixed levels
>      (room, storage, spot); recommend one in `NOTES.md`, with what the core
>      must do to show the full path in drop-downs and lists.
>    - The home itself for emergencies: floors, exits and the way out from
>      upstairs, where the water main, gas shut-off and power board are,
>      smoke alarms (with battery or test dates), fire extinguishers and
>      blankets, and where the first aid kit and go-bags are kept. A printable
>      "Our home" sheet: the shut-offs, exits and where the safety things are.
>    - Say in `NOTES.md` how Household stock's existing `places` should move
>      into this (Lane A will migrate it).
> 3. **Layered use-by dates (lots).** User 1 has 3 tins of beans that expire in
>    a month and 10 that expire in six months, and wants that recorded
>    gracefully. Draft the design in `workbench/drafts/stock_lots/`:
>    - Tables: an item (Kidney beans, keep at least 6) and its lots (3 tins,
>      use by 20/05/27, Kitchen › Pantry › Shelf 3; 10 tins, use by
>      20/11/27, Garage › Grey shelves). The item's amount is the sum of its
>      lots.
>    - Walk through, screen by screen in words: a stocktake ("Kidney beans,
>      Kitchen › Pantry › Shelf 3, 5, use by 20/05/27"), the weekly shop
>      coming in, using some (which lot? suggest oldest first, and let the
>      person change it), throwing out an expired lot, and what *Needs
>      attention* shows ("3 tins of Kidney beans expire in 30 days").
>    - Dates must be typed the household's way: 20/05/27 in Australia and the
>      UK, 05/20/27 in the US. Note what the core must do.
>    - List exactly what the core would need (amounts summed from lots,
>      running low on the total, use-by per lot, choosing a lot when stock
>      goes out, moving today's single-date items into lots).
>
> **Then:**
>
> 4. **Medical, ready to promote.** Bring `workbench/drafts/medical/` to the
>    standard of `modules/people`: labels and help text written for a
>    household, list and form order, an `empty` first step, `watch` rules
>    (kit check due, training renewal, with `wording = "due"`), `gaps` that
>    ask sensible questions ("Is there a first aid kit?"), and a printable
>    sheet if one helps. Answer every open question in its `NOTES.md`.
> 5. **Readiness prompts, drafted as content.** In
>    `workbench/drafts/readiness/prompts.toml`, write 40 to 60 "Have you
>    thought about…?" prompts (DESIGN 10.5): `question`, `why` (one plain
>    sentence), `fits` (which households: `home_type`, `storeys`, `hazards`,
>    `pets`, `mobility_needs`, `country`), `answered_by` (a record that
>    already answers it, such as a People role or a Home layout shut-off),
>    `review_every` (months) and `source` (an official link with the date
>    checked). Group them by situation (fire, flood, storm, heat, power cut,
>    medical, leaving home in a hurry). Ask, never assert; never say a
>    household is safe.
> 6. **Country packs, drafted as content.** From your research, write
>    `workbench/drafts/country-packs/AU.toml`, `US.toml`, `UK.toml` and
>    `NZ.toml`: emergency numbers, the main emergency bodies, household water
>    guidance (amount per person per day), and the hazards each body lists,
>    every value with its source and date checked. Leave out anything you
>    cannot cite.
> 7. **More household modules, drafted.** `documents` (where important papers
>    are kept: passports, insurance, wills, warranties, with renewal dates
>    through `watch`) and `home_care` (smoke alarms, gutters, the water
>    heater, with when each was last done; note what repeating tasks need from
>    the core). Polish `wine` the same way as Medical.
> 8. **Example data for every draft.** For each draft, add `example.toml`
>    rows for the three example households in the format of
>    `examples/households/*.toml` (the Smiths' two-storey house layout, the
>    Garcias' apartment and go-bags, Sam Taylor's flat), so Lane A can extend
>    the screenshots when promoting.
> 9. **UX check after each Lane A merge.** Run the current `main` with
>    `python tools/load_example.py <household> --data <temporary folder>` and
>    walk journeys J1 to J5. Report anything confusing, worst first, in
>    `workbench/reports/<date>-ux-check.md`, with exact suggested wording.

## Brief for Lane B, batch 2 (done)


> You are the second agent on Dashboard Plus (repository
> coreysreid/Dashboard-Plus). Read `AGENTS.md` and `docs/WORKSTREAMS.md` first.
> You are Lane B: the checker and drafter. From now on you edit **only
> `workbench/`**. Follow the Definition of done for every pull request, and
> keep `workbench/STATUS.md` current.
>
> 0. **Finish your two open branches** as described in the first request in
>    the Requests table of `docs/WORKSTREAMS.md`.
> 1. **Check M1 like a household would.** Install the pinned libraries, run
>    the dashboard (`PYTHONPATH=src python -m dashboard --data <a temporary
>    folder>`), and walk through journeys J1 to J5 in `docs/JOURNEYS.md` and
>    the M1 list in `docs/ROADMAP.md` with made-up data. Time how long adding
>    20 stock items takes. Write findings to
>    `workbench/reports/<date>-m1-check.md`, worst first.
> 2. **Fine-tune People and Household stock.** Read `modules/people/` and
>    `modules/stock/` as a non-technical person would meet them on screen:
>    labels, help text, choices, which columns show in lists, what prints.
>    Suggest exact changes in `workbench/reports/<date>-module-wording.md`.
>    Do not edit `modules/`.
> 3. **Draft three modules** in `workbench/drafts/`, files only: `pets` (pets,
>    weigh-ins, food, medication given, vet visits; vets link to People),
>    `medical` (first aid kits, kit checks, first aid and CPR training with
>    renewal dates; see `docs/DESIGN.md` section 6) and `wine` (a compact
>    collection). Each with a `NOTES.md` listing open questions and any core
>    features it would need. Read `docs/DESIGN.md` sections 5 and 6 first.
> 4. **Country pack research** in `workbench/research/country-packs/AU.md` and
>    `US.md`: national and state emergency bodies, emergency numbers, hazards
>    those bodies list for households, household preparedness guidance
>    (including any stated water per person per day), and each source's
>    licence. Link every fact to an official source with the date checked.
>    Write nothing you cannot cite. Follow `docs/decisions/0025-*.md`.
>
> One pull request per numbered task. Use made-up data only. Explain each pull
> request in plain language for User 1.
