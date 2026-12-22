# 0353. What crossed: how much each helper read and suggested, by list and day

- **Status:** Accepted
- **Date:** 2026-12-22
- **Decided by:** User 1 for the design (accounts, devices and connections, decision 0334, stage 4); Claude for how it
  is built (delegated).
- **Builds on:** 0074 (the API's routes), 0307 (a restore never loosens), 0308 (a helper's lists), 0352 (connections)

## In plain words
Each helper in Settings, Helpers now says how much it read and suggested today, such as "3 records read, 1 suggested".
**What crossed** opens a page with every day, list by list. It keeps only the lists' names and the numbers, never what
a record says or is called.

## What we chose
- **One line for each connection, day, list and direction** (`core__connection_crossings`, core migration 0027): how
  many records and over how many requests. No time of day, no record number, no name and no value. The one function
  that writes refuses anything that is not shaped like a list's own name.
- **Reads:** a page of records counts each record sent, one record counts one, and what needs attention counts one for
  each line it sends, under that line's list. The same record read twice counts twice.
- **Suggestions:** new records and changes, counted as they are saved. The same request sent again is not counted
  again, and a refused one is not counted.
- **Kept before the reply is sent.** If a line cannot be kept, the helper gets an error and nothing is sent or saved,
  so nothing can cross without a line. `tests/test_connection_crossed_0353.py` fails when a new helper route appears
  until someone says whether it sends records.
- **It cannot keep growing.** Days are kept for twelve whole months and this one, then become a line for each month,
  and after five years one total. No count is lost.
- **Turning a helper off keeps its record.**
- **A restore keeps today's record** for every helper today's records know, so an older copy cannot make it look as if
  less was read. Undo does the same.
- **No helper can see it,** it is in no export, and nothing on a printed sheet or Home changed.

## What is not here yet
The design's page has a second list, **Access**: each yes, change and stop, with who and when. Those lines are already
in the history (`core__audit`) but are not shown on this page. "Who" waits for signing in (stage 5 or 7), so the two
belong together.

## What else we considered
- **A line for each request.** It would show when someone is at the computer and grow without end.
- **Which records were read.** More exact, but it makes a second list of private things, such as whose treatment.
- **Count after the reply.** Faster by a moment, and it could miss what really crossed.

## What this costs us (the downsides)
- Every read by a helper now writes a line, so a read can wait for another save to finish, and fails if the disk is
  full. Before, it would have worked.
- The list names alone say something, such as that a helper reads Pets' treatments every day. Anyone at this computer
  can open the page, as they can every page today.
- The names of lists and details, and replies about a helper's own suggestions, are not counted. A refused suggestion's
  words can name a record it clashed with, and that is not counted either.
- It is an honest record, not a sealed one: someone who can open the data file can change it.
- A helper made since the backup being restored is lost with its record, as the helper itself is.

## How hard it is to undo
Easy. Stop writing and showing it, and drop the table.

## We should revisit this if
- A household asks which records were read, or for one page across every helper.
- Helpers read so often that the extra write is felt.
