# 0311. Whose records are whose

- **Status:** Accepted
- **Date:** 2026-12-18
- **Decided by:** User 1 for the direction (18 December 2026, below); Claude for the technical shape and every word
  on the page (delegated, following User 1's rule that every UI and UX choice is recorded). Where two choices were
  both reasonable and changed who sees whose records, the stricter one was taken and is listed under "Owner
  decisions to confirm" for User 1.
- **Builds on:** 0309 (Who uses Dashboard Plus, stage 1), 0310 (sign in with a PIN, stage 2), 0100 (permanent record
  IDs), 0136 and 0202 (speed ceilings), 0140, 0145, 0305, 0307 and 0308 (health lists, private lists, helpers' own
  yes, restore keeps the stricter answer).
- **Stage 3 of 5** of per-person logins. Stage 4 (a yes between people: sharing or handing a record over) and stage 5
  (helpers, pairing, export and phones per person) are not built here.

## In plain words
Health lists, private lists and Money now belong to one person each. While sign-in is on, each person sees only their
own records in those lists, and the records of a child they care for, everywhere in Dashboard Plus. An owner of the
household cannot see anyone else's either. Everything else, such as Stock, People and Pets, stays shared by the
household, as before.

When Dashboard Plus first starts with this step, every record already kept becomes the household's first owner's, so
nobody loses anything and nobody new sees anything. While sign-in is off, nothing changes at all.

## User 1's words
- **Decision (User 1), 18 December 2026:** asked "Should each person in the household get their own login?",
  answered "Yes, before phones".
- **Decision (User 1), 18 December 2026:** "Everything is consent based." and "it should be consent for sharing with
  anyone, another user, an agent, a family".
- **Decision (User 1), 18 December 2026:** asked to accept Claude's picks for whose records are whose (health,
  private and Money lists are one person's, everything else household-wide; one adult named as carer owns a child's
  records; sharing more needs every owner's yes, later), answered "Use your picks".
- **Decision (User 1), 17 December 2026:** "all UI / UX decisions need to be recorded as per the project
  documentation."

## What we chose

### 1. Which lists belong to one person (`core/ownership.py`, `owned_names`)
- Every list a module marks as a **health list** or a **private list**, and **Money**: a ledger list (transactions)
  and the lists its ledger names for **accounts, transfers, bank layouts, budgets and money back**.
- In today's modules that is 14 lists: Important details, Visits, Medicine doses, Medicine plans, a pet's treatments,
  given medicines and vet visits, pet feeding compare notes, and the six Money lists.
- Every other list stays **household-wide**: People, Pets, Stock and the rest. Money's **categories** and **tags**
  stay household-wide too: they are the household's shared words, never an amount, an account or a payee.
- A list a later module adds is one person's automatically if it is a health, private or Money list.

### 2. Where the owner is kept (`core/migrations/0026_record_owners.sql`)
- `core__record_owners (table_name, record_id, owner, how, at)`, one row per record of an owned list. `owner` is
  `user:<permanent ID>` (a person in Who uses Dashboard Plus) or `child:<People permanent ID>` (a child, seen by
  their carer). `how` is `upgrade`, `created` or `filled`.
- **Kept beside the records, never in them:** no module table gains a column, nothing a household saved changes, and
  a backup made before this step still restores.
- `core__carers (people_global_id, carer_uid, named_at, named_by)`, one carer per child.
- Neither table is exported, synced, given to helpers or printed; backups hold them like every other table.

### 3. A new record's owner (`owner_for_new`), first rule that fits
1. It links to a record in an owned list (a dose to its medicine plan, a transaction to its account): **the same
   owner**, so a record never splits from the record it belongs to.
2. It is about a child who has a carer, and nobody is signed in or the carer made it: **the child** (so the carer sees
   it).
3. Someone is signed in: **whoever made it**, so nobody ever makes a record they cannot see. A helper's suggestion is
   made by whoever accepts it in Review.
4. It is about a person who uses Dashboard Plus (their "This is me" People record): **that person**.
5. Otherwise **the household's first owner** (the earliest owner in Who uses Dashboard Plus).
- "About" means the list's first link to People, or one step on: a pet's records are about the pet's owner in People.
- **Editing a record never changes its owner.** Handing a record over is stage 4.

### 4. Upgrade (`settle`, run at every start)
- The start-up backup (`before-update-*.db`) is made first, as for every migration.
- Every record of an owned list with no owner goes to the household's first owner (`how = 'upgrade'` the first time,
  `filled` after). The records themselves are never changed. Running it again finds nothing to do.
