# 0302. The pairing consent record: what was agreed, kept on this computer

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1; User 1 asked on 17 December 2026 for the consent and
  access groundwork to be done right first, because phones rely on it)
- **Builds on:** 0089 (household sync direction), 0100 (sync stage 1), 0140 (sharing choices), 0145 (health lists ask
  first), Lane B's pairing design (`workbench/drafts/sync/PAIRING.md`)

## In plain words
When pairing with another computer is built, the household will say yes to "What User 2's laptop will get". This
change builds the place where that yes is kept: the exact sharing choices agreed, which modules were in use, who
said yes and when. Nothing is sent anywhere and there is no new screen. The record is **not used until pairing is
built**; until then it only exists, with its tests, so pairing can rely on it. It also builds three checks pairing
needs: what would now share more than was agreed (which needs a fresh yes), a first copy that follows exactly what
was agreed, and which lists were shared again after a point in time.

## What we chose
1. **A new core table, `core__sync_consents` (core migration 0021).** One row per yes: a random pairing ID, the
   household's own name for the other computer (up to 60 characters, such as "User 2's laptop"), who agreed (a
   household label such as "User 1", no account data), when, the household ID, the epoch, the exchange format, the
   history line number at that moment, the sharing rules and the module versions. The rules are JSON of list and
   detail names with choice words only (`{"stock__items": "shared", "stock__movements.price": "local"}`), exactly
   what `sync_sharing.current` gives: never a value. A fresh yes for the same pairing adds a new row with the same
   pairing ID; the newest holds. The name and the label are one line each and pass the 0141 check (no card number,
   code or ID number).
2. **A yes is refused** while any health list is not answered (0145) or while `sync.check` finds a problem, and when
   the rules the screen showed differ from today's (the household changed a choice in another window). Nothing is
   kept then.
3. **`sync.before_pairing`** lists everything that blocks an exchange: what `sync.check` finds plus each unanswered
   health list (0145 point 5). `sync.check` itself is unchanged, because nine test files and the sync checks expect
   it to stay empty while health lists are unanswered.
4. **`needs_fresh_yes`** compares today's rules with the agreed ones, list by list and detail by detail, with the
   same test the page uses for "Start sharing these private things?" (`sync_sharing.compare`, which `starts` now
   calls). Anything that would share more needs a fresh yes, and whether it is private is said the same way. A list
   or detail the agreement never named (a module switched on later, a detail its module only now lets travel) counts
   as kept here when agreed, so sharing it needs a yes. What is now kept here is reported separately and needs no yes.
   Module changes and an epoch change are reported too, for the screen to mention.
5. **The first copy follows the agreement.** `sync.snapshot(conn, registry, agreed=...)` (and `first_copy`) uses the
   agreed rules instead of today's choices, so the copy is exactly what was shown (PAIRING.md check 5). Where the
   household has since kept something here, that stays out too: less always takes effect at once. A reminder move
   that names a record of a list kept here is left out of that copy. Without `agreed`, the snapshot is exactly as
   before.
6. **Lists shared again.** `sync_sharing.shared_again` reads the sharing history after a point (a history line number
   or a time) and names each list that moved from kept here (or not answered) to shared, each list whose private
   details started to travel, and each detail that moved from kept here to shared, if still shared now. Stage 2 must
   send these from a full copy, because their records did not reach the change log while kept here (0140's
   downside). `shared_again_since(consent)` asks it from the moment of a yes.

## Why we chose it
- PAIRING.md rule 4 and check 5 need a record of what was agreed; without it a later screen cannot know what "more"
  means, and the first copy would follow whatever the choices are when it is made, not what was shown.
- One definition of "more" for the page and for pairing, so a household is never asked differently for the same change.
- Kept apart from `sync.check` so nothing that works today changes; pairing calls the stricter `before_pairing`.
- Names and choice words only: the record can be shown, exported or compared without holding anything private.

## What else we considered
- **Adding unanswered health lists to `sync.check`:** it would break its callers, which treat an empty answer as "the
  IDs and links are sound", and they are right to; a sibling function says more without changing what they read.
- **Storing the rules as a copy of `core__sharing_choices`:** that holds only differences from each module's rule, so
  a module update would silently change what the record means. The full effective choices do not.
- **Following today's choices in the first copy:** simpler, but a choice changed between the yes and the copy would
  send something nobody agreed to.

## What this costs us (the downsides)
- Nothing reads the record until pairing is built, so it is untested against a real exchange.
- PAIRING.md has two people say yes, each on their own computer. This keeps main's yes only; the member's own yes
  will be kept on the member's computer when that side is built.
- A first copy made after the household kept something here sends less than was agreed. That is the safe way, but the
  other computer then lacks those records until they are shared and sent from a full copy again.
- `shared_again` reads history. A list whose module changed its own rule (rather than the household's choice) is not
  in that history; `needs_fresh_yes` catches it as more than agreed, but stage 2 must also send it from a full copy.
- A new core table means one more migration to carry; a household can never remove it, only stop using it.

## How hard it is to undo
Easy while pairing is not built: nothing reads the table, so dropping it needs one new migration and removing
`sync_consent.py`, the `agreed` argument of `sync.snapshot`, `before_pairing`, `compare`, `agreed_rules`, `stricter`
and `shared_again`. Once pairing uses it, Medium: pairing would need another place to keep the yes.

## We should revisit this if
- Pairing's screens need something the record does not keep (such as each private line ticked separately).
- Members' own refusals ("Not on this computer") are built: they may belong beside this record.
- A household finds "Your sharing choices changed while you were looking" confusing.
