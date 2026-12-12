# 0201. Accessibility sweep of every page, in light and dark colours

- **Status:** Accepted
- **Date:** 2026-12-12
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0064 (the real-browser check), 0127 (the 320px width sweep), 0135 (link words a screen reader
  hears alike), 0165 (pages named for the sweep).

## In plain words
The browser check now also reads every page it opens for the most common accessibility faults: a box or button a
screen reader cannot name, a picture with no words, a link with no words, headings out of order, text too faint to
read in the light or the dark colours, buttons too small or too close together to press, and links or buttons that
do not change when the keyboard is on them. Any fault stops the check, naming the page, the element and why. The
first run found four real faults, now fixed; a household sees slightly darker grey example words in dark mode, a
clearer count on printed sheet group rows, a focus ring on Arrange Home's width buttons, and properly ordered
headings on a person's medicine dose day.

## What we chose
1. **Where it runs.** `tools/browser_check.py` already drives the real app over the Smith, Garcia and Taylor
   households. Every page its 320px sweep opens is read, and then every other page the run went to by address or
   link (a page shown only after a form is sent is opened again by its address; one deleted since is skipped).
   The setup wizard and Set up my home are read as they are first shown. About 370 pages a run: 2 in setup, 173
   Smith, 111 Garcia, 81 Taylor. The whole check went from about 60 to about 90 seconds.
2. **Our own small code, no new library.** `tools/browser_a11y.js` reads facts from the page (about 200 lines);
   `tools/a11y.py` does the arithmetic and judges them, so the maths has plain unit tests. No axe-core or other
   package was added.
3. **The seven rules.**
   - *Names:* every `input` (not hidden), `select`, `textarea`, `button` and `[role=button]` has a name from
     `aria-labelledby`, `aria-label`, a `<label>`, its own words (or value for a submit button) or `title`.
     A placeholder alone does not count.
   - *Pictures:* every `img` has `alt` (empty is fine for decoration) or a label; every `svg` has `aria-label`,
     `aria-labelledby` or a `<title>`, or is `aria-hidden="true"` or `role="presentation"`.
   - *Contrast:* every element on screen with its own words (and the words in a text box, its placeholder, and a
     `select`'s chosen option) has at least 4.5:1, or 3:1 for large text (24px, or 18.66px bold). The text colour
     comes from the computed style (`fill` inside a chart); the background is found by walking up to the first
     opaque background and painting any see-through ones over it. Words on a gradient (the calendar's "skipped"
     stripes) must pass on every colour in it. It runs twice per page, with Playwright's light and dark colour
     scheme. Hidden, see-through, disabled and 1px "screen reader only" text is skipped.
   - *Headings:* exactly one `h1`, and no heading more than one level below the heading before it (going back up
     is fine; a heading before the `h1` counts as a skip).
   - *Links:* every link has words a screen reader can say (its text, an image's `alt`, `aria-label` or `title`).
   - *Target size (WCAG 2.2, 2.5.8):* every link, button, field, `summary` and focusable element on screen is at
     least 24 by 24 CSS pixels, measured at the 320px phone width, unless one of the standard's exceptions holds:
     it sits inline in a sentence (an inline element whose block has other words), it is a checkbox or radio button
     the browser draws unchanged, it is a link inside a server-drawn chart or sketch, or the spacing rule holds (a
     24px circle on its centre touches no other target and no other small target's circle). A target inside
     another target counts as one place to press.
   - *Focus:* for each kind of link and button on a page (by tag and class, and its parent's, at most 40 kinds), the
     outline or box shadow must change when it is focused as from the keyboard.
4. **Fails loudly.** `browser_check.py` turns every fault into one line: page (and "and N more pages" when the
   same element fails on many), element, and reason, at most 60 lines.

## What the first run found and fixed (counts per kind)
- Names: 0. Pictures: 0. Links: 0. Target size: 0 (about 4,900 small targets, such as the header's links at 320px,
  pass by the spacing rule; 1,250 sit inline in a sentence; 720 are browser-drawn checkboxes).
- Contrast: 2. Placeholder words ("Type to find…") were 3.4:1 in dark mode on 4 pages: `base.html` now gives
  every placeholder the muted text colour (about 7:1 dark, 6:1 light). The group count "(1)" on printed sheets was
  grey on the grey group row (4.4:1): it now uses the ordinary text colour.
- Headings: 1. On a person's medicine dose day page "Planned times" was an `h3` straight after the `h1`; the shared
  panel now takes its heading level from the page (`h2` on the day's own page, `h3` inside a record's card).
- Focus: 1. Arrange Home's width buttons already had an outline when pressed, so focus showed no change; they now
  get a thicker outline in the text colour with a gap when focused.

## Narrowed rules, and why
- **Focus is checked on HTML links and buttons only.** Links inside the server-drawn way-out sketch show focus with
  a thicker room box instead of an outline (decision 0118) and charts underline their label; both are real
  indicators that an outline-or-shadow rule cannot see.
- **Target size skips links inside a drawing** (charts, the sketch): their size is the drawing's, and each has the
  same link in the table beside it (an equivalent target, which 2.5.8 allows).
- **Focus is sampled by kind**, not every link on a page, so the check stays quick; links of one class under one
  kind of parent share their styles.

## What else we considered
- **axe-core.** The standard tool, and more complete, but a new dependency of several hundred KB that must be pinned,
  hashed and kept current (AGENTS.md asks for few dependencies). Our rules cover what matters most for these pages.
- **Chromium's own accessibility tree** (through the DevTools protocol) for names. Exact, but harder to map back to
  an element a person can find, and tied to Chromium's internals; the simple name rules match how our templates
  label things.
- **Checking only the 320px sweep's pages.** Cheaper, but misses pages reached only by a click (a dose day, a view's
  edit page), where one of the four faults was.

## What this costs us (the downsides)
- About 30 more seconds per browser check.
- The name rules are a simplified version of the accessible-name rules browsers use; an unusual pattern (a name
  from CSS `content`, `aria-describedby`) could be judged wrongly either way.
- Contrast walks up the page's parents, not what is painted underneath: text over a positioned box, an image or a
  chart's bar is not measured exactly, and words over a picture are skipped. Text in `::before` or `::after`
  (the phone table's column names) is not measured.
- Pages are read as the run left them: a state the run never reaches (an error on a form it fills correctly, a
  household with no records in a list) is not checked.
- **What is not covered at all:** testing by a person with a real screen reader (NVDA, VoiceOver, TalkBack);
  keyboard order and traps (only partly covered by the existing keyboard steps); zoom to 200% and text spacing;
  forced colours and print (checked elsewhere only for the area icons and some sheets); motion; error messages
  being announced; language of parts; and whether words and labels make sense. Passing this check is not a claim
  of WCAG conformance.

## How hard it is to undo
Easy. Remove the `a11y(...)` calls in `tools/browser_check.js` and the four lines in `drive()` in
`tools/browser_check.py`; the fixes in the templates are small and independent and can stay.

## We should revisit this if
- A person testing with a screen reader finds a fault this sweep passed: add a rule for it.
- A rule keeps failing on something that is fine: narrow that rule here, with the reason, rather than switch it off.
- The browser check grows past two minutes per household: read fewer revisited pages, or sample more.
