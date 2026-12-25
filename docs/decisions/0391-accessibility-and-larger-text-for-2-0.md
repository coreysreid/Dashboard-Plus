# 0391. Accessibility and "Text size" for 2.0

- **Status:** Accepted; the choices under "Decisions taken for User 1 to review (2.1)" are for User 1 to look at on the 27th.
- **Date:** 2026-12-25
- **Decided by:** User 1 (24 Dec 2026: "polished 2.0", a design "just like google apps or m365 apps", and "Implement recommend decisions ... I'll review ... on the 27th"); Claude (how it is built, delegated by User 1)

## In plain words
Settings, under Look and feel, has a new tile: **Text size**. Choose Normal, Larger or Largest and the whole program grows: the menu, lists, forms, tables and charts. It is remembered for each person who signs in, or for the household while nobody signs in, the same way "How much you see" is. Printed sheets keep their own size. A short Help page explains it.

I also went through the pages the way someone using only a keyboard or a screen reader would, beside the checks the program already had (decisions 0201 and 0204). The pages already had a page language, a title, one main area, one top heading, a skip link, labels on every field, errors tied to their field, names on every control, a word beside every status dot, and a text title, description and table for every chart. Nothing needed repairing in the pages themselves. What changed is that the layout is now measured in rem everywhere, nothing moves unless a person asks (and a "reduce motion" setting is respected anyway), and a test keeps all of this true.

## What we chose
- **One root size.** `<html data-text="normal|larger|largest">` sets the root font size to 100%, 125% or 150%. Every length in the shared style sheet is in rem, so everything follows. The few fixed pixel sizes that remained (the header, the Dashboard+ button, the menu rows, the area pictures, the status dot, buttons and fields, the way-out sketch) are now rem, so a bigger text also gives bigger touch targets.
- **Per person, like the detail level.** `core/text_size.py` keeps `text_size.person.<id>` or `text_size.household`; a person who has not chosen follows the household; anything unreadable means Normal. No data-file step is needed.
- **It works in Read.** It is a display choice, so the Read switch does not refuse it (like the detail level).
- **The menu folds earlier.** Browser width rules ignore the root size, so at Larger and Largest the left menu folds behind **Menu** at 70rem and 84rem wide instead of 56rem. The page then keeps its room.
- **Print is unaffected.** `@media print` puts the root back to 100%.
- **Charts scale** because their width is a rem limit (30rem), so they grow with the text, and their words are the same text as before.
- **Reduced motion.** Nothing in the program animates; a `prefers-reduced-motion` rule now makes sure that stays so.
- **Checks.** `tests/test_a11y_0391.py` checks text size saving and the page structure of every kind of page in the Garcia household. `tools/browser_check.py` now also sets Largest, reads 14 pages at 1280 and 360px (no sideways scroll, contrast, target size, names and focus as before), opens Menu at 360px with the keyboard, and sets Larger and Normal.

## Why we chose it
- A household with tired or older eyes should not have to rely on browser zoom, which they may not know about and which the program cannot remember.
- A single root size is the smallest change that makes everything scale; no page needed its own rule.
- Matching how "How much you see" is kept means one idea for "my display choices".

## What else we considered
- **Only browser zoom:** works, but is not remembered across computers or people and is unknown to many.
- **A slider or exact percentage:** more to explain, and harder to test. Three named sizes are enough.
- **Asking on the first run:** User 1 said Settings only.
- **Scaling with a script:** a flash of the old size on every page, and nothing for someone with scripts off.

## What this costs us (the downsides)
- The sign-in, unlock and paired-device pages are separate and cannot yet tell who is asking, so they stay at Normal (browser zoom still works there).
- At Largest on a mid-size window the menu is folded, so one more press reaches it.
- Fixed widths we do not know of in a future page would not scale; the browser check catches sideways scrolling at Largest.

## How hard it is to undo
Easy. Remove the `data-text` rules from the style sheet and the Text size tile; saved choices are two harmless settings.

## We should revisit this if
- Households ask for a size between, or above, the three.
- A page is added in its own style (like sign-in) that should follow the choice.

## What only a real screen reader (or a person) can confirm
The tests read the page's structure and names, not what is spoken. Not confirmed here: the order and wording of what NVDA, VoiceOver or Orca say on the menu, Read/Edit and charts; whether the chart description reads clearly aloud; how the focus ring looks to someone with low vision at Largest; and whether Larger and Largest feel the right size. A short session with a real screen reader and a person who needs larger text is the next step.

## Decisions taken for User 1 to review (2.1)

| Taken | Not taken |
|---|---|
| Three named sizes: Normal (100%), Larger (125%), Largest (150%). | A slider or a typed percentage. |
| Stored per person with sign-in, per household without, like the detail level. | One size for the whole computer; or kept only in the browser. |
| Chosen in Settings, Look and feel, only. | Also asking on the first run. |
| The menu folds behind Menu sooner when text is bigger. | A menu that stays beside the page and squeezes it. |
| Printed sheets stay at their normal size. | Printing at the chosen size. |
| The sign-in and unlock pages stay at Normal. | Reading a saved choice before anyone has signed in. |
| No new reading mode (such as high contrast); forced colours and dark mode already work. | A separate high-contrast switch. |
