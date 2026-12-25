# 0384. The new look on every page, for the 2.0 release

- **Status:** Accepted; the choices under "Decisions taken for User 1 to review (2.1)" are for User 1 to look at on the 27th.
- **Date:** 2026-12-24
- **Decided by:** User 1 (24 Dec 2026: the app felt "bland... unrefined", "design is a big part of trust", "Just like google apps or m365 apps", and "Implement recommend decisions based on previous answer and I'll review ... on the 27th"); Claude (how it is built, delegated by User 1)

## In plain words
Every page now looks like the new Home: a menu on the left, white and grey tiles that sit slightly raised, quiet grey buttons, one purple button for the one thing you are expected to do, red only for a risky action or a problem, and a yellow or red dot with a word for status. The pages that used to look different (the unlock page and the pages another device sees before it is paired) were still green and plain; they now match. Tables are cleaner, long lists keep their column names in view, and small spacing differences between pages are gone.

## What we chose
- **One look, everywhere.** Decision 0374 stage 1 is applied to every page, not only Home. An audit of the example households (Garcia and the others) in light and dark, at 360 and 1200 pixels, found the shared sheet already covered every page that has the menu, so the work was in the gaps below.
- **The stand-alone pages share the colours.** `unlock.html` and `device.html` cannot use the menu or `base.html` (they must work while records are locked, or before a device is paired), so they now include `_standalone.css`: the same colours, tile, buttons, red dot and focus ring as `_style.css`, with the Dashboard+ name in purple above a white tile. A test keeps the two colour lists equal.
- **A spacing scale instead of page by page margins.** About 450 inline `style="margin..."` attributes on 84 pages became shared classes (`mt-0`, `m-0`, `my-1`, `my-2`, `plain`, `strong`, `wrap-any` and a few more) built on five spacing steps in `_style.css`. Nothing moves; new pages use the names.
- **Tables.** A quiet grey header row (smaller, muted, always readable), clean rows with no line under the last one, even-width digits so numbers line up, and on a wide screen a long list scrolls inside its own frame so its header stays in view.
- **Controls.** Ticks and round choices use the one dark grey, disabled boxes look disabled, the focus ring shows on white, grey and dark, and every "Show more" line looks the same.
- **Nothing for "fine".** The tick marks on "Is my data healthy?" are gone: a good result is plain words, a problem is a red dot, a warning is a yellow one.
- **Unchanged:** wording, behaviour, print sheets (they stay plain black on white), the one red, the one purple rule, and the Read/Edit and detail-level features.
- **Test:** `tests/test_look_0384.py` checks the shared rules: stand-alone colours equal the shared ones, no emoji, no gold, no leftover inline margins, one title per page, at most one purple button per screen, and sticky list headings.

## Decisions taken for User 1 to review (2.1)
Where a choice was open, the recommended one was taken. Please look at each on the 27th.
1. **Stand-alone pages keep their own small sheet** (`_standalone.css`) rather than loading the full one. Reason: they must stay tiny and work before anything else loads. Cost: two colour lists to keep equal (a test does that).
2. **The "Open my records", "Pair this device", "Close now", "Download the certificate" and "Open Dashboard Plus" buttons are purple**, as the one expected action on their screen.
3. **Long lists scroll in a frame with the column names fixed on a wide screen** (not on a phone, where a second scroll area is awkward).
4. **Quiet grey stays the look of every secondary button**; no new button kinds were added.
5. **Print sheets stay plain** (no tiles, no colour), as in 0374.
6. **Tick marks for "fine" were removed** from the data health page, to match "nothing for fine".
7. **The two yellows are kept**: the bright status yellow, and the area pictures' own yellow. No gold anywhere, and no logo mark beyond the Dashboard+ name.
8. **Settings stays one long page of sections** for now; splitting it into tiles is a 2.1 idea that would change how people find things.

## Why we chose it
- User 1 judges the product by how it looks and feels, and asked for one polished design in 2.0.
- Sharing one sheet and a few shared names means a later change is made once.
- Fixing the gaps rather than redrawing pages keeps wording and behaviour exactly as tested.

## What else we considered
- Loading `_style.css` on the stand-alone pages: rejected, it carries the menu and Home rules they never use.
- Redrawing Settings as tiles now: left for 2.1 (see 8).
- Moving every page's own print rules into the shared sheet: left, they are small and work.

## What this costs us (the downsides)
- Two colour lists (`_style.css` and `_standalone.css`), guarded by a test.
- The scrolling list frame means a list is a scroll area inside the page on a wide screen.
- The utility classes use `!important` so they win over older page rules, as the inline styles they replace did.

## How hard it is to undo
Easy. The shared rules are in one block of `_style.css`; the stand-alone pages can go back to their own sheet by one include line; the class names can be put back as inline styles by a script.

## We should revisit this if
- User 1 finds a page that still looks different from the rest, or dislikes a choice listed above.
