# 0399. Fourth check: the journeys, and every word

- **Status:** Accepted
- **Date:** 2026-12-26
- **Decided by:** User 1 (polish 2.0 on all three platforms); Claude (what was checked and fixed, delegated)
- **Builds on:** 0387, 0393 and 0396 (the first three checks), 0214 (notes on charts), 0325, 0354 and 0357 (wording), 0379 (detail levels), [JOURNEYS.md](../JOURNEYS.md)

## In plain words
Five of the seven journeys were walked from start to finish in a real browser: putting the shopping away, a power cut, food about to expire, thinking about a fire, and the vet's question. Each was done in a new household and in an example one, at Simple and at Advanced. All five can be done. What was wrong was mostly silence, or words that were not quite true: Save said nothing, a half-accepted receipt said "Nothing has been added", and in the Australian morning History gave yesterday's date.

Every word a household can read was then listed and looked at, and a test now keeps programmer words out.

## What we chose
**Decision (User 1), 24 December 2026:** "Aim for a polished 2.0 release across all three platforms. Implement recommend decisions ... I'll review ... on the 27th".

The rest is **Project decision**.

**Found and fixed:**

| Found | How serious | Now |
|---|---|---|
| History, and "on 26/12/26" on many pages (receipts, backups, sharing, connections, passwords), used world time. In Australia a change made at 7 am was said to be from 8 pm the day before | High | The time on this computer's own clock. What is stored did not change |
| **Add to Stock in and out** on a batch's page left Item empty, so Save was refused (J5) | High | The item is filled in from the batch |
| A receipt with some rows accepted still said "Nothing has been added." (J2) | Medium | "1 row added already." |
| After **Save**, the next page said nothing about it | Medium | `Saved "Rice" in Stock items. Open it`. A private list's entry is never named |
| **Not yet** on a question came back in 12 months (J6) | Medium | In 1 month, unless another day is chosen |
| A note such as "New food brand" was on the weight chart but not on the food bars, where J7 looks for it | Medium | Listed under the bars, with **Add a note to this chart** |
| Stock dated today was refused as "in the future" when the computer's time zone was behind the home's | Medium | It is saved |
| **Restore** said nothing | Low | "Restored. It is back in its list, as it was." |
| Refusals ran a field's name into a sentence: "Date Is this on order? …" | Low | The sentence alone |
| **Accept ticked** and **Reject ticked** showed when there was nothing left to tick | Low | Left out |
| Units read "G" and "Ml"; "Used, 1 bars" | Low | "g", "ml", "1 bar" |
| Bring in earlier feedings offered "Taken from Stock", which the program fills in itself | Low | Left out |
| "Review the remaining lines." after the last line | Low | Only when one is left |
| The choice before printing private parts said only "Detail" | Low | "Detail (Important details)" |
| "Printed 05 December"-style dates on sheets ignored the household's date order | Low | They follow it |
| Start-up problems spoke of SQLite and a "database change" | Low | "The Python on this computer is too old…" and "An update to your records…", with the technical part last |

**Kept out from now on.** `tests/test_qa_0399.py` reads every page, help page, label, question, sheet and message. It stops the build on a programmer's word, a decision number, "you must", "invalid", or American spelling. Text read only by a program, an assistant or somebody writing a module is left out, and each exception is listed with its reason.

## Decisions taken for User 1 to review (2.1)

| Taken | Not taken |
|---|---|
| **Not yet** comes back in 1 month. | Keep the question's own date, often a year away; or ask for a date each time. |
| Notes are listed under the food bars, not drawn on them, because a one-day note is not a whole week's bar. | Draw a mark on the week's bar. |
| **Save** names what was saved, with a link to it, at the top of the next page. | Stay on the saved record. |
| A private list's entry is not named after Save: "Saved in Visits." | Name it, as the person just typed it. |

## Checked
- **J2, J3, J5, J6 and J7**, each on a new household and on the Smith example, at Simple and at Advanced, in Chromium, with the keyboard for forms, links and Review. The first walk, at Simple in the new household, was the closest; the others repeated the same steps by script and read what each page said.
- **J7:** 98 invented feedings brought in from a CSV file, taken as far as "Could they be related?" on Noticed in your records.
- **Words:** no page asks for a password, PIN, card or bank number to be kept as a record. Sign-in's own password and PIN are the only ones asked for. Names (Connections, Turn off access, Add to, Read and Edit, Text size) and the capitals in headings are the same everywhere.

## Left, as a matter of taste
- Clock times are written two ways: "3:38 pm" in History, "14:05" about sync and backups.
- "In piece" on the food bars, and "5 each" in stock, are units as the household chose them.
- Home's water card links **See how this is worked out** to Needs attention, and **What is counted** to the item list; the second is the fuller answer.
- Making a new stock item from a receipt line does not fill in its name from the line.
- Messages for assistants and for people who write modules still use technical words.

**Not checked:** other browsers than Chromium, a real phone, a screen reader, a real printer, a real Windows PC or Mac.

## Why we chose it
- A journey shows what one page cannot: whether the person knows it worked.
- Wording slips back a word at a time, so a test holds it.

## What else we considered
- Keeping the walks as a browser check: slow, and tied to the example's records. The faults found have small tests instead.

## What this costs us (the downsides)
- A new message with a word on the list fails the build until it is reworded, or allowed with a reason.
- The next page's address holds the list and number of what was saved, so opening that address again says "Saved" again.

## How hard it is to undo
Easy. Only pages, words and one suggested date changed; no saved data did.

## We should revisit this if
- People find a month too soon for **Not yet**.
- Notes are wanted on the bars themselves.
