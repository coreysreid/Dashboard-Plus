# 0341. Pin to a view

- **Status:** Accepted
- **Date:** 2026-12-22
- **Decided by:** Claude (technical decision delegated by User 1)

## In plain words
A card or chart anywhere in the app can be pinned to one of the household's own views. Press **Pin to a view**, choose
a view (or **New view** and a name) and press **Pin it**. It works without JavaScript, can be undone straight after, and
the tile can later be moved or removed from the view. A view remembers only where the tile came from, never what it
says, so nothing private or about health is copied into it.

## What User 1 asked
"The user should be able to create a custom view, and pin any of the tiles from within the app to this view." (22 December
2026, step 2 of 0340 to 0342.)

## What we chose
1. **A plain pin page.** `GET /pin?tile=...&back=...` lists the household's views (a full one, or one that already has the
   tile, is shown but cannot be chosen) and **New view** with a name; `POST /pin` adds the tile. Both are ordinary forms
   with the session token. `back` is only ever a path on this program. A tile that cannot be pinned is a 404. The page is
   in `PAGE_HELP`, the Help link samples and the browser check.
2. **Where the control is.** On Home's cards for Things to do, Needs attention, This week at a glance, Noticed in your
   records, Last month, Your home, Days of supplies (Stock) and each area; on the Needs attention, Things to do and Days
   of cover pages; and under a dots chart and a per-record bars chart. It is left off while arranging Home.
3. **Only a reference is stored.** A pinned Home card is the tile `{"kind": "card", "key": "needs-attention"}` (the
   key of Home's card, decision 0153; `supplies:<list>` and `area:<module>` for those) and nothing else. A pinned chart is
   the same choices-only panel decision 0155 already stores: the display, the record it is about (local number and permanent
   ID) and the period. No reading, total, rendered text or private value is saved. A key is checked against a short
   fixed list and the household's switched-on lists, so it cannot name anything else.
4. **Drawn when the view is opened.** A card tile is drawn by the same template part Home uses (`_home_tile.html`, moved
   out of `home.html` so there is one body for both), from the same data, with the same words. A chart tile is drawn by
   its source's own code with its Show rules (0155). A card with nothing to say today (Home leaves such a card out) keeps
   its place in the view and says so in words, with a link to its page.
5. **Private stays private.** The Home cards pinnable here are the ones Home already shows without a Show; none is
   from a private list (0120). A pinned private display (medicine doses, for example) is still stored as choices only and
   drawn closed with its Show, as in 0155. The pin link is not offered under a private display.
6. **Undo, move, remove.** Pinning is one history line on the view (the pattern of 0140 and 0155) and the page it lands on
   offers **Undo**. **Change this view** lists every tile with **Move earlier**, **Move later** and **Remove** (Arrange this
   page, decision 0149); a pinned card has no Change because it has no choices. A repeat of the same tile, or a thirteenth
   tile, is refused in words. A new view made by the pin form uses the usual name guard (0141) and never echoes a refused
   name; undoing the pin leaves the new, empty view (delete it from My views).
7. **Tile kind `card`** is added to the saved definition. A view holding one is not read by a program older than this one.

## Why we chose it
- It is "pin any tile from within the app" without a second place to keep data: the view stays a list of references.
- One shared body for Home and views means a pinned card can never say something its own card does not.

## What else we considered
- Storing a snapshot of the tile: it would copy private values and go stale.
- Pin buttons that need JavaScript or a pop-up: not usable by Tab key alone or without script.

## What this costs us (the downsides)
- Only a short list of Home cards can be pinned at first; more can be added by giving each a key and a home in `FIXED`.
- Drawing a pinned card asks Home for all its cards, so a view with a card tile opens a little slower.
- Several private views show as "Private view (number N)" in the pin list, since their names are hidden by 0155.

## How hard it is to undo
Easy to hide (remove the links); pinned tiles are plain references and can stay unused in saved views.

## We should revisit this if
- Households ask to pin something not listed, or a pinned tile ever needs a value stored to be drawn.
