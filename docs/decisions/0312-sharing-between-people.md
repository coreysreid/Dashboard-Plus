# 0312. Sharing between people, by consent

- **Status:** Accepted
- **Date:** 2026-12-18
- **Decided by:** User 1 for the direction (18 December 2026, below); Claude for the technical shape and every word
  on the page (delegated, following User 1's rule that every UI and UX choice is recorded). Where two choices were
  both reasonable and changed who sees whose records, the stricter one was taken and is listed under "Owner
  decisions to confirm" for User 1.
- **Builds on:** 0309 (Who uses Dashboard Plus), 0310 (sign in with a PIN), 0311 (whose records are whose), 0100
  (permanent record IDs), 0136, 0202 and 0207 (speed ceilings), 0140 and 0306 (a yes before anything is shared), 0120
  and 0145 (private and health lists), 0307 (export asks first; restore keeps the stricter answer).
- **Stage 4 of 5** of per-person logins. Stage 5 (helpers, pairing, export and phones per person) is not built here.

## In plain words
While sign-in is on, a person can offer someone else who uses Dashboard Plus on this computer a look at some of their
health, private or Money records, or hand records over to them. Nothing changes until the other person says yes when
they next sign in. A record about a child someone else cares for needs that carer's yes too. What is shared can be
seen, never changed. Any one of them can stop it at any time, at once, with nobody else's yes. Nothing goes over a
network, and while sign-in is off nothing changes at all.

## User 1's words
- **Decision (User 1), 18 December 2026:** "Everything is consent based." and "it should be consent for sharing with
  anyone, another user, an agent, a family".
- **Decision (User 1), 18 December 2026:** asked to accept Claude's picks for whose records are whose, including
  "sharing more needs every owner's yes", answered "Use your picks". Sharing less works from any one owner.
- **Decision (User 1), 17 December 2026:** "all UI / UX decisions need to be recorded as per the project
  documentation."

## What we chose

### 1. Where offers are kept (`core/migrations/0027_shares.sql`)
- `core__shares`: one row per offer: a permanent `global_id`, `kind` (`see`, `hand` or `carer`), `scope` (`record`,
  `subject`, `list` or `child`), what was chosen (`table_name`, `record_id`, `subject_gid`), `giver` and `receiver`
  (permanent IDs of people in Who uses Dashboard Plus), `state` (`owners`, `receiver`, `active`, `done`, `declined`,
  `stopped`) and when it was offered, answered and stopped, and by whom.
- `core__share_items`: the records an offer holds, **fixed when it is made**, each by list, number and permanent ID;
  `stopped_at` when that one record stops being shared.
- `core__share_owners`: every owner whose yes the offer needs, the giver first (their offer is their yes).
- `core__record_owners` is made again with `how = 'handed'` allowed, every row copied as it was.
- Kept beside the records, never in them; not exported, not kept ready for other computers, never given to a helper;
  backups hold them like every other table.

### 2. What can be offered (`share_people.items_for`)
- Only the giver's own records in owned lists (0311): theirs, a child's they care for, or (for the first owner) a
  record with no owner row yet. Never a record someone else only shares with them (no passing on), never a deleted one.
- **One record**: the record's page, **Share or hand over**.
- **Everything about one subject**: a person's or a pet's page (**Share or hand over your records about this one**),
  or an owned record that others follow (an account, a medicine): **Share or hand over with everything linked to it**.
  That is the subject itself if it is owned, the owned records linking to it (for a person, also through their pet),
  and the records that follow those, up to three steps (a treatment's given doses).
- **A whole list**: Sharing between people, **A whole list of yours**.
- The offer's own page says what it holds ("Everything about Mia: 3 records in Important details and 1 in Visits"),
  then **To whom** (everyone else who is on) and **How**: **Let them see it** ("they can see it, never change it,
  until one of you stops it") or **Hand it over** ("it becomes theirs, and you no longer see it"), and **Offer**.

### 3. Whose yes is needed (`share_people.involved`)
- For each record: its owner (a child's carer for a child's record); the carer of a child the record is about, when
  someone else owns it (for example Leo's note about Mia, whose carer is Rosa); and the same for the owned record it
  follows (a dose's medicine).
- **Sharing more needs every owner's yes.** Every owner other than the giver says yes first (state `owners`). Until
  all have, the receiver is not told anything. Then the receiver says yes (state `receiver`). A receiver who is also
  an owner says yes once, as the receiver.
- A **no** from anyone ends the offer (`declined`). A no stays a no: the offer cannot be answered again.

### 4. Waiting for your yes
- Every page shows, while someone is signed in and offers wait for their yes: "**Waiting for your yes:** 1 offer from
  someone who uses Dashboard Plus. Nothing is shared until you answer. Answer now". It is read in the same one
  question that says whom they see (`ownership._seen_rows`), so it adds no question to any page.
- Sharing between people, **Waiting for your yes**: each offer as one sentence, never a record's own words: "Rosa
  offers to let you see 1 record in Important details.", "Rosa offers to hand over to you 2 records in Accounts and 5
  in Money in and out.", "Rosa offers to make you Mia's carer.", and, for an owner asked first, "Leo offers to let Sam
  see 1 record in Important details about Mia." with **Yes** and **No**.
- What an offer holds is named only by its lists and counts, and by the person or pet it is about when that is a
  household-wide record. An account's or a record's own name is never shown before the yes.

### 5. Seeing what is shared (`ownership.hide`)
- Each owned list's temporary view (0311) also holds the records of shares that are active for this person
  (`... OR id IN (SELECT record_id FROM core__share_items WHERE ... share_id IN (...))`). The shares come in the same
  one question as whom they see, so a page asks nothing more, and nothing per record. History lines across records
  (`visible_expr`) include them the same way.
- So a shared record shows everywhere stage 3 hides records: lists, record pages, Show, search, Home, calendars,
  charts, counts and timelines.
- A shared record's page says: "Shared with you by Rosa Garcia to see only. You cannot change it."

### 6. To see only (`records`, `tidy`, `proposals`)
- Changing, deleting, restoring or pressing a one-step button on a shared record is refused: "This record is shared
  with you to see only, so nothing was changed." (`Records._see_only`, also when a delete would reach it).
- A new record that would link to it (a transaction in a shared account) is refused: "… is a record shared with you to
  see only, so nothing can be added to it."
- Tidy sensitive details lists, tidies, undoes and forgets only the person's own records; Review shows a helper's
  suggested change only to the record's own owner (`own_only`).
- Show (revealing a private detail) is allowed: seeing the record is what was agreed.

### 7. Stopping (`share_people.stop`)
- **Stop** for the giver, or any owner who was asked; **Stop seeing** for the receiver; **Take back the offer**
  while it waits. Each works at once, with nobody else's yes, and the next page shows it gone.
- The page then says "Stopped. It is not shared any more."

### 8. Handing over (`kind = 'hand'`) and a child's carer (`kind = 'carer'`)
- A hand-over needs the receiver's yes (after every other owner's). On it, each record's owner becomes the receiver
  (`how = 'handed'`), or the child, when the record is about a child the receiver cares for. The giver no longer sees
  it.
- Changing a child's carer is a hand-over between adults: only the current carer offers it, under **Hand over a
  child's care** ("New carer for Mia", **Offer the care**), one offer per child at a time, and the new carer says yes.
  Then the new carer sees the child's records and the earlier carer does not. Naming a carer the first time stays as
  in 0311; trying to name another now says "Mia already has a carer: Rosa. Changing it is a hand-over: Rosa offers it
  on Sharing between people, and the new carer says yes. Nothing was changed."
- When records change owner (a hand-over or a carer change), every other share of them stops, and every other offer
  still waiting that holds them is stopped: the new owner never said yes to either.

### 9. One page for each person: Settings, Sharing between people (`/settings/between-people`)
- Lead: "Let another person who uses Dashboard Plus see some of your health, private or Money records, or hand
  records over to them. Nothing is shared until they say yes, and you can stop at any time."
- A note: "They can see what you share, never change it. Only the records you choose now are shared: a record you add
  later is shared only if you offer it too. A record that is also about a child someone else cares for needs that
  carer's yes as well. Any one of you can stop it, at once, with nobody else's yes. A copy someone printed or exported
  cannot be taken back."
- Sections: **Waiting for your yes**; **What I share** (each with whom, since when and **Stop**, then the offers still
  waiting with whose yes they wait for and **Take back the offer**); **What others share with me** (from whom, since
  when, **Stop seeing**); **Offer something** (how to offer one record or a subject, and a whole list here);
  **Hand over a child's care** (only for a carer); **Earlier offers and answers** (who made an offer, said yes, said
  no, stopped it or took it over, and when).
- While sign-in is off or nobody is signed in, the page says only: "Sharing between people works while sign-in is on
  and you are signed in, so Dashboard Plus knows who says yes. While sign-in is off, anyone at this computer sees
  everything, as before." Offering and saying yes are refused (403); stopping needs someone signed in.
- Settings links to it ("Sharing between people: what you share with others who use Dashboard Plus, and what they share
  with you") only while someone is signed in. The record pages' links show only while the page hides records.

### 10. History
- Each offer, yes, no, stop and hand-over is a line in `core__audit` (`table_name = 'core__shares'`, the offer's
  number) by `user:<permanent ID>`: `share_offered`, `share_yes`, `share_no`, `share_stopped`, `share_handed`. A share
  stopped because its records changed owner is a `share_stopped` line by the person whose yes moved them.

### 11. Export my records
- **Also include what others share with me**, shown only when something is shared with the person, unticked each
  time: "Records other people let you see are theirs. Left unticked, they stay out of the download. Ask them before you
  give a copy to anyone." Unticked, the export's connection drops the shares from its views first
  (`ownership.without_shares`). The export's history line records `shared_yes`.

### 12. Restore keeps the stricter (`share_people.keep_stricter`)
- A share is active after a restore (or its Undo) only if it is active in both the copy and today; one stopped today
  stays stopped; one only the copy holds, or only today holds, comes back stopped; every offer still waiting, in either,
  is dropped. Records are found again by permanent ID. Each change is a history line by `system:restore`.
- Owners and carers follow today's (0311), so a hand-over or carer change made after the copy stays.

### 13. Unchanged
- **Sign-in off:** no view, no question and no link anywhere; every page is as before.
- **Helpers, sync and the API** read exactly as before (stage 5). Backups hold every record.

### 14. Speed
- A signed-in page asks the same number of questions with or without shares, and however many records are shared
  (tested). No ceiling in `test_speed_0136.py`, `test_speed_large_household_0202.py` or
  `test_speed_mixed_household_0207.py` was raised. A record page of an owned list asks one more question only when
  something of that list is shared with the person.

## Why we chose it
- User 1's rule: sharing more needs every owner's yes, sharing less works from any one. Offers that wait, a yes per
  owner and a stop for each person follow it directly.
- Fixing an offer's records when it is made means a yes covers exactly what the person was shown.
- Reusing 0311's views means every page that hides a record also shows a shared one, with no page to forget.
- To see only keeps "sharing" from becoming "changing someone else's records", which nobody agreed to.

## What else we considered
- **A share that grows with new records** (a whole list including later ones): more useful, but shares records nobody
  was shown; lost for now (Owner decision 1).
- **"Can change" sharing:** not in this stage (Owner decision 2).
- **Telling the receiver while owners are still asked:** they would learn of records before every owner agreed; lost.
- **Showing a record's own name in an offer:** helps decide, but shows what is not agreed yet; lost.
- **Checking each record on each page:** slower and easy to miss; the views do it once.

## What this costs us (the downsides)
- A share does not grow: a record added later needs a new offer.
- A turned-off owner whose yes an offer waits for holds it until the giver takes it back.
- Records the receiver printed or exported cannot be recalled (the page says so).
- Backups, the household's other computers and helpers still hold every record (stage 5).
- One more table set to keep right in a restore.

## How hard it is to undo
Medium. Removing the share part of `ownership._seen_rows` hides every share at once; the tables can stay or be
dropped. Hand-overs moved owners, which a later hand-over can move back.

## We should revisit this if
- People keep re-offering records they add, wanting a share that grows.
- Someone wants to change a record shared with them.
- Stage 5 (helpers and phones per person) is built.

## Owner decisions to confirm (the stricter choice was taken)
1. An offer holds the records there when it is made; records added later are not shared by it.
2. Sharing is to see only; "can change" does not exist yet.
3. The receiver is told nothing until every other owner has said yes.
4. An offer names only lists, counts and a household-wide person or pet, never a record's own words, before the yes.
5. A record about a child someone else cares for needs that carer's yes to be shared or handed over.
6. A hand-over or carer change stops every other share of those records.
7. Only the current carer can offer a carer change; a turned-off carer's child keeps that carer until an owner names
   no new one (no override).
8. A restore keeps a share only if it is active in both the copy and today; a share made after the copy comes back
   stopped; waiting offers are dropped.
9. Offering and saying yes need sign-in on; stopping needs only someone signed in.
10. Received shares are left out of Export my records unless ticked each time.
11. A shared record's private details can be shown (Show) by the receiver.
12. Shares are not passed on: a receiver cannot offer what is only shared with them.
