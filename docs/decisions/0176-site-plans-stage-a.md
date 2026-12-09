# 0176. Site plans, stage (a): static records and a first form that folds

- **Status:** Accepted
- **Date:** 2026-12-09
- **Decided by:** Claude (technical decision delegated by User 1)

## In plain words
A household can now keep a short list of what it wants to keep working, such as
drinking water or a way to keep in touch. Typing one name is enough to save it.
Everything else (why it matters, a place, what you found, who checked) sits
behind a **More details** line that is closed to start with. You can also write
down situations to plan for, supplies, what depends on what, a use rate you
chose, ways to get more, and follow-up jobs. Links to Household stock and People
are optional. All of it stays on this computer until you choose otherwise. The
app never says a place is safe, ready or covered: it only keeps your own words,
dates and checks. Nothing is worked out yet.

## What we chose
- A new module, `modules/site_capabilities/` ("Site plans"), built on Lane B's
  draft (`workbench/drafts/site_capabilities/`: its tables, labels and sheet).
  Eight lists: things to keep working, situations, what a situation needs,
  supporting supplies, dependencies, use rates you chose, ways to get more and
  follow-up work. It requires nothing; People and Stock are optional links
  (decision 0115). Its one migration was regenerated as `0001_first_tables.sql`
  and is identical to the draft's SQL.
- **A name is enough.** Only the name is required on a thing to keep working,
  a situation, a supply, a way to get more and a follow-up. The other lists need
  their links to say what they join, as before.
- **Every list starts "Only on this computer"** (decision 0140): each table
  declares `travels = "never"`, so nothing is written to the change log until the
  household chooses to share it. Private notes are marked private, so they are
  hidden until Show and left out of every export and helper read. Every table
  has `suggestions = false`: a helper may look if granted the module but may not
  write a plan. The sheet prints names, dates and open follow-ups, never notes.
- **A small, general "More details" option.** `labels.toml` accepts
  `more = true` on a column. The add and change form then draws that field inside
  a plain `<details>` element after the other fields. It is closed to start and
  opens by itself when a hidden field has a problem or already holds a value, so
  nothing is out of sight when it matters. There is no script (decision 0139).
  The module loader refuses `more` on an always-required field or one shown only
  for a choice, so a required answer is never hidden. Declared in labels.toml,
  not tables.toml, next to `show_when`, because it is only about how the form is
  laid out; it has no effect on what is stored. It is documented in DESIGN.md
  section 5.5. Other modules can use it without further core change.
- **What the first form shows.** Things to keep working: name and why it
  matters. Situation: name and days. Supply: name, thing, Stock item, role.
  Use rate: situation, thing, amount, unit. Way to get more: name and Stock item.
  Follow-up: the job, a thing or situation, and a do-by date. The rest is under
  More details.
- **Words.** No label, help text or sheet says a site is safe, ready, covered or
  approved. "What you found" is the person's own observation and says so. A test
  scans the module's words and its forms for those claims.
- **Registered like the last promotions:** the modules INDEX (one row merged to
  stay within 25 lines), the project map, the Garcia example household's `modules`
  line and a few invented rows, and the browser check.
- **Tests:** `tests/test_module_site_capabilities.py` covers saving with only a
  name (with and without Stock and People installed), optional and refused links,
  a closed fold that opens on a problem or a saved value, every hidden field still
  saving, the refusal to fold a required field, default sharing, no change-log
  lines, the export, a granted and an ungranted helper, the sheet, switching the
  module off and on, the migration and the example file.

## Why we chose it
- The draft's own notes ask for a short first use before the deeper, more
  professional fields appear, and the generic form had no way to do that.
- A general fold is a few lines and helps any later module with optional detail.
- A record that says only what the household typed cannot mislead. A saved
  situation and a Stock link do not prove anything works, so no view claims it.

## What else we considered
- **A second step or a separate "Add detail" page.** More code, harder with the
  keyboard and a phone, and it splits one form in two. A `<details>` element is
  native, needs no script and works by keyboard and screen reader.
- **Flag in tables.toml.** The request allowed it. It is a layout choice, like
  `show_when`, so it sits in labels.toml; tables.toml stays about what is kept.
- **Hiding the fold when the person edits.** Rejected: an edit form with a saved
  value tucked away would hide it. It opens when there is something in it.
- **Several households in the examples.** Only Garcia has it, so Smith and Taylor
  still show the module switched off.

## What this costs us (the downsides)
- A household can still make a plan that looks full and is not true: the list
  records claims, it does not check them. The words say so, and nothing here
  calculates or warns.
- Fields under More details are one press further away, and a person who never
  opens it may not know they exist. The summary says "More details" and the form
  opens it for any field that already has something.
- Eight lists is a lot of screens for a household that wants only the first.
  Only the first appears large on Home; the rest are in the line of other lists.
- A "state" and a checked date are still a person's own word. Nothing marks them
  stale when a Stock item changes (a later stage).

## How hard it is to undo
Easy. Switch the module off in Settings (records are kept) or remove the
folder. The `more` option is a loader key, a field flag, one template block and a
few lines of style; removing it only returns forms to showing every field. The
Garcia example rows and `modules` entry would be taken out with it.

## Draft folder
`workbench/drafts/site_capabilities/` is still in place, because the draft's reference
calculation and tests are the starting point for stages (c) and (d). `tests/test_workbench_drafts.py`
skips a draft whose module is already shipped (decision 0175), and Lane B is asked to remove the
draft folder once the later stages no longer need it.

## Later work (stages b to e of the draft; none is built here)
- (b) Fix Stock's date order and unit handling, and the water disagreement
  between Stock and Readiness for a batch with no place, before any cover is shown.
- (c) A scenario cover calculation tied to current Stock data, showing every
  input, exclusion and unknown, and going stale when a source changes.
- (d) Dependency and resupply views: a plain list of the chain, checks for loops
  and broken links, and a practice finding that becomes a follow-up.
- (e) Household custom fields, only after typed fields, privacy and migration
  rules exist.
- Still missing for a "done" follow-up: a separate record of the day it was done
  and any correction (today only the current date is kept, with history).

## Questions for User 1
- Should Site plans be offered to a new household at setup, or stay something
  a person switches on later? It starts off for everyone but the Garcia example.
- Is "Site plans" the right name, or would "Keep working plans" or similar read
  better to a household?
- Should the first form show more than the name and why it matters, for example
  the place?
- Do you want stage (b) next, or would you rather leave this at the records?

## We should revisit this if
- Households save a name and never open More details, or never come back to the
  module: the fold or the module is the wrong depth.
- Anyone reads a saved row as a claim that something works.
