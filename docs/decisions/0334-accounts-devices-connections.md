# 0334. Accounts, devices and connections

- **Status:** Proposed, with five answers from User 1 recorded below (nothing is built, and no earlier decision changes until the rest is accepted)
- **Date:** 2026-12-22
- **Decided by:** User 1 for the direction and for the five answers below; Claude for the rest of the proposed shape, which waits for User 1's answers
- **Builds on:** 0089 and 0100 (household sync), 0141 (no fraud-grade details), 0309 (Who uses Dashboard Plus)
- **Would replace, once accepted:** the household-wide sharing choices (0140, 0145, 0306), the pairing consent record
  (0302), per-helper ticks (0305, 0308), "private details are never returned" for programs given them (0067), and
  0089's rule that every row from another computer waits on Review (only if User 1 agrees, question 5)
- **Would replace unmerged work:** 0310, 0311 and 0312 (pull requests #416 to #418), reusing their parts
- **Full design:** [accounts-devices-connections.md](../plans/accounts-devices-connections.md), and every wording
  change in [helper-to-connection-wording.md](../plans/helper-to-connection-wording.md)

## In plain words
An account is a person. A device keeps its own records. A connection is the only way anything passes between
devices, between people, or to a program, and it starts with nothing. A family can run a Linux computer at home as
the hub, and each person connects their own laptop, phone or tablet to it. A person living alone with one computer
notices only that Helpers is now called Connections.

## User 1's words
- **Decision (User 1), 22 December 2026:** "Consent work needs to be redone. It's a foundational component. Account
  tied to user. Data storage tied to a device. Connections allow for inter device syncs, sharing between users and
  external connections through the api. So I can run a Linux home hub as the family super user. My partner can sync
  her laptop, I can sync my phone or tablet. All through connections."
- **Decision (User 1), 22 December 2026:** "Rename helper to connections is fine, just make sure it makes sense in the
  context".
- **Decision (User 1), 22 December 2026:** "Erase for good is fine to be completed. I think it should be an admin level
  choice. As in maybe I want all the house records to never be deleted. Or maybe I don't care or want a clearer look
  over data integrity".
- **Decision (User 1), 20 December 2026:** "New connections always start with no consent. Drop the AI help questions
  now. There is API access which AI can use. Or a program can use. It's consent based just like people access.
  Everything starts with nothing and access is given. Sensitive content approval gives a pop up or second screen
  approval with password."
- **Decision (User 1), 20 December 2026:** "There needs to be information category tagging where it's marked as
  sensitive." On a program that stays on this computer: "You may give it everything, explicitly".

## What we chose
Proposed, in short; the plan has the detail:
1. **Accounts** are the people in Who uses Dashboard Plus. The credential is a password, asked for only when first
   needed. 0310's PIN becomes an optional shortcut on one device and never counts as a second approval. An owner
   becomes a **super user**, who runs the hub but does not see other people's own records.
2. **Devices** each have their own store and an identity key kept outside the database. One device may be the
   **hub**; the others sync with it and work offline.
3. **Connections** are one model with three kinds: device, person and program. Each has ticks list by list, a
   separate tick for sensitive details, a second approval with the password for those, Stop on either side, and a
   record of what crossed that never holds a value.
4. **One function decides** what crosses, for every page, export, sync and API route; the narrowest rule wins, and a
   connection never gets more than the person behind it may see.
5. **The change log stops holding values.** They are read and filtered for each connection when sent.
6. **"Helper" becomes "connection" for the link, and "program" (or its own name) for what reads and suggests.** A
   person's account is never called a connection. Existing keys, addresses and app settings keep working.
7. **Erase for good** (0335, built separately, off by default) becomes a super user permission. Once devices sync, an
   erase sends a marker with no values, every device that ever had the record scrubs it, and an erase always wins
   over a late change or an old backup.
8. **Nothing listens beyond the computer** until an independent security review passes (0089's stage 0).
9. **Pull requests #416 to #418 are not merged.** Their parts and tests are reused in the 19 stages of the plan.

## What User 1 has decided (22 December 2026)
User 1 answered "Use its picks" to five questions of the plan (section 11, questions 2, 3, 4, 5 and 8), and the
answer said this means reusing pull requests #416 to #418, not merging them.

- **Decision (User 1):** The family super user does not see other people's own health, private or Money records.
  Each person can share them, and that is how anyone else sees them.
- **Decision (User 1):** A person's own records are copied to the hub only if that person ticks it.
- **Decision (User 1):** The super user's own devices save straight away. Other people's devices wait on Review until
  the super user ticks "save straight away" for that connection. Clashes always wait.
- **Decision (User 1):** One password per person. The PIN of 0310 is an optional shortcut on each device, and
  sensitive approvals always need the password.
- **Decision (User 1):** With the household Erase for good switch off, a person can still erase their own health,
  private or Money records.
- **Decision (User 1):** Pull requests #416 to #418 are reused in the plan's stages, not merged.
- **Decision (User 1):** The hub has a screen. The first hub is a Linux computer someone can open a browser on; a
  version with no screen comes after.
- **Decision (User 1):** Plan for a real phone and tablet app (stage 18 of the plan). It is planned, not started, and
  has its own plan first.
- **Decision (User 1):** Work on the consent redesign starts now, with the stages that need no further answer
  (stages 1 to 4 of the plan).

Not answered yet, so not decided: whether one encryption library may be added (question 9; User 1 asked what it
is, and the answer is that it protects what is sent between computers, which stage 11 needs); which lists belong to one person (7); what comes first after the Connections page
(10); what a clearer view of data integrity should show; and the plan's stricter step of pausing an existing helper's
health and access ticks until a person confirms each once with a password (section 6). Building follows the stages of the
plan, starting with stages 1 to 4, which need no further answer.

## Why we chose it
- It is the shape User 1 described, and it answers "who can see this?" in one place instead of four.
- Keeping records on the device they belong to protects them better than hiding them on a shared one: what was never
  sent to the hub cannot be read there.
- One deciding function and one page are easier to test, and to understand, than separate rules for programs,
  computers and people.
- Most of what exists is reused: permanent IDs, keys, Review, ownership, offers and stops.

## What else we considered
- **Merge #416 to #418 and add stage 5 on top:** quickest, but it builds on several people sharing one computer
  behind a PIN, and leaves separate rules for programs, computers and people. Lost.
- **One shared database on the hub, with every device as a browser:** simpler, and phones work sooner. It fails when
  the hub is out of reach, opens the whole program to the network, and puts everyone's private records in one
  place. Lost; question 6 lets User 1 choose it for phones first.
- **Every device syncs with every other, no hub:** no single point to fail, but clashes, erasing and taking access
  back become much harder to get right and to explain. Lost.
- **An online account or a cloud service:** easiest to connect, and against the local-first promise. Lost.
- **Keep the PIN as the only credential:** too short to guard sensitive details or a new device. Lost.
- **A super user who sees everything:** simple, and the opposite of consent. Lost, unless User 1 says otherwise
  (question 2).
- **Replace the word "helper" with "connection" everywhere:** gives sentences such as "the connection read the unit".
  Lost to the two-word rule.
- **Erase only on the device where it was pressed:** leaves copies elsewhere while saying "for good". Lost.

## What this costs us (the downsides)
- It is the largest change so far: 19 stages, and phones come late.
- The finished work in three pull requests is partly redone.
- It needs one new dependency (an encryption library) and a private network program on each device.
- The hub is a single point: while it is off, devices do not hear from each other.
- A person's own records that are not copied to the hub are lost if their device and its backups are lost.
- A password is one more thing to forget, though only households that need one have one.
- Files on each device stay unencrypted, so a stolen device relies on its own disk encryption.
- Access taken back cannot recall what was already copied, and an erase cannot reach a device that never connects
  again.
- Erased markers are kept for good, so the fact that something was erased stays, though not what it said.
- Some old names stay (the `dph_` key prefix, the address file, history actions) so nothing already set up breaks.
- Reading values when sending means a device gets the latest value, not each step in between.

## How hard it is to undo
Easy now: this is a document. After stages 1 to 6, medium: the old ticks can be rebuilt from the connections. After
stage 12, when households have connected devices, high: each device would carry on alone with what it holds. Apart
from an erase a person asks for, no stage changes a household's records.

## We should revisit this if
- User 1's answers to the plan's ten questions change its shape.
- The security review finds the device connection unsafe or too hard to set up.
- Households with one person see any new step.
- People share by habit without reading the second approval.
