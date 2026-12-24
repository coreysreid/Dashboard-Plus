# 0371. Data is individual or group, earlier ticks are turned off, encryption follows 1Password, and logins come before sync and phones

- **Status:** Accepted (direction); the first stage of the design below, owners and groups, is built: 0375; limited sharing and the group view are too: 0378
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

So every such tick is cleared, and each person ticks again from scratch, now behind the second approval with a password (0368). Proposed way to build it (since built, 0372): one step at the next start that clears the health-list ticks and the access-hint ticks of every connection, writes one line in History saying so, and tells the household on the Connections page that these ticks need to be given again. Ticks for other lists, and any tick given after passwords exist, are left alone. This changes what connections can read, so it is described to the household before and after, and is not repeated on later starts.

## Encryption: TLS in transit, 1Password's standard for what is stored
**Decision (User 1), 23 December 2026**, after a short survey of how several well-known services handle encryption: "Okay I would like TLS for data in transit. And I would like to copy 1Passwords standard".

What this means, from 1Password's published security design (as relayed to User 1; to be checked against their white paper before building): authenticated encryption with AES-GCM using 256-bit keys, keys derived from the password with PBKDF2-HMAC-SHA256, and a 128-bit random Secret Key combined with the password, so the service holding the data cannot read it without both.

User 1 did not name a library. Python's standard library has PBKDF2 and TLS (`hashlib.pbkdf2_hmac`, `ssl`) but no AES-GCM, so meeting this standard needs one well-known, widely reviewed library (the usual choice for Python is `cryptography`). Under the repository's rule, adding a dependency needs User 1's OK for the named library, so **no library is added by this decision** and nothing is built. The password step (0367) stays on the standard library's scrypt until then.

Questions that follow, still to put to User 1 before building: whether the data at rest on each computer is encrypted with the Secret Key (so losing the Secret Key and the password loses the data, with a printed Emergency Kit like 1Password's), or only what travels between computers; and how TLS gets a certificate on a home network (a local certificate the household trusts, or an address the household already owns).

## Order of work: logins, then sync, then phones
**Decision (User 1), 23 December 2026:** "Logins, then sync, then phones".

So the next stages are: per-person logins and the individual or group choice (this record), then safe sync between computers (encrypted as above), then the phone and tablet apps. Stage order follows the consent plan; the earlier health and access ticks are cleared first (above).

## Answers of 23 December (a walk through the open questions)
Recorded as User 1 gave them, in the order asked.

- **Library (Decision, User 1):** adding one well-known encryption library is approved: `cryptography`. It is added when the encryption stage is built, not before.
- **Stored data (Decision, User 1):** "Stored data too, with a Secret Key". Records on each computer are encrypted with a Secret Key plus the password, in the 1Password manner, with a printed Emergency Kit. Losing the Secret Key and the password loses the data, so the plan must say this plainly, make the Emergency Kit part of setup, and keep encrypted backups readable only with the same keys. Proposed (not confirmed): the stored-data encryption is a household setting that can be turned on at setup or later.
- **TLS certificates (Decision, User 1):** "Both, local first". The hub makes its own certificate, each new device is paired once and trusts it; a certificate for an address the household owns is added later.
- **Groups (Decision, User 1):** the owner-per-list, named groups, limited sharing and group view direction above is confirmed. Build in stages: owners and groups, then limited sharing, then the group view.
- **Correlation line (Decision, User 1):** keep the word cut-offs and also show the plain number (for example 0.62).
- **Stock, Received step (Decision, User 1):** "The receive step should ask for what information is available to be keyed now. With tick boxes." Quantity is always asked and is the only required part. Price and use-by date (and other details) are tick boxes, unticked unless wanted now; unticked stays blank to fill in later. A receipt-based order pre-fills the price from the receipt line and leaves use-by empty. Price stays private. This replaces the proposal in 0343.
- **Pets, plan and given doses (Decision, User 1):** "Think of this like budgeting, and transactions. You can't modify actions on a budget the budget is the plan. Transactions are actions like giving a tablet." The plan is never edited by giving a dose. Each dose given is its own record (like a transaction) in Treatments given, and Give again by comes from those records. A plan change applies from its start date; the start date may be in the past, with a plain warning; doses already given stay as they were (Decision, User 1: yes to a past start date with a warning). Marks and given doses never move when a plan changes. The pets module starts off until chosen: setup asks whether the household has pets (Decision, User 1).

## Answers of 24 December (second part of the walk-through)
**Decision (User 1)** for each, in his words where quoted.

- **"Go back by" nudge (0350):** one visit at a time, each with its own Dismiss; 3 days stays the suggested lead time.
- **Fridge sheet:** state and council numbers print after the national ones when the household chose a region; each shows its source and a "check this" date. A builder drafts the first real state and council layers from official sites; User 1 reviews the list before it merges; nothing unverified ships.
- **Printing:** all three: a detailed print of My views; private Notes may print (marked private, left out of every print unless ticked for that one print, with a plain warning); a detailed health export needs its own tick and the password approval each time.
- **Connections wording:** the button is "Turn off access"; the old-key message and form heading say Connections everywhere ("Add a connection").
- **Lists work like a sheet:** "In the same way I can sort a sheet by column so should the list function. Place A to Z or Z to A. Then type, then price or name or whatever, sub space like shelf 1. Then they can save a view or setting for quickly reference". Multi-level sort by column, both directions; a sort can be saved as a named view. List names stay as they are; sorting and saved views do the organising.
- **Read/Edit:** one toggle for the whole app; pages open in Read with edit buttons hidden.
- **Wide pages:** list, Analysis and calendar pages use the full width on wide screens.
- **Data-integrity view:** all four: a plain pass-or-problem line with the last-check date; what was checked; a fix-it button for safe repairs that writes a History line; an alert on Home until resolved.
- **Sharing page:** add the "Show all" link.
- **Unit conversions:** "Unit conversion should default to standards, but the house hold can add a custom ratio. Dog food scoop = 25g or tsp = 5mm3 etc".
- **Held PRs #416 to #418:** rework on top of accounts: a builder keeps what fits the consent design, opens fresh PRs, and closes the old ones with a note.
- **Warning buttons:** a button that carried a warning in its label (for example "Add an earlier time it was given (does not change Give again by)") becomes the normal "Add to <list>", with the warning as a short note beside it.
- **Money's buttons:** the add buttons become "Add to Accounts", "Add to Transactions" and so on; the action buttons ("Move money between my accounts", "Plan an amount for a month") keep their own plain wording.

## All four consent questions of 23 December are now answered
1. Which lists belong to one person: chosen, individual or group (above).
2. Earlier health and access ticks: all turned off (above).
3. Encryption: TLS in transit and 1Password's standard, stored data too with a Secret Key, `cryptography` approved (above).
4. Order: logins, then sync, then phones (above).
