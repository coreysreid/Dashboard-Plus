# 0374. A calmer, clearer look: white and grey, colour only where it means something

- **Status:** Accepted; stage 1 (the shared look) is built. The red buttons for risky actions are a proposal, to confirm with User 1.
- **Date:** 2026-12-24
- **Decided by:** User 1 (the look, from mock-ups); Claude (how it is built, delegated by User 1)

## In plain words
Every page now has a menu on the left, more space, and white cards that float slightly on grey shadows. Colour is kept for three jobs: the picture of each area, a yellow or red light on what needs attention, and purple on the one button the page expects you to press.

## What we chose
**Decision (User 1), 24 December 2026**, in their words. The screens were "bland, or at least unrefined", and "design is a big part of trust".

- **White and grey.** "Clinical white with light grey/grey shadowing. Colour for fast identification like a first aid kit... Just like google apps or m365 apps."
- **Menu and spacing.** "The m365 menu on the left is better for general navigation I think. But I like the spacing of googles content."
- **The name as a button.** "don't like the 3 square and plus logo just keep Dashboard+ in the top left maybe but frame it to look like a button to click back to the users launch page." Later: "Dashboard+ can be in purple".
- **Few colours.** "dropping all the sub colours... that aren't modules picture or priority picks, see even a green status feels like it doesn't need to be there. Only show me yellow and red."
- **Purple once.** "Purple buttons for actions is a bit much." "save the brand purple for attention point of the user on that page. The save button in a pop up". A purple glow on a card was tried and dropped for the grey shadow.
- **Lights.** "change the warnings to only include an error light... don't use that emoji but render a clean leading bullet that is colour appropriate". "It should be just a yellow dot no need for the ring." "all red dots should be the same colour".
- **Tiles.** "The tiles can be a little crisper in the edges to appear as though they are floating slightly."
- **Needs attention.** "In the needs attention screen font size and space needs to highlight the section heading better there".
- **Buttons.** "Keep the purple on the save button, or delete button etc. depending on the action it should highlight the users expected response. Hmm or maybe even those need to be red for risk".

**Project decision: how stage 1 does it.**

1. **One stylesheet**, `templates/_style.css`, holds every colour as a named value, for the light and dark schemes. It is still placed in the page, so the page shown after a safe close keeps its look.
2. **Purple** has two uses: the Dashboard+ name, and the class `primary-expected` on the one button a page expects (Save, Add, Confirm, or the answer to a question). A page has at most one. Other buttons are white with a grey edge; links are underlined in the text colour.
3. **Red for risk (proposal, to confirm with User 1, who said "maybe").** Delete, Erase for good and Turn off access use the class `danger`: a red outline. The button that confirms such an action is filled red (`danger confirm`), and nothing else on that page is purple. It is the same single red as the lights.
4. **Lights** come from `templates/_status.html`: red for an issue (a date has passed), yellow for a warning (still coming, or running low). The word is always there, so colour is never the only sign. In range shows nothing; there is no green.
5. **The menu** lists the main pages and every switched-on area with its picture. Below 56rem it folds behind a Menu button; without scripts it stays open. It names no area to a browser that is not signed in (0369).
6. **Dashboard+** leads to `/open`, which forwards to the page the household chose to open on (0336), or Home.
7. **Area pictures** are redrawn in two of blue, red, yellow and green, on 52px tiles on Home. This replaces the single-colour outlines of 0169. The grid button of 0337 is now All modules in the menu.
8. **Left without purple on purpose:** agreeing to share something, and choosing the detailed version of a sheet or export, so the look never nudges anyone to share more (0140).

**Agreed for later.** A detail level: Simple, Standard or Advanced, each including the one before, with optional switches under each (now built, 0379). Not built yet: a Read or Edit choice for pages. Page-by-page polish.

**Open question: the name.** The product name may change later. Steward, Indexed, Accounted, Filed and Dashboard+ are being considered. Nothing is decided, and nothing is renamed now.

## Why we chose it
- A page with little colour makes the few coloured things quick to find.
- One shared stylesheet means a later change of colour, or of name, happens in one place.

## What else we considered
- Gold as the brand colour: User 1 did not like it.
- Purple edges or a purple glow round the card that matters: too much colour.
- A green light for "in range": it adds something to read and nothing to do.
- Filled red on every Delete: many red buttons on a page would hide the red lights.

## What this costs us (the downsides)
- The menu takes 15rem of width, so a record's cards show in two columns at 1280px, where there were three. Three columns start at about 1440px.
- One more forward when Dashboard+ is pressed.
- Screenshots and help pictures made before this look out of date until they are made again.

## How hard it is to undo
Easy for colours and spacing (one file). Medium for the menu, which every page now has.

## We should revisit this if
- User 1 says red buttons are wrong, or too many.
- People miss something because "in range" no longer says so.
- The menu gets too long to scan with many areas switched on.
