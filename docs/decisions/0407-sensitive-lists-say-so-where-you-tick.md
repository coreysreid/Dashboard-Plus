# 0407. Sharing is by consent, and whatever is sensitive says so where you tick

- **Status:** Accepted for the labels and the wording; whether a person's own medicines can be shared waits for User 1
- **Date:** 2026-12-28
- **Decided by:** User 1 ("Again it's consent based maybe someone is comfortable sharing it, we just need to label things as sensitive in the list so they know what they are ticking", 28 December 2026); Claude for how it is done (delegated)
- **Builds on:** 0305 and 0308 (the ticks), 0351 (what is sensitive, and why), 0368 (the second approval)
- **Part of:** [the connector test plan](../plans/connector-test-recommendations.md), question B (finding 1)

## In plain words
Dashboard Plus does not decide for a household what it may share. It says plainly what is sensitive, and the household
decides. So on Connections every sensitive list now carries a label with the reason, beside the box that gives it.

## Decision
- **Pets' treatments, treatments given and vet visits can be read** by a connection the household says yes to, as
  before. The guide, the tool descriptions and the API description wrongly said medicines are never given. They now say
  that a pet's are health lists, and that a person's own are not given.
- **A label beside the box:** "Sensitive: medical" on each health list and on Let it use health lists, and one on access
  hints. The words come from What is sensitive, so a new list is labelled by itself.
- **What a tick does not give:** on Add a connection, a list with private details says "Does not include: Cost".
- **Include sensitive details?** gives the reason after each detail: "Cost (money)".
- Nothing about who is asked changes: nothing is ticked at the start, health lists need their own tick, and private
  details need an owner's password.

## Limits
- A person's own medicine doses, medicine plans and doctor visits are still never given to a connection, whatever is
  ticked (0120, 0368). User 1 is being asked whether consent should cover them too.
- Notes are not read, so something private typed in an ordinary note has no label.

## How hard it is to undo
Easy: words and labels only. No permission changed.
