# 0178. Grab list is switched on: what to take, where it is and who carries it

- **Status:** Accepted
- **Date:** 2026-12-10
- **Decided by:** Claude (technical decision delegated by User 1)

## In plain words
A household can write down what it would take if it had to leave in a hurry: a bag, a
pet carrier, the family papers. Each row says when to take it (first, next, only if
there is time), where it is, and who would carry it. A row can point at something the
household already records (a Stock item or place, a Document, a Person), but it always
keeps its own words, so deleting or switching off the thing it points at never breaks
the row. A **Grab list** sheet prints every row. The list is the household's own: it says
nothing about being safe or prepared, never tells anyone when to leave and starts with
"Follow current local instructions".

## What we chose
- **A new module, `modules/grab_list/`**, built on Lane B's draft
  (`workbench/drafts/grab_list/`, left for the lead to remove). One list, Things to take:
  what, when, an order, a printed Place, a private place, who carries it (People), an
  optional Stock item, an optional Document, and private notes.
- **Links are checked and never break a row.** The Place, Stock item and Person links
  clear when their record is deleted. The Document link is optional (`optional_requires`,
  decision 0115): Documents may be off, the link is then kept by its ID and cannot be
  changed or cleared until it is on again. The row's own name stays either way, and the
  sheet prints the row's words, never the linked record's name.
- **Privacy is per row, by which place field a row uses.** "Where it is (printed)" is an
  ordinary Place and prints. "Where it is, kept private" is a few words (Study, top
  drawer) that are private (`sensitive`, Only on this computer, `guard = "where_kept"`):
  it is never printed, never in the list, helper
  view or ordinary export, and shows only after Show. A Document row normally uses the
  private place. Notes are private by default. Nothing is copied from the linked
  Document, Stock item or Person (no number, notes or its own place), so a private
  record's details cannot reach the sheet through a row (decisions 0140, 0141).
- **No ID numbers or codes.** There is no field for a document number, code or copy;
  the help says a Document row says where the paper is, never what is on it.
- **The sheet reuses 0175's options:** three sections (Take first, Take next, Only if
  there is time), each `complete = true` (no 200-row cut) with a `count` ("2 things").
  Rows sort by the order number, blanks last. `group_by` is not used: it works on a
  link column and the grouping here is by priority, so it does not fit. The columns are
  name, place and carrier, so it opens without the private-sheet warning and folds into
  rows at 320px. A place prints as its full path (Hallway › Hall closet).
- **Not a helper's to suggest.** The list is `suggestions = false` and starts Only on
  this computer. A question asks who would take a row that has no carrier.
- **Example households:** Smith and Garcia each have four invented rows. Taylor has none.
- A new 320px browser check step, an outline icon, and tests for links, deleting a
  target, Documents off, privacy on the sheet, list, export and a helper read, and a
  complete print.

## Why we chose it
- A row that points at a record but keeps its own words follows the shipped optional
  link behaviour and avoids a broken row.
- Choosing a private place is one visible choice per row, with no hidden print setting.
- Reusing Stock's places gives one set of places with full paths.

## What else we considered
- **Copy the draft's model exactly** (typed source links to Pets and Medical kits, a
  per-print "include private locations" choice, review flags when a source moves).
  These need new core: a print-time choice, source-change review and per-row old/new
  values. Not built.
- **A single Place with a "print it" tick.** A sheet cannot show a column for some
  rows only without more core, so the second place field is the declarative answer.
- **A private place that links to a Stock place.** A private link column is not
  supported by the export test and helper paths, so the private place is plain words.
- **Link Pets and first aid kits.** Pets, Medical and People already hold them; the
  row's own words and an optional Stock item cover the common case. A later list can add
  links.

## What this costs us (the downsides)
- Only some of the draft's acceptance checks are met. Not built: "Linked record
  missing" wording on the row, a "Check location" word for a blank place (a blank
  prints empty), "N rows still need a carrier" on the sheet (the Needs attention page
  asks per row instead), old/new review when a source moves, a "Take first" ordering
  across groups, a page-2 marker, household name and review date on the sheet (the
  printed date is there), and links to Pets and Medical kits.
- A moved Document does not change a row: the household chooses the row's place.
- The private place is plain words, not a link, so it does not follow a moved Stock
  place. The printed list leaves it out, so a paper row may print with no place; the
  intro says so.
- The sheet cannot show a tick box column; households tick on paper.
- Any place name that a household makes ordinary prints; the choice is the household's.
- A helper allowed to read this list sees names, priorities and printed places.

## How hard it is to undo
Easy. Switch the module off in Settings (records are kept) or remove the folder.

## Questions for User 1
- Should the printed list have a choice at print time, "Include private places on this
  copy", with a preview of exactly what will print, as in the draft? It is not built.
  Today a household picks the private place per row.
- Do you want rows that link to a Pet or a first aid kit, with a prompt when the pet's
  owner or the kit's place changes?
- Should the sheet show a "Check location" word for a row with no place, and a count of
  rows with no carrier near the top?
- Should the list carry the household name and a "last reviewed" date, and a second page
  marker?

## We should revisit this if
- Households put papers in the printed place instead of the private one.
- People ask for tick boxes or a second page marker on the sheet.
