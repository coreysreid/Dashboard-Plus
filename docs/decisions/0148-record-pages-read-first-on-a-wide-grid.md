# 0148. Record pages read first, on a wide grid

- **Status:** Accepted
- **Date:** 2026-11-28
- **Decided by:** Claude (technical decision delegated by User 1)

## In plain words
A pet's, person's or car's page now opens on a summary you can read at a glance: what it is, the latest weight
or reading with the change since the one before, and what is coming up. Charts, calendars and history sit beside
it as cards that fill a wide screen (three or four across on a big monitor, one on a phone). The form only opens
when you press **Edit**, and each card keeps its own small Add button, such as "Add to weigh-ins".

## What User 1 asked
After testing the Windows build (28 November 2026): navigation is clunky, a pet's or person's page is a long scroll,
it "feels write oriented not read oriented"; to see the pet's weight you scroll past a form asking for the name and
microchip number; perhaps a Read/Write toggle at the top; use more of the screen; is a flexible grid with movable
sections and custom layouts and tables planned?

## What we chose
1. **Read first.** `GET /t/<table>/<id>` shows the record read only. `GET /t/<table>/<id>?mode=edit` shows the form.
   The form still posts to the same address with the same session token, so nothing about CSRF, the
   Content-Security-Policy (0139) or the saved-record checks changed. After **Save changes** the page goes back to the
   read view with the same "Saved." notice. A refused save (problems or a gentle check) stays on the form with the
   error summary focused as before. A new record and a private record after its Show (0121) are still the form.
2. **The summary card**, built from what modules already declare, never per module:
   - the facts are the list's own columns (`labels.toml` `list`, the same ones the grid shows), filled-in ones only,
     the name left out because it is the heading;
   - a watched date of the record itself (`watch.expiring`, such as Vaccinations due by) says how far off it is
     ("Overdue since 11/23/26 (5 days ago)");
   - the latest value of every dots chart that links here (`chart` in `tables.toml`):
     "Weight 3.8 kg on 10/29/26 (down 0.3 kg)". The change is given only where the chart declares `change`, only
     against the reading before in the same unit, and nothing is converted;
   - **Coming up**: the three soonest watched dates of records that link straight here, at any distance, such as a
     pet's next flea treatment or a car's insurance renewal (`watch.coming_up`). A private list or private date is
     never read for this;
   - a private fact is a Show button exactly as on the list (0123, 0134); its value is never in the page.
3. **Order, generic by kind of card**: Summary, then an item's batches and stocktake, then charts, today's log,
   calendars, bars, the timeline ("What happened"), lists of linked records, and last **Details** (every other
   filled-in field, short ones first and notes last, plus "Not filled in yet: …" with a link to Edit) and
   **History**. The microchip number, birthday and notes therefore sit at the end. No module needed an ordering hint,
   so none was added.
4. **Cards on a grid that uses the screen.** Record pages (read view) and Home drop the 64rem limit (it becomes
   160rem). Cards sit in `grid-template-columns: repeat(auto-fill, minmax(min(100%, 22rem), 1fr))`: four columns at
   1600px, one at 320px. Summary, charts, calendars and linked-record tables take two columns from 50rem up. No
   dense packing: what is read aloud is what is seen, in page order. Every card is a `section` named by its heading,
   the Skip to links (0144) now also reach Details and History, and print puts the cards one under another.
5. **Quick add stays one click away.** The Add button for a chart's list sits in that chart's card, a linked list's
   in its own card, the feeding log keeps Add food, the dose panel keeps Record a dose. Any other Add buttons sit
   beside Edit at the top (more than four fold under one "Add something linked…", as 0135 decided). Delete moves to
   the edit view.
6. "Fill this in" on Needs attention now opens the form at the missing field (`?mode=edit#f-vet`).

## Why we chose it
- It answers the complaint directly: the weight is at the top, the form is gone until wanted.
- `?mode=edit` keeps one route, one form handler and one set of protections; a separate edit route would have
  doubled the code that checks a saved record.
- Everything comes from declarations the modules already have (`list`, `watch`, `chart`), so every module, a
  promoted draft included, gets a sensible summary with no new keys to learn or check.

## Why there is no global Read/Write toggle
User 1 suggested one. With pages that read first and an Edit button one click away, a toggle would be a second way to
reach the same form, and a remembered "write mode" would bring back the long form-first pages for whoever left it on,
or surprise the other person on the same computer. A per-page Edit button is also clearer for a screen reader and
for a link from elsewhere ("Fill this in" lands straight in the form). If a household often edits many records in a
row, the list's own grid is the better place for a quick-edit mode, and that can come later.

## What else we considered
- A new `summary = [...]` key per table: more precise, but every module would need it and the checker would need to
  know it; the `list` columns already say what matters most, so this waits until a page shows a wrong fact.
- Opening the form inline in the read view with a script: would need focus juggling and a page script for something a
  plain link does without one.
- Dense grid packing to close gaps: it reorders cards visually away from the reading order (0135).

## What this costs us (the downsides)
- Editing a record now takes one more click, and Delete is one more click away.
- A wide grid can leave a gap at the end of a row when a two-column card does not fit.
- The summary chooses facts from `list`, which was written for the grid: a list column that only makes sense in a
  table would show in the summary too.
- Browser checks and tests that read a form's values from a record page now open `?mode=edit` first.

## How hard it is to undo
Easy. `editing=True` by default in `pages._render_form` brings back the form-first page; the CSS grid is a few lines in
`base.html`, and `record_page.py` and `watch.coming_up` can be left unused.

## Later stages
- **Stage 2, "Arrange this page"** (move cards up or down, hide or show them, choose one to three columns of width,
  with buttons and the keyboard, saved per kind of page, such as all pet pages, with Reset to default): not built
  yet. It needs core migration 0012 for a small `page_layouts` table (page kind, card key, position, hidden, width),
  and other work in flight may also claim 0012, so it is left for its own change. The cards already carry a stable
  `data-card` key and sit in page order, so an arrangement only has to reorder, hide or widen them.
- **Stage 3, household-built views**: Lane B's plan for views with the household's own panels and tables
  (`workbench/drafts/my_views/`, batch 24 item 133) builds on this grid: a view is a page of these same cards, chosen
  and arranged by the household instead of declared by a module.

## We should revisit this if
- User 1 still finds a record page a long scroll on a phone, or keeps pressing Edit only to read something that the
  summary should have shown.
- A module's summary shows a fact that means nothing out of its table.
