# 0169. A small outline beside each area's name on Home

- **Status:** Accepted
- **Date:** 2026-12-09
- **Decided by:** Claude (technical decision delegated by User 1); three acceptance checks are still to do with User 1, listed below

## In plain words
Each area card on Home (People, Household stock, Pets and the rest) now has a small line drawing beside its name, to help the eye find an area. The name is still there, unchanged, and is still what a screen reader says; the drawing is only a hint. It takes the colour of the words, so it follows dark mode, high-contrast settings and prints in black.

## What we chose
- **Artwork.** Lane B's 19 outlines (`workbench/drafts/graphics/icons/`, `DRAWN.md`) are promoted as they are into `src/dashboard/web/icons/`, one `<module ID>.svg` each. They were drawn by Lane B for this project: original work with no outside artwork, logo, font or icon set, so no third-party licence applies. Each is a 24 x 24 outline, `fill="none"`, `stroke="currentColor"`, `aria-hidden="true" focusable="false"`, with no text, title or link.
- **Placement**, following Lane B's placement study (`workbench/drafts/graphics/PLACEMENT.md`): only in each Home area card's `<h2>`, at 24px, before the name with a .5rem gap; the name sits in its own `<span>` and wraps beside the outline. The heading's `id`, the card's `aria-labelledby`, card order, links, counts, Add buttons and tab order are unchanged; the outline adds no link and no tab stop. Not in list rows, charts, status or Needs attention cards, nor in the global header.
- **Inline, through one template function.** `web/module_icons.py` reads the files once, checks each is a plain outline (only shape elements; no `href`, `url(`, style, handler, entity, comment, text or title; must use `currentColor` and be `aria-hidden`), adds `class="area-icon" width="24" height="24"` and returns it as trusted markup. `module_icon(g.name)` is a Jinja global used in `home.html`. Inline is needed for `currentColor` to follow the text (an `<img>` cannot), and needs no change to the Content-Security-Policy of decision 0139: nothing is fetched and nothing runs. The SVG markup comes only from these program files, never from household data.
- **Each module maps its outline by its ID**, never by its display title. A module with no file shows its name alone; `WITHOUT_ICON` names modules that go without one on purpose (none today). A test fails if a shipped module has neither, or if an outline names a module that does not exist.
- **Colour and print.** `.area-icon` inherits the heading's colour, so dark mode and forced colours (Windows High Contrast) recolour it with the words; no `forced-color-adjust: none`. In print it is set to black, as the study asked; it is not hidden.
- **Checks.** `tests/test_module_icons_0169.py` (every shipped module has an outline or is deliberately without one, each outline is decorative and in the text colour, an unsafe outline is refused, headings read their name alone, the policy still holds). `tools/browser_check.js` `checkHomeIcons`: at 320px every outline is 24 x 24 beside an unchanged name, hidden from screen readers, drawn in the heading's colour, with no sideways scroll; the same under Playwright `forcedColors: 'active'`; black under print emulation; and the sweep's usual no console errors and no refused requests.

## Still to check with User 1 (the study's open acceptance gates)
1. **Real Windows forced colours** (a High Contrast theme on a Windows computer), not only Chromium's emulation.
2. **Mac increased contrast** (System Settings, Accessibility, Display).
3. **Household recognition**: ask User 1 or User 2 to find People, Household stock and a vehicle area with the words visible. If an outline slows them down or reads like a status ("ready", "paid", "safe"), drop that outline (delete its file or add the module to `WITHOUT_ICON`) and keep the words.
Also still to look at: Home printed on A4 and Letter from the live page, and 200% text zoom with the longest area names.

## Why we chose it
- The study asked for exactly this, and its mock-ups at 320px, forced colours and print kept every name readable.
- Inline SVG in the text colour is the only way the outline follows dark mode and forced colours without a second set of files.
- One map by module ID keeps a new or regional module safe: no file, no outline, nothing breaks.

## What else we considered
- **Static files under `/static/` shown with `<img>`.** Allowed by the policy, but an `<img>` cannot use the page's `currentColor`, so it would stay one colour in dark mode and forced colours.
- **An `icon` key in each `module.toml`.** Puts artwork choice into the module contract and the loader for little gain; a file named by the module ID is simpler and a module (or a draft) can add one later.
- **The 20px module menu** the study sketched: out of scope; there is no module menu today.

## What this costs us (the downsides)
- Nineteen small SVGs ride inside every Home page (a few hundred bytes each, only for the areas shown).
- Recognition is untested with a household; an outline that confuses will need removing.
- The outline at 24px beside a heading that wraps to three lines at 320px sits at the top line, which is intended but slightly looser than a single-line heading.

## How hard it is to undo
Easy. Remove the `{{ module_icon(g.name) }}` call in `home.html` (or delete the files); the names and everything else stay as they were.

## We should revisit this if
- User 1 or User 2 find an outline slows them or reads as a status: drop that outline.
- A live Windows or Mac contrast check shows an outline disappearing: drop it or thicken its stroke.
- A module menu is built: reuse these files at 20px, with the study's notes on fine details.
