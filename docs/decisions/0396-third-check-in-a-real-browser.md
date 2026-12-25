# 0396. Third check, in a real browser

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decided by:** User 1 (polish 2.0 on all three platforms); Claude (what was checked and fixed, delegated)
- **Builds on:** 0387 and 0393 (the first two checks), 0354, 0372 and 0374 (wording and look), 0379 (detail levels), 0382 (Read and Edit), 0391 (Text size), 0394 (filters)

## In plain words
The first two checks read the pages. This one used the program as a person does, in a real browser: on a wide, a middle and a phone-sized window, at each detail level and text size, with only the keyboard, and with scripts off. No records were ever wrong. One link was dead, some buttons led to an empty page, and at the biggest text size some forms were wider than a phone. These are fixed.

## What we chose
**Decision (User 1), 24 December 2026:** "Aim for a polished 2.0 release across all three platforms. Implement recommend decisions ... I'll review ... on the 27th".

The rest is **Project decision**.

**Found and fixed:**

| Found | How serious | Now |
|---|---|---|
| **Move money from this account**, on an account in Money, led to "That page does not exist" | High | It opens the form, with the account chosen |
| With scripts off, at Larger or Largest text, the menu was shut and the **Menu** button did nothing | High without scripts | The menu is open, and buttons that need a script (Menu, Print, Copy) are left out |
| In Read, **Mark done**, **Skip this time**, **Record it given**, **Record a check**, **Bring in a receipt** and **Bring in earlier entries** still looked live and opened a page with no form | Medium | They are plain grey words, like Add and Edit |
| At Largest on a phone, forms were wider than the screen, and so were the import page, Arrange, a long email address in History, and the dates box under Compare | Medium | They fit |
| At Larger or Largest on a middle-sized window, wide tables made the whole page scroll sideways | Medium | A chart's table turns into cards sooner; a printed sheet scrolls inside its own frame |
| The table of service quotes made the page scroll sideways at 768 px, at Normal | Medium | It scrolls inside its own frame |
| Pressing a column of **Food and weight** or **Fuel and distance** on a pet's or vehicle's page did nothing | Medium | It opens the chart's own page at that row |
| A filter in use kept its boxes open, so on a phone the rows began two screens down | Medium | The boxes fold; what is filtered, the count and **Clear filters** stay. They open when nothing matches or something was left out |
| Opening the address of a form that was refused said "The method is not allowed for the requested URL" | Low | Plain words, and that nothing was changed |
| Who uses Dashboard Plus said "Sign-in comes in a later step" | Low | "Sign-in is off", and when it can be turned on |
| Saving a view said it was "for you only (everyone here, until people sign in)" | Low | One or the other, whichever is true |
| "Your views" in the menu had no sign that it opens | Low | An arrow |
| Small things: **Menu** in the middle of the top line on a phone, **Search** and **Save this view** stuck to their boxes, a choice parted from its words, day names touching in a calendar at Largest, unstyled date boxes under Compare | Low | Tidied |

## Decisions taken for User 1 to review (2.1)

| Taken | Not taken |
|---|---|
| A filter's boxes fold once it is in use, so the rows come first. | Keep them open, as 0394 had it. |
| At Larger and Largest, a chart's table turns into cards on a wider window than at Normal (800 and 960 px, not 640). | Keep the table and let it scroll sideways in a frame. |
| In Read, the buttons that lead to a form for a change are grey words. | Leave them live and explain on the next page. |
| With scripts off, Print and Copy are left out; the browser's own Print still works. | Show them, though they do nothing. |

## Checked
- **Every link from Home and Help**, followed to the end, with no more than two or so of each kind of page: the Garcia example at Simple, and at Advanced with Largest text; Smith at Advanced, at Normal and Largest; Taylor at Standard with Larger; Nguyen at Advanced; and a new, nearly empty household with every module on. Each page at 1280, 768 and 360 px, with every fold open at 360: sideways scroll, text cut off or on top of other text, words from the code, and errors.
- **With the keyboard only:** the first questions, adding a stock item, filtering and saving a view, Read and Edit, Text size, restoring a backup, signing in, sharing a list, the Menu and Escape, and saying no to a delete. The focus ring was there at every stop on the pages tabbed through. These were mostly at 360 px, at Standard and Advanced; Simple was only followed link by link.
- **With scripts off:** adding, filtering, saving a view, opening a record's form, deleting, Text size and finding a setting.
- **Sign-in with two people:** a wrong password, a list made one person's, two of its details shared, and what the other person then sees.
- **Error pages:** none blames the person.

## Left
- **Low:** with scripts off, **Delete** does not ask first. The record can be restored from the page that follows.
- **Low:** the setup questions at 360 px are a long page, about 50 presses of Tab from start to end.
- **Low:** in Read, Settings says twice that nothing can be changed.
- **Not checked:** other browsers than Chromium, a real phone, a screen reader, and a real Windows PC or Mac. Of the journeys, J1 (the first ten minutes) and the restore in J4 were walked by hand; for J2, J3, J5, J6 and J7 only their pages were opened, besides what `tools/browser_check.py` presses.

## Why we chose it
- The faults were ones a test that reads a page cannot see: a press that goes nowhere, or a form wider than its window.
- `tests/test_qa_0396.py` now follows the links of every kind of page, so a dead one stops the build. The browser check reads four more pages at Largest and opens the menu with scripts off, because only a browser can tell.

## What else we considered
- Keeping the whole crawl as a check: about ten minutes on each change, for faults the smaller test finds.

## What this costs us (the downsides)
- Changing a filter takes one more press.
- The rule for cards is written three times in the style sheet, because a window's width does not know the text size.

## How hard it is to undo
Easy. Only pages and styles changed; no saved data did.

## We should revisit this if
- User 1 wants the filter boxes kept open.
- A new page has a form that opens from an address `read_edit_page.py` does not know as a change.
