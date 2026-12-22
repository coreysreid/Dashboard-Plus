# 0340. Many named views, each up to twelve tiles

- **Status:** Accepted
- **Date:** 2026-12-22
- **Decided by:** Claude (technical decision delegated by User 1)

## In plain words
A household can now make as many of its own pages as it likes (up to twenty): a personal view, a family view, a pet
view, whatever it wants. Each has a name, an optional line saying what it is for, and up to twelve tiles on the same
card grid as the rest of the app. They are listed on **My views** and in the app menu. Every view made before this still
opens at the same address.

## What User 1 asked
On 22 December 2026: "the user should be able to create a custom view, and pin any of the tiles from within the app to
this view. Don't limit custom views to a single page either, they should have the ability to have a personal view
family view pet view if they wanted to, all custom." This is the first of three steps (0340 many views, 0341 Pin to a
view, 0342 who sees a view). Decision 0155 already allowed any number of views of up to three panels; this widens them.

## What we chose
1. **Up to twenty views, each up to twelve tiles.** `MAX_VIEWS` is 20 and `MAX_PANELS` is 12 (it was 3). A tile is a
   panel of 0155 and 0166, so a saved view keeps every panel it has and nothing is converted. Making a twenty-first view
   says "You have 20 views, the most there can be. Delete one to make another." Undoing the delete of a view is never
   refused because of the count.
2. **A purpose.** Core migration 0025 adds `purpose` (text, at most 100 letters, empty by default) to `core__views`.
   Existing rows get an empty purpose and nothing else moves. The purpose goes through the same fraud guard as the name
   (0141) and a refusal never repeats what was typed. A private view (one with a private source) hides its purpose
   as it hides its name ("Private view"); its edit box is blank and a blank save keeps the saved one.
3. **History and Undo keep working across the change.** A history line written before this has no purpose; Undo reads
   a missing purpose as empty, so every earlier Undo still works.
4. **Listed twice.** The My views index shows each view's name, purpose and what is in it. The app menu gains a
   **Your views** fold-out (a plain `<details>`, no script) when there is at least one view, listing each by name, a
   private view as "Private view". It wraps on a phone and has a visible focus like the other menu links.
5. **Same grid.** Tiles sit on the card grid of 0148 and 0155. Tables and charts keep the width 0155 gave them; a
   tile never scrolls sideways at 320px.
6. **Not in exports or helper reads.** Views are the household's own pages and sit in no export, backup list for helpers
   or helper read; this was already so and is now a test.

## Why we chose it
- It is what User 1 asked: several named pages, not one.
- Reusing the panel as the tile means no conversion, no second storage shape and no risk to an existing view.
- A cap of twenty views and twelve tiles keeps the menu and a view's page readable and bounded.

## What else we considered
- A separate `tiles` column beside `panels`: two lists on one page to order and explain, for no gain.
- No cap on views: an unbounded menu.

## What this costs us (the downsides)
- A view saved with more than three panels cannot be opened by the previous program version, which would refuse it.
  Nobody downgrades in normal use; the data is kept.
- Twelve tiles of tables on a phone is a long page. Each tile is a labelled card and Print is unchanged.

## How hard it is to undo
Medium. Lowering the caps again would leave views already over them; the purpose column can stay unused.

## We should revisit this if
- Households fill the twelve tiles or twenty views often, or find the menu fold-out crowded.
