# 0227. Drag a card into place when arranging a page

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0149 (Arrange this page), 0153 (Arrange Home), 0156 (widths), 0139 (scripts only from files),
  BACKLOG 2026-11-28 ("drag and drop later")

## In plain words
On **Arrange Home** and **Arrange this page** a card can now be dragged with the mouse and dropped where it should
go. Dropping it on the left half of another card (or the top half, when the cards are in one column) puts it just
before that card; the right or lower half puts it just after. A line in the page's accent colour shows where it will
land. Each drop is saved straight away, like a press, and the page comes back with the cards in their new order.
The buttons stay exactly as they were, so the keyboard, a screen reader and a browser with scripts off all still work.

## What we chose
1. **One more kind of press, `place`.** The arrange form takes `do=place` with `before`, the key of the card to land
   in front of, or nothing for "after the last card". `page_layouts.change(..., before=)` moves the card there among
   the cards shown; hidden cards and cards not on the page just now keep their places, exactly as for Move earlier
   and later. A drop where the card already is saves nothing and writes no history line; any other drop writes one
   line that says `placed`.
2. **A small script file, `static/arrange-drag.js`,** loaded only in arrange mode. It makes each card draggable and,
   on a drop, sends the same hidden fields as that card's buttons (the session check, the record and the card) plus
   `do=place` and `before`, as an ordinary form. It never changes the page itself or asks the program in the
   background, so the page a person sees is always the one the program drew.
3. **A drop on a card hidden or gone since the page was drawn changes nothing**: the page simply comes back as it is
   now, as for a press on a card that has gone.
4. **Tested** by the layout rules, the form on a pet page and on Home, the script only in arrange mode, and a real drag
   on Home in the browser check.

## Why
User 1 asked on 2026-11-28 for a grid "where I can move subsections"; 0149 and 0153 gave buttons and left drag and
drop for later. With more cards on Home (Noticed, This week at a glance, My views), moving a card from last to first
took many presses. A drag does it in one, and reusing the same form keeps one way of saving and one history.

## What else we considered
- **A drag library.** More features (touch, animation), but a new dependency for a page used now and then. Not now.
- **Reordering the cards in the page without a reload.** Smoother, but the page could then differ from what was
  saved, and the order a screen reader meets would need care. A reload is quick here and always right.
- **Sending the whole new order.** Simpler to describe, but a page drawn before a card came or went could then undo
  someone else's change. Placing one card before another changes only that card.

## Downsides
- HTML drag and drop does not work with a finger on most phones and tablets; there the buttons remain the way.
- The card's whole box is the handle, so text inside a card cannot be selected while arranging.

## How hard to undo
Easy. Remove the script tag and `do=place`; layouts saved by a drop are ordinary layouts.

## Revisit if
- People arrange mostly on a phone or tablet: add touch dragging or a "Move to…" choice.
- A page gains so many cards that dropping needs the page to scroll while dragging.
