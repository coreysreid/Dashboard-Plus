# Pictograms in Home headings and a possible module menu

**Batch 27 item 161, checked 5 December 2026** against `src/dashboard/web/templates/home.html:96–113`, `src/dashboard/web/home.py:7–90`, `src/dashboard/web/templates/base.html`, the 19 original SVGs in [icons/](icons/), [DRAWN.md](DRAWN.md), and the invented Smith Home captures from 29 November 2026. This is a **workbench mock-up**, not a shipped UI change. The source screenshots predate current main and are embedded unmodified in [PLACEMENT_MOCKUP.html](PLACEMENT_MOCKUP.html); the proposed cards beside them are HTML reconstructions, not altered screenshots. They carry illustrative invented counts and keep the screenshot's first-row area order.

## Exact proposed placement

| Place | Size and behavior | Keep from today's UI |
|---|---|---|
| Home area card `<h2>` | Inline one trusted SVG before `g.title`, 24×24px, 0.5rem gap, `flex-shrink:0`, with the heading text allowed to wrap. Select by `g.name`/module ID, never by the display title. | Keep the area heading's text, `id` and section `aria-labelledby`, card order, links, record counts and Add actions. The icon adds no link or tab stop. Do not add it to every list row, chart, status or Needs attention card. |
| A **future** module menu row, if Lane A chooses to build one | Decorative 20×20px SVG before the written module name inside one full-row link. At 16px the contact sheet showed several fine details becoming weak. Use a visible underline/border plus `aria-current` for the selected row. | The shipped top navigation in `base.html` has no module menu. The mock-up's menu panel is a proposed separate Areas list, not a claim that 19 module links already exist. Do not put nineteen icons into the current global header. |
| Print | Inherit black/current text colour; keep the written name even if icons are omitted. Avoid background fills as the only difference. | Keep Home's one-column paper card flow and existing sheet words. The mock-up paper panel rendered as a single page on A4 and Letter, but live Home print still needs checking. |

Use the existing local SVG path data as trusted static assets; render it inline so `currentColor` can follow ordinary, dark and forced colours. Every decorative SVG remains `aria-hidden="true" focusable="false"`, without a title, description, tooltip, extra accessible name or separate focus target. Do not derive SVG markup from household data. The heading/link's written name is the navigation cue; the outline must never mean “ready”, “safe”, “paid” or another status. If a symbol is ambiguous, change or omit it without replacing the name.

## What the mock-up actually checks

- [Desktop capture](captures/placement-desktop.png) compares an unmodified 1280px source crop with a three-column Home arrangement using 24px outlines beside People, Household stock, Home layout and Pets. The proposed frame is near full size; the reference crop is shown at half scale. This is a placement study, not pixel-identical current UI.
- [Phone capture](captures/placement-phone.png) compares the unmodified 320px source crop with the same first three headings. In Chromium at a 320×640 viewport the mock-up document width was **320px**; the three heading names stayed beside the 24px icons. Longer wrapping names and 200% text zoom remain acceptance checks. The source crop contains more list content than the simplified proposed cards.
- [Forced-colours emulation](captures/placement-forced-colours.png) used Chromium `forcedColors: active`: the proposed inline `currentColor` outlines and written names remained visible. The reference screenshot is a raster and does not change colours in that emulation. This is **not** a Windows high-contrast or Mac increased-contrast check.
- The [A4](captures/placement-print-a4.pdf) and [Letter](captures/placement-print-letter.pdf) mock-up PDFs each fit one page, with black outlines and unchanged names. They show the mock-up paper panel, not the shipped Home print route. The 19-icon [contact sheet](CONTACT_SHEET.svg) is a separate artwork check, not a live layout proof.

## Acceptance before moving this into shipped code

1. On fresh Smith, Garcia and Taylor Home pages at 320px, desktop and 200% text zoom, every enabled area heading still reads in the same order and wraps without clipping or document sideways scroll. Long regional/module names and switched-off modules do not break alignment. The icon map uses module IDs; a missing icon leaves the text untouched.
2. Keyboard tab order and target count are unchanged on Home. A screen reader announces each area heading once, with its full words and without SVG title or duplicated accessible name. If a module menu is later added, each row is one text-labelled link and one tab stop with an explicit current marker.
3. Test real Windows forced colours and Mac increased contrast, plus light/dark and monochrome. The outline may be omitted when it loses clarity; the text, focus marker and status words remain. Do not set `forced-color-adjust:none` merely to keep a brand colour.
4. Print current Home and affected sheets on A4 and Letter. Names, record rows and links remain readable if the icon prints black or is hidden; no card splits awkwardly and no extra page appears just for an icon. The mock-up's PDFs are a starting comparison only.
5. Ask a household to find People, Stock and a vehicle area with words visible. If icons slow recognition or look like status claims, keep text alone. A visual adoption needs Lane A's decision and a live UI/print pass; this draft does not alter `src/` or `modules/`.

Repository evidence checked 5 December 2026. Accessibility basis: W3C WCAG 2.2 Use of Color, Non-text Contrast and Focus Visible guidance previously checked 27 November 2026 in [PLAN.md](PLAN.md). No conformance claim is made here.
