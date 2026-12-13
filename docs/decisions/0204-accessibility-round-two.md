# 0204. Accessibility round 2: keyboard order, zoom, text spacing, forced colours and messages

- **Status:** Accepted
- **Date:** 2026-12-12
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0201 (the accessibility sweep, whose "not covered" list this works through), 0127 (the 320px
  sweep), 0144 (a notice that takes the keyboard after Undo), 0139 (no inline scripts).

## In plain words
The browser check now also uses the Tab key on the main journeys, makes the text bigger (as 200% and 400% zoom
does) and more spread out (as some people set their browser), turns on Windows' high contrast colours, and checks
what happens after every form is sent. It found three real faults, now fixed. After you save, undo or get
something wrong, the keyboard now goes to the message ("Saved.", "Undone.", what went wrong) instead of the top of
the page, so a screen reader says it and you carry on from there. With high contrast colours on, filled buttons
such as Save and Add now keep an edge; before, they looked like plain words. On a phone, the Tab key now reaches
the small "On this computer only" line where you see it, above the name, not after it.

## What we chose
1. **The Tab key on the key journeys.** On setup's first page, Set up my home, Home (at 1280 and 320 pixels), the
   Stock in form, Count this batch, Review with a helper's receipt waiting, a private record before Show, and
   Arrange Home, the check presses Tab from the first control until focus comes round again, and fails if a
   control is never reached, focus gets stuck, it jumps back against the page order (a `tabindex` above 0), it goes
   left along a line or back up a column (a layout drawn in another order than the page), or it lands on something
   that cannot be seen. A card in the next column, up the page, is fine.
2. **A skip link on every page.** On each of the 370 pages the sweep reads, the first place Tab reaches must be a
   link to something on the page. It already was ("Skip to main content").
3. **Escape and Show.** Escape closes the name suggestions under a Stock item's name and leaves the keyboard in
   the box. Show pressed with the keyboard puts it on the private words that appear. There are no pop-up dialogs;
   the folding parts ("More", "Accept all") open in place and close with Enter or Space on their heading, as
   the browser makes them.
4. **Zoom and text spacing, on a sample.** One page of each kind (Home, a list, a record, an add form, Things to
   do, a calendar, bars, charts, Needs attention, My views, Review, Settings, Money, Help, the Shopping list, a
   sheet, questions or drills, the way-out sketch, a timeline: 16 or 17 a household) is opened at 1280 pixels, at
   640 pixels with the screen scaled twice (200% zoom of 1280) and at 320 by 256 scaled four times (400%). The page
   may not scroll sideways, and no box may scroll sideways unless it holds a table, chart or code (WCAG 1.4.10).
   Then the standard spacing is added (line height 1.5, 2em after paragraphs, letters 0.12em, words 0.16em) and no
   words may be cut off or spill out of a box that keeps its height, counting only what the spacing caused
   (WCAG 1.4.12). The 320 pixel width alone was already covered by 0127.
5. **Forced colours.** Playwright's `forced_colors="active"` in the dark scheme, on that sample and on up to 30
   pages a run that have charts, calendars, timelines, pressed buttons or Show: every kind of button, field and
   button-styled link has an edge, focus shows an outline (shadows are removed in this mode), chart marks are not
   drawn in the background colour, calendar and timeline marks keep their edge, and a pressed button differs from
   an unpressed one with the same words by more than colour.
6. **Messages after a form is sent (WCAG 4.1.3).** Each page reports, as it finishes loading, its messages
   (`.notice`, `.problem`, `role=status` or `role=alert` with words) and where the keyboard is; the check keeps the
   report when the page came from a form being sent (about 130 a run). Every message must be in a `role=status` or
   `role=alert` region, and the keyboard must be on it, or on the field the page asks for next (`autofocus`), the
   error list, or the part of the page the address points to (a room on Set up my home).
7. **The code.** `tools/browser_a11y.js` reads (about 250 more lines), `tools/a11y.py` judges with plain unit tests
   (`tab_problems`, `zoom_problems`, `forced_problems`, `sent_problems`), and a second made-up page in
   `tests/test_browser_check_a11y.py` has one of each new fault, all of which must be found.

