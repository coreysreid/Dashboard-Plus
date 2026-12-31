# 0414. Connector answers are short, clear and sent once

- **Status:** Accepted
- **Date:** 2026-12-31
- **Decided by:** User 1 (findings 2, 6, 7, 8, 9 and 17 of [the connector test](../plans/connector-test-recommendations.md)); Claude for how each is done (delegated)
- **Builds on:** 0083 (the connector), 0097 (links to new records), 0102 (starting amounts and the guide), 0112 (counted twice), 0117 (reminders that move), 0353 (what crossed)

## In plain words
An assistant used to get every answer twice, with every field of every list. It now gets a short list first and asks for
the part it needs. Messages name the tool to use, and three gaps that made it guess are closed.

## Decision
- **Sent once (2).** A tool's answer is compact JSON as text. The second copy, `structuredContent`, is gone.
- **Short first (2).** The guide and the list of tables give names only until a `table` or `module` is named. The web API
  still gives everything unless `detail=summary` is asked for, so other programs see no change. With every part ticked, the
  first guide went from about 166 KB to 19 KB, and the list of tables from about 358 KB to 11 KB.
- **Not given and not there read the same.** Naming a part the connection was not given is answered like one that does not
  exist.
- **Tool names (6).** Refusals and the guide name the tool, with the web address after it.
- **Links to new records (7).** A field that holds several links may point at new records in the same send, mixed with ones
  already there: `[{"ref": 0}, 12]`. Accepting and rejecting follow them as for a single link.
- **Vehicle insurance (8).** While the household has not chosen where those reminders are kept, the guide says to ask first.
- **Where it is kept (17).** A Stock item read by a connection has `kept_at`: each place, its path and the amount there. It
  is left out when the batches, the places or either list's place or amount is private or marked sensitive. The batches
  read this way count as read on Settings, Connections.
- **Opening amount (9).** A new item may say `opening_on`, the day its starting amount was counted. A Stock in dated after
  that day is a real addition and gives no warning. One dated that day or before still warns. Without it, nothing changes.

## What this costs us (the downsides)
- An assistant makes one more call before its first suggestion into a list.
- An app that shows only `structuredContent` would show nothing. The protocol asks every app to read the text.
- The opening day is kept with the suggestion and shown on Review. It is not a detail of the item, and the item's chart
  still starts on the day it was accepted.
- The numbers under Connections go up, because batches are now counted when items are read.

## How hard it is to undo
Easy: nothing in the records changed.
