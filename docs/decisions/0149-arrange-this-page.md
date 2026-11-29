# 0149. Arrange this page

- **Status:** Accepted
- **Date:** 2026-11-28
- **Decided by:** Claude (technical decision delegated by User 1)

## In plain words
On a pet's, person's or car's page, **Arrange this page** lets the household put the cards in the order they want,
hide the ones they never look at, and make a card one, two or three columns wide. The layout is the same for every
page of that list (all pets share one), it is saved straight away, and **Put back as it was** returns to the usual
layout. Nothing about the records themselves changes.

## What User 1 asked
On 28 November 2026: "do we have a flexible grid in the works? where I can move subsections or create custom layouts
and tables". Decision 0148 made record pages read first on a card grid and named this as stage 2.

## What we chose
1. **One table, core migration 0012.** `core__page_layouts` (page kind, card key, position, hidden, width,
   updated at), one row per card once the household changes anything for that kind of page. The brief called it
   `page_layouts`; core tables carry the `core__` prefix. Only page kinds and card keys are kept, never a record's
   value. A page kind is `record:<list>`, such as `record:pets__pets`. Width is stored only when it differs from the
   card's own width, so a card follows the program if its own width changes. Each change, and each reset, is a line
   in `core__audit` (table `core__page_layouts`, record 0, actions `page_layout` and `page_layout_reset`) with the
   layout before and after, the same pattern as sharing choices (0140).
2. **Stable card keys.** Each card says what it is and, where a page can have several, which list it comes from:
   `summary`, `batch:<list>`, `stocktake`, `chart:<list>`, `daily:<list>`, `calendar:<list>`, `bars:<list>:<key>`,
   `timeline`, `under:<list>`, `details`, `history`. They are the `data-card` attribute of each card (0148 had only
   the kind). The page ids (`sec-chart-1`, `sec-details`) are unchanged, so links and Skip to still land.
3. **What the household can do**, all as ordinary buttons in ordinary forms that post with the session token and work
   with only the keyboard and with scripts off (0139): on every card, **Move earlier**, **Move later** (only where
   there is a card to pass), **Hide**, and **Width: 1 2 3** (the current width is marked `aria-pressed`). Each button's
   name says which card, such as "Move Details earlier". Hidden cards are listed at the bottom under **Hidden on these
   pages**, each with **Show**. **Done** goes back to the page; **Put back as it was** forgets the layout. After each
   press the page comes back to the same card.
4. **Order is page order.** The cards are written into the page in the arranged order, so a screen reader, the Tab
   key and print follow it; Skip to also follows it and leaves hidden cards out. There is still no dense packing.
5. **Widths never make the page scroll sideways.** Two and three columns take effect only where they fit
   (two from 50rem, three from 75rem); a three-column card is two wide in between and one on a phone.
6. **Changes to the page are safe.**
   - A saved key that is not on the page now (a module switched off, a list gone) is ignored and kept, so the card
     comes back where it was if the module is switched on again.
   - A card that is not in the saved layout (a new chart, a module switched on) appears in its default place: after
     the card it follows in the program's own order.
   - A press for a card that is not on the page changes nothing; a choice that is not offered is refused (400).
   - Hiding a card only leaves it out of the page. A private detail inside it is still a Show button wherever it is
     shown, and a hidden card is listed by its title only, so nothing of it is in the page.
   - Details may be moved. When it is hidden the arrange view warns that it lists what is not filled in yet, and the
     page keeps one line: "Details is hidden on these pages. Not filled in yet: …", with Edit and Arrange this page.
   - A private list (0121) has no read view, so it has nothing to arrange (404).
7. **Home is left for later.** Home's areas are built in three separate containers (the top cards, Needs attention
   and the areas by module), mostly without headings that name them and without stable keys; some appear only when
   there is something to say (Start here, Helpers, Tidy). Arranging it well means rebuilding Home as one card list
   first, which is its own change. The same table and code take a page kind `home` when that is done.
8. **No drag and drop yet.** The buttons do everything; a small drag script in `static/` can be layered on top later
   and would post the same forms.

## Why we chose it
- It answers User 1's "move subsections" with the least new machinery: one small table and cards that already had
  a place on the grid.
- Per list rather than per record: a household arranges "pet pages" once, not each pet; a per-record layout would
  also leave new records looking different from the others.
- Plain forms keep the protections the program already has (the session token, the Content-Security-Policy) and work
  for keyboard and screen-reader users, which a drag-only design would not.

## What else we considered
- **A layout per record.** More flexible, but every new pet would start unarranged; it can be added later as a page
  kind `record:<list>:<id>` that falls back to the list's.
- **Keeping the layout in core__settings as one JSON value.** No migration, but no checks on each card's width or
  hidden flag, and a change would rewrite every list's layout at once.
- **Drag and drop first.** Quicker to use with a mouse, but it needs a script and a fallback anyway; the fallback is
  what we built.
- **Forgetting unknown keys on save.** Simpler rows, but a module switched off and on again would lose its place.

## What this costs us (the downsides)
- The layout lives on this computer. It is not in the sync change log, so a second computer starts with the usual
  layout until sync stage 2 decides whether layouts travel.
- A layout is shared by both people in the house; if they want different pages they have to agree.
- Each press reloads the page. With many cards, arranging takes several presses.
- A card's width choice applies on wide screens only; on a phone every card is one column, which may surprise.
- History lines for layouts are stored but not yet shown on any page.

## How hard it is to undo
Easy. Leave `arrange_pages.lay_out` out of `pages._render_form` (pass the cards straight through) and remove the
Arrange this page button; the table can stay unused, or a later core migration can drop it.

## Later stages
- **Stage 3, household-built pages and tables.** Lane B's plan (`workbench/drafts/my_views/`, batch 24 item 133) comes
  next on top of this: a view is a page kind of its own whose cards the household chooses, then arranges with the same
  table, keys and buttons.
- **Home**, once its areas are one list of cards with stable keys (point 7).
- **Drag and drop** as a small script over the same forms.

## We should revisit this if
- User 1 or User 2 wants a different layout for one record, or for each person.
- Households hide Details and then miss what is not filled in.
- Many presses to arrange a page become a complaint (then drag and drop moves up).
