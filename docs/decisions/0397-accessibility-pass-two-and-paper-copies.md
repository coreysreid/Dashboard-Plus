# 0397. Accessibility pass two and paper copies

- **Status:** Accepted; the choices under "Decisions taken for User 1 to review (2.1)" are for User 1 to look at on the 27th.
- **Date:** 2026-12-25
- **Decided by:** User 1 (24 Dec 2026: "polished 2.0", "Implement recommend decisions ... I'll review ... on the 27th"); Claude (how it is built, delegated by User 1)

## In plain words
**No screen reader was run for this.** Everything below was checked by reading the pages' HTML and the style sheet with tests, and (where a real browser is installed) by the existing browser check. What a screen reader actually says, and how things look to a person, still needs a person.

I went through every kind of page again, after decision 0391, for the same list of things, and fixed what was wrong:
- **Every table now has a name and real header cells.** About thirty tables (lists, charts' tables, backups, devices, sheets, the bank file preview and others) had header cells but no name, so a screen reader could not say what the table was. Each now has a short hidden caption. Every list's last column had an empty header; it now says "Open the record" to a screen reader.
- **The edges of buttons, saved-view chips and fields are darker** (3 to 1 against white and against grey, in the light and the dark colours). They were about 1.9 to 1 (light) and 2.6 to 1 (dark), so the outline of a button was hard to see. Text was already 4.5 to 1 or better, except red button words on a hovered button in the dark colours (4.2 to 1); that red is a little lighter now.
- **The Filter box's boxes are named by what they do** ("Filter 1: column", "Filter 1: how", "Filter 1: value"), and when a filter is refused, the boxes in use point at the message.
- **Paper copies are black on white always.** A new rule at the end of the style sheet sets the colours back to black on white for printing, even if the screen is in the dark colours, takes off buttons, the skip link and shadows, and says in writing that links never print their address. Before, only the sheets that had their own paper rules did this; a page like a saved view or the Money plan would print in the screen's greys (or white on dark).

## What was checked and found already right
Read from 588 pages of the Garcia household (links followed from Home, Settings and every address the program lists, stopping at 600 addresses, so not every record page) with the checks of decision 0391 plus new ones: a page language, a title, exactly one main area, a skip link, one top heading and no skipped heading levels, a label for every input, errors tied to their field, names on icon-only buttons and links, the area pictures hidden from a screen reader (their name sits beside them), a word with every status dot, no duplicate ids, no positive tab order, no `target=_blank` without a safe link, and a visible focus ring (a 3 pixel line in the strongest grey, never removed, except on a box the keyboard never reaches or one whose own rule draws a different outline). The Read/Edit switch states where you are ("Editing" or "Read only") and says what pressing does ("Switch to Read"). Saved views are a named list of links; the chosen one is bold as well as shaded, and the Filter box is a plain form. The sync and Settings pages and tiles pass the same checks, and Settings headings do not skip.

## What we chose
- **One colour for the edge of anything you press or type in** (`--edge`): `#858890` light, `#7a7e87` dark, as dark as the field edge was. `--red` in the dark colours is `#ff6574`. The stand-alone pages (sign in, unlock, devices) use the same values, and a test keeps them equal.
- **Table names are hidden captions** (`<caption class="vh">`), so nothing changes on screen; on a phone the same caption stays hidden.
- **Paper:** `@media print` last in the shared style sheet. The pages that promise one sheet (the printed sheets, the shopping list, the way-out sketch, the printed months) keep their own tighter rules and the browser check keeps proving one A4 and one Letter page.
- **Tests:** `tests/test_access_0397.py` reads the CSS (contrast maths for text and edges in both colour schemes, the focus ring, the paper rule and its place after the dark colours), every template (a name for every table) and the pages (tables, the Filter box, saved views, Read/Edit, Settings and sync, the printed sheets: Print buttons only inside "no-print", no web address in the words). No browser is used.

## Why we chose it
- A table without a name is announced as just "table"; with several on a page (a month, its categories) a person cannot tell them apart.
- A button's outline is how many people find it; at 1.9 to 1 on white it was nearly gone for low vision.
- Printing is the way many households share the emergency and shopping pages, so a dark-mode screen should never give a grey or dark sheet.

## What else we considered
- **Darkening the yellow and green in the area pictures to 3 to 1.** The pictures are decoration (the name is always written beside them and they are hidden from a screen reader), and the yellow would turn to mustard, so they stay as the look decided in 0374. Not taken.
- **A ring or outline on the yellow status dot** (1.5 to 1 on white). The word beside it says the same, so the dot is never the only way; adding a ring changes the look. Not taken.
- **Visible captions** on every table: duplicate the heading above most of them.
- **Hiding only `.no-print` buttons on paper:** misses the pages that have no such wrapper. The one rule is simpler.

## What this costs us (the downsides)
- Buttons and chips have a heavier grey outline than the first look of 0374. It is the colour the fields already had.
- Hiding every button on paper means a page cannot print a button on purpose; none does.
- A hidden caption adds a few words a sighted person never sees; if a heading and a caption disagree, a screen reader says both.
- The Filter box points every in-use box at the first message, not at the exact condition that was refused (the messages already say "Condition 2 ...").

## How hard it is to undo
Easy. Remove the captions, put `--edge` and `--red` back, and delete the last block of the style sheet; the tests name each.

## We should revisit this if
- A real screen reader or a person with low vision says the outlines are still faint, or the captions are noisy.
- A page is added in its own style (like sign in) without the shared print rule.

## What only a real screen reader (or a person) can confirm
**No screen reader was run.** Not confirmed: how NVDA, VoiceOver or Orca read the new table names and the "Open the record" column; whether "Filter 1: how" is clear aloud; how the focus ring looks at Largest or in forced colours; the dark colours on a real screen; and a real printout (the one-sheet check is by the browser's print preview in `tools/browser_check.py`, not by paper).

## Decisions taken for User 1 to review (2.1)

| Taken | Not taken |
|---|---|
| Darker outlines on buttons, chips and fields (3 to 1) for everyone, in both colours. | Keeping the lighter grey outlines of 0374's first look. |
| Hidden captions that name every table. | A visible caption on every table. |
| Paper is always black on white, with no buttons, whatever the screen's colours. | Printing the screen's colours; or a Print "in colour" choice. |
| The area pictures and the yellow dot keep their colours (the words carry the meaning). | Darkening the yellow and green, or ringing the dot. |
| No screen reader run for 2.0; a short session with one is the next step. | Holding 2.0 for one. |
