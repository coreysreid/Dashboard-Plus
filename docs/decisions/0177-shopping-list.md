# 0177. The Shopping list: filled from Stock minimums, ticked in the shop, brought in through Review

- **Status:** Accepted
- **Date:** 2026-12-10
- **Decided by:** Claude (technical decision delegated by User 1)
- **Refines:** 0170 (Bring in a receipt), 0105 and 0164 (receipt lines on Review, Undo on Review)
- **From:** Lane B's draft `workbench/drafts/shopping_list/` (FLOW.md, NOTES.md, ACCEPTANCE.md), journey J2 in
  `docs/JOURNEYS.md`

## In plain words
Stock items, Stock in and out and Needs attention now lead to a **Shopping list**. **Add what is running low** puts
every Stock item that is below its Keep at least on the list, with how much would bring it back up, in the item's
own unit (2 tins at home, keep at least 6: buy 4 tins; 0.5 kg of rice against 2 kg: buy 1.5 kg). An item already on
the list is never added twice. The household can add any Stock item or a line in its own words ("Birthday
candles"), change an amount, take a line off (and put it back), tick lines off in the shop, and print a one-page
list. None of this changes Stock. When they get home, **We're home: bring these in** puts the ticked lines on
Review as one receipt; Stock rises only when they accept it there, and Undo works as for any receipt.

## What we chose
- **A core Stock page, not a declarative module** (`core/shopping.py`, `web/shopping_pages.py`,
  `templates/shopping.html`, `/shopping`). It works on whichever switched-on list declares Stock in and out and its
  items (`receipt_intake.tables`, as 0170 does) and the items' `running_low` watch, so nothing names the Stock
  module. One core table, `core__shopping_lines` (core migration 0015): a Stock item by its local id (with its name
  when added, shown if the item is later deleted) or the household's own words (80 characters at most), an amount as
  text, the unit that amount was written in, a tick, removed and the Review batch it was sent to. **No price column.**
- **Filling** (`fill_from_minimums`): each item with a positive Keep at least and an amount on hand below it, not
  already on the list, gets `Keep at least − on hand` in its own unit, as a decimal (nothing rounded to packs, never
  turned into grams or litres). A zero or blank Keep at least adds nothing. The page says "Nothing is below your
  chosen minimum. Add items if you want a list for this trip." when that is so (the draft's words).
- **Adding**: choose one of the household's Stock items, or type words. Words that are exactly one item's name
  (matched as 0170 matches: ignoring case, accents, punctuation, a bracketed size and a plural ending) become that
  item. An item or the same words already on the list are refused with "… is already on the list". Words holding a
  card, account or ID number are refused and never echoed (0141). Left blank, a low item's amount is the amount
  that reaches its Keep at least.
- **The list shows** each item's amount on hand and Keep at least now, grouped by Stock category ("Other things"
  for own words), and, when the household changed an amount and the shortfall since moved, "To reach your Keep at
  least now: 5 tins." beside their own figure, never over it (draft check 5). If an item's unit changes after its
  amount was written (Change unit, 0163), the line says so and cannot be brought in until the amount is typed again.
- **Ticking** is a button per line ("Tick" / "Got it", with "picked up <item>" for screen readers and
  `aria-pressed`), and "N of M picked up". It changes only the list.
- **We're home: bring these in** (`/shopping/home`): a check page ("Check what came home. Stock has not changed
  yet.") lists each ticked line and what it becomes on Review, with the day shopped (today filled in, the household's
  date style, a later day refused) and an optional shop, checked exactly as Bring in a receipt checks them. **Send to
  Review** calls 0170's `proposals.stage_receipt` with a new fixed source name `/shopping-list`: an item line is a
  bought Stock in for that item, amount and day; a line in own words is matched by exact name only for an item
  counted in its own units (tins, packs), so "2" is never taken for 2 kg; anything else is an unmatched receipt line
  with its amount as a hint, for Choose item or Skip line on Review (0105). Every row is dry-run first. Review says
  "Your shopping list" and "You brought these in from your shopping list…", the repeat-receipt check and Undo after
  Accept (0164) work unchanged, and the history names "You". The lines are marked sent **in the same transaction**
  that puts them on Review, so a second press, a refresh or another window sends nothing.
