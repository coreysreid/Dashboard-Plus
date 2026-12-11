# 0190. Month by month: How worked out, waiting suggestions, moved dates, a printable view and the export

- **Status:** Accepted
- **Date:** 2026-12-11
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0185 (Month by month and complete-through), 0078 (Export my records), the printable sheets
  (`sheet.html`, the Shopping list's print page, 0177)

## In plain words
On **Month by month**, a counted month now has a **How worked out** link: a page listing the entries in its number,
each with its date and a link to the record. Beside a month the page also says when suggestions are still waiting on
Review for it ("2 suggestions waiting on Review are not counted") and when an entry's date was moved into or out of
it after the household said every entry was in. There is a **Print these months** page that fits six months on one
A4 or Letter page with no buttons, and **Export my records** now includes every "every entry is in" statement and
take-back as one more spreadsheet file.

## What we chose
1. **How worked out** (`/outcomes/<count>/<YYYY-MM>`). Only a counted month links to it. It lists exactly the entries
   `outcomes.count` counts: one shared SQL rule (`outcomes._counted`) gives the number and the list, so they can never
   disagree (accepted, not deleted, of the count's kind, dated in the month; private and health lists can't declare a
   count at all). Each line is the entry's name (the list's own record name, its name column, or the record it
   belongs to, with the choice that made it count when there are several, like "Tinned tomatoes: Expired"), its date
   in the household's words and a link to it. Entries added or changed after the household's word say so, and one
   moved here from another month says "Date moved here after you said this". Below, under **Not counted in this
   month**, are entries moved to another month ("Now dated 5 November 2026") and entries deleted after the word.
   A month not counted yet lists nothing and says "Not counted yet"; an empty counted month explains why it is 0.
2. **Suggestions waiting on Review.** New entries from a helper or a spreadsheet still waiting on Review that would
   count once accepted (same list, same kind, dated in the month) are said beside the month, counted or not:
   "1 suggestion waiting on Review is not counted", linked to Review. They are never added to the number. Read fresh
   from `core__proposals` on each visit.
3. **Dates moved after the household's word.** From each entry's history (`core__audit`, updates and one-press
   actions after `said_at`), the date it had when the word was said is compared with its date now. A counted month
   adds "(1 moved here from another month)" to the existing "added, changed or deleted after you said this" note (a
   move in is one of those changes) and, on its own, "1 entry moved to another month after you said this" for an
   entry that left. Moving within a month, moving and moving back, or a move before the word is not a move. A garden
   job first marked done has no earlier date, so it is an added entry, not a move.
4. **A printable view** (`/outcomes/print`, with the same `?to=` as the page, linked as **Print these months**). The
   six months of each count as a small table, what the household said, and the same notes, in plain text. It follows
   the existing sheet pattern: a Print button and a back link marked `no-print`, the header hidden, `@page { margin:
   12mm }` with no paper size so A4 and Letter both work, 10pt type, a count's section kept on one page. Printing the
   Month by month page itself also leaves out its forms, Take back, the month links and How worked out.
5. **Export my records.** `core__complete_through.csv`: ID, Count, Count key, First day, Last day, Said on, Taken back
   on, oldest first, every statement including those taken back; listed in the manifest's `tables` (module `core`),
   the README and the Export page. It is not private (dates and a count's name only) and does not name who said it.
6. **Browser check.** The 0185 step at 320px now also opens How worked out for the counted month (as many lines as its
   number, no sideways scrolling) and the printable view (no sideways scrolling, no button, form or menu in print,
   and one page as an A4 PDF and as a Letter PDF).

## Why we chose it
- These are 0185's listed follow-ups that need no new choice from User 1: each explains or carries what is already
  shown, and none adds a comparison, a baseline or a judgement.
- One SQL rule for the number and its list means "How worked out" is proof, not a second calculation.
- History already records every date change, so moves are read from it; nothing new is stored.
- Waiting suggestions are only said, never counted, keeping 0185's rule that only a person's Accept makes an entry.

## What else we considered
- **Counting a waiting suggestion as "1 waiting" inside the number.** Rejected: the number must stay what was
  accepted.
- **A per-paper print page (`?paper=a4|letter`)** like the way-out sketch. Not needed: the content is short text, so
  one page works for both papers without splitting.
- **Storing the dates each month held when the word was said.** More exact, but a new table; history already holds it.
- **A separate manifest key for the statements.** They are a plain list like any other, so they go in `tables`.

## What this costs us (the downsides)
- History is read for every update after the word; with years of changes on one list this is slower, but still one
  query per count per visit.
- A suggested change to an entry already there (0173) is not said beside a month, nor are receipt lines the helper
  could not match: only suggested new entries are. An entry changed so it is no longer of the count's kind (Thrown
  away changed to Used) is not called a move; it simply leaves the count.
- An entry moved and then deleted is still said as moved; a change in the same second as the word is not seen (as in
  0185).
- The export's statements file is written even when no list is switched on (it has only its headings then).
- "How worked out" names entries; it never shows private columns, but it does show the linked record's name (such as
  a Stock item), as the list itself does.

## How hard it is to undo
Easy. Remove the two routes and templates, the notes, the export file and the browser step; nothing new is stored and
no migration was added.

## We should revisit this if
- Households read "moved to another month" as an error, or want to see suggested changes beside a month too.
- A month's How worked out list becomes long enough to need paging.
- The printed view runs onto a second page with more counts declared.

## Open questions for User 1
1. Is **"How worked out"** a clear name for the list of a month's entries, or would "Which entries" read better?
2. Should suggestions waiting on Review be said beside every month, or only beside months already counted?
3. When an entry's date is moved out of a counted month after you said it was complete, is saying it beside the month
   enough, or should the month go back to "not counted yet" until you say it again?
4. Should the printed page also list each month's entries (it would no longer fit on one page), or is the count with
   How worked out on screen enough?
