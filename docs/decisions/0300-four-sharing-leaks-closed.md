# 0300. Four sharing leaks closed: readiness references, access hints, cleaning at every start, health lists shared again

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (fixes that make the code keep rules User 1 already set in 0089, 0140 and 0145; delegated). User 1 said on 17 December 2026 that the consent and access work is fundamental and that phones rely on it being done right.
- **Builds on:** 0089 (access instructions never travel), 0100 (the change log), 0140 (sharing choices), 0145 (health lists ask first)
- **Found by:** an independent review of the consent and access model on 17 December 2026, run before pairing is built

## In plain words
Four places let something reach the list of changes kept ready for the household's other computers when the
household's own choices said it should not. Nothing has ever been sent (computers cannot be paired yet), so this
only cleans what was waiting and stops it happening again:
1. A readiness answer confirmed by a medical detail kept that detail's reference, so another computer would have
   learnt that a person has a recorded medication even while the medical list was "not answered yet".
2. Home layout's "Who to ask, or where the code is kept" travelled, although User 1 said in 0089 that access
   instructions (where a spare key is) never travel.
3. When a module made one of its own rules stricter, values already waiting stayed waiting.
4. A health list the household had answered "Keep them here" could later be shared without the "Start sharing
   these private things?" question.

## What we chose
1. **Readiness references stay here.** `record` and `record_check` in Your answers and Practice answers
   (`modules/readiness/tables.toml`) are `travels = "never"` with a fixed reason: "It points to a record on this
   computer, and each computer works it out again, so it never leaves." The answer, its dates and its note still
   travel. On the sharing page these two details show as always only on this computer.
2. **Access hints stay here, always.** The four Home layout `access_hint` columns are `travels = "never"` with a
   fixed reason: "Who to ask or where a code is kept is an access instruction, so it never leaves the computer
   where it was typed." This matches People's Access kind, which also never travels. They are **not** made private:
   they still show on the record's page without Show, and stay in the household's own export, because hiding them
   on this computer was never asked for.
3. **Every start cleans what is waiting.** Startup now calls `sync_sharing.clean_waiting` in place of
   `hold_unanswered`. It looks at every list in use and scrubs (decision 0140's `scrub`) only those with something
   to clean: a list kept here that still has lines, or a detail kept here whose name is still in a waiting value.
   A household with nothing to clean pays one small indexed look per list and detail kept here.
4. **A health list shared again asks first.** In `sync_sharing.starts`, a health list (0145) that moves from an
   answered "Only on this computer" to shared counts as private, so the page asks "Start sharing these private
   things?". Answering the health question **Share them** for the first time asks exactly as before (0145 point 4).

## Why we chose it
- Each is a case where the code broke a promise already made: 0145 ("nothing of them is kept ready to go"),
  0089 ("access instructions never travel"), 0140 ("a value that must stay home is never stored in anything that
  could be sent").
- Pairing and the phone apps will read this change log and the first full copy, so it has to be right first.
- All four only keep more on this computer. Nothing is shared that was not before.

## What else we considered
- **Making the access hint private** (Show to see, out of the export and away from helpers): tighter, but it
  changes what the household sees on its own computer and in its own export. Left for User 1 (see below).
- **Letting the household choose to share access hints** (`travels = "never"` without a fixed reason): 0089 said
  they never travel, and People's Access kind cannot be shared either. Fixed for now; one line to change.
- **Dropping the readiness reference only when its target list is kept here:** more precise but more code in the
  one write path; each computer already works the reference out again, so it never needs to travel.
- **Scrubbing every list at every start:** simplest, but it reads every waiting line on every start; a large
  household (decision 0202's speed gate) would feel it.
- **Asking again when Share them is the first answer to a health list:** the answer is already the household's yes.

## What this costs us (the downsides)
- Another computer will not have where a key is kept, even if the household wanted it to; it would need a change
  to the module.
- Each computer works out readiness matches itself, so a match confirmed on main is confirmed again on a member.
- Startup does a little more work: one look per list kept here and per detail kept here.
- A helper key that may read Home layout still reads the access hint, as before (see below).

## How hard it is to undo
Easy. Remove the `travels` keys from the two module files and the `health` clause in `starts`, and call
`hold_unanswered` at startup again. Lines already cleaned stay cleaned; nothing was ever sent.

## Left for User 1
- Whether a helper key (a local program the household lets in, decision 0082) should be able to read access hints
  and health lists. Today helpers are kept from private lists only.

## We should revisit this if
- Households want where a key is kept on their other computers: then a household choice with a confirmation.
- Startup gets slow for a household with a very long change log: then record the last cleaned position.
