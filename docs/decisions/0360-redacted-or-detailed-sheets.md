# 0360. A printed sheet with private details is a plain choice: redacted or detailed

- **Status:** Accepted
- **Date:** 2026-12-23
- **Decided by:** User 1 (the rule, 18 December 2026, recorded in docs/BACKLOG.md); Claude (the shape and every word, delegated)
- **Builds on:** 0071 (a private sheet opens only from a pressed button), 0078 and 0307 (Export my records), 0141 (nothing fraud-grade is kept), 0175 (Home inventory), 0178 (Grab list)

## In plain words
Where a sheet could print private details, you now choose each time: a **redacted sheet** (private details left
off, safe to hand to a visitor or leave on a bench) or a **detailed sheet** (complete, but anyone holding the paper
can read the private details). Each choice says its good and not-so-good side. Redacted comes first and is the
suggested one. Detailed asks one more question before it shows. Nothing is remembered between prints.

## What User 1 said
**Decision (User 1), 18 December 2026:** "I think these are all choices for the person to make. Give them the option
of a redacted sheet or a detailed sheet and highlight the pros and cons; this app is meant to facilitate choice, not
enforce a made up requirement."

## What was already built (checked in the code and in decisions/INDEX.md)
- Sheets declared by modules and printed by the browser (0038); a sheet with a private column opens only from a pressed
  POST button, never a link (0071). That was one all-or-nothing question ("Show private sheet").
- Home inventory sheet (0175) and Grab list sheet (0178): private columns kept off entirely, no way to print them.
  0175 asked User 1 for "a private printed version"; this is it.
- Export my records, private columns left out; health lists only with a tick (0078, 0307).
- Not built before this record: a redacted sheet beside a detailed one; any sheet with extra private columns.

## What we chose
1. **Choice page.** A sheet with any private column, in `columns` or the new `private_columns`, opens on a page that
   names, by label only, what the detailed sheet adds, with a card for each version. Redacted is first, marked
   "(suggested)". The page reads nothing from the records, so no private value is in its markup.
2. **Pressed buttons.** **Show redacted sheet** and **Show detailed sheet** each POST with the page's own token. The
   address never changes and no address, `?version=` or bookmark opens either sheet. Anything other than the detailed
   button gives the redacted sheet.
3. **Detailed asks once more.** The detailed button shows "Show the detailed sheet?" with **Yes, show the detailed
   sheet** and **No, show the redacted sheet**; only the yes (`confirm=yes`) shows private values.
4. **Redacted never reads private columns.** The sheet code drops every private column before any value is read, and
   a section with nothing left is left off. The sheet says "Redacted sheet" or "Detailed sheet" under its date.
5. **`private_columns` in sheets.toml (checked at load).** A section may list private columns printed only on the
   detailed sheet. Each must be a private column of that table, not in `columns`, not a link, not a retired one
   (0141); an added section of another module's sheet may not have them (0252).
6. **Which sheets.** Home inventory detailed adds Serial number, What you paid, Where the receipt is and Where the
   photos are. Grab list detailed adds the private place. **Notes are never printed**, on any sheet: free text could
   hold anything. Existing sheets with private columns (the emergency sheet with private medical details) get the same
   two choices through the same code.
7. **Never fraud-grade (0141).** The detailed version prints only columns the app already allows: last 4 digits, "where
   kept" words, a serial number of a belonging. Passwords, ID numbers and full card or account numbers have no column.
8. **Help.** Private details and the Show button names the four buttons (bold names listed in `help_page.py`).

## Why we chose it
- It is what User 1 asked for: a person's choice per print, with the trade-offs said, not a hidden rule.
- One shared mechanism covers every sheet and keeps 0071's protection.

## What else we considered
- A tick box on the choice page: no, a pressed button needs no memory of an earlier state.
- Redacted shown straight from a link: no, 0071 and the brief want a pressed button.
- Printing Notes on the detailed sheet: left out, see above; a question below.

## What this costs us (the downsides)
- Inventory and Grab list sheets need one extra press before they show; their old direct link now shows the choice.
- The detailed sheet is only as safe as the paper: that is the stated trade-off.

## How hard it is to undo
Easy: delete `private_columns` from the two sheets files and the choice page falls back to the old private question.

## We should revisit this if
- Households say the second question is annoying, or ask for notes on the paper.

## Questions for User 1
- Should the detailed Home inventory or Grab list print private Notes too, knowing they are free text?