## What the first run found and fixed
- **Keyboard after a form is sent:** every page with a message after a save, Undo or refusal left the keyboard at
  the top of the page (7 on Set up my home alone). `common.js` now notes that a form was sent and, on the next page,
  puts the keyboard on the first message, or on the part the address points to; a page that already chose a place
  (a field to type in, the error list, 0144's notices) keeps its choice. Without the script nothing moves.
- **Forced colours:** 26 kinds of filled button and button-styled link (Save changes, Add, Edit, Accept, Mark done,
  Print, Restore this backup and more) lost their only boundary, their fill. `base.html` gives buttons a 1px
  `ButtonText` edge in forced colours only.
- **Tab order on a phone:** the header's "On this computer only" line is drawn first on a phone but came after the
  name in the page. It is now written in both places with one shown for each width, so Tab meets it where it is.
- **A standing reminder:** Settings' "Share them or keep them here?" question is not a reply to the save, so it is
  marked `role="note"` instead of being read out as a status.
- Nothing else failed: no page scrolls sideways at 200% or 400% zoom, no words are cut off by the spacing, chart
  marks, calendar chips, the pressed width buttons and focus outlines stay visible in forced colours, and every
  message after a send was already in a status or alert region.

## Why we chose it
- These are the parts of WCAG 2.2 AA that 0201 listed as not covered and that a script can measure honestly.
- Sampling one page of each kind keeps the check quick: about 20 seconds more a run (it was about 80, now about
  100). The templates are shared, so a fault on one list page is on them all.
- Putting the keyboard on the message is what 0144 already did for a few pages; one script now does it for all.

## What else we considered
- **axe-core**, again: it does not test Tab order, zoom, spacing or what happens after a send, and adds a
  dependency (0201).
- **Every page at every zoom:** about 1,100 more page openings a run, for templates the sample already covers.
- **Escape closing the folding parts:** they open in place, not over the page, so Escape is not expected there,
  and closing "More details" while typing in it would hide the words being typed.
- **Moving the keyboard to the message from the server** (an `autofocus` on every notice): it would fight with the
  forms that already put the keyboard in a field, and with no-script use it does nothing more.

## What this costs us (the downsides)
- About 20 seconds more per browser check.
- Zoom is imitated with a narrower, sharper window, as browsers do it, and forced colours with Chromium's
  emulation; a real Windows high contrast theme or a real zoom may still differ in small ways.
- "Visual order" is judged from boxes only (left along a line, up a column); a layout that reads oddly but moves
  down the page is not caught. The Tab walk covers the listed journeys, not every page.
- Spacing problems are caught only where a box hides or keeps its height; words over another part with
  `position: absolute` are not measured.
- A message that takes the keyboard is read once, then the person tabs on from it; someone who expected the top
  of the page starts lower down. A download form remembers for 30 seconds that it was sent.
- **What remains for a person with a real screen reader** (NVDA or JAWS on Windows, VoiceOver on a Mac or iPhone,
  TalkBack on Android): whether a focused message is read once and fully; how the name suggestions are announced
  as you type and choose; how charts' words, the phone table's column names (drawn with CSS) and the calendar's
  symbols are read; whether Review's one-letter keys (J, K, A, Space) clash with a screen reader's own keys, and
  whether they need an off switch (WCAG 2.1.4); whether Arrange Home says where a card moved; whether labels and
  messages make sense when heard out of context; and print, motion and language of parts, still untested. Passing
  this check is not a claim of WCAG conformance.

## How hard it is to undo
Easy. Remove `keys(...)`, `checkZoom` and the `reportSent` lines in `tools/browser_check.js` and the new judges in
`tools/a11y.py`. The fixes are independent: the `forced-colors` rule and `role="note"` are one line each, the
header line can go back to one link with `order: -1`, and the end of `common.js` can be deleted.

## We should revisit this if
- A person using a screen reader or high contrast finds a fault this passed: add a rule for it.
- Someone finds the keyboard landing on the message after saving confusing: keep it on the field instead for that
  form, with `autofocus`.
- The browser check passes two minutes per household: sample fewer forced colour pages.
