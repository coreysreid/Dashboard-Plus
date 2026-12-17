# 0307. Health lists leave in an export only with a tick, and a restore never brings back a yes taken back

- **Status:** Accepted
- **Date:** 2026-12-18
- **Decided by:** User 1 (the rule, 18 December 2026: "Everything is consent based." and "it should be consent for
  sharing with anyone, another user, an agent, a family."); Claude (the technical shape and every word on the pages,
  delegated)
- **Builds on:** 0066 (helper keys are never in a backup), 0078 (Export my records), 0120 (private history is never
  exported), 0140 (sharing choices), 0145 (health lists ask first), 0302 (pairing consent), 0305 (a helper's own
  yeses, pull request #410), 0306 (every list starts "not answered yet", pull request #412)

## In plain words
Two gaps let something leave, or come back, without a yes. **Export my records** put health lists (Important
details, a pet's treatments and vet visits, Food and weight notes) into the download without asking. Now they are
left out unless you tick **Also include my health lists**, which names them, and every export is noted in history
with your answer. **Restoring an older backup** could bring back a yes you had since taken back: a list you had
moved to "Only on this computer", a pairing yes, or a helper's access. Now a restore keeps, for each of these, the
stricter of the backup's answer and the one you had just before. Your records themselves come back exactly as
before, and your backups still hold everything.

## What User 1 said
**Decision (User 1), 18 December 2026:** "Everything is consent based." and "it should be consent for sharing with
anyone, another user, an agent, a family." Nothing about the household leaves this computer or is shown to someone
else unless someone in the household said yes to it, and a yes can be taken back.

## What we chose

### 1. Export my records (`core/export.py`, `web/export_page.py`, `export.html`)
1. **Which lists ask.** A list its module marks `health = true` that is not private history
   (`export.health_list`): today Important details, Treatments and medicine, Treatments given, Vet visits and Food
   and weight notes. Private history (medicine doses, medicine plans, doctor and other visits, money back) is still
   never exported (0120), tick or not.
2. **Left out by default.** `export.build(..., include_health=False)`. The page's box is unticked every time the page
   opens; nothing remembers an earlier tick. The download includes them only when the form sends
   `include_health=yes`.
3. **The page, every word.** The list under *What you get* no longer names the health lists. When any is switched on,
   a card follows *Private details are left out*:
   - Heading: **Health lists are left out unless you tick the box**
   - "These lists hold health details: <title> (<part>), .... They are not in the download unless you tick **Also
     include my health lists** below. They always stay in Dashboard Plus and in your backups."
   - Beside *Also include records I deleted*, a second box: **Also include my health lists: <titles, comma
     separated>**, with the help line "Anyone who opens the file can read them. Left unticked, they stay out of the
     download. Your choice is noted in history."
   With no health list switched on, neither the card nor the box is shown.
4. **The file says so.** `manifest.json` gains `includes_health_lists` (true or false) and `health_lists_left_out`
   (titles). README.txt's *Keep it private* adds "Lists of health details are in it only if you ticked "Also include
   my health lists"." and its notes end with either "Health lists left out because you did not tick to include
   them: <titles>. They stay in Dashboard Plus and in your backups." or "Health lists you ticked to include:
   <titles>."
5. **History.** Every download is one `core__audit` line (`action = 'export'`, `table_name = 'core__export'`,
   `record_id = 0`, actor `person`) whose `after` is `{"health_yes": true|false, "health_lists": [list names the yes
   covered], "include_deleted": true|false}`: names only, never a value (`export.record`).
6. **Backups do not change.** `backups.py` copies the whole data file and is the household's own copy on this
   computer; it is not an export and still holds every list, health and private ones included (tested).

### 2. Restore (`core/restore.py`)
1. **Before staging**, the records in use are read (read only) for every yes they hold (`_answers`): each list's and
   detail's sharing answer (`sync_sharing.current`), the pairing yeses kept (`core__sync_consents`, 0302), and each
   helper's access, parts, whether it is on, and any column of its own yeses (`*_yes_at`, 0305).
2. **In the prepared copy** (`_keep_answers`), after the existing steps:
   - **Sharing:** for each list and detail, where the copy's answer shares more than today's (`sync_sharing.loosens`;
     "not answered yet" and "Only on this computer" are the strictest), today's answer is saved with
     `sync_sharing.apply`, so it is one history line (actor `system:restore`) and the change log is cleaned of
     anything now kept here. Where the copy is stricter, or equal, the copy's answer stands, as before.
   - **Pairing yeses:** a row of `core__sync_consents` that is not in today's records (same pairing, same moment,
     same rules) is removed from the copy, with a history line `sync_consent_not_restored` naming the pairing, the
     computer's name, who agreed and when. A pairing agreed after the backup was made is not in the copy, so it asks
     again: that is a restore putting things back as they were, and it fails closed.
   - **Helpers:** a helper that is on in the copy is turned off (`helper_off`, actor `system:restore`) if today's
     records do not have it on, or share no part with it; otherwise it keeps only the parts it has today, **Look
     only** if that is what it has today, and none of its own yeses that today lacks (`helper_narrowed`, with before
     and after). Keys are still never in a backup (0066); `_turn_off_lost_helpers` still runs first.
3. **Nothing else changes.** Records, history, settings and every other part of the copy are put back exactly as
   before; nothing of the household's records is removed.
4. **A yes taken back while the copy is prepared still holds.** Just before the swap, with no page using the data
   file, the answers are read again; if any changed, the restore stops with "Your sharing choices, a helper or a
   pairing changed while the backup was being prepared, so it was not put back. Try again. Nothing was changed."
5. **Undo of a restore** puts back the copy from just before the restore, whose yeses were the household's own a
   moment earlier and were never taken back. So Undo brings back what the restore narrowed, and holds to today's
   answer only what history says changed after the restore (the restore journal keeps the last history line of the
   restored records, `answers_mark`). A journal from before this change has no mark, so Undo then keeps the stricter
   answer for everything (fails closed).
6. **The pages, every word.**
   - *Backup restored* and *Restore undone*, only when something was kept: "<n> yes was not brought back." (or "<n>
     yeses were not brought back.") "This backup said yes to more than your records did just before, so your answer
     from just before was kept: sharing with your other computers, a helper's access, or a pairing with another
     computer that you took back stays taken back. See What your other computers get and Helpers." (both links).
   - The Undo restore box adds: "A sharing choice, a helper's access or a pairing that you took back since the
     restore stays taken back."
   - *Earlier sharing choices* on What your other computers get marks such a line "(kept as it was just before a
     restore)".
   - Help, Backups and restore, and Help, Private details and Show say the same in a sentence each.

## Why we chose it
- User 1's rule: nothing leaves without a yes, and a yes can be taken back. An export is something leaving the
  computer; a restore must not quietly undo a take-back.
- Health lists are exactly the lists decision 0145 holds back from the household's own other computers until asked;
  the export was the one way out that did not ask.
- Keeping the stricter answer, list by list and detail by detail, reuses the one definition of "shares more" the
  sharing page and pairing already use (0140, 0302), so the three can never disagree.
- Reading Undo's changes from history, not from values, catches a yes given and then taken back again after the
  restore.

## What else we considered
- **Asking on the restore page which answers to keep.** More questions on a page meant for getting records back; the
  stricter answer is always safe and can be loosened on the sharing page with its own confirmation.
- **Clearing every sharing answer and helper yes on restore.** Simpler, but it would take away yeses nobody took
  back, and the household would have to answer everything again.
- **A core migration to mark pairing yeses as taken back** instead of removing the copy's row. Not needed: the copy's
  row was never in today's records, and the history line keeps what it said.
- **Leaving health lists in the export with a warning.** A warning is not a yes.

## What this costs us (the downsides)
- A household that wanted its health lists in every export has to tick the box each time.
- A restore of a backup that shared more puts sharing back stricter than the backup had it; the household shares
  again on the sharing page, which asks first for anything private.
- After a restore and Undo, a yes given and taken back again after the restore stays taken back even if the copy
  from before had it. That is the safe side.
- A readiness answer's own reference to a health record (`readiness__answers.record`) is a text column, so the
  export still writes its permanent ID when Readiness is exported; it names the list but no detail. Left for a later
  change.
- Pull request #410 (0305) also clears every helper yes on restore; if both are merged, its rule is the stricter one
  and wins.

## How hard it is to undo
Easy. Default `include_health` to true and drop the card and box; remove `_keep_answers` from `_stage` and the
re-read before the swap. No data format changed and no migration was added.

## We should revisit this if
- Households regularly tick the health box and ask for it to be remembered (then: a remembered choice, noted in
  history, shown on the page).
- Pairing or phones add another kind of yes (a member's refusal, a phone's view): it must join `_answers` and
  `_keep_answers`.
