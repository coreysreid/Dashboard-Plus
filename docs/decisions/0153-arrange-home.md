# 0153. Arrange Home

- **Status:** Accepted
- **Date:** 2026-11-29
- **Decided by:** Claude (technical decision delegated by User 1)

## In plain words
Home is now one set of cards across the whole screen (several side by side on a big monitor, one under another on
a phone). **Arrange Home** lets the household put those cards in the order they want, hide the ones they never look
at and make a card one, two or three columns wide, the same way as **Arrange this page** on a pet's or person's page.
**Put back as it was** returns to the usual Home. Home says exactly what it said before; only the layout can change.

## What User 1 asked
A dashboard that "maximise[s] the users screen size", with sections they can move. Decisions 0148 and 0149 did this
for record pages and left Home for later (0149 point 7), because Home was built in three separate containers whose
cards mostly had no stable name, and some cards only appear when there is something to say.

## What we chose
1. **One list of cards.** `home.home_cards` lists Home's cards in today's order: Start here, Helpers, Have you
   thought about…?, Things to do, each log of the day (Food put out today), Your home, each days-of-cover card, Needs
   attention, then one card per area (household areas first, then A to Z, as 0056). They are written into one
   `.cards` grid, the same one record pages use (0148): the full width (`body.wide`, 160rem), auto-fill columns of
   at least 22rem, one column on a phone, no dense packing. The "Look after what your household has" heading, the
   lead, backup lines, the data file line and module problems stay outside the grid and cannot be hidden.
2. **Stable keys that never depend on what a card says.** `start-here` (whichever list it offers), `helpers`,
   `questions`, `things-to-do`, `daily:<list>`, `my-home`, `supplies:<list>`, `needs-attention` and
   `area:<module>`. An area is keyed by its module's name, not its title, so a renamed title keeps its place; Money is
   `area:money`. Each card is a `section` named by its heading, with `data-card` set to its key. The ids other pages
   and checks look for are kept (`to-do`, `my-home`, `daily-<list>`, the `area-<module>` heading); cards that had no id
   now have one (`start-here`, `helpers`, `asked`, `supplies-<list>`, `needs-attention`, `home-area-<module>`).
3. **The same table, code and buttons as 0149.** No migration: `core__page_layouts` with page kind `home`. `POST
   /arrange-home` takes one press (Move earlier, Move later, Hide, Show, Width 1, 2 or 3) and `POST /arrange-home/reset`
   is Put back as it was; both are plain forms with the session token, work with the keyboard and with scripts off,
   and come back to the same card. The Move, Hide, Width and Show forms are now one shared template piece
   (`_arrange.html`) used by record pages and Home, so the two cannot drift apart. History lines go to `core__audit`
   as in 0149.
4. **Cards that come and go keep their place.** A card that is not on Home now (nothing needs attention today, a
   module switched off, no suggestions waiting) is kept in the saved layout, and a later press saves its place among
   the others too: `page_layouts.change` now writes the whole order, absent cards included, rather than only the
   cards on the page. So it comes back exactly where it was, not merely somewhere near its old number. This also
   applies to record pages, where 0149 already promised it. A card never saved (a module switched on for the first
   time) appears straight after the card it follows by default. A press for a card that is not on Home changes
   nothing.
5. **Hiding Needs attention leaves one line.** When it is hidden, Home keeps "Needs attention is hidden on Home. See
   what needs attention · Arrange Home to show it again", and the arrange view says what the card is for, as Details
   does on record pages.
6. **The Tidy sensitive details notice** (0141) is a notice, not a card: it now sits above the cards, where it is
   seen first, and cannot be hidden. This is the only thing that moved by default.
7. **Order is page order.** The cards are written in the arranged order, so a screen reader, the Tab key and print
   follow it. The browser check arranges Home with the keyboard, reloads, checks the width at 1600px, one column and
   no sideways scroll at 320px, that Tab meets the cards in the arranged order, then puts it back.

## Why we chose it
- It answers "use the screen" and "move sections" on the page the household sees most, with no new table and no new
  kind of control to learn.
- Keys by what a card is, not by what it says, so a layout survives the data changing every day.
- Saving absent cards' places is what makes Home's coming-and-going cards behave; without it, a card that was away
  while others moved would come back in a surprising place.

## What else we considered
- **Keeping three containers and arranging each.** Less change, but the household could not put an area above Needs
  attention, which is the point of arranging.
- **Making the Tidy notice a card.** It could then be hidden, and a warning about sensitive details should not be.
- **Keys by title (`area:Pets`).** Readable, but a renamed module or a translated title would lose its place.
- **Leaving 0149's position numbers as they were.** Simpler, but an absent card could come back one place off.

## What this costs us (the downsides)
- Home's areas used a slightly narrower grid (19rem); on a mid-sized screen there may be one column fewer of areas.
- Home now does all its reading again for each Arrange Home press (counts, attention, questions). It is the same work
  as opening Home, so a press takes about as long as loading Home.
- A hidden card is listed under Hidden on Home only while it is there; a hidden card with nothing to say today (an
  empty Needs attention) is not listed until it has something to say.
- The layout is per computer and shared by both people, as in 0149.

## How hard it is to undo
Easy. Render `layout.shown` in the default order (skip `arrange_pages.lay_out_home`) and remove the Arrange Home
button and the two routes; saved `home` rows can stay unused or be deleted with one statement.

## We should revisit this if
- User 1 or User 2 want different Homes for each person.
- Households hide Needs attention and then miss what it said.
- Many presses to arrange Home become a complaint (then drag and drop over the same forms moves up).