- A household with nobody in Who uses yet gets owners at the next start once its first owner exists.

### 5. Hiding, while sign-in is on and someone is signed in (`hide`, `web/app.py`)
- On the page's own database connection only, each owned list in use is covered by a **temporary view of the same
  name** holding only the records this person may see: `user:<them>`, plus `child:<id>` for each child they care for.
  The first owner also sees records with no owner row (records made before the next start filled them in).
- So every page reads only those: lists, record pages (another's is "not found", 404), Show, search and
  suggestions, Home cards, Needs attention, Things to do, calendars, bars and charts, counts, People pages'
  timelines and Export my records.
- The program's own writes name the real table (`main.`), so they are unchanged. A record you cannot see cannot be
  edited, deleted or revealed (each gives "not found").
- **History** lines across records (Tidy, Things to do's done list, calendars' presses, bars' "changed since",
  Review) are filtered by the same rule (`history_filter`, `visible_expr`). The history table itself is not covered by
  a view, because 0310's sign-in trigger updates it.
- A **link** to a record you cannot see reads **"a record you cannot see"**, never its name; in an export it is the
  same words with no ID. A record in a household-wide list that links to a hidden one shows the same words.
- **An owner of the household cannot see anyone else's records** in these lists: being an owner changes Who uses
  Dashboard Plus, not whose records you see.
- **Sign-in off:** no view is made and no extra question is asked; every page is exactly as before.

### 6. Children (`children`, `name_carer`, Settings, Who uses Dashboard Plus)
- A child is a People record marked as a child (relationship "child") or with a birthday under 18 years ago, that is
  not someone's "This is me".
- Under "Children's records", each child shows "Cared for by *name* since *date*", or a **Carer** choice of everyone
  on and a **Name carer** button ("Name the carer for *child*" for screen readers), with the help "No carer yet:
  records about *child* belong to whoever adds them."
- A carer is named **once**. Changing it gives: "*Child* already has a carer: *name*. Changing it waits for a later
  step. Nothing was changed." Only a child can have one ("That People record is not a child here. Nothing was
  changed."), and only a person who is on ("That person is not in the list or is turned off. Nothing was
  changed."). While sign-in is on, only a signed-in owner may name one (as for all of Who uses, 0310). Each is a
  `carer_named` history line.
- Naming a carer does not move records already kept: they stay with whoever has them.

### 7. Restore (`core/restore.py`)
- **Today's owner wins** for every record matched by permanent ID: a restore never moves a record back to an older
  owner. **Today's carers** replace the copy's. A record only the copy has keeps the copy's owner, or goes to the
  first owner if the copy is from before this step. (The stricter choice: a restore never widens who sees a record.)

### 8. Helpers, sync and backups (unchanged)
- A helper still reads by the household's ticks (0305, 0308), whoever owns each record; sync and backups still hold
  every record. Stage 5 makes these per person. The Who uses page says: "A helper still reads the lists you ticked for
  it, as before."

### 9. Words on the pages
- **Settings, Sign-in:** "**Signing in hides only what is one person's.** While sign-in is on, each person sees only
  their own records in health lists, private lists and Money, and a child's they care for; an owner of the household
  cannot see anyone else's there either. Everything else is shared by the household. See Whose records are whose."
  (replaces 0310's "Signing in does not hide anything yet.").
- **Sign in page:** "Signing in hides only what is one person's: in health lists, private lists and Money each person
  sees only their own records (and a child's they care for). Everything else is shared by the household."
- **Settings, Who uses Dashboard Plus,** when sign-in is on: "Each person sees only their own records in health lists,
  private lists and Money; everything else is shared by the household." A new section **Whose records are whose**:
  "Health lists, private lists and Money belong to one person each. While sign-in is on, each person sees only their
  own records in those lists, and the records of a child they care for. Everything else, such as Stock, People and
  Pets, is shared by the household. An owner of the household cannot see anyone else's records in those lists
  either." / "A record belongs to whoever adds it while signed in. Records kept before this step belong to *first
  owner*, the household's first owner, so nobody lost or gained anything. While sign-in is off, anyone at this
  computer still sees everything." / "Handing a record to another person comes in a later step, and will need their
  yes. A helper still reads the lists you ticked for it, as before." After naming a carer: "Saved. Records about this
  child added from now on are kept for their carer."
- **Help, Sharing:** a section "Whose records are whose" with the same rules in a list.

### 10. Speed
- Sign-in off: no added question on any page. Signed in: one question for what this person may see, and one temporary
  view per owned list the page's modules have, whatever the number of records. No ceiling in `test_speed_0136.py`,
  `test_speed_large_household_0202.py` or `test_speed_mixed_household_0207.py` was raised.
- Saving a record in an owned list writes its owner beside it: one more write per record saved, like its history
  line (one question when it follows the record it links to, such as a transaction's account). A dry run that checks
  rows before they are kept (a bank file's preview, decision 0150) writes no owner, because it is all undone, unless
  the page hides records, where the tried record must stay readable.

## Why we chose it
- User 1's picks: these lists are the ones a person would expect to be theirs (health, private, money); the rest is
  what a household shares.
- One view per list on the page's own connection means every page, search, card, chart and export hides the same way
  without each having to remember; a missed page would be a leak, and this shape has no page to miss.
- Owners kept beside the records leave every household record, backup, sync change and helper reply untouched.
- Giving every old record to the first owner keeps everything where it was: the person who used the computer before
  keeps it all, and nobody new sees anything.

## What else we considered
- **An owner column in every module table:** changes every household's records, every module's numbered changes and
  sync; lost.
- **A check on every page instead of views:** each page, card and export would need its own rule; one missed is a
  leak; lost.
- **Covering the history table with a view too:** breaks 0310's sign-in trigger, which writes to it; the few places
  that list history across records filter it instead.
- **Letting an owner see everything:** the opposite of "Everything is consent based"; lost.
- **A record someone else adds about a child going to the child:** it would vanish from the person who added it;
  lost until stage 4 (a yes between people).

## What this costs us (the downsides)
- While signed in, every page asks one more question and makes one temporary view per owned list (a fixed number,
  tested; no ceiling raised).
- A program write that forgets `main.` would fail while someone is signed in (tested for every write path the tests
  reach); new code must remember it.
- Backups, the household's other computers and helpers still hold every record: this hides records on this computer's
  pages, not in its files. Stage 5.
- A carer cannot be changed yet, and a record cannot be handed over yet; both wait for stage 4.
- Review hides a change suggested to a record you cannot see, so the person who owns it reviews it; a suggested new
  record is seen by whoever opens Review and becomes theirs when accepted.
- Tidy's "forget old values" reaches only your own records.
- The first owner also sees records made while nobody was listed, until the next start fills their owner in.

## How hard it is to undo
Medium. Dropping the hiding call in `web/app.py` shows everything again at once; the owner and carer tables can stay
or be dropped. Records are never changed, so nothing needs repair.

## We should revisit this if
- Someone signed in cannot find a record they added, or sees one that is not theirs.
- A household wants another list (such as Documents or Wine) to be one person's: change `owned_names`.
- Stage 4 (a yes between people) or stage 5 (helpers and phones per person) is built.

## Owner decisions to confirm (the stricter choice was taken)
1. Money's categories and tags stay household-wide (they hold no amount, account or payee).
2. A record someone other than the carer adds about a child stays with whoever added it.
3. A record added while nobody is signed in, about a person who uses Dashboard Plus, is that person's.
4. A carer is named once, by an owner, and cannot be changed yet.
5. A restore keeps today's owner of each record and today's carers.
6. Review hides suggested changes to records you cannot see; suggested new records stay visible to whoever reviews.
7. Tidy's "forget old values" reaches only your own records.
8. The first owner sees records with no owner yet, until the next start gives them one.
9. Editing a record never changes its owner.
10. Helpers, sync, backups and exports made while nobody is signed in still hold every record (stage 5).
