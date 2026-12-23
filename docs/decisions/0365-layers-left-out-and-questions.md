# 0365. Pack layers: what is left out, and questions for User 1

- **Status:** Accepted
- **Date:** 2026-12-23
- **Decided by:** Project decision: leave unsourced facts out; questions for User 1.
- **Builds on:** 0363, 0193, 0188.

## In plain words
Everything in a country pack names an official page that was checked (AGENTS.md; 0025). This session cannot reach
official sites (its network refused them), so nothing could be checked. So no real state or council layer was written
and Australia's pack still has no 000. The mechanism is ready; the data is waiting for a checked source.

## What is left out, and why
1. **000 in Australia's national pack.** The answer is to use a national page (for example the Triple Zero site) and
   drop the readiness module's state-sourced copy (0108). The national page could not be opened here, so nothing
   was added and the older copy stays. Add it with `number = "000"` and a checked `source` in `australia.toml`, then
   remove the readiness module's entry.
2. **Real state or territory and council layers.** None written: no official list or page was checked.
3. **The council question in Set up my home's form.** The question is on the pack page only.
4. **State and council lines on the emergency sheet, drills and Needs attention.** Not built (see 0363).

## Questions for User 1
1. Should a state's or council's emergency number ever be printed on the fridge emergency sheet, or stay on the pack
   page only?
2. Should Set up my home also ask for the council, or is the pack page enough?
3. Who checks and writes the first real state and council layers (each needs an official page and a check date)?

## How hard it is to undo
Not applicable: nothing was built.

