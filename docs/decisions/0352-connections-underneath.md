# 0352. Connections underneath: one table and one function decide what may cross

- **Status:** Accepted
- **Date:** 2026-12-22
- **Decided by:** User 1 for the design (accounts, devices and connections, decision 0334, stage 2); Claude for how it
  is built (delegated).
- **Builds on:** 0066 and 0093 (keys and their file), 0305 (a helper's own yeses), 0307 (a restore never loosens),
  0308 (a helper's lists), 0351 (what is sensitive)

## In plain words
Nothing looks or works differently. Underneath, each helper is now stored as a *connection*, and one piece of the
program decides what any connection may see. Later, other devices and people can use the same rules, so there is only
one place where a mistake about sharing could be made. Your helpers keep their keys, lists and suggestions.

## What we chose
- **`core__connections`** (core migration 0026) is the old helpers table under its new name, so every number, key
  name, suggestion and history line still belongs to the same helper. It gains a `kind`: `program` for every helper.
  `device` and `person` are named for later stages, cannot be made, and are given nothing if one is ever found.
- **`core__connection_lists`** holds one row for each list a connection was given, in place of a list inside one field.
  A helper from before 0308 keeps "every list of its parts" until its lists are written in by name, as before.
- **One deciding function,** `connections.may_cross(connection, lists, list, record)`. It answers whether the list or
  record may cross and which details may. Every other question (`allowed_registry`, `private_columns`, `hidden_links`)
  repeats it, and the record routes ask it for each record they send. Anything not plainly allowed is refused.
- **Nothing starts with access,** and nothing has more than it had: the rule is the one from 0074 to 0351.
- **The old name still reads.** A view called `core__helpers` answers as the old table did, so a restore can read a
  copy from before or after with the same words. It can never change which lists are given. The interface, the code's
  "helper" names, the history's names and the key file stay until the rename (stage 3 of the design).
- **App settings need no move.** What a household pastes into an assistant's app holds a helper's key and an address,
  no permission of its own, so it follows that helper's connection.

## Where this stops short of the design
- The design's second rule, "never leaves this device", is about other computers. Helpers read some ordinary details
  marked `travels = "never"` today, so applying it to them would take something away. It is left for devices.
- The rule about the person behind a connection waits for "whose records are whose" (stage 8).

## How it was checked
- Every existing API, helper and consent test passes without being touched.
- For each example household, every answer of the API and guide, every export and every sheet was compared before and
  after and was the same. `tests/test_connection_answers_0351.py` keeps the part of that which can be kept.
- `tests/test_connections_0352.py` writes the old rule out separately and compares it with the new function, for every
  list and many shapes of helper. It also moves a data file holding every shape of old helper and compares each value.
- The update makes a backup first, as every update does, and the test puts that copy back. As always since 0305, a
  restore asks for the health and access hint yeses again.

## What else we considered
- **A new table beside the old one, kept in step.** Two answers to "what may it see" is the risk this removes.
- **Rename everything now.** It would touch every page, test and help text at once. It is its own step.
- **Move the sharing choices for other computers too.** No computer connects yet; they join when devices do.

## What this costs us (the downsides)
- Two names for one thing in the code until the rename.
- The view is one more thing to remove then. Its trigger lets old statements still change a helper.
- An older version of the program cannot open the moved data file; the backup made at the update is the way back.
- The migration drops a column, which needs SQLite 3.35 or newer. Every packaged build has it. Someone running the
  source with an older SQLite is told so in plain words before the backup or any change, and their file stays as it was.
- Three stored kinds with one in use is a small guess about later stages.

## How hard it is to undo
Medium. A later migration can put the lists back in one field and the old name on the table; the test helper
`before_connections` in `tests/support.py` does exactly that.

## We should revisit this if
- A device or person connection needs an answer `may_cross` cannot give, such as whose records they are (stage 8).
