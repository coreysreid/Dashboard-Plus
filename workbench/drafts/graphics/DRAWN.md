# Original module outlines: drawing and review notes

**Draft artwork, not shipped.** Drawn and checked **30 November 2026** against the 19 directories in `modules/`, the existing [visual plan](PLAN.md) and the repository's current module names. The icons use no household data, external artwork, logos, font, remote asset or status colour. They sit beside written names and should be decorative (`aria-hidden`, not an icon-only control).

## What each outline means

| Area | Outline | Read it with the name; it does not say |
|---|---|---|
| Bills and insurance | Page with short marks | paid or insured now |
| Important documents | Two offset pages | a document copy is stored here |
| Vegetable garden | Sprout on soil line | a harvest is ready |
| Home care | Roof above a tool mark | a job is complete |
| Home layout | Two joined spaces | an approved plan or safe route |
| Things lent out | Box with outward arrow | an item came back |
| Medical readiness | First-aid kit | a kit is full or checked |
| Medicine doses | Split capsule | a dose was given |
| Money | Entry lines with returning arrow | a refund changed a balance or purchase |
| People | Small group outline | a fixed number of household members |
| Pet feeding log | Shallow bowl | food was eaten |
| Pets | Paw | a species or health state |
| Readiness | Question card | a safety score or official pass |
| Routines | Looping arrows | a missed day or completed task |
| Household stock | Jar with one level line | food only or a full container |
| Utilities and accounts | Plug | supply is on or an account verified |
| Vehicle running log | Gauge arc and needle | a service prediction |
| Vehicles | Small side vehicle | every vehicle is a car |
| Wine collection | Plain bottle | quantity, price or a recommendation |

## Render checks

All 19 files parse as SVG XML with a 24 × 24 viewBox, transparent `fill="none"`, `currentColor` stroke at 1.8, rounded ends and joins, and no embedded text or external reference. [The contact sheet](CONTACT_SHEET.svg) places each at 24 and 16 px beside its name on light, dark, black-and-white paper and a black/white high-contrast simulation. Its [raster capture](captures/contact-sheet.png) was exported with Inkscape and visually checked: no mark disappeared in those four palettes; at 16 px the fine details in the page, paw and vehicle become small, so the written names remain essential. The separate [A4 print source](PRINT_SHEET.svg) exported to a [one-page PDF](captures/print.pdf), then was rasterized and checked for clipping and black outlines. The 19 labels and icons remained on the page.

The contrast panel is a simulation, **not** a Windows forced-colours or Mac increased-contrast test. These source SVGs have no colour dependence and use inherited `currentColor`, but a live browser and operating-system test is still needed before promotion. These are area-finding hints, not proof that a calendar/chart state or a safety warning passes contrast checks. The named area remains the accessible text; a keyboard focus ring must surround the whole Home link. Lane A should try recognition with a household member and omit a symbol that slows them down.

Repository and accessibility sources checked **30 November 2026**: `modules/INDEX.md`, `modules/*/module.toml`, `src/dashboard/web/templates/base.html`, and W3C WCAG 2.2 [Use of Color](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html), [Non-text Contrast](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html) and [Focus Visible](https://www.w3.org/WAI/WCAG22/Understanding/focus-visible.html). This artwork alone does not establish WCAG conformance.
