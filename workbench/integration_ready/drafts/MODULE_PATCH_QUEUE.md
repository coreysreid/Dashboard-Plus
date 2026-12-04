# Four loadable modules: promote or hold

Checked **3 December 2026**. All four `module.toml` files load and have one generated migration matching their current `tables.toml`. This only proves schema compatibility. Lane A owns shipped-code changes. When a draft migration has never been released, regenerate it after declaration changes; once released, add a new migration instead.

## 1. Collections: sale correction and private values

**Current draft:** `workbench/drafts/collections/` has an invented, loadable `DEMO.toml`. `sold_on` is required when status is Sold; Sold for can be blank. Bought for, Your value now, Sold for and notes are sensitive and stay on this computer by default. Sale fields remain visible on Owned rows so earlier details are not hidden. Its list and sheet omit money.

**Core patch:** An Owned → Sold → Owned correction needs an explicit choice to clear old sale fields while retaining history, or a visible warning that they remain saved. A private current-value total, if wanted, needs one-currency arithmetic, missing-value counts and Show gating; no figure should appear in titles, ordering, helper output, ordinary export or print. Decide whether item names and places require further privacy before promotion.

**Gate:** Use the 10 checks in `workbench/drafts/collections/ACCEPTANCE.md`, including direct POST, Undo, helper/export, sale reversal and a missing value. The current `DEMO.toml` loads one collection and three items; `example.toml` remains illustrative.

## 2. Home inventory: sheet completeness is a core blocker

**Current draft:** `workbench/drafts/home_inventory/` marks serial, paid, evidence locations and notes sensitive. The default list omits them. Its sheet is explicitly titled **Home inventory extract**; it sorts by belonging name and warns that the renderer caps a section at 200 rows (`workbench/drafts/home_inventory/sheets.toml:1-10`). This is a limited extract.

**Core patch for Lane A:** A complete claim sheet must sort and group by displayed full place path, repeat group headers, and paginate or explicitly refuse more than 200 rows before emitting a partial PDF. Add a printed-on date and source count. A full private export, if offered, needs separate consent and copy-handling words; ordinary export omits sensitive fields.

**Gate:** 201 invented belongings, two nested same-name shelves, one moved place, A4 and Letter; rendered output has 201 rows or a clear refusal, no silent cut, no plain serial/paid before deliberate print/reveal. See `workbench/drafts/home_inventory/ACCEPTANCE.md`.

## 3. Person visits: private journey and sync

**Current draft:** `workbench/drafts/person_visits/` has a standalone invented `example.toml` with two visits, `health = true`, current 0140/0141/0145 notes and a private person timeline declaration. Its optional `follow_up` is saved as a date but creates no reminder.

**Core patch:** Put **Add a visit** beside the selected person and preselect them. Test closed private views, timeline, browser title, print, helper and ordinary export. Decide whether the follow-up date creates a private reminder or stays a saved date; a later visit must not silently close an earlier reminder. Check paired-computer transfer where required reason is individually kept here while the list is shared; the receiving record must remain valid.

**Gate:** Run `workbench/drafts/person_visits/ACCEPTANCE.md` with the fixture, 320px layout, Show/reload, helper refusal, health sharing choices and a paired-computer test. Do not promote before the receiving-record gap is resolved.

## 4. Site capabilities: static records first

**Current files:** `workbench/drafts/site_capabilities/` is in ready PR #283. It has a standalone invented fixture and pure reference tests. The first capability saves with only a name; Stock and People links are optional, and all eight tables start Only on this computer. The generic form still displays optional advanced fields. The reference calculator is not wired into the app.

**Core patch order:** (a) approve the static model and a short/collapsed first-use form; (b) fix Stock chronology/unit and Stock/Readiness place-free water inconsistency from PR #281; (c) bind a checked scenario-cover calculation to current, revisioned Stock data and render every input/exclusion; (d) add dependency/resupply views and a practice-to-follow-up link; (e) build household custom fields only after typed schema, privacy and migration gates. `NOTES.md` and `ACCEPTANCE.md` give the exact refusals. No automatic "site ready" verdict.

**Gate:** run `SCENARIOS.md`'s disposable fixture and `test_reference.py` from PR #283; then use a real 320px screen and rendered A4/Letter sheet. A passing pure reference test does not certify core integration.
