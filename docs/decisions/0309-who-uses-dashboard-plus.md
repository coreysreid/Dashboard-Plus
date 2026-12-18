# 0309. Who uses Dashboard Plus: a record of the people who use it, with nothing enforced yet

- **Status:** Accepted
- **Date:** 2026-12-18
- **Decided by:** User 1 for the direction (18 December 2026, below); Claude for the technical shape and every word
  on the page (delegated, following User 1's rule that every UI and UX choice is recorded).
- **Builds on:** 0100 (permanent record IDs), 0140 and 0306 (sharing only with a yes), 0141 (no fraud-grade details:
  no PIN or password field), 0302 (pairing consent), 0305 and 0308 (a helper's own yes and lists), 0307 (a restore
  keeps the stricter answer), VISION principle 13 ("Everything is consent based"), the open plan
  `docs/plans/accounts-and-consent.md` and Lane B's planning drafts in `workbench/drafts/accounts_consent/` (read only).
- **Stage 1 of 5** of per-person logins. Stages 2 to 5 (sign-in 0310, whose records 0311, a yes between people 0312,
  helpers, pairing, export and phones 0313) wait for User 1's choices.

## In plain words
Settings has a new page, **Who uses Dashboard Plus**. It lists the people who use the program on this computer, each
an owner or a member. You can rename a person, say which People record is them ("This is me"), add a person and turn
one off. Nothing else changes yet: nobody signs in, and anyone at this computer still sees everything, as now. The
page says so plainly. Your household's records, links and history are untouched; the first time Dashboard Plus starts
with this change it lists one owner for you, named after the one person who lives here, or "Me".

The one other thing you will notice: history lines that used to say "You" now say "Someone using this computer
(before sign-in)", because the program never knew which person made them and must not guess.

## User 1's words
- **Decision (User 1), 18 December 2026:** "Everything is consent based." and "it should be consent for sharing with
  anyone, another user, an agent, a family."
- **Decision (User 1), 18 December 2026:** asked "Should each person in the household get their own login?",
  answered "Yes, before phones".
- **Decision (User 1), 4 December 2026** (accounts plan): "Users have accounts." and "Only someone who uses the app
  needs an account." Children are People records, not users, until they make an account.
- **Decision (User 1), 17 December 2026:** "all UI / UX decisions need to be recorded as per the project
  documentation."

## What we chose

### 1. The record (`core/migrations/0024_users.sql`, `core/users.py`)
`core__users`: `id`, `uid` (random and permanent, a UUID like every record's permanent ID, 0100), `name` (1 to 40
characters, one line, refused if decision 0141's check finds a card number, a code after its word, a bank account or
an ID number), `role` (`owner` or `member`), `people_global_id` (optional "This is me": a People record's permanent
ID; one People record is linked to one person at most), `created_at`, `disabled_at` (turned off; nobody is ever
deleted). **No PIN, password or hash column**: a sign-in credential needs its own record (0310) saying it is
Dashboard's own credential, kept as a hash only.

It is kept apart from the People module. People describes everyone the household keeps details about (a child, the
vet); this list says who uses the program. Linking does not change the People record.

### 2. Upgrade and new households
- **Upgrade:** at start-up (`startup.prepare`), after every module's migrations and permanent IDs and before anything
  else reads the list, a household whose setup is finished and whose list is empty gets exactly one owner
  (`users.ensure_owner`). Its name is the only People record that lives here (and it is linked to it), otherwise
  "Me", unlinked. It is idempotent: a list with anyone in it, on or off, is never refilled. The usual "Before an
  update" backup is made first, because migration 0024 is waiting. One history line, actor `system`, action
  `user_first_owner`. No household record, link, permanent ID, change line, setting or earlier history line changes
  (tested on every example household).
- **New households:** the setup wizard's **Finish setup** makes the first owner by the same rule, actor `person`.
  The wizard's steps and words are unchanged: it asks nothing new, and the owner is renamed or linked on the new page.
  `tools/load_example.py` does the same, as the wizard would.
- **Restore of a copy from before this change:** the prepared copy gets its first owner the same way, so it restores
  normally.

### 3. History (`records.ACTOR`, `display.actor_text`)
- `user:<uid>` is accepted as an actor (a change made by that person once sign-in exists). Nothing writes it yet. It
  counts as a person's own change (`edited_by_person`), like `person`.
- Old `person` lines are never rewritten or relabelled as one person (Lane B's MIGRATION.md: "Do not relabel an old
  generic actor as User 1"). While the list names one person they still read **"You"**, so a household sees no
  change; once it names two or more they read **"Someone using this computer (before sign-in)"** on record history,
  question history and receipt lines. A `user:<uid>` line shows that person's name now, or
  **"Someone who uses Dashboard Plus"** if they are not in the list.
- Every change to the list is one `core__audit` line (`table_name = 'core__users'`): `user_first_owner`, `user_added`,
  `user_renamed`, `user_linked`, `user_off`, `user_on`, `user_off_kept` (by a restore). Names and permanent IDs only.

### 4. The page, every word (`web/who_uses_page.py`, `templates/setup_who_uses.html`)
- **Settings**, under *1. Who lives here*: a link **"Who uses Dashboard Plus: the people who use the program on this
  computer"** (Settings only, never the wizard).
- Address `/settings/who-uses`. Back link **Settings**. Heading **Who uses Dashboard Plus**.
- Lead: "The people who use Dashboard Plus on this computer. This is not the same as People: People holds everyone
  your household keeps details about, such as a child or the vet. Here you list who uses the program."
- A note, always shown: "**Sign-in comes in a later step.** Until then nobody signs in, and anyone at this computer
  sees everything, as now. This list does not change what anyone can see or do." and "This list stays on this
  computer and in your backups. It is not in Export my records, not kept ready for your other computers and never
  given to a helper."
- **People who use it**, with "An owner looks after this list, and at least one owner always stays on. A member uses
  Dashboard Plus. For now both can do everything, as now."
- Each person on a card: their name; "Owner" or "Member", then "This is me: <name> in People", "Linked to a People
  record that is no longer there" or "Not linked to a People record".
  - **Name** box (up to 40 characters) and **Rename**.
  - **This is me in People**: a list with **Not linked**, then the People records that live here under **Lives
    here** and the rest under **Other people**, with the help line "Which People record is this person, if any. It
    changes nothing in People." and **Save link**. When People is switched off the list is not shown, and the page says
    "People is switched off, so nobody can be linked to a People record."
  - **Turn off**, or for the only owner who is on, "The only owner stays on." instead.
- **Add a person**: **Name**, help "They are added as a member. Up to 40 characters.", **Add this person**.
- **Turned off** (only when someone is): "Kept in the list with their history. Nothing they added is changed." Each
  with "Owner" or "Member", "Turned off <date>" and **Turn back on**.
- **Changes to this list** (latest 50): "<date> · <who> <what>", where who is as in history above (the start-up line
  reads "The program") and what is "listed <name> as the first owner", "added <name> as a member", "renamed <old> to
  <new>", "linked <name> to a People record", "took off <name>'s link to a People record", "turned off <name>",
  "turned <name> back on" or "kept <name> turned off after a restore".
- After a press: "Added. They are a member.", "Renamed.", "Saved.", "Saved. They are not linked to a People record
  now.", "Turned off.", "Turned back on." or "Nothing was changed: it was already like that."
- Refusals, each ending "Nothing was changed.": "Write a name, so nothing was changed.", "A name can be up to 40
  characters, so nothing was changed.", "A name must be one line, so nothing was changed.", decision 0141's own
  sentence after "That", "At least one owner must stay on, so this person was not turned off. Nothing was changed.",
  "That person is not in the list any more. Nothing was changed.", "That People record could not be found. Nothing
  was changed." and "That People record is already linked to <name>. Nothing was changed." A refused name is never
  put back in the box, except one that was only too long.
- Buttons name their person for screen readers, starting with their visible words ("Rename Rosa Garcia", "Save
  link for Rosa Garcia", "Turn off Leo Garcia", "Turn back on Leo Garcia").

### 5. Restore keeps the stricter answer (`core/restore.py`)
Like decision 0307: before staging, the records in use are read for who is turned off (`users.states`). In the
prepared copy, a person who is on there but turned off today is turned off with today's date, one history line
(`user_off_kept`, actor `system:restore`). A copy that has them off stays as it was. On Undo, only people whose line
changed after the restore are held to today. A person turned off while the copy is prepared stops the restore (the
same re-read as 0307). This is counted apart from the 0307 yeses (`people_kept_off`), and *Backup restored* and
*Restore undone* add, only when it happened: "<n> person you had turned off stays turned off in Who uses Dashboard
Plus." (or "<n> people you had turned off stay turned off ...", with a link to the page).

### 6. Never leaves this computer
Core tables are never exported, synced or given to helpers, and this one is no exception: `export.build` writes only
module lists and a few named core summaries; `sync.check` and the change log skip `core__` tables and nothing here
writes a change line; `helpers.allowed_registry` and every `/api/v1` route read only module lists. Tests check all
three. Backups hold the list, as they hold everything.

## Why we chose it
- User 1 answered "Yes, before phones" to a login for each person, and the accounts plan starts with individual
  accounts. A list of who uses the program is the base every later stage needs, and it can be built without deciding
  anything about sign-in, ownership or who sees what.
- Building it with nothing enforced changes no one's access, so nothing is loosened or tightened by surprise. The page
  says so, so nobody thinks the list protects anything yet.
- Kept apart from People because User 1 said children are People records, not users, and People also holds the vet
  and the neighbours.
- One owner on upgrade, never more, because the old records cannot say who else uses the program; naming the only
  person who lives here is the one safe guess, and "Me" otherwise guesses nothing.
- "You" while one person is listed, "Someone using this computer (before sign-in)" once two are (my change after
  review, 18 Dec): with two people in the list, "You" would claim that whoever reads the page made the change, but
  with one it is still true and the household sees nothing change.

## What else we considered
- **A sign-in PIN now:** decision 0141 forbids PIN fields in household data; a credential needs its own decision
  (0310) and User 1's choices first.
- **One user for every People record that lives here:** turns children and others into users, which User 1 ruled
  out, and guesses who uses the program.
- **Asking in the wizard who is setting it up:** a new step for every household before sign-in exists; renaming
  "Me" on the page does the same without changing the wizard.
- **Changing a person's role (make an owner) now:** nothing depends on roles yet; left for the stage that gives
  roles meaning, so the only owner is the first one and cannot be turned off.
- **Keeping "You" in history until sign-in whatever the list holds:** simpler, but it is the relabelling Lane B's
  plan warns against once the list names more than one person.
- **"Someone using this computer (before sign-in)" always:** honest, but it changes every history line for a
  household that has only ever had one person.

## What this costs us (the downsides)
- Once a second person is added, every history line made before sign-in reads "Someone using this computer (before
  sign-in)" instead of "You": longer and less friendly.
- A record page with history asks the database one more question (are two or more people listed?), so the Stock
  item page's ceiling in the speed tests goes from 25 to 26. It is one fixed question, not one per row.
- The list protects nothing yet; a household may think it does. The page's note is the only guard against that.
- A restore of a copy from before this change makes a new first owner with a new permanent ID, not the owner of
  today's records.
- The owner is named "Me" in most households (more than one person lives here) until someone renames it.
- If a person is turned off while a restore is being prepared, the restore stops with the 0307 sentence, which names
  sharing choices, helpers and pairings but not this list.

## How hard it is to undo
Easy. The table is new and nothing reads it but this page and restore. Drop the page, the start-up and wizard calls,
the restore step and the `user:` actor; put "You" back in `display.actor_text`. Migration 0024 would stay (a released
migration is never edited); an empty or unused table does no harm.

## We should revisit this if
- Households rename "Me" rarely, or link the wrong People record (then: ask once on Home).
- Sign-in (0310) is built: `user:<uid>` starts being written, and the page's note must change.
- A later stage gives roles meaning: changing a role and the "at least one owner" rule need their own words.
