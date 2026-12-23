# 0371. Data is individual or shared, and earlier health and access ticks are turned off

- **Status:** Accepted (direction); the design below is Proposed until the first stage is built
- **Date:** 2026-12-23
- **Decided by:** User 1 (direction); Claude (the proposals below)

## In plain words
Every person has their own account. Whether a piece of information is kept just for one person, or shared with a group, is something the household chooses. It is not fixed by the kind of list.

## What we chose
**Decision (User 1), 23 December 2026:** "Accounts are per person. Data can be set up in individual / private or joint / group. It should be chosen. As a scout leader for example might need the medical information collected for the scouts on hand for the group rather than just access to all private medical records. I guess private could work with limited shared access, but I guess then I would need a specific group view to see shared data from others on one screen."

This answers the consent plan's question of which lists belong to one person. It replaces the plan's suggestion of a fixed set (health, private lists, Money).

Proposals, not yet confirmed by User 1:
- Each list (and later a kept record) has an **owner setting**: *individual* (only that person) or *group* (a named group). The household sets it; a person sets it for their own data.
- A **group** is a named set of people (a family, a scout group). A person can be in several groups. Information a person puts in a group's space is visible to that group's members and only them.
- **Private with limited sharing:** an individual list can be shared with named people or groups for named details only, still behind Show and the second approval for sensitive details (0368).
- A **group view**: one screen that shows the shared data from every individual and group the viewer may see, each part marked with whose it is and why the viewer can see it.
- Sensitive details (0351) keep their second approval with a password (0368). A group space does not make a sensitive detail visible to the group without that approval from its owner.
- Nothing changes for a household that does nothing: today's single household space stays the default group.

## Why we chose it
- It is the owner's direction, with a real example: a group leader needs the group's medical details on hand without access to everyone's private records.
- A fixed list of "personal" lists cannot serve both a family and a group.
- It builds on what exists: per-person accounts (0367), the second approval (0368) and consent per connection (0352).

## What else we considered
- Fixed one-person lists (health, private lists, Money): simple, but wrong for a group leader and for families who want to share health information.
- One shared household space only (today): no way to keep a person's records private from the rest of the household.

## What this costs us (the downsides)
- More to set up and to explain: a household must understand individual versus group.
- A group view must make it obvious whose data is on screen, or people will share more than they mean to.
- Today's records have no owner field; existing records need a safe default (the household group) and a clear way to move them.

## How hard it is to undo
Medium to high once records carry owners. Designing it first, before any ownership field is added, is cheaper than changing it later.

## We should revisit this if
- Households find the choice confusing, or most never change the default.
- The group view leaks more than people expect.

## Earlier health and access ticks are turned off
Some connections were given ticks to read health lists or access hints before passwords existed (decision 0368), so nobody confirmed them with a password. The plan suggested pausing them until each owner confirmed them once.

**Decision (User 1), 23 December 2026:** "Turn them all off".

So every such tick is cleared, and each person ticks again from scratch, now behind the second approval with a password (0368). Proposed way to build it (not built yet): one step at the next start that clears the health-list ticks and the access-hint ticks of every connection, writes one line in History saying so, and tells the household on the Connections page that these ticks need to be given again. Ticks for other lists, and any tick given after passwords exist, are left alone. This changes what connections can read, so it is described to the household before and after, and is not repeated on later starts.

## Not decided yet (still open with User 1)
- Whether to add one well-known encryption library.
- What comes first after Connections (the plan suggests per-person logins, then sync, then phones).