- **Unticked lines stay** on the list. "Take ticked lines off without bringing in" clears ticks without touching
  Stock (it asks first).
- **Printing** (`/shopping/print`): the lines with a pen box each, grouped, in two columns, the date printed, no
  buttons; fits one page for most lists and 320px on a phone.
- **Sharing (0140):** the list is kept **on this computer only**. It is a core table, so it never enters the change
  log or the export, and it is not on What your other computers get. The page says so.
- **Helpers: left out.** Review accepts helper suggestions as records of a module's lists; a shopping line is not
  such a record, so a helper suggestion cannot become one without a second kind of Review row. Helpers can still
  suggest Stock ins as before. The helper API has no route to the list.

## Why we chose it
- The list needs things no declaration offers (fill from a watch, a tick that is not a record change, a hand-off
  to Review that marks lines sent atomically), so a declarative table would still need all of this core code, plus a
  new contract for core to find "the shopping table", generic add and edit forms that know nothing of units, and a
  sharing rule. A core page over the existing Stock contracts is the smaller design and matches 0170.
- Reusing 0170's Review path keeps one way into Stock, with its repeat check, group rules and Undo. A tick in a shop
  is a plan, not a purchase (the draft's rule), so Stock must not rise until a person accepts.
- Keeping the amount's unit with the line means an amount is never silently read in another unit.

## What else we considered
- **A `shopping` table in the Stock module:** History, Undo and sharing for free, but every tick would be a record
  change in History and the change log, helpers could suggest lines as records, and core would still need a way to
  find it. Rejected as larger and noisier.
- **Adding to Stock straight from the list:** one step fewer, but a second way into Stock without Review's checks;
  the draft and the brief both rule it out.
- **The draft's full trip model** (splitting one line over two dates and places, choosing an existing batch,
  aisles per shop, a trip commit with conflict-aware Undo): Review already starts a new batch per accepted Stock in
  and has its own Undo (0164), so a first version needs none of that machinery. Splits, batch choice, use-by dates, places and aisles
  are left for later (open questions below).
- **Storing prices:** not needed for a list, and private; Review is still the one place to type a price (0133).

## What this costs us (the downsides)
- One line becomes one Stock in on one day: two tins with different use-by dates come in as one new batch, and the
  household sets dates and places on the batch afterwards (or uses Stock in by hand). Draft checks 9, 13 and 14 are
  not met.
- No aisles: lines are grouped by Stock category only (draft check 3).
- A removed or brought-in line keeps no History entry, and the list cannot be shared to another computer.
- Lines sent to Review leave the list; if the household rejects them on Review, they add them again (Add what is
  running low puts low items back).
- Ticking needs a page load per tick (no script), which is slower on a poor connection in a shop; the printed list
  is the fallback.
- Choose item on Review adds a line's Stock in outside 0164's Undo, as for a typed receipt (unchanged from 0105).

## How hard it is to undo
Easy. Remove `web/shopping_pages.py`, `core/shopping.py`, the template, the blueprint line in `app.py` and the links
in `grid.html` and `attention.html`; leave migration 0015 (an unused table) in place. `/shopping-list` batches
already on Review keep working because `typed_receipt` still accepts the name; drop it only once none are waiting.

## We should revisit this if
- Households want to split a line across dates or places, or pick aisles per shop.
- Two people want the same list on two computers or phones.
- Households ask a helper to add to the list.

## Open questions for User 1
1. **Sharing:** should the list travel to your other computers (a sharing choice, starting "Only on this
   computer"), so User 2 can tick on another device?
2. **Aisles:** is grouping by Stock category (Pantry, Water, …) enough, or do you want your own aisles per shop?
3. **Dates and places when bringing in:** should "We're home" ask for use-by dates and where each item went, and let
   one line be split over two batches (the draft's full trip), or is setting them afterwards fine?
4. **Helpers:** should a helper be allowed to suggest lines for the list? That needs a new kind of Review row.
5. **Pack sizes:** the list never turns 1.5 kg into "two 1 kg bags". Would a remembered pack size per item help?
