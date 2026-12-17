# 0304. Links to records kept on this computer travel as a "kept here" marker, never as an ID

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0100 (permanent IDs and the change log), 0115 (optional links), 0117 (reminder moves), 0140
  (sharing choices), 0145 (health lists ask first)
- **Acts on:** the consent and access review of 17 December 2026, findings 6e and 6i; the phone plan's rule that a
  phone shows **"Linked detail is kept on the main computer"** and never sees the ID of something it was not given
  (`workbench/drafts/phone/PLAN.md`, `WEB_CONTRACT.md`)

## In plain words
Some records point at other records: a medicine dose points at the medical detail it was for, a paper points at the
place it is kept. When the household keeps the second list on this computer (or has not answered the health
question yet), nothing about it goes anywhere, and now that includes the pointer. The shared record still says
"this is linked to something", but only as **kept on this computer**, with no number another computer could use. If
the household later shares that list, the links are reconnected from the full copy that sharing sends.

Separately, a module can no longer make a health or private list write lines into a more open list, so a future
"each dose takes one tablet off Stock" cannot show every dose on a shared Stock list.

## What we chose
1. **The wire form.** A link column (`type = "link"`) whose value points into a list that stays on this computer is
   written as the object `{"kept_here": true}` (`sync.KEPT_LINK`, checked with `sync.is_kept_link`). It carries no
   ID, no list name and no words. An empty link stays empty (`null`), and a link into a shared list is the linked
   record's permanent ID as before. A list "stays on this computer" when it is Only on this computer, a health list
   not answered yet, or not in use here (its module is off or not installed): `sync_sharing.target_kept`. Without a
   list of the lists in use, every link into another list is the marker (it fails closed).
2. **Everywhere a value is taken.** Every place the change log and the first copy take a value now follows it:
   - `sync.record`: the line's `patch` (via `_project`). Records and Tidy pass their lists in use (`registry`).
     The line's other fields are unchanged: the record's own ID, its list's name, revisions, operation, epoch,
     action, the changed field names (`columns`, a name and never a value), `withheld` names, `effect` and time.
   - `sync._record_pairs` (many-to-many links): a pair into a list kept here is **not written at all**, because a
     pair line has room only for the other record's ID.
   - `sync.snapshot`: each record's `values` (via `_project`), the `pairs` (left out the same way), and
     `reminder_moves`, the one core table the copy includes. A reminder move is in the copy only when both of its
     lists are in use and shared; otherwise it is left out whole, IDs, list names and state. `household_id`,
     `epoch` and `exchange_schema` are the household's own and unchanged. For a pairing's first copy under
     the rules agreed (decision 0302), a list kept here by today's choices or by the agreement counts as kept,
     so the links into it are the marker too.
   - `sync_sharing.scrub`, which rewrites waiting lines when a list is kept here: it now also turns links into
     that list from other lists' waiting lines into the marker and removes pair lines that name its records. It
     runs when the household keeps a list here and at start-up for health lists not answered yet.
   - `sync_sharing.mask_waiting_cards` only masks card numbers and takes nothing new.
3. **Reconnecting later.** `sync.relink(conn, registry, lists)` lists, for lists that are shared again, every link
   and pair into them from shared records, with real IDs. A later stage sends it with those lists' full copy
   (0140 already says a list shared again needs a full copy; the review's finding 6c will record when that
   happened). It is built offline and sends nothing. Nothing on this computer is ever changed: the saved link stays
   exactly as typed.
4. **No derived writes out of a health or private list.** At load time, `adjusts`, `total`, an action that adds a
   record (with `copy`) and its `latest` date written back, `takes_from` and `takes_over` are refused when they
   start from a health list (`health = true`) and write into a list that is not health, or start from a private
   list (`private = true`) and write into a list that is not private. The message names the list and this
   decision. Every shipped module in `modules/` and the example in `examples/` loads unchanged.
5. **Readiness answers are outside this contract.** Readiness saves a text reference to a medical detail in two
   text columns. They are not link columns, so this marker neither covers nor depends on them; another change
   marks them as never travelling.

Tests: `tests/test_sync_kept_links_0304.py`; `tests/test_optional_links.py` test 10 now expects the marker while Our
home is off, and the real ID again once it is on.

## Why we chose it
- **It gives away the least that still works.** No ID means another computer or phone cannot match, count or keep
  anything of a list it was not given. Saying only "kept here" is exactly what the phone plan shows, so a phone
  never guesses a name or shows a blank that looks like "no link".
- **It cannot be mistaken for an ID or for "no link".** An object is not a text ID, and `null` already means the
  link was cleared. A receiving computer that sees the marker keeps whatever it had and shows the neutral line.
- **Reconnecting needs no secret.** The real ID is only ever sent once the list it belongs to is shared, together
  with that list's own records.
- **The load rule stops a leak before it can be written,** for every module, without naming one.

## What else we considered
- **The ID plus a "kept on main" flag.** Lost: the ID is the thing the phone must never see. A random ID reveals
  little, but it lets another computer count links to one hidden record, and it is still an identifier.
- **Withholding the link field (listing it in `withheld`).** Lost: the field name would appear only when the link
  points somewhere hidden, so it reveals as much as the marker but cannot be told apart from "this detail never
  travels", and the phone could not say "Linked detail is kept on the main computer".
- **A marker string such as "kept-here".** Lost narrowly: an object is harder to treat as an ID by mistake.
- **Keeping the ID while a module is off (0115's earlier wording).** Lost: while Our home is off its records are
  not in the copy, so the ID would point at something the other computer was not given. The saved link itself is
  unchanged, as 0115 promises; only what would be sent changed.
- **For the load rule, "health or private" either way.** Lost: a private (but not health) list can be shared
  without the health question, and a health (but not private) list shows on Home and to helpers, so each kind must
  carry over to the list written into.

## What this costs us (the downsides)
- Another computer learns that a shared record is linked to *something* kept here (as it did before, through the
  ID). A many-to-many link into a hidden list is left out entirely, so a phone cannot say "some linked items are
  kept on the main computer" for those.
- A later stage must send `relink` with a list's full copy when it is shared again, or links stay as markers there.
- A household that switches a module off here sends markers for links into it until it is switched on again.
- Two health lists can still be answered differently (one shared, one kept here). The load rule only stops writes
  from a health list into a list that does not ask the health question at all.
- A change written by code that does not pass its lists in use (none today) writes markers for every link into
  another list: safe, but less useful.

## How hard it is to undo
Easy for the code: `_project` would write the ID again and `relink` would go. Lines and copies already written with
the marker would need a full copy to restore their links, which is what `relink` gives. The load rule is one
function and one call in `modules.py`.

## We should revisit this if
- A phone or second computer needs to show how many hidden items a many-to-many link has.
- Pairing (stage 2) records when a list was shared again, so `relink` can run from that record.
- A shipped module needs a derived write between two health lists the household may answer differently.
