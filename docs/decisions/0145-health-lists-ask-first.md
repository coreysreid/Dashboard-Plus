# 0145. Health lists ask first: "Share them or keep them here?"

- **Status:** Accepted; its "not answered yet" start now applies to every list a module lets travel, not only health lists (decision 0306)
- **Date:** 2026-11-28
- **Decided by:** User 1 (the rule: "When two computers pair for the first time, ask first", 2026-11-28); Claude (which lists count and the technical shape, delegated)
- **Builds on:** 0140 (sharing choices), 0089 (household sync direction), 0100 (sync stage 1: the change log), 0120 (medicine doses)
- **Acts on:** Lane B's check, workbench item 115 (`workbench/reports/2026-11-27-sharing-choices-check.md`, PR #224)

## In plain words
Medicine doses, people's medical details and a pet's treatments and vet visits
no longer start out shared. Until someone in the household answers **"Share
them or keep them here?"**, they stay only on this computer, exactly as if the
household had chosen Only on this computer: nothing of them is kept ready to go
to another computer. The question is on **Settings, What your other computers
get**, with two buttons, **Share them** and **Keep them here**. Settings points
to it while it is unanswered. Sharing a list with private details still asks
"Start sharing these private things?" first, and Undo puts the question back.

## What User 1 said
Lane B found that Medicine doses (amounts too) and medical details started
Shared without anyone saying yes (decision 0140 kept 0089's "medical safety
details travel"). User 1 decided on 2026-11-28: "When two computers pair for
the first time, ask first" for medicine doses and medical details.

## What we chose
1. **A declared property, not a list of names.** A table in `tables.toml` may
   say `health = true`: its records are someone's health, a person's or an
   animal's. It is checked when the module loads like every other table key:
   it must be true or false, and a health list may not also say `travels` (its
   start is "not answered yet", so a `travels` rule there would mean nothing).
   `sync_sharing.py` still names no module.
2. **Which lists say so:**
   - Medicine doses (`medicine_doses.doses`): doses and amounts.
   - Important details (`people.important_info`): allergies, conditions,
     medications, care needs and diet. The list also holds access
     instructions, which already never travel by kind; the question is for the
     whole list, since another computer would otherwise still learn that a
     person has a medical detail.
   - Pets' Treatments and medicine, Treatments given and Vet visits
     (`pets.treatments`, `pets.given`, `pets.vet_visits`): a pet's medicines,
     doses and why it saw the vet.
   - **Not** Medical readiness (first aid kits, kit checks, first aid
     training): these are supplies and a course date, not anyone's health.
     **Not** Pets' Weigh-ins: a weight, not a medicine or a diagnosis. Either can
     be added later with one line in its `tables.toml`.
3. **"Not answered yet" (`ask`) is the default of a health list**
   (`sync_sharing.list_default`). It is never stored and never offered as a
   choice. Everything that writes or builds anything for another computer
   treats it exactly as Only on this computer (`sync_sharing.kept_here`):
   `sync.record` writes no change-log line (a value typed under a kind that
   stays here is still held, as for a list kept here), `sync.snapshot` (the
   first full copy) leaves the list out, link pairs are not logged, and
   `scrub` removes waiting lines of such a list. In ranking for "does this
   share more", `ask` counts the same as Only on this computer.
4. **The question.** On the sharing page, a card at the top says which lists
   still need an answer, with a link to each. Each such list shows
   **"Share them or keep them here?"**, "This list holds health details. Until
   someone answers, it stays only on this computer.", and **Share them** and
   **Keep them here** (`POST /settings/sharing/answer`, page token needed; a
   stale page that was answered meanwhile changes nothing). The answer is saved
   with the usual `sharing.apply`: one line in history. **Share them** means the
   list's usual Shared, with each detail at its own usual (a medical detail
   still only for the medical kinds); on a list with private details (Medicine
   doses, Important details) it goes through the existing **Start sharing these
   private things?** confirmation first. **Undo** of Share them puts the list
   back to "not answered yet", and the question shows again. Keep them here is
   like any choice to keep something here: no Undo is needed, the radio buttons
   are there to change it. Once answered, the list shows the ordinary radio
   buttons.
5. **Where it is asked before pairing.** Pairing is not built yet. The sharing
   setup starts on Settings, so Settings section 8 says "Share them or keep them
   here? Medicine doses, Important details … hold health details. Nobody has
   answered yet, so they stay only on this computer. Answer now". When pairing
   is built (Lane B's design, `workbench/drafts/sync/PAIRING.md`), its step that
   lists what will travel must call `sync_sharing.unanswered(conn, registry)`
   and ask the same question for each list it returns, before any first copy
   is made; pairing must not finish while that list is not empty. Nothing needs
   to change in the change log or the snapshot for that: an unanswered list is
   already out of both.
6. **Existing households.** A household that has saved its own choice for one
   of these lists (a row in `core__sharing_choices`, such as Only on this
   computer) keeps it. One still on the usual moves to "not answered yet". Since
   decision 0140 never stores a choice that equals the usual, a household that
   once chose Shared, then the usual, looks the same as one that never chose;
   it is asked once more, which is the safe side. Change-log lines such lists
   wrote while they started Shared are removed at startup
   (`sync_sharing.hold_unanswered`): nothing has ever been sent (stage 1 sends
   nothing), so this only cleans what was waiting. Detail choices already saved
   for these lists are kept and apply once the list is shared.

## Why we chose it
- It is User 1's rule: medical and dose information does not leave this
  computer until someone in the household says yes.
- Treating "not answered yet" as Only on this computer everywhere that writes
  for sync keeps 0100's promise without a second rule to get wrong: there is one
  check, `kept_here`.
- A declared `health` key means a new module (a medication plan, Lane B item
  119) says so in its own file, and the loader checks it.
- Keeping the answer in the existing choices table, `apply` and history gives
  one history line, Undo and the private confirmation for free.

## What else we considered
- **Starting these lists as Only on this computer** (`travels = "never"`):
  simpler, but then nobody is ever asked; the household would have to find the
  page by itself, and "Only on this computer" would look like a choice someone
  made.
- **Asking only at pairing:** pairing is not built; until then the change log
  would keep medical lines ready to go, which is what User 1 wanted stopped.
- **Using the existing `private` table flag or sensitive columns:** `private`
  only covers Medicine doses, and sensitive columns include prices and account
  references, which are not health. A separate word says what it means.
- **Asking about each medical detail rather than the list:** the list is what
  tells another computer that a record exists, so asking about the list is the
  one question that keeps everything here.

## What this costs us (the downsides)
- Households that relied on medical details reaching a paired computer by
  default must now answer once; until they do, the other computer will not
  have allergies or medicines for the emergency sheet.
- Lines removed at startup are gone: if the household then shares, earlier
  doses reach another computer only through the first full copy at pairing
  (as decision 0140 already says for a list shared again).
- One more state to understand: "Not answered yet, so only on this computer"
  appears in history lines.
- Important details' access instructions are now asked about together with
  the medical kinds, although they never travel either way.

## How hard it is to undo
Easy while nothing is paired: remove `health = true` from the five tables and
those lists start Shared again; or drop the key and `ASK` from
`sync_sharing.py` and the answer route from the page. Saved answers stay as
ordinary choices.

## We should revisit this if
- Pairing is built: its consent step must use `unanswered()` (point 5).
- A household finds the question unclear, or answers "Keep them here" and then
  is surprised that the other computer has no allergies.
- A new module holds health records: it should say `health = true`.
