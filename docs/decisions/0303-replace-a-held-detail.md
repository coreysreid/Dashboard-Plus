# 0303. Held on this computer, and Replace this detail

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical and UI decisions delegated by User 1; User 1 asked that every UI/UX choice be
  recorded, so each wording and placement is listed below)
- **Builds on:** 0100 point 6 (a detail whose kind changes across the travel line is held), 0032 (one checked write
  path), 0140 and 0145 (sharing choices, health lists ask first), 0121 and 0123 (private details behind Show), 0141
  (no codes), 0135 (links a screen reader hears alike), 0189 and 0194 (help pages), 0201 and 0204 (accessibility
  checks), `workbench/drafts/sync/STAGE1.md` (Lane B's "replace this detail" gate)

## In plain words
If an Important detail was typed as something that stays on this computer (such as "Ask the neighbour for the key")
and its kind is later changed to one that is shared (such as Medication) without retyping it, its text stays here.
Until now nobody could see that. Now **What your other computers get** lists each held detail by its record and kind
(never its words), the record's own page says so, and a **Replace this detail** page saves new text on purpose. The
new text then follows the list's sharing choice. The page warns that once computers are paired, a copy already on
another computer cannot be erased from here. Doing nothing keeps it held.

## What we chose
1. **What counts as held and worth showing** (`sync.held_details`). A row of `core__sync_held` whose record still
   exists (not deleted) and whose kind is now one that would be shared. A held row whose kind went back to one that
   stays here (access, other) is not shown: its text would not travel anyway. The reader selects only the record's
   number and kind, never the held column, so no page built from it can show the text.
2. **The section on the sharing page.** Placement: after "How these choices work" and the health question card,
   before the Jump to links, so it is seen without scrolling. It is drawn only when something is held.
   - Heading: **Held on this computer** (an `h2`, like the other cards).
   - Words: "This detail was (These details were) typed as a kind that stays on this computer, and its (their) kind
     was changed later to one that is shared. So the old text stays here, and is not kept ready for your other
     computers, until someone types new text."
   - One line per detail: the record's ordinary title as a link to its page ("Important details #4"), whose it is in
     brackets when the record belongs to a person ("(Sofia Garcia)"; a private list's owner is never named, as on
     the confirmation, decision 0198), then "Important details, detail, kind now “Medication”. Held since
     17/12/26." and a **Replace this detail** link whose hidden words add the record's title (decision 0135).
   - Last line: "To keep it held, do nothing: it stays on this computer until its text is typed again." Keeping it
     held is not a button, because it changes nothing.
3. **On the record's own page** (read view and edit form), a notice under the other notices: "Detail is held on
   this computer. It was typed as a kind that stays here, and its kind is now “Medication”, so its text stays here
   until someone types it again." with a **Replace this detail** link. The text itself stays behind Show as before.
4. **The Replace this detail page** (`/t/<list>/<record>/replace/<detail>`, a plain page and form, no script):
   - Breadcrumb Home · list · record; `h1` **Replace this detail**.
   - A card, `h2` "Why it is held", says the detail of the record was typed as a kind that stays here, its kind is
     now "Medication", which is shared, so the old text stays until new text is typed; and "To read the old text,
     open the record and press Show." The old text is never on this page and the box starts empty.
   - One labelled box, "New text for detail", `autocomplete="off"`, full width (fits 320px).
   - Under it, linked to the box by `aria-describedby`, where the new text would go, worked out from the list's
     sharing choice now: "When you save, the new text replaces the old text here and is kept ready for your other
     computers, because Important details is shared for “Medication”." or, while the list is kept here or not
     answered yet, "…For now it stays on this computer too, because of the sharing choice for Important details in
     What your other computers get." Then, in bold: **"Once computers are paired, a copy already on another
     computer cannot be erased from here."** This is true today (nothing is paired) and stays true after pairing.
   - Buttons: **Replace this detail** (submit) and **Keep it held** (a link back to the record, changing nothing).
   - After saving, the browser is sent to the same address with `?done=1`: `h1` "Detail replaced", "The new text is
     saved. The old text is kept only in this record's history on this computer.", and Back to the record.
   - Problems, shown in a `role="alert"` line tied to the box: empty ("Type the new text, or leave it held."), the
     same text as before ("That is the same text as before, so nothing was changed and it is still held. Type the
     new text, or leave it held."; the typed words are not put back, because they are the held text), a code or
     number the program never keeps (the usual decision 0141 message; the refused words are not put back), and a
     second press after the hold ended ("Nothing is held for this detail any more, so nothing was changed.", 409).
   - A detail that is not held shows "… is not held. Change it on its page as usual." Only a detail with a
     kind-dependent travel rule has this page; anything else is "not found".
5. **How it saves.** The page token is required (as for every form). The new text is saved with `Records.update`,
   the one checked write path (decision 0032): the usual checks, history and change log in one transaction. The
   hold ends only because the text changed (`sync._note_kind_changes`, unchanged), so the only value that can reach
   the change log is the newly typed text, and only if the list's sharing choice lets it travel. Nothing new
   writes to `core__sync_held` or the change log.
6. **Help.** One paragraph on the sharing help page names Held on this computer, Replace this detail and Keep it
   held; the Replace page's "Help with this page" opens that topic.

## Why we chose it
- 0100 point 6 requires this action and its warning before stage 2 pairs a computer.
- Saving through `Records.update` keeps one write path: no second way for a value to enter the change log.
- Never reading the held value for the summary or the Replace page means a mistake in a template cannot show it.
- Showing a held detail only while its kind would travel keeps the list to the cases that need a choice.

## What else we considered
- **Lane B's fuller proposal** (STAGE1.md): a new permanent ID for the replaced detail and a delete marker for the
  old shared one. It only matters once copies exist on other computers; with nothing paired it would add IDs and
  markers for no benefit. Left for stage 2, which must decide it before the first pairing.
- **Blocking a kind change across the line** (STAGE1.md's acceptance check 8). Not done: the hold already keeps the
  value here, and blocking an ordinary edit would surprise a household today.
- **A "Keep it held" button that records the choice.** It would change nothing, so a sentence is enough.
- **Prefilling the box with the old text** for editing. Refused: it would put the held text on a page.

## What this costs us (the downsides)
- The ordinary edit form also ends the hold when the text is changed there, without this page's warning. The record
  page's notice points to Replace this detail, but a household may still edit the text directly.
- Naming the person in brackets on the sharing page tells whoever opens Settings whose detail it is (the detail is
  not named). The record's page shows the same, so nothing new is revealed.
- One more page and one more help paragraph to keep true.

## How hard it is to undo
Easy. Remove `held_detail_page.py`, its template, the section in `sharing.html`, the notice in `form.html` and the
help paragraph; `sync.held_details` only reads. No data or migration changes.

## We should revisit this if
- Stage 2 pairs computers: decide then whether a replace also sends a delete marker for the old copy, and whether a
  kind change across the line must be blocked while paired.
- Households edit held text on the ordinary form and are surprised later; then show the warning there too.
