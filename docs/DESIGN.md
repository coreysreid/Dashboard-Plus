# Design

This document says how Dashboard Plus will be built. It is written so a
newcomer can follow it. Section 15 lists the decisions that User 1 needs to
confirm before code is written; each has a recommendation in plain language.

Contents: 1 Layers · 2 Folders · 3 Object model · 4 Links · 5 Time ·
6 Modules · 7 Migrations · 8 Review and inbox · 9 Agent API ·
10 Annotations and the question loop · 11 Audit, backup, export ·
12 Security and privacy · 13 Packaging · 14 Testing and CI ·
15 Decisions and their records · 16 Build order · 17 Agent-friendly layout

## 1. Layers

```text
Browser (on this computer)
   |  http://127.0.0.1:<port>
Web layer         pages, forms, grid, review screen, JSON API
   |
Core services     records, links, time, review, audit, annotations,
                  question loop, backups, module loader, migrations
   |
SQLite file       data/dashboard.db  (stable, single file)
   ^
Modules           files that describe tables/labels/insights,
                  optionally Python that fetches or proposes data
```

Rule: modules talk to core services, never to SQLite directly. Core services
never mention any particular topic.

### The look (decisions 0374 and 0384)

Every page takes its look from `templates/_style.css`: colour tokens (one red, one
yellow, one purple for Dashboard+ and the expected action), a raised white tile, the
button kinds (`primary-expected`, quiet by default, `danger`), the table, form and
focus rules, and a small spacing scale (`mt-0`, `my-2`, `plain` and so on) used
instead of inline margins. The few pages that stand alone without the menu (unlock
and the device pages) include `_standalone.css`, which repeats the same tokens; a test
keeps them equal. Print sheets keep their own plain rules.

## 2. Folders

The program and the data are separate. Updating means replacing the program
folder and keeping `data/`.

```text
Dashboard/                      <- the portable folder (or the git clone)
  Open Dashboard.bat            starts the program and opens the browser
  Save and exit Dashboard.bat   stops it cleanly
  app/                          program code (replaced on update)
    core/  web/  modules/  python/  (bundled interpreter + libraries)
  data/                         YOUR data (kept on update, never committed)
    dashboard.db
    config.toml                 real settings, written by the wizard
    secrets/                    API keys and agent token hashes
    backups/  exports/  attachments/  reports/
    restore.json                the last restore, so it can be undone (no secrets)
```

In the git repository only `config.example.toml` exists. `data/` is in
`.gitignore`, and CI fails if a database, a `config.toml`, a token-looking
string or a personal path is committed (section 14).

A second automatic backup is also written to a folder on the computer itself
(for example under the user's local app data), because a USB stick can be lost
or corrupted. The location is a setting.

## 3. Object model

Everything a person tracks is a **record** in a **table**. Tables are declared
by modules (section 6); the core turns them into real SQLite tables.

Every table automatically gets these system columns, so features like review,
audit and undo work for every module without module code:

| Column | Meaning |
|---|---|
| `id` | Integer primary key |
| `created_at`, `updated_at` | Timestamps (UTC, ISO 8601 text) |
| `review_status` | `confirmed`, `needs_review`, `rejected` or `sample` (invented, never counted: decision 0411) |
| `source` | `person`, `agent:<name>`, `import:<source>` or `module:<name>` |
| `batch_id` | The batch that created it, if any (for undo) |
| `edited_by_person` | 1 once a person has edited it (locks out agents) |
| `deleted_at` | Soft delete; undo and history rely on this |
| `global_id` | A random permanent ID (UUID version 4), made with the record and never changed; the same on every computer of the household once sync exists (decision 0100) |
| `row_revision` | Goes up by one for each operation that changes the record; 0 for records from before decision 0100 |

The last two are added by the core itself, after each module's migrations at
start-up, under that module's own confinement rule (decision 0055), so they
work for every module, including ones added later, with no module edits. Links
between records stay local integer `id`s; the change log below translates them
to permanent IDs.

### Field types

`text`, `longtext`, `integer`, `decimal`, `boolean`, `date`, `datetime`,
`choice` (one value from a dropdown), `link` (one record in another table),
`links` (many records, section 4), `money` (integer minor units plus a currency
code), `measure` (a number with a unit, used by analysis), `file` (path inside
`data/attachments/`).

Each column may declare: `required`, `default`, `min`, `max`, `unit`,
`choices` (the dropdown values, each with a stable key and a friendly label),
`sensitive` (hidden by default, given to a connection only by a yes with a password; see
section 12) and `help` text. A private column, or a private or health table, may say
`tag = "medical"`, `"money"`, `"number"` or `"personal"`: the reason shown on Settings, What is sensitive. Without
one, a money column is money, a column of a health list is medical and any other is personal (`core/sensitive.py`,
decision 0351). A household can mark more columns there; connections are then never sent them. A text column with `guard = "where_kept"` that is not
`sensitive` is an access hint (who to ask, or where a code is kept): a connection reads
it only with its own yes (decision 0305).

**One line on adding new information** (decision 0146). `templates/_no_secrets.html` holds the only copy of
"Do not keep passwords, ID numbers or copies of ID, or full card or bank numbers here. Write where they are
kept instead." It shows once per form: at the top of an add form, and beside the first notes box
(`display.free_text`: long text, or a column named `notes` or `note`) of an edit, Mark done or Review form,
a readiness note and a drill's own words, and beside a connection's notes on Review. It never shows on lists,
sheets or a record page with no form.

**Never fraud-grade details** (decision 0141). A text column may say `guard =
"last_digits"` (only up to 4 digits, kept as "••••1234") or `guard =
"where_kept"` (who to ask or where a code is kept; four digits in a row or a
secret after its word, such as "PIN 4821", are refused, but a phone number is
who to ask), optionally only while a choice holds listed values (`guard_when =
{ kind = ["access"] }`). Every text value anywhere, on forms, in suggestions and
imports, is refused if it holds a full payment card number (13 to 19 digits
starting 2 to 6 that pass the card check digit, however it is spaced or typed;
a shop barcode, a pet microchip or a phone's IMEI is not one), a code, PIN or
password after its word ("alarm code 4321"), a full bank account (IBAN, or a
BSB, sort code or routing number with its account) or a tax, social security
or health card number after its word (decision 0143). A column that used to invite such a
detail is kept for what was saved with `retired = { replaced_by = "…", note_to
= "…", label = "…" }` (private, never travelling): it is taken out of the
table's columns when the module loads, so no page, sheet, export, connection or
change log ever sees it, until a person tidies it on **Tidy sensitive
details** (`/tidy`). A module whose column name or label asks for a password,
PIN, access code, card or bank number, ID number, copy of ID or security answer
does not load.

**What may travel to another computer** (decision 0100): `travels = "never"`
keeps a column's value on the computer where it was typed; `travels =
"always"` is the default for ordinary columns; `travels_when = { kind =
["allergy", "medication"] }` lets it travel only while another choice column
of the same table (which always travels) holds one of those choices. A
`sensitive` column that says none of these stays local and is reported as not
yet reviewed. People's Important details travel for the medical kinds and stay
local for access instructions and "other"; Home layout's retired access details and
vehicle registration never travel; a pet's microchip does (decision 0089), though it is private (0409).

**The household's sharing choice** (decision 0140): these rules are the most a
list or detail may ever share. Settings, *What your other computers get*
(`/settings/sharing`, `core/sync_sharing.py`, table `core__sharing_choices`) lets the
household choose per list (`shared`, `shared_not_private`, `local`) and per
detail (`shared` or `local`; `kinds` or `local` for a `travels_when` detail).
A table may say `travels = "never"` to start the whole list kept here (Money
back does), and a `travels = "never"` column may add `travels_fixed = "<why>"`
to be never shareable (Home layout's codes and access details). A list kept
here writes no change-log line at all; a tighter choice also cleans lines still
waiting; a looser one counts from then on and, for anything private, needs the
person's confirmation; every choice is in history, with Undo for one that
shared more. `sync.record` and `sync.snapshot` apply the choices.
Nothing is shared without a yes (decision 0306, User 1: "Everything is consent
based."): every list a module lets travel starts "not answered yet", treated
exactly as Only on this computer (no change-log line, not in the first copy, a
link into it travels only as the kept-here marker), until someone in the
household answers **Share them or keep them here?** on that page, one list at a
time or with **Share all of these** for a whole part (which never shares a
private detail or a health list). Pairing cannot start while any list is
unanswered (`sync.before_pairing`). A table may say `health = true` (decision
0145: Medicine doses, People's Important details, Pets' treatments, treatments
given and vet visits): it is always answered on its own (a health list may not
also say `travels`). A health list is not given to a connection either, whichever
parts are ticked for it (decision 0301), unless the household ticks **Let it use
health lists** for that connection (decision 0305); a private health list never is.

Dropdown values are stored by stable key (`dry_food`), shown by label
("Dry food"). Renaming a label never changes stored data.

### Declared, not hard-coded

The same declaration drives the entry grid, the forms, the review screen, the
API's live column list, validation and the export. There is exactly one place
to change a field.

### Real tables, not a single generic table

Each declared table becomes a real SQLite table named `<module>__<table>`
(for example `pets__weights`). This keeps queries fast and the file readable
by any SQLite tool, which supports the no-lock-in promise. Generated column
types and constraints come from the declaration; the core adds indexes on link
columns and date columns automatically.

## 4. Links between records

Links exist from day one. Three kinds:

1. **Belongs to (many-to-one).** A column of type `link` pointing at another
   table. A vet visit belongs to a pet. Stored as a foreign key. The
   declaration says what happens when the parent is removed: `restrict`
   (default; refuse and explain), `cascade` (soft-delete the children too) or
   `clear` (set the link empty).
2. **Many-to-many.** A column of type `links`. The core creates a small join
   table. A project can involve many people; a person can be on many projects.
3. **About (generic).** A core table `core__about` ties a *note, annotation,
   event, attachment or inbox item* to any record in any table
   (`target_table`, `target_id`). This is how a note "about the cat" or a photo
   "about the leaking tap" works without every table needing a notes column.

Cross-module links are allowed only through an explicit `requires` entry in
`module.toml`, so removing a module cannot silently orphan another module's
data. The loader refuses to switch off a module that another enabled module
depends on, and says which one.

A link the record makes sense without may instead name a module listed under
`optional_requires` (decision 0115), like Utilities' meter in Home layout. The
referring module loads and works while that module is off or not installed.
Such a link is never required, never cascades, is not a gap question and is
not printed through (`meter.place`). While its module is off the form has no
picker and says so in the module's own words (labels.toml
`columns.<name>.optional`), the saved ID is kept exactly, and any write that
would set, change or clear it is refused. Lists, sheets, history and exports
say only that a link is saved, never a name from the off module; connections do not
see the field. When the module is on again the same ID is shown; an ID that is
no longer a live record is a repair state on the form ("Choose another, or
leave it blank"), never matched by name. New optional links have no database
`REFERENCES` rule.

## 5. Time

Time is first-class because the question loop depends on it.

- **Dates and times.** Stored as ISO 8601 text. A household has one configured
  time zone; "a day" always means a local calendar day.
- **Dates the household's way** (decision 0052). People type and read dates in
  their country's order: 20/05/27 in Australia, the UK, New Zealand and most
  places; 05/20/27 in the United States; 2027-05-20 in Canada. 2027-05-20 is
  understood everywhere. Two-digit years mean 2000 to 2099. Impossible dates
  (31/04/27) are refused, never rolled over. One parser and formatter
  (`core/dates.py`) serves forms, lists, *Needs attention* and sheets; the
  form previews the date in words ("1 February 2027") while typing. Changing
  the country changes how dates look, never what is stored. The record
  service and the Agent API take only 2027-05-20.
- **Events.** A core `core__events` table: a title, a start date (and optional
  end date), an optional recurrence, an optional "about" link, and a kind
  (`note`, `milestone`, `appointment`, `annotation`, `external`). Events are
  what analysis searches when it looks for explanations.
- **Recurrence.** A small, closed set: daily, weekly (chosen weekdays),
  monthly (day of month or "last Friday"), yearly; an interval; and an end date
  or count. Occurrences are calculated on demand for a date range and not
  stored in bulk. No free-form calendar rules.
- **Daily facts.** Each module may expose a *daily facts* view: one row per
  local day with the numbers that matter (for Pets: grams eaten, weight,
  medication given). Charts and analysis read these views only, so the idea of
  "the number for a day" is defined in one place per module. Where the person's
  sheet disagrees on detail but agrees on the day's total, the total wins
  (section 6, Pets).

### 5.1 Watch views (resilience in the core)

A table opts in with a `watch` section in `tables.toml`. The core then shows the
results across all modules on the home page and on shared pages. They are views,
not alarms: nothing is sent anywhere.

```toml
[tables.items.watch]
# Running low: rows where quantity < minimum (both columns of this table).
running_low = { quantity = "quantity", minimum = "minimum", unit_from = "unit" }
# Expiring soon: rows whose date falls within warn_days (default 30); past dates show as expired.
expiring = { date = "expires", warn_days = 30 }
# Days of cover for the household, for rows matching `where`.
supply = { quantity = "quantity", per_person_per_day = 3, per_pet_per_day = 0,
           target_days = 3, unit = "litres", label = "water", where = { category = "water" } }
```

- `expiring` may add `wording = "due"` for things to do by a date rather than
  use-by dates ("due in 3 days", "overdue since …"), and `what` to name it
  ("vaccinations due …").
- `expiring` may add `where`, equality filters on columns of the same table,
  so finished rows are never reminded about: `where = { status = "out" }`
  skips a loan already returned, `where = { done = false }` a job already
  done. Every filter must match. A blank yes/no counts as "no", as the form
  shows it; a blank choice matches nothing. Filters are checked like the
  `where` of gaps and sheets: an unknown column, a choice that does not exist,
  or a yes/no written as anything but `true` or `false` is a plain error
  (decision 0072). There is no "only while blank" filter yet; a module that
  needs one uses a choice or yes/no column instead.
- `expiring` may add `chore = true` for routine jobs, which Needs attention lists
  apart, and `important = true` for a safety check, treatment, insurance or bill,
  which comes first among things as late (decision 0413).
- `running_low` may add `unit_from`, the text column with each row's unit ("0.5 kg
  left, keep at least 1 kg"). A row exactly at its minimum is "getting low",
  said apart from running low (decision 0412).
- `running_low` and `expiring` name columns of the same table; `quantity` and
  `minimum` must be number columns, `date` a date column. Checked when the
  module loads, with plain-language errors like everything else.
- `supply` adds up `quantity` for matching rows and divides by the household's
  daily need. **Household size** comes from the People module (rows of
  `people__people` with `lives_here` set) when it is installed, otherwise from
  the `household.people` setting the wizard writes. Pets count from the Pets
  module's records when it is switched on, otherwise from the `household.pets`
  setting. The page shows the working ("2 × 10 litres
  for 3 people at 3 litres a day = about 2 days") and says the daily figures
  are a starting point, local advice comes first. The home page shows the
  daily amounts it assumes next to the result ("Based on 3 litres per person a
  day, 1 per pet"), so the basis is never hidden (decision 0046).
- `supply` may add `counts_only` (a yes/no that must be yes to count, such as
  "safe to drink") and `unit_from` with `unit_words` (rows recorded in another
  unit, like "6 bottles", are left out and named until their total is
  entered in the supply's unit). `sized_units` (decision 0271) names size words
  and how much of the supply's unit each holds, like `{ l = 1, ml = 0.001 }`:
  a row whose unit carries one size, like "bottles of 1.5 L" or "600 ml
  bottles", then counts its amount times that size.
- `supply` may add `kept_at`, a link column naming where each row is kept: Home then says where the counted
  supply is ("Kept at Laundry cupboard"), reading the batches where a row has them (decision 0213).
- Watch results always leave out deleted rows.
- `weight_watch` (decision 0183), on a table such as Pets, names the pet's own lower and upper weight columns, their
  kg or lb unit, the column that remembers a stopped crossing, and the weigh-in list (its link, date, weight and unit).
  Needs attention then says, for the latest accepted weigh-in outside a bound, one plain line with the number, date
  and bound, once per crossing; units are compared by exact conversion and shown in both; it is never a verdict.

### 5.2 Printable sheets

A module may declare one-page printable sheets in `sheets.toml`, rendered by the
core at `/sheet/<module>/<name>` with print-friendly styling and no internet
needed. The People module uses this for the emergency sheet.

```toml
[[sheet]]
name = "emergency"
title = "Emergency sheet"
intro = "Keep a printed copy on the fridge."

[[sheet.section]]
title = "Who lives here"
table = "people"                      # a table of this module
where = { lives_here = true }         # equality filters only
columns = ["name", "phone"]
order_by = "name"

[[sheet.section]]
title = "Who to call"
table = "roles"
columns = ["role", "person", "person.phone"]
order_by = "priority"
```

A column written as `link.column` (for example `person.phone`) prints a column
of the record the link points at. The link may point into this module, or into
a module listed under `requires` (Vehicles prints `roadside_contact.phone`
from People). A link into another module is checked once every module has
loaded: the column must exist there, and it must not be private, because a
sheet is printed and left out, and another module's private detail should not
reach it through a link (decision 0072). Sensitive columns of the module's own
tables are printed only if a section lists them explicitly, and the page says
they are included. A section's `where` filters still use this module's tables
only.

A section prints at most 200 rows and says how many are left out, unless it says `complete = true`, which prints every row (decision 0175). `group_by = "<link column>"` (a printed link column) groups and sorts the rows by the text that column shows, such as "Kitchen › Pantry › Shelf 3", with a blank last; each group is its own table so a printed page break repeats the group's heading. `count = ["belonging", "belongings"]` prints the true total, such as "201 belongings". Home inventory uses all three.

A sheet may say `country_pack = true` (decision 0193): it then prints, under its intro, the emergency numbers from the household's country pack (`src/dashboard/packs/`), each with its source site and check date, or the readiness module's own checked number while the pack has none, or "No country pack yet" for a country without one. The People module's two emergency sheets use it.

A module may also add sections to a sheet of a module it requires (decision 0252): `[[adds_to_sheet]]` with `sheets = ["people.emergency"]` and `[[adds_to_sheet.section]]` parts written like a sheet's own. They print after the sheet's own sections, never anything private, and are left off when they have no rows. Any section may carry `note`, one sentence printed under its title. Utilities adds each service's fault line and its phones to both emergency sheets.

### 5.3 Records that change a count (stock in and out)

A table may declare that each of its records adds to or takes from a number on a
linked record. Household stock uses it so buying, using or throwing something
away updates the item's count by itself.

```toml
[tables.movements.adjusts]
link = "item"          # a link column of this table, to a table of this module
quantity = "quantity"  # the number column on the linked record that changes
amount = "amount"      # the number column of this table: how much
direction = "reason"   # a choice column of this table
adds = ["bought"]      # choices that add; every other choice takes away
```

- The change happens in the same step as saving the record, and appears in the
  linked record's history.
- Taking away more than there is is refused with a plain message; correcting the
  count itself (a stocktake) is done by editing the linked record directly.
- Changing a record corrects the count; deleting it undoes its effect;
  restoring it applies it again.
- A date column may use `default = "today"`.
- On a record's page, every table that links to it offers an "Add to …" button
  with the link filled in, and saving returns to that record.

### 5.4 Gaps: details worth filling in

A table may list `gaps` in its `watch` section: details a household would want
written down before they are needed. The core asks each one as a question under
*Worth filling in* on the Needs attention page, with a link to the place to
fill it in, and counts them on the home page. Nothing is sent anywhere.

```toml
[[tables.roles.watch.gaps]]
none = { role = "emergency_contact" }     # asked when no row matches
message = "Who would you call first in an emergency? Nobody is listed as an emergency contact yet."

[[tables.roles.watch.gaps]]
missing = "person.phone"                  # asked for each row where this is blank
where = { role = "doctor" }               # optional equality filters
message = "What is {person}'s phone number?"
```

- Each gap uses either `none` (equality filters; asked when no row matches,
  linking to a new-record form with the filters filled in; `none = {}` asks
  when the table has no records at all) or `missing` (a
  column of this table, or `link.column` within the module; asked per row where
  it is blank, linking to the record that holds the blank). `missing` asks once
  per linked record, even when several rows point at it.
- `missing_all = ["person.phone", "person.other_phone"]` (decision 0160) asks
  only when every listed column of one linked record is blank, so either number
  is enough. All paths go through the same link; none may be private.
- `{column}` in a `missing` message is filled in from the row as a person reads
  it (a link shows the record's name, a choice its label). A `none` message has
  no row, so it cannot use `{...}`.
- Messages ask; they do not assert or judge. Ask only what nearly every
  household would want answered; anything that depends on the household's
  situation belongs in prompts (section 10.5), which can be answered "not
  relevant". Gaps have no "not relevant" answer in M1: they stop when filled in.
- Deleted rows are left out.

### 5.5 Picking from a list while typing

A text column can offer matches while someone types, from a CSV list in the
module folder. Household stock uses it for the name of an item:

```toml
# labels.toml
[tables.items]
columns.name = { suggest_from = "catalogue.csv", fills = { category = "category", unit = "unit", drinking = "counts_as_drinking_water" } }
```

- The CSV needs a `name` column; `also_called` (other names separated by `|`)
  is searched too, and `fills` copies cells into other fields when a match is
  picked (a choice must be one of the column's choices; yes/no is `yes` or
  `no`; blank cells fill nothing).
- Matches come in this order: the household's own records (shown as "you
  already have this: open it", so nothing is added twice), then names that
  start with what was typed, names with a word that does, then other names.
  Case, accents and punctuation are ignored.
- Whatever was typed can always be kept as it is.
- Any linked-record drop-down with more than eight choices also gets a box to
  type into, and offers to add a new record when nothing matches.
- A yes/no column can be required only for some records
  (`required_when = { category = "water" }` in tables.toml). It is then asked
  as two choices with neither picked (`answers` in labels.toml give the
  words), so nobody agrees by not noticing a ticked box.
- Any field can also be required when a yes/no column is ticked
  (`required_when = { done = true }`, decision 0160: Garden's Done on). A record
  saved before the rule, already ticked with the field blank, stays editable
  without a made-up value; ticking it again after unticking needs the field.
- A field can be shown only when a choice has a particular value
  (`show_when = { category = "water" }` in labels.toml).
- A field can sit behind a closed **More details** line on the add and change
  form (`more = true` in labels.toml, decision 0176). It is a plain `<details>`
  element, so it needs no script; it opens by itself when one of those fields
  has a problem or a saved value. The loader refuses it on an always-required
  field or one with `show_when`. Other forms and the list pages are unchanged.
- A date field can show the date saved last time for the record chosen in a link on the same form
  (`last_time = "item"` in labels.toml, decision 0213): "Last time: 20/05/27." under Use by on Stock in. It is a
  hint only and never fills the box, because a use-by date comes from the pack.

### 5.6 Records inside records (nested places)

A table can nest its records by naming a link to itself as `parent`:

```toml
[tables.places]
parent = "inside"
columns.inside = { type = "link", to = "places", on_delete = "restrict" }
```

- Everywhere a nested record is shown (lists, drop-downs, record pages,
  printed sheets) it reads as its full path: **Kitchen › Pantry › Shelf 3**.
  Drop-downs are sorted by path, so a room is followed by what is inside it,
  and the find box matches any part of the path.
- Moving a record moves everything inside it; paths update at once because
  only the link is stored.
- Saving refuses a record inside itself or inside something it contains, and
  paths deeper than eight levels.
- With `on_delete = "restrict"`, a room cannot be deleted while places are
  still inside it.

A table can also **join two records** of one table, such as two rooms with a
door between them (decision 0103), by naming its two link columns as a `pair`:

```toml
[tables.connections]
columns.place = { type = "link", to = "places", required = true, on_delete = "cascade" }
columns.connects_to = { type = "link", to = "places", on_delete = "cascade" }
pair = { columns = ["place", "connects_to"], blank_when = { kind = "outside_door" } }
```

- Saving refuses a record that joins a record to itself, and a pair that is
  already joined, either way round (Hallway to Kitchen is Kitchen to Hallway).
- The second column may be blank only while the `blank_when` choice holds
  (a door straight outside); without `blank_when` it may always be blank.
- Restoring a joining record whose pair was joined again meanwhile is refused.
- **Set up my home** (`/set-up-home`) uses Household stock's Places and
  connections: rooms and areas, storage spots inside them, and which rooms
  connect, on one page that works without scripts.

### 5.7 Batches: layered use-by dates

An item's stock can be split into batches, each with its own amount, use-by
date and place: 3 tins of kidney beans on Shelf 3 use by next month, 10 in the
garage in six months (decision 0053). Declared in files:

```toml
[tables.lots]
record_name = "{item}, {quantity}[ {item.unit}][ at {place}][, use by {expires}]"

[tables.lots.total]            # batches add up into their item
link = "item"
amount = "quantity"
into = "quantity"              # the item's amount is the sum of its batches
earliest = { date = "expires", into = "expires" }   # its Use by: the earliest batch still holding some
starts_from = ["quantity", "place", "expires"]      # an item typed in with these starts its first batch

[tables.lots.watch]
expiring = { date = "expires", warn_days = 30, only_positive = "quantity" }

[tables.movements.adjusts]     # stock in and out changes one batch
link = "lot"
belongs_to = "item"
new_batch = { expires = "expires", place = "place" }
oldest_first = "expires"
counts = { more = "counted_more", less = "counted_less", note = "notes" }  # stocktake (decision 0070)
dated_by = "happened_on"       # a Stock out never uses a batch whose stock all came in later (decision 0160)
# plus quantity, amount, direction and adds as in 5.3
```

- The item's amount and Use by are worked out, never typed over: changing them
  directly is refused with "is worked out from its batches". A stocktake
  correction changes the batch, and the item follows, both in history.
- **Count this batch** (decision 0070), on a batch whose table is the target of
  an `adjusts` rule with `counts`: the person types what they counted; a review
  says "You counted 5 tins; 3 tins are recorded here. This adds 2 tins as a
  stocktake correction"; Save records one movement of the difference with the
  `more` or `less` reason, the batch, the item and a note of both amounts. The
  count is never added on top. Saving compares the amount the review showed with
  the batch now and refuses an out-of-date review; a batch that already holds
  the count saves nothing (so a second click adds nothing). A `counts` reason
  with no batch chosen is refused. Undo, edit and restore move only the
  difference, as for any movement. The item total has no count form.
- Stock in with no batch chosen starts a new batch with the use-by date and
  place given. Adding to an existing batch is an explicit choice of that batch.
- Using some with no batch chosen takes from the batch with the earliest known
  use-by date; an undated batch comes after dated ones. If that batch holds
  too little, the person is asked to record it batch by batch (no silent
  split); more than the item holds is refused with "only 13 left".
- A chosen batch must belong to the movement's item.
- With `dated_by`, a Stock out (new, or with its day, batch or reason changed)
  only uses a batch the household had by that day: one that started with an
  amount typed in (that has no day, so it counts for any day), or has a
  positive Stock in dated on or before it. A batch whose stock all came in
  later is skipped, or refused when chosen. This is not a past balance: later
  movements are not replayed (decision 0160).
- On the form, the batch list follows the item (decision 0057): a link whose
  table has a `total` rule is tied to the other link on the form that points
  at the same table, each choice carries `data-owner`, and a few lines of
  script show only the chosen item's batches. The blank choice is worded from
  the `adjusts` rule ("Start a new batch" for reasons in `adds`, otherwise
  "Use the batch with the earliest use-by date"); labels.toml can reword it
  with `blank = { adds = "…", takes = "…" }`. The `new_batch` boxes are
  hidden once a batch is chosen. Saving checks again, scripts or not.
- Each batch that still holds something gets its own use-by warning, named by
  `record_name` ("Kidney beans, 3 tins at Kitchen › Pantry › Shelf 3"); a part
  in [square brackets] is left out when it is blank. A used-up batch stays as
  history but never warns and is not printed.
- Delete and restore keep amounts right: a deleted batch leaves the item's
  total, and comes back into it when restored.
- Upgrading: each item recorded before batches becomes one batch with its
  amount, use-by date and place; earlier stock in and out is linked to it, not
  replayed. A backup is made first (startup, decision 0050).

### 5.8 One-step actions and date order

A table can offer a one-press button on a record's page that sets a few fields
(decision 0075):

```toml
[[tables.loans.actions]]
key = "returned"                                     # in the address: /t/lent_out__loans/3/do/returned
label = "Mark returned"                              # the button
show_when = { status = "out" }                       # shown only while every filter matches
set = { status = "returned", returned_on = "today" } # fixed values; "today" / "now" for dates and times
done = "Marked as returned today."                   # the notice afterwards

columns.returned_on = { type = "date", not_before = "lent_on" }
```

- All five action settings are needed. Checked when the module loads: `set`
  and `show_when` name columns of this table; choices are real choices; values
  fit the column; links, files, private columns and columns worked out from
  other records (batch totals, amounts changed by stock in and out) can't be
  set; private columns can't decide when a button shows; `set` must change a
  `show_when` column, so the button goes away once pressed; and it must fill in
  any field its values make `required_when`.
- labels.toml can reword a declared action:
  `actions.returned = { label = "Back now", done = "Marked as back." }`.
- The button is a small POST form with the page's token, on the record's page
  only (not the list). Saving goes through the ordinary change: every check,
  history, batches and totals, in one transaction. If the record no longer
  matches `show_when` (a double click or an old page), nothing changes and the
  page says so.
- Each press also writes one named `action` history entry with a one-use
  operation number, the fields before and after and the day pressed (decision
  0112), so Things to do counts it as done, and the notice offers Undo while
  the record is unchanged since. Optional `undo = "Undo Mark returned"` names
  that button (default "Undo"); labels.toml can reword it.
- `with_place` (on a single link column, naming a link column of the linked
  table) shows that record's own place path after its name wherever the link is
  shown or chosen: `meter = { type = "link", to = "home_layout.meters", with_place = "place" }`
  reads "Water meter — Front yard › Meter box" (decision 0106). A blank place
  shows just the name.
- `not_before` (on a date column, naming another date column of the same
  table) refuses an earlier date when adding, editing or pressing an action:
  "Returned on can't be before Lent on.", from the labels. The same day is
  fine; a blank date is not compared.

**Actions that add a record** (decision 0091). An action with `adds` opens a
small form instead of saving at once, and one save adds a linked record and
changes this one:

```toml
[[tables.jobs.actions]]
key = "done"
label = "Mark done"
title = "Mark “{record}” done"                      # optional; {record} is the record's name
intro = "Nothing changes until you save."           # optional
done = "Marked done on {done_on}. Work done was saved."  # may name asked fields
undo = "Undo this completion"                       # optional: offers Undo after saving
adds = { table = "work_done", link = "job", ask = ["done_on", "done_by", "notes"],
         values = { }, add_note = "Does not change the job dates." }
latest = { date = "done_on", into = "last_done" }   # optional: the asked date becomes this record's
next_date = { into = "next_due", question = "When do you want to do it again?",
              repeat = { count = "repeat_count", unit = "repeat_unit" } }  # optional; repeat optional
help = { done_on = "The day the work was finished." }  # optional words under asked fields
messages = { stale = "...", same_day = "... {date} ...", undo_refused = "..." }  # optional
```

- `show_when` and `set` are optional here. `ask` names fields of the added
  table (public, typed in, not the link); `values` fixes others with the same
  rules as `set`; every required field of the added table must be asked,
  fixed or have a default. `latest.date` must be an asked date; `latest.into`
  and `next_date.into` public date columns of this table; `repeat.count` a
  whole-number column and `repeat.unit` a choice of weeks, months or years.
  All checked when the module loads, with plain messages.
- The `latest` date may not be after today, nor before the record's current
  value (older work goes through the ordinary add form, which changes no
  dates), nor a day that already has a linked record. `next_date` asks for
  one explicit choice, none preselected: a date (not before the `latest`
  date; a date already passed is explained and needs a second Save), the
  date the record's repeat offers from the `latest` date (calendar months
  and years, clamped to the month's last day; weeks of seven days), or no
  date, which clears the reminder.
- One save is one transaction: the linked record through the ordinary create
  path, this record through the ordinary change path, and one `action` entry
  in history holding the fields before and after and the new record's id.
- The form carries the record's **revision** (its newest history entry) and
  a one-use **operation number**. A different revision saves nothing and says
  `messages.stale`; the same operation number sent again returns the first
  result and saves nothing new.
- **Undo** is offered on the notice after saving while nothing about either
  record has changed since (both revisions are what the operation left). It
  deletes the added record (kept in history) and puts the fields back, in one
  transaction, with an `undo` history entry; otherwise it says
  `messages.undo_refused` and changes nothing.
- labels.toml may reword `label`, `done`, `title`, `intro` and `undo`.
- **For routines** (decision 0107), four optional settings: `adds.copy =
  { planned_for = "next_due" }` copies fields of this record into the added
  one (same kind, public); `latest` may leave out `into`, so a "Skip this time"
  records its day without setting Last done; `repeat` may add `from` (a date
  column of this record: the repeat steps from that planned date to the first
  date after the day it was done, skipping the dates in between and never
  filling them in) and `anchor` (a date column whose day of the month is kept,
  so the 31st comes back after February); and `counts_as = "skipped"` marks an
  action that is a decision, not work done. Repeats may also be in days. When
  `from` is used and at least one whole repeat passed, the notice adds
  "Earlier times were not recorded."

### 5.9 Things to do

**Things to do** (`/to-do`, decision 0107) has tabs Today, This week, This month,
This year and No date yet. It reads, on each view, every table of a switched-on
module whose `watch.expiring` has `wording = "due"`, with the same `where`, so
it always agrees with Needs attention; use-by dates are not tasks. Nothing is
stored by the page.

- One record is one row, read from its own table: late rows show once, as
  "Due since 18/11/26", in every window; in This year, late rows from an earlier
  year are under "Still to decide". A record with no date is under No date yet.
- A row's button comes from the table's own `actions`: an action with `adds`
  opens its form; a one-step action whose `set` takes the row out of `where`
  is pressed at once; otherwise "Open to update". Forms and buttons
  return to Things to do (only to its own addresses) with their notice and Undo.
- Week, month and year are calendar ranges; the week starts on the household's
  setting `household.week_starts` (Monday, Sunday or Saturday; unset, Sunday
  where dates are written month first). Done lists and This year's counts come
  from saved operations in history, dated by the day entered, leaving out ones
  undone or whose records were deleted.

### 5.10 Gentle checks, readings in their own unit and records listed under another (decision 0111)

```toml
# tables.toml: asked before the household's own form saves; never a block
[[tables.readings.confirm]]
key = "lower"            # its own key
when = "lower"           # "lower": below the nearest earlier record in `order` (or above the nearest later one)
column = "distance"      # "different": not the same as the record before ({before} names that value)
per = "vehicle"          # a required link: only that subject's records are compared
order = "read_at"        # a required date or date-and-time; record number breaks ties
among = "unit"           # optional: only records with the same value here are compared
message = "This is lower than the last reading. Check the vehicle and unit before saving."
later = "This is higher than a later reading. Check the date, vehicle and unit before saving."

columns.unit = { type = "choice", required = true, choices = ["km", "mi"], default_from = "distance_unit" }
chart = { kind = "dots", x = "read_at", y = "distance", per = "vehicle", unit = "unit", latest = "Last recorded", caveat = "…", what = [...], entry = [...], subject = "vehicle" }

# labels.toml: this table's records on the page of the record `link` points at
[tables.estimates]
add_button = "Add estimate"
under = { link = "service", title = "Cost estimates", intro = "…", columns = ["kind", "quoted_on", "amount"], order = "quoted_on", reveal = "Show estimated cost and scope" }
```

- The form says "Nothing is saved yet.", the sentence, **Go back** and **Save as
  entered**; Save as entered carries a fingerprint of the checked values, so a
  changed value is asked about again. Connections, Review and imports are not asked.
- `default_from` starts an empty form from a household choice in Settings
  (`distance_unit`: km or mi; unset, miles in the US and UK). Nothing converts.
- `used_when = { choice = "food_sorting", is = "type" }` ties an optional column
  to a household choice (decision 0406): until the household chooses it, the
  column is not asked, shown or offered, and keeps what was saved in it.
- A chart's `unit` draws only readings in the latest reading's unit and lists
  the others as "Not drawn: recorded in km, not mi"; on a record's own page only
  the latest 50 are read. `under` lists the latest 50, then links to the list;
  private columns are Show buttons and `reveal` presses all of them.

A third kind of gentle check, `when = "reverted"` (decision 0174), asks when a saved choice goes back and details of the
earlier state are still saved, such as a sale date and price after Sold goes back to Owned:

```toml
[[tables.items.confirm]]
key = "sale_reversed"
when = "reverted"
column = "status"            # a choice column that is not private
was = ["sold"]               # the saved choice
now = ["owned"]              # the choice being saved
clear = ["sold_on", "sold_for"]   # optional columns that still hold the earlier state, private ones allowed
message = "This was sold, and you are saying you have it again. ..."   # never names a value
clear_words = "Clear the sale date and price"
keep = "Keep them saved"
```

- Only an edit of a saved record is asked, and only while a `clear` column still holds something. Nothing is saved
  until the person presses Clear (the columns are blanked, private ones the person did not open too) or the keep
  button. History keeps the earlier values either way. Connections, imports and Review only add records, so they are not asked.

### 5.11 One reminder per policy (decision 0117)

```toml
[tables.commitments.watch.expiring]
date = "next_due"
wording = "due"
what = "bill or policy check"
[[tables.commitments.watch.expiring.what_when]]   # first match wins; others keep `what`
where = { kind = "bill" }
what = "bill check"

[tables.commitments.takes_over]                    # records of another module this table may take over
from = "vehicles.insurance"                        # under requires or optional_requires; reminds by a date
where = { kind = "policy", category = "vehicle" }  # what such a record is here
copy = { vehicle = "vehicle", name = "name", next_due = "renew_by" }  # never a private column; the date included
```

- Nothing moves on its own. The newer list shows the household's choice (Keep, Review and move, Decide
  later); until Keep or Review, a new record of the `where` kind is refused while the older list still reminds.
- Moving one record is one core transaction after a `before-move` backup: a new record with the copied
  columns, one row in `core__reminder_moves` (both IDs and permanent IDs, a state), a history line on each.
  The older record is not changed; it becomes read-only and cannot be deleted on its own.
- Needs attention, Things to do, the connection's attention list and every sheet leave out the record that no
  longer reminds, from that table alone, whichever modules are on. Transfer back copies the current date back.
- Export adds a "Reminder" column; sync's snapshot lists the moves by permanent IDs. Words: labels.toml
  `takes_over`. Any sheet section over 200 rows now says it is not complete.

### 5.12 Month calendars and trends on a dots chart (decision 0119)

```toml
[tables.times.calendar]
when = "done_on"            # a required date or date-and-time column; placed on the household's own day
per = "routine"             # a required link: whose mark it is
show = "all"                # "one": one record's month with a chooser; "all": every record together
title = "Routines calendar"
entry = ["time", "times"]
state = "outcome"           # optional choice column; without it, every record has `look` (default "recorded")
looks = { done = "done", skipped = "skipped" }  # each choice: "done", "recorded" or "skipped"
due = true                  # optional: the linked record's one open date, from its own `watch.expiring` "due"

# A dots chart (decision 0109) may add:
chart = { ..., ranges = ["3m", "1y", "all"], change = true, line = { gap_days = 365 }, scale = "zero",
          running = true }  # running (decision 0244): a number that only adds up, never offered to Analysis;
                            # its page also draws the average a day between readings next to each other (0248)
```

- Looks are fixed (✓ done, ● recorded, – skipped, ○ due, ◇ planned), each with a symbol, a colour and, where
  colours could be confused, a pattern or dashed edge. A blank day is never called missed; a due date is shown
  once, on its own date. Each calendar has a legend and the same days listed in words.
- `line` is a guide under the dots, broken across longer gaps; `scale = "fitted"` writes where the scale starts.
- **A calendar of a table's own records** (decision 0122) leaves out `per`: `title`, `entry` and `due = true`
  are required, and the table's own `watch.expiring` "due" gives each record's one open date (with its `where`,
  and never a reminder moved to another list). Done marks come from `when`, an optional non-private date column
  such as `last_done`, or else from the table's own Mark done buttons saved in history (Undo takes them away).
  `show` is always "all"; `state`, `looks` and a private table are refused, and one record's due date may be on
  only one calendar. Garden jobs, Vehicles (registration, insurance, services), Bills and policies, Documents, Home layout's alarms
  and Things lent out use it (decision 0125); Home care's Work done and Medical's Kit checks use the 0119 form
  with a `per` link.
- **Earlier done days** (decision 0129): an own calendar with `when` may add `history = true`. Then each earlier
  value of `when` that the record's saved history shows was later moved on to a later date, saved on a later day
  than it was typed, is also a ✓ day, said "(an earlier time, from its history)". A date typed back (a
  correction), cleared by Undo, or changed or cleared again the same day never counts (0132); a deleted record has
  none; one record counts once a day. A Mark done press that did not set `when` itself (saved before the table
  kept the date) also counts on the day it was pressed, unless undone. Nothing is stored or backfilled
  (`done_days` in `core/calendars.py`). Vehicle services, Home layout's alarms, Things lent out and Garden
  jobs (`done_on`, set by Mark done) use it.
- **Correcting done days** (decision 0132): three rules on top of 0129. (1) A date cleared on a later household
  day than it was typed counts as an earlier done day (a thing lent again, a job needing doing again); a clear
  the same day, and a clear made by Undo (the history line just before an `undo` entry), never do. (2) A one-step
  press that did not set `when`, and the first `when` date saved after it while every field the press set still
  holds the press's value and before another press, are one completion: only the typed date counts. (3) Each line
  read from history (an earlier date or an old press, never the date the record keeps now) has a small POST form,
  **Not a done day — remove from the calendar**, with the session token and no script. It adds one history entry
  (`not_done_day`, after = `calendar_day` and `operation` only); **Undo** on the calendar's notice, or **Put back
  on the calendar** on that history line, adds a `done_day_back` entry. Neither changes the record, its earlier
  history or its revision (so a Mark done's Undo still works), and neither enters the sync change log. Offered
  on every own calendar with `history = true`, never a private table; nothing more to declare. The bars count
  the same days.
- **Things to do, Calendar** puts every calendar with due dates in one month: one grid, one legend, a count per
  module, and each line in words starting with its module's name. **Show: All / one module** links keep one
  module's lists (`?only=<module>`, with the month kept). With only one such calendar it is shown as before.

### 5.13 Bars over time (decision 0124)

```toml
[[tables.servings.bars]]    # a list: a table may declare several, each with its own key
key = "food"                # the page is /bars/<table>/food
title = "Food put out"
when = "given_at"           # a required date or date-and-time column; placed on the household's own day
per = "pet"                 # a required link: one subject per chart, shown on its page
measure = "sum"             # "count": how many entries; "sum": one number column added up
amount = "amount"           # for a sum: an ordinary number column (not private, not money)
unit = "unit"               # each entry's unit; leave out when the number column has its own `unit`
verb = "put out"            # for a sum: "240 g put out"
where = { kind = "bowl" }   # optional: only entries with these choices
group = "medication"        # optional: each linked record also gets its own bars
by = ["day", "week", "month"]  # 14 days, 12 weeks or 12 months; the first is shown first
entry = ["feeding", "feedings"]
subject = "pet"
caveat = "Food put out, not necessarily eaten."  # optional
```

- Only accepted, undeleted records count. A sum adds one unit at a time (the latest entry's, or one chosen
  with a link); other units and entries with no amount are said, never converted or read as zero.
- Bars start at zero, oldest at the top; every value is printed in words. A period with nothing to draw says
  "nothing recorded" beside a dashed empty box, never "missed"; the period still going on is striped and says
  "so far". The same values are in a table; periods, Earlier, Later and units are server links.
- A private table (0121) may only count, with no `where`; its `group` bars and names appear only after a
  pressed Show.
- **Decision 0128** adds three things. Leaving out `per` (and `subject`) gives one chart of the whole list,
  linked from the module's card on Home and from the list, never on a record's page. `group = "item.category"`
  gives each choice of the linked record its own bars. `amount` may be a `money` column (shown with two
  decimals, its currency as the unit) or a private one: a private amount is counted until a pressed Show (a
  POST, never an address; after it, the period links are pressed buttons too), and only then added up.
  `missing = "price"` names what an entry without an amount lacks ("1 Stock in has no price").
- **Done days from history** (decision 0129): `history = true` (with `when` a non-private date column, not
  required) counts each done day the calendar's `history` reads, earlier ones included; `measure = "count"`,
  no `where` or `group`. A whole-list chart is also shown under the table's own calendar. Garden's **Jobs done
  per month** is a whole-list chart with `when = "done_on"`, `history = true`, `by = ["month", "week"]`.

### 5.13a A confirmed purchase price (decision 0128)

```toml
[tables.movements.price]
paid = "price"              # money, private, travels = "never": what the person typed
basis = "price_basis"       # a private choice of exactly "total" (for these goods) and "each" (for each one)
total = "paid_total"        # money, private: the line total, worked out on every save (price, or price x amount)
currency = "currency"       # private text: a three-letter code, from Settings when left blank, never guessed
amount = "amount"           # the bought amount a price for each one is multiplied by
only = { reason = "bought" }  # only these records may carry a price
only_words = "can only be saved on a Stock in that was bought or added. A Stock out never takes money off."
```

- A price without its basis, on a record outside `only`, or with no currency known is refused with every other
  problem, and nothing is saved. Without a price, the basis, line total and currency are cleared.
- The four columns are private, so a connection, a spreadsheet import, a list, a sheet, the export and the change
  log's values never carry them; they stay in local backups. A receipt's price on Review stays checking text
  (0097): nothing copies it into a price.

### 5.13b Money back and a price on Review (decision 0133)

```toml
[tables.refunds.refund]
of = "movement"             # a required link to the Stock in the money came back for
when = "happened_on"        # a required, non-private date: the day it came back
paid = "paid_total"         # the Stock in's line total (private money); the refunds' sum may not pass it
currency_of = "currency"    # the Stock in's currency: a refund is always in it
amount = "amount"           # money, required, private, travels = "never"
currency = "currency"       # private text, filled in from the Stock in
confirm = "over_paid"       # a private tick: "This is more than was paid"

[[tables.movements.bars]]
refunds = "refunds"         # said beside the bar after Show: "less 3.00 refunded", never a negative bar
```

- A refund needs a Stock in that has a price, is more than 0, and (all the money back for that Stock in together)
  is not above the line total unless the tick is on; a different currency is refused; a deleted refund does not
  count. A refund never changes the stock: the person records a Stock out with the reason `returned` if the goods
  went back, and that Stock out never carries a price.
- Money back is counted in the period of its own day, in its own currency (another currency is said, never
  converted), through the Stock in so a chart's `where` and category apply. The summary gives the net for the
  months shown in words, or says more came back than was spent.
- On Review, `core/receipt_prices.py` reads `price`, `price_basis` and `currency` from a person's press of
  Accept (or Save this Stock in on a receipt line) and checks them first; a mistake keeps the row waiting with the
  reason, a good price is saved with the Stock in in one transaction. The receipt's price is never copied in, and
  Accept all and Accept ticked add none.
- A priced Stock in's page ends with a read-only Line total behind a pressed Show (the generic reveal, with the
  currency added), and its money back under it with amounts behind Show.

### 5.13c A private total of the household's own estimates (decision 0267)

```toml
[tables.items.estimate_total]
amount = "value_now"            # a money column that is sensitive and never travels
where = { status = "owned" }    # optional: one choice of one choice column
title = "Total of your estimates"
entry = ["item", "items"]
```

The list links to `/t/<table>/total`, which says nothing about money until a pressed Show (a POST with the session
check). Then it adds up the amount of the kept, undeleted records in the household's currency and counts those with
no amount apart, never as zero. Nothing keeps the sum; it is not on Home, a sheet, the export or given to a connection.

### 5.14 One timeline on a record's page (decision 0126)

```toml
[tables.weigh_ins.timeline]
when = "day"                # a required date or date-and-time column; placed on the household's own day
per = "pet"                 # a required link: the record whose page shows it; "treatment.pet" goes one link further
entry = ["weigh-in", "weigh-ins"]
words = "{weight}"          # optional: a short text with {column} names, never a private column
look = "measured"           # recorded (●), done (✓), measured (◆) or visit (■): a symbol beside the words
change = "weight"           # optional: a number column with its own unit; "up 0.3 kg since 2 Oct, from ..."
# change_unit = "unit"      # optional (0130): the choice column that says each entry's unit, for a change between
#                           # two entries in the same unit only; per = "service.vehicle" may cross a module link
# summarise = "day"         # optional: one line a day, "3 feedings recorded on Tue 24 Nov"; a private table must
```

- The record's page ends with **What happened, newest first**: every accepted, undeleted entry of every switched-on
  table that declares a timeline for it, newest first under month headings, 8 lines with **Earlier** and **Open the
  whole timeline** (`/timeline/<table>/<id>`, 25 lines a page; **Earlier** is `?before=<day>`, and a day is never
  split across pages). Nothing recorded says "Nothing recorded yet for Rex."; a gap is never called missed.
- A private table (0121) must summarise by day and may not use `change`: before Show a day says only how many;
  **Show** is a POST with the session check that adds each entry's time and `words` (a private table's link shows
  its `link_rule` words), on that page only. A private column is never in `words`, so an amount never appears.
- **Add from the subject's page (decision 0181).** A private table with a timeline, no `daily` panel and an `add_button`
  in labels.toml is offered that button on the page its timeline `per` points at (Visits: **Add a visit** on a person's
  page), opening `/t/<table>/new?<per>=<id>` with that record chosen. Without this a private list is added only from its
  own panel (0120). The address holds a list name and a number, never a private word.
- Decision 0130 adds the vehicle (readings with their change in the same unit, estimates without any private value),
  a Home care job (work done) and a routine (done or skipped). After Show a dose reads in the medicine's own words
  with no id; only two medicines with the same words get "(1 of 2 with the same words)". `words` with every
  `{column}` empty says nothing.

### 5.15 Bring in earlier entries (decision 0137)

```toml
[tables.weigh_ins.bring_in]
when = "day"                # a required date or date-and-time column, not private
per = "pet"                 # a required link, not private: what each entry is about
entry = ["weigh-in", "weigh-ins"]   # optional; else the daily, timeline or calendar words, else "entry"
```

- The list page gets **Bring in earlier entries** (`/bring-in/<table>`); Settings, Import from a spreadsheet links to
  each such list. Only the household's own pages reach it, never the API.
- Records with the same name on a choice list are told apart by the record they belong to (their first required,
  non-private link: "Flea and tick (Biscuit)"), then "(1 of 2)" (decision 0245).
- A list that is private, has a private column or a `link_rule` with `shows` starts with a pressed **Show**; every
  step after it is a POST that carries the press, and nothing private is ever in an address.
- The CSV is read in memory only (the Import reader and limits, decision 0080), carried in the page between steps,
  checked again from the start on every step and never written anywhere. Columns are matched by label or key, with
  "Date" and "Time" headings and a "time of day only" field for a separate time column. Times without an offset are
  the household's own clock (0110); a number may carry only its column's own unit (0111).
- Linked records are matched by exact name (ignoring capitals and spaces); a `shows` rule matches the person's own
  allowed records by their private words. Anything else is the person's choice of an existing record, or "Leave
  these rows out". Nothing is ever created.
- The same `per` and `when` (minute or day) as a live entry or an earlier row is a possible repeat, skipped unless
  ticked. Bring in needs the preview's fingerprint, its count and a one-use operation number, then adds every row
  in one transaction through the ordinary create path, and writes one `bring_in` history entry (record 0) with the
  new ids. **Undo** deletes exactly those ids in one transaction, refused if any changed since.
- Refused at load: a list with `adjusts`, `total`, `pair`, `takes_over`, `price` or `refund`, or a required file.

### 5.16 A money ledger (decision 0147)

```toml
[tables.transactions.ledger]   # on the transactions table: happened_on, account, direction (in/out), amount, payee,
accounts = "accounts"          #   category (a key), tags (links); accounts: name, kind, currency, starting_balance,
transfers = "transfers"        #   starting_on, status (open/closed); transfers: happened_on, from_account,
categories = "categories"      #   to_account, amount; categories: key, name, archived; tags: name
tags = "tags"
owed = ["credit_card", "loan"] # kinds whose minus balance reads "250.00 AUD owed"
```

- Column names are fixed and checked at load; all five tables must say `travels = "never"` and `suggestions =
  false`, and the amounts must be private. The module folder holds `groups.csv` and `categories.csv` (a stable
  `key`, `name_au`, `name_us`, `name_uk`, a group's `flow`, a category's `also_called`); a bad row stops the load.
- Balance = starting balance + money in − money out ± moves, from accepted, undeleted entries dated on or after the
  starting date (an earlier one is listed, never counted), in whole cents in the account's own currency.
- A move is one record with two accounts: it changes both balances and is never in the month's money in or out.
  Both accounts must differ and share a currency (other currencies come later). A closed account takes no new entry.
- An account's currency comes from Settings when blank (0128) and cannot change once money is recorded in it.
- A category is a stable key, shown as the household's own name (`categories`) or the starter words for its
  country (Australia, United States, United Kingdom; any other reads the UK words). Put away hides it from the
  picker; a saved transaction keeps it. Tags are typed by name, separated by commas, reused whatever their case,
  made in the same save; at most 10 on a transaction and 40 letters each.
- Pages (`/ledger/<module>`): accounts and balances, one account's entries newest first with the balance after
  each, a month's money in and out by group and category (a server-drawn bar chart and an equal table), and the
  categories. Amounts, payees and last 4 digits appear only after a pressed Show (a POST, `no-store`).
- `starts_on = false` in module.toml leaves a module switched off where it is first seen (Money and, since decision 0385, the pet modules).
- `keeps` (decision 0385) copies text from the linked record onto an entry once, when it is made, so a dose given never changes with its
  plan. A `confirm` with `when = "past"` warns, never blocks, when a saved plan is changed with a first day already gone.
- Optional `layouts = "bank_layouts"` (decision 0150): a table with `account` (link), `date_column`,
  `description_column`, `amount_column`, `in_column`, `out_column` (column headings, text), `date_order`
  (dmy/mdy/ymd) and `signs` (minus_out/minus_in), Only on this computer, one per account. It remembers how an
  account's bank CSV is laid out for **Bring in from a bank file** (`/ledger/<module>/account/<id>/bring-in`),
  which reads the file in memory, masks every cell through the fraud guard before anything is shown, previews
  every row and adds the ticked ones in one transaction with one Undo.
- Optional `budgets = "budgets"` (decision 0154): monthly Money plans with `scope` (a category key, or
  `group:<key>`; Money out groups only), `currency`, `amount` (private money, 0.00 allowed), `starts_on`,
  `ends_on` (saved as the first of the month) and `carry` (no/yes), Only on this computer, no suggestions from a connection.
  A group and one of its categories, or the same scope twice, can't overlap in a currency and month. The Money
  plan page (`/ledger/<module>/plan`) compares each plan with that month's confirmed Money out in its scope
  (never moves, never Money in, which is shown on its own); left = planned + carried − out, and a month passes
  on max(0, left) only when its plan says carry and the next month is planned for the same scope. Nothing is
  saved but the plans: every figure is worked out from the ledger on each page.
- Optional `money_back = "money_back"` (decision 0161): a private table (`private = true`, Only on this computer,
  no suggestions from a connection) with `money_in` and `money_out` (required links to the transactions, `on_delete =
  "restrict"`), an optional `stock_refund` link (`on_delete = "restrict"`) and `more_than_paid` (boolean). Only
  permanent IDs are kept; one live link per Money in and per Stock record (partial unique indexes). Saves, corrections
  and restores check: a Money in and a different Money out, the same currency, a Stock record with the Money in's
  amount and currency on a priced Stock in, and the person's yes when the linked total passes the purchase. A linked
  entry can't be deleted until the link is undone. Linked money back is a named part of Money in in its received
  month (`/ledger/<module>/month`) and a separate line beside a plan; Money out recorded, Left and carry stay gross.
  The pages are `/ledger/<module>/money-back/<transaction id>` (status, picker, Review, Undo), Show-gated.

## 6. Modules

A module is a folder:

```text
modules/<name>/
  module.toml       name, version, description, core_api needed,
                    requires, outbound hosts
  tables.toml       tables, columns, types, dropdown values, links,
                    one-step actions (5.8)
  labels.toml       friendly names and form layout
  migrations/       numbered migration files for this module's own track
  sources.py        optional: pulls data in
  insights.toml     optional: what the question loop should watch
```

### Tier 1: declarative modules (files only)

Only `.toml` files. No code runs. The core builds everything. Safe by
construction. Anyone can write one, and an AI assistant can write one from a
sentence. The loader validates every file against a schema and gives errors in
plain language ("In `tables.toml`, table `weights`, column `kg`: unknown type
`numbr`. Did you mean `number`? Allowed: ...").

`module.toml`:

```toml
name = "pets"
title = "Pets"
version = "1.0.0"
description = "Track pets, their weight, food, medication and vet visits."
core_api = "1"                 # the contract version this module was written for
requires = []                  # other modules this one links into
optional_requires = []         # modules it may link into but works without (0115)
outbound_hosts = []            # empty for modules that never contact anything
kind = "declarative"           # or "code"
```

`tables.toml` (shortened):

```toml
[tables.pets]
title = "Pets"
columns.name     = { type = "text", required = true }
columns.species  = { type = "choice", choices = ["cat", "dog", "rabbit", "other"] }
columns.born     = { type = "date" }

[tables.weights]
title = "Weigh-ins"
columns.pet      = { type = "link", to = "pets", required = true, on_delete = "restrict" }
columns.weighed  = { type = "date", required = true }
columns.weight   = { type = "measure", unit = "kg", min = 0 }
daily_fact = { date = "weighed", subject = "pet", measures = ["weight"] }
```

`labels.toml` supplies friendly names, help text, column order and which
columns appear on the quick-entry form. A table may also give `empty`, a short
first step such as `empty = "Add a few things from the pantry."`: while that
table has no records, the home page shows it under *Start here* with a button to
add one (the first such table wins, so the home page never shows a list of
chores).

The home page has one card per module (decision 0056). A table may say where
it sits in that card: `home = "main"` shows it large with its count and an Add
button; `home = "more"` puts it in the card's one line of links. With no
`home` anywhere, the module's first table is the main one and the rest are
links. Any other word is reported when the module loads. Cards come in the
order People, Household stock, Home layout, Medical readiness, Pets, then
other modules from A to Z; a module's printable sheets are linked from its
card.

### Tier 2: code modules

Add `sources.py` (and may add custom checks). Code modules run with the user's
own permissions, exactly like any program the user installs. The interface
says so plainly before a code module is switched on ("This module includes
program code that can read and change files on this computer. Only turn it on
if you trust where it came from"), and the README repeats it. The core does not
try to sandbox Python; it limits the damage a *buggy* module can do (section
below) but does not claim to stop a *malicious* one.

A code module imports only the **toolkit**, a small stable surface:

```python
from dashboard_toolkit import fetch, propose, alert, log, secret

def pull(ctx):
    data = fetch.json(ctx.source.url)          # honours the host allow-list
    propose(table="weather__readings",
            entries=[{"day": ..., "max_temp": ...}],
            why="Daily weather from <source>")  # lands as needs_review or
                                                # confirmed, per module setting
```

- `fetch.json / fetch.text` enforce the allow-list, timeout, retries and rate
  limit, and record every attempt.
- `propose` writes through the same path as the Agent API (batch, audit,
  review flag).
- `alert` raises a visible notice. `log` writes to the module's log.
- `secret(name)` reads from `data/secrets/`; modules never see other modules'
  secrets.

### Failure isolation

The loader runs each module's startup, each source and each insight inside its
own guarded call. An exception or timeout marks that module "unavailable",
shows a plain message and a *Save a report* button, and everything else keeps
running. A module that fails to load never prevents the app starting.

### Version contract

`core_api = "1"` means "written for contract version 1". The core supports
contract version 1 for the whole 1.x life of the program. A module asking for a
newer contract is refused politely. Contract-breaking changes require a new
number and the core can load both for a transition period.

### v1 modules

- **Pets** (declarative; shipped in M1, decision 0047). Tables: pets (kind,
  breed, birthday, microchip, vet and carer linked to People, vaccinations
  due), treatments and medicine (with how often and next due), treatments
  given, weigh-ins and vet visits (with a private cost, decision 0351). Gaps ask for a missing vet or vet
  phone number; due dates appear under *Needs attention*; a pet details sheet
  prints for a sitter, kennel or evacuation; a pet's page links to its **Vet
  visits** per month or week as bars of the count, never why or the cost
  (decision 0286), and each visit is marked on the pet's charts by its day
  (decision 0288). Setup asks each pet's name and
  kind. Later: meals and daily food totals, litter or walk logs, entering data
  off paper (below).
- **People** (declarative; on by default; a pillar of resilience). Tables:
  - *people*: name, preferred name, lives here (yes/no), relationship, birthday,
    phone, email, address, notes.
  - *roles*: a person and a role (emergency contact, family, neighbour, doctor,
    dentist, vet, tradesperson, roadside assistance, school, workplace, key
    holder, other) with a
    priority order, so "who do I call first" has an answer.
  - *important_info*: a person and a kind (allergy, condition, medication,
    care or mobility need, dietary, access instructions, other) with detail.
    These columns are marked `sensitive`.
  - *dates*: birthdays, anniversaries and appointments; these recur through
    core events.
  - Behaviour: a **Who do I call?** view by role, a **printable emergency
    sheet** (one page, offline, household members first), and a **gaps** check
    ("your emergency contact has no phone number"). The first-run wizard writes
    "who lives here" into this module. Pets link their owner and vet to people,
    through `requires = ["people"]`. This is a notebook with a print button, not
    a medical record (see the non-goals).
- **Medical** (declarative; requires People and Household stock). Tables:
  - *kits*: a first aid kit (name, where it is kept, when it was last checked,
    how often to check it).
  - *kit contents* are ordinary Household stock items in the first-aid
    category, each with a minimum and an expiry date, so the shared "running
    low" and "expiring soon" views cover the kit with no extra code.
  - *training*: a person, a course (first aid, CPR, other), the provider, the
    date completed and when it needs renewing; renewals appear in the same
    expiry view.
  - Medical contacts (doctor, pharmacist, nearest hospital) are People roles.
    Allergies, conditions and medications stay in People's sensitive details.
  - Behaviour: *kit check due*, *training due*, and prompts such as "Is there a
    first aid kit?" and "Does anyone here know how to use it?". The module does
    not give medical instruction or diagnose; it records what the household has
    and links to guidance from recognised first aid and health bodies. A
    kit's page links to its **Kit checks** per month or week as bars of the
    count, never notes or who checked (decision 0284).
- **Home layout** (declarative; requires Household stock; shipped, decision
  0054). Tables: ways out (floor, place, how to get there), shut-offs and power
  board, alarms and safety equipment (last tested, battery changed, test or
  check again by), and meters. Every "where it is" links to `stock.places`, so
  the household's places are shared and none were moved. Behaviour: gaps ask
  for a way out, the water shut-off, the power board and a smoke alarm (not
  gas, which many homes lack); a check is *due* on the date the household
  chose, never one worked out for it; an **Our home** sheet prints everything
  with full place paths and no notes. Each of the four lists also has an
  optional private `access_details` box for alarm codes and key-safe numbers
  (`sensitive`, shown only on Show, never in the sheet; decision 0077). The
  alarms list links to **Tests done** per month or week, every alarm together,
  read from Last tested and its history like Vehicle services (decision 0287).
- **Vehicles** (declarative; requires People and Household stock; shipped,
  decision 0058). Tables: vehicles (registration or plate number, marked
  `sensitive`; registration or vehicle tax due; who to call if it breaks
  down, a link to `people.people`; where it is usually kept, a link to
  `stock.places`; its car emergency kit, a link to `stock.items`), insurance
  renewals and services and checks. Behaviour: each date is *due* on the day
  the household chose, never one worked out from the last; one gap asks, per
  vehicle, "Who would you call if it broke down?"; a household with no
  vehicle is asked nothing; a **Vehicles** sheet prints the vehicles and
  dates without plate or policy numbers.
- **Important documents** (declarative; requires People and Household stock;
  shipped, decision 0062). A list of where papers are kept, not a document
  vault. One table: documents (name, kind such as passport, insurance, will
  or warranty; whose it is, a link to `people.people`; where it is kept, a
  link to `stock.places`; a review or renew-by date; the places copies are also kept, a link to the
  small table `copy_places`, decision 0090; notes). There is no
  field for a document number, password or copy of the paper. Behaviour: the
  date is *due* on the day the household chose; one gap asks, per paper,
  "Where is it kept?"; a household with no papers listed is asked nothing; a
  **Document review dates** sheet prints names, kinds and dates only, never
  where papers are kept.
- **Home care** (declarative; requires People and Household stock; shipped,
  decision 0063). Tables: home care jobs (what kind, which of the household's
  `stock.places` it is at, who usually does it, a link to `people.people`;
  last done; do again by; an optional repeat the household chose) and work
  done (a dated note of each time, and who did it). Behaviour: a job is *due*
  on the date the household chose, never one worked out for it; **Mark done**
  (decision 0091, section 5.8) adds Work done and sets Last done and the
  chosen Do again by in one save, offering one date from the job's repeat
  only if the household set one, and can be undone; adding an older Work done
  entry changes no dates; one gap asks where a job is done; smoke alarms and
  extinguishers stay in Home layout; a **Home care** sheet prints the jobs and
  dates without notes. No field holds alarm codes or how to get in.
- **Vegetable garden** (declarative; requires Household stock; shipped,
  decision 0076). Tables: beds (a link to `stock.places`), crops, plantings
  (a name, bed, crop, planted on, quantity), harvests (a planting, a date, an
  amount) and jobs (a due date, "Done?" and, optionally, who usually does it from
  People, an `optional_requires` link, decision 0247). Behaviour: a job is "due" from two
  weeks before its date, only while not done (`where` on `expiring`, decision
  0072); one gap asks where a bed is; a **Garden plan** sheet prints beds,
  plantings and jobs not done with who usually does each, without notes. No
  growing advice is stored.
- **Things lent out** (declarative; requires People and Household stock;
  shipped, decision 0073). Table: loans (what was lent; an optional
  `stock.items` link that changes no count; the borrower, a link to
  `people.people`; lent on; due back; "is it back?"; returned on, required
  once it is back; notes). Behaviour: "return due" or "overdue" from a week
  before the agreed date, only while the loan is out (`where` on `expiring`,
  decision 0072); a returned loan stays as history; one gap asks how to reach
  a borrower with no phone, once per borrower, only while something is out; a
  **Things still lent out** sheet prints open loans with the borrower's phone
  from People, without notes; the list links to **Things lent** per month or
  week as bars of the count, the whole list only, never per borrower (decision
  0285). Nothing is ever sent to the borrower.
- **Routines** (declarative; requires People and Household stock; shipped,
  decision 0107). Tables: routines (a task, an optional place and person, an
  optional repeat every 1 to 99 days, weeks, months or years, first date, next
  date, last done, paused, notes) and done or skipped (the routine, done or
  skipped this time, the date it was planned for, the day it happened, who,
  notes). Behaviour: due from a week before the next date while not paused;
  **Mark done** and **Skip this time** each ask for the next
  date, offered from the repeat and never chosen for the person; Undo straight
  after. Shown with every other due date on Things to do (section 5.9).
- **Readiness** (declarative; the home of the prompts in section 10.5).
  Tables: plans (a situation the household has thought through: what we would
  do, who does what, the answer to "could we get down from upstairs?"), drills
  (date, who took part, what we learned), and the household's answers to
  prompts. It ships household-wide prompts for every pillar plus optional
  **country packs** (below). Behaviour: the "Have you thought about…?" panel,
  the coverage view, and review reminders.
- **Household stock** (declarative; the resilience heart of v1). Tables:
  items (name, category such as pantry, water, medical, tool, hardware, fuel;
  unit; location), stock (current quantity, minimum, target, expiry date, where
  stored), purchases (a weekly shopping receipt: shop, date, total, with lines
  linking to items and quantities), movements (stock in and out, each with a
  reason: used, expired, discarded, gifted, bought, so waste can be measured),
  and places (shelf, cupboard, garage box, so "where is the ladder?" has an
  answer). Behaviour comes from files plus
  the core's watch views (section 5.1), not module code:
  - *Running low* and *Expiring soon* lists.
  - *Supply cover* for emergency basics: the household's people and pets come
    from the first-run wizard; the module declares a per-person and per-pet
    daily need and a target number of days. The household sees plain language
    ("about 2 days of water; about 12 litres short of 3 days"). The default
    figures are a starting point the household can change, and the advice of
    its own country or local authority takes priority.
  - *Receipt in, stock up:* a receipt entered by hand or proposed from a photo
    through the inbox arrives as reviewable rows; approving them raises the
    stock levels. Nothing changes stock until a person approves.
  - Tools and hardware work the same way as pantry items (a quantity, a
    minimum, a place), so "which screws do I have, which do I need" is a list.
- **Vegetable garden** (declarative; the worked example for module authors).
  Tables: beds (name, kind, size, sun), crops (name, variety, days to harvest),
  plantings (crop, bed, sown or planted date), harvests (date, planting,
  quantity, unit, weight), garden jobs (watering, feeding, pest notes, which
  recur as events), and water used. It is the best teaching example because it
  touches everything: seeds are stock items, seasons are time, weather arrives
  from the API connector, jobs are recurring events, and the outcome is a
  money-saved figure. A step-by-step "build this module" guide uses it. It is
  an optional module, off unless chosen in the wizard.
- **Wine collection** (declarative; requires nothing; shipped, decision 0095;
  kept compact on purpose). Tables: wines (name, producer, vintage, region,
  grape), bottles (a count the household types, a free-text "Where kept", bought
  on, a private Price paid) and tasting notes (a date and text). Behaviour:
  counts never change by themselves, and a tasting note does not take a bottle
  away; one gap asks where the bottles of a wine are kept; a wine with bottles
  or notes cannot be deleted; a wine's page links to its **Tasting notes** per
  month or week as bars of the count (decision 0283); a **Wine collection** sheet prints wine, count,
  place and bought on, without price or notes. Price paid is
  private (decision 0351): behind Show, not given to a connection without a yes with a password or put in the
  spreadsheet export. Tasting notes are ordinary: a connection granted Wine reads
  them and the export includes them, and the forms say so. No drinking, storage, buying, health or
  value advice is stored or worked out.
- **Home inventory** (declarative; requires Household stock; shipped, decision 0175). One table, Belongings: name, a Stock place, how many, make or model, bought on, and private serial, paid, receipt place, photo place and notes (Only on this computer, never in the sheet, list, a connection's view or the ordinary export). The **Home inventory** sheet prints every belonging (no row cap), grouped by full place path with the heading repeated on each printed page, with a count and the printed date. A private printed version is a question for User 1.
- **Grab list** (declarative; requires People and Household stock, Documents optionally; shipped, decision 0178). One table, Things to take: what, when (first, next, only if there is time), an order, a printed Place, a private place (a few words) and private notes (Only on this computer, never printed, shared or in the ordinary export), who carries it (People) and optional links to a Stock item and a Document. A deleted or switched-off record never breaks a row: the row keeps its own words. The **Grab list** sheet has three complete sections (no row cap) with counts. It claims nothing about being prepared and gives no instruction to leave or stay.
- **Doctor and other visits** (declarative; requires People; shipped, decision 0181). One private health list, Visits: who went, the day, the kind, who they saw, why (private), an optional Go back by date and private notes. **Add a visit** is on a person's page with that person chosen; the timeline says how many a day until Show. **Visits recorded** bars count each person's visits per month or week, never the kind or why (decision 0281). Closed to connections, Home, sheets and the ordinary export, and kept on this computer until the household answers the sharing question. Go back by is a saved date; since decision 0350 a household may choose a count-only line on Needs attention a few days before it.
- **Site plans** (declarative; People and Stock optional; shipped as stage (a),
  decision 0176). Eight lists of the household's own records, all Only on this
  computer to start: things to keep working (a name is enough), situations,
  what a situation needs, supporting supplies (with an optional Stock item),
  dependencies, use rates the household chose, ways to get more and follow-up
  work. Optional fields sit behind **More details**. Nothing is calculated or
  checked and no word says a site is safe, ready or covered; an *Our site plan*
  sheet prints names, dates and open follow-ups without private notes. Cover
  arithmetic, dependency views and custom fields are later stages.
- **Pet feeding log** (declarative; requires Pets; shipped, decision 0110).
  One table, Food given: each bowl, refill or treat with its time, food,
  optional bowl and an optional amount with its unit (food put out, not
  eaten). A table may declare `[tables.<name>.daily]` with `when` (a required
  datetime), `per` (a required link), `amount` and `unit` (optional, set
  together), the words `entry`, `what`, `verb`, `add`, `sheet` and `caveat`, and
  an optional `repeat = { minutes, same }`. The core (`core/daily.py`) then adds
  up accepted rows by the household's own day (the `household.timezone`
  setting, else this computer's clock; a value with an offset is an instant
  moved into that zone, a value without one is local time), one total per
  unit, and counts rows with no amount. It never infers a missed entry. Pages:
  Home's card, the subject's page, `/daily/<table>` and `/daily/<table>/sheet`
  (complete or refused: at most 92 days and 1,000 rows). Review marks a
  suggestion matching another within `minutes` as a possible repeat.
- **Medicine doses** (declarative; requires People; shipped, decision 0120).
  One table, Medicine doses: who received it, which of their own medication
  details, when, who gave it, and an optional private amount and unit. Three
  core additions: a table may say `private = true` (with `suggestions = false`):
  never on Home, a sheet, the export or to a connection; a link may say
  `link_rule = { where, same, shows }`, checked by the record service on every
  save, restore and change to the linked record; and `daily` may say
  `group` (separate totals per linked record) and `repeat.form`/`repeat.keep`
  (asked on the form before saving). A private daily table shows counts and
  times until a pressed **Show details**. Every column travels (decision 0089).
- **Graphing** (module). Charts over any table or measure or daily-fact view.
  Chart configurations are saved as records. Annotations and events are drawn on
  charts. **Started (decision 0109):** the first two charts are drawn as SVG on
  the server, each with an equal table and exact empty words, no script or
  library. *Drinking water counted today* (`/supplies/<table>`) shows each item
  behind Home's days of water from the same `watch.supplies` result, and each
  item left out with its reason. A table can declare
  `chart = { kind = "dots", x = "day", y = "weight", per = "pet", what = ["weight", "weights"], entry = ["weigh-in", "weigh-ins"], subject = "pet" }`;
  Pets' Weigh-ins does, so a pet's page shows its recorded weights as dots
  (never joined, from zero, one pet at a time) and `/charts/<table>` chooses
  the pet and dates. **Bars over time (decision 0124, section 5.13):** a
  declared `bars` list counts entries or adds one number column in one unit
  per day, week or month; Pet feeding (food put out), Routines (times done)
  and Medicine doses (counted, each medicine only after Show) use it, and
  Vegetable garden's harvests per planting (decision 0257) and Household
  stock's amount used per item (decision 0258) and thrown away or expired
  per item, a bars `where` listing two choices (decision 0262), and bought or
  added per item (decision 0264). A year in Money draws its
  By month table as Money out and Money in bars per month after Show
  (decision 0259) and one chosen category per month with an equal table
  (decision 0261), the Money plan page one plan's Money out over 12 months
  with what each month had available (decision 0263), and an account's page its balance at the end of each day
  as dots for the last year, a card or loan as what is owed (decision 0260).
  **Amount on hand by day (decision 0320):** a table may declare
  `level = { amount = "quantity", unit = "unit", keep_at_least = "minimum" }`
  (decimal columns, the amount a `total.into` target, none private); Household
  stock does, so each item's page draws the amount at the end of each day its
  history changed it (the day it was saved), with an equal table and a dashed,
  labelled line at today's Keep at least (`dot_chart(reference=...)`), only
  the span in today's unit. Not offered to Analysis or connections.
  **Days meter (decision 0266):** Home's Days of card draws the days as one
  bar from zero with the aim as a dashed line and both numbers written
  (`charts.meter`), from the figure Home already has, never coloured by verdict.
  **Spent per month (decision 0128, section 5.13a):** Household stock adds
  up the prices people typed on a bought Stock in, in one currency at a time,
  overall and for each category, after a pressed Show. **Money back (decision
  0133, section 5.13b):** a refund linked to a priced Stock in is said beside
  that month's bar ("less 3.00 refunded"); a price can be typed on Review.
  **One timeline (decision 0126, section 5.14):** a record's page ends with
  what happened, newest first, from each table's `timeline` declaration;
  Pets (weigh-ins with the change since the one before, vet visits,
  treatments given), Pet feeding (one line a day) and Medicine doses (how
  many a day, the medicine only after Show) use it; decision 0130 adds Vehicle running log (readings, estimates),
  Home care (work done) and Routines (done or skipped).
  **Bring in earlier entries (decision 0137, section 5.15):** Weigh-ins, Food
  given, Medicine doses (after Show), Odometer readings, Treatments given and Vet
  visits (decision 0245) and Meter readings (decision 0244) take a person's own
  old spreadsheet, every row previewed, added at once with one Undo.
  **Notes on charts (decision 0214, section 10.1):** a pet's or vehicle's own dated
  notes are drawn on its dots charts and listed under them, and a pet's vet
  visits are marked on its charts as a numbered dotted line in the module's own
  words, never why or the cost (decision 0288), and a vehicle's services and
  checks done on its odometer chart, never which one (decision 0289). Saved chart settings
  are still to come; a charting library (0004) may return for those.
- **Analysis** (module, section 10.3).
- **API connector** (module, section 6.1).

#### Entering data off paper (Pets)

The module's quick-entry and agent guidance follow the lessons from the
original project:

- File in two passes: first the items (bowls, doses, meals), then the checks
  and totals. Link related rows by id.
- Verify with a dry run on a copy of the database before committing.
- A day's total is what the person cares about most. Where two sheets
  disagree on the detail but agree on the total, keep one version and add a
  note with the other.
- When a written total disagrees with the parts, file the calculated figure
  and add a note mentioning the written figure.
- The aim is "a quick picture", not exact grams.

#### 6.1 API connector module

One generic connector that can be aimed at any API.

- A **source** record has: name, URL, optional key (stored in
  `data/secrets/`), schedule (every N hours or daily at a time), target table
  and a **mapping** from JSON paths in the response to columns.
- **Raw responses are kept** (`data/raw/<source>/<timestamp>.json`, with
  retention so it does not grow forever) so rows can be rebuilt when the
  mapping changes.
- **Attempts are recorded** for every fetch: when, HTTP status or error, rows
  added, duration. A failing source shows "unavailable" with the last good
  time; it never crashes the app.
- Built-in timeouts (default 15 s), retries with backoff (default 3), rate
  limit per host, and a response size cap.
- **Safety.** Only hosts the user has added to the allow-list are contacted.
  URLs are never taken from stored data (no user-supplied URLs inside rows),
  so a stolen or imported row cannot redirect traffic. Requests include no
  personal data. Redirects to a host not on the list are refused. Private and
  loopback addresses (for a smart-home hub) are allowed only if the user has
  added that exact address, with an explanation of what it means.
- **Documented examples:** weather alerts, exchange rates, a smart-home hub's
  local API. Home Assistant integration is a future idea.
- Mapping parsers are tested with **fixtures**: saved real responses with
  anything personal removed.

## 7. Migrations

- Numbered, linear, forward-only: `0001`, `0002`, ... Each is a SQL file (or a
  small TOML description the core turns into SQL) plus a checksum.
- **One track per module.** The core has its own track (`core`). A module's
  track starts at `0001` when it is first switched on. Adding, removing or
  re-ordering modules cannot disturb any other track's numbering.
- A table `core__migrations(track, number, name, checksum, applied_at)` records
  what has run. A checksum mismatch (a migration edited after release) stops
  startup for that track with a clear message.
- The database also stores its overall version in `PRAGMA user_version` and the
  list of enabled modules with their versions, so a file can be inspected
  without the program.
- **Generated migrations.** For declarative modules, a developer command
  compares `tables.toml` with the last recorded schema and writes the next
  migration (add table, add column, add index). Destructive or ambiguous
  changes (rename, drop, change type) need a hand-written migration. Generated
  migrations are committed; the program never changes the database from a
  `tables.toml` edit alone.
- **Order on start:** back up automatically if any migration is pending → run
  core track → run each enabled module's track in dependency order → record the
  result. If any migration fails, the transaction rolls back, the pre-update
  backup is offered for restore, and a plain message appears.
- **Switching a module off** hides it and keeps its data. **Removing its data**
  is a separate, confirmed, backed-up action.
- Storage changes are made only through migrations, never by ad-hoc code.
  The one exception is the core's own permanent-ID step (decision 0100): right
  after each module's migrations it adds `global_id` and `row_revision` to that
  module's declared tables, fills in IDs and adds a unique index, in one
  transaction, under that module's confinement rule. A hand-written table
  rebuild must copy these two columns across.

## 8. Review and inbox

### Review queue

Connections' suggestions are **not** stored as `needs_review` rows in module tables
(decision 0068): creating a row applies its side effects at once, and lists and
totals do not filter on review status. They wait in the core tables
`core__helper_batches` and `core__proposals`. The **Review** screen (`/review`)
shows waiting batches newest first, each with the connection, the reason and every
suggestion in plain words. The person can accept or reject each one, or a whole
batch. Accepting creates the record by the normal path in one transaction,
credited to `agent:<helper>`, marked `edited_by_person`; if it can no longer be
added it stays waiting with the reason. Rejected rows stay in history. The
`review_status` column is not used by connections, except that a send that says
`sample: true` makes sample records (decision 0411).

### Importing from a spreadsheet

Rows from a CSV file wait on the same Review screen (decision 0080). Settings,
*Import from a spreadsheet* (`/settings/import`): choose a list, upload a CSV
(UTF-8, comma or semicolon, up to 1 MB and 2,000 rows), match each column to a
field (guessed from the headings by label or key; any can be changed or
skipped), and see a dry run: "38 rows ready, 2 need fixing" with the plain
problem for each row by its spreadsheet row number. The dry run converts each
cell (dates the household's way or ISO; links by name, places by full path)
and then runs the same `check_create` as a connection's suggestion. *Send to
Review* stages the ready rows as one batch with `kind = 'import'`, no connection
and `source_name` set to the file's name; each row keeps its `source_row`.
Accepting creates the record credited to `import:<file name>`. Connections never
see import batches. The file is read in memory and never written to disk;
private (sensitive) columns cannot be imported.

The check page pauses on four things before anything is sent (decision 0094).
A row whose name is already in the target list (case and spacing ignored; for
nested places, under the same parent) is shown as "Rice is already in Stock
items. This row would add a second one." with an *Add anyway* box, off by
default, so it is skipped unless chosen; Review shows "Already exists" beside
such a row if it is added. A short date that reads either way (1/2/27, both
parts 12 or less and different) is shown with how it will be read in the
household's order, and sending needs one tick saying they are right; ISO
dates are never flagged. A link column whose values match nothing is
summarised once at the top with the count and the first three values. A
column the person skipped that the heading named a field for says "Skipping
Place leaves it blank on N rows" above the Send button.

### Inbox

The **Inbox** holds unsorted items: a photo, a pasted note, a forwarded email's
text. Each item has a type, a file or text, and a received time. The core asks
the sorting logic for a **proposed destination** (a table and pre-filled values,
or "just a note about <record>"), shown as a suggestion the person accepts,
changes or discards. In v1, proposals come from simple rules in modules
(for example, a filename pattern or keyword) and from agents using the Agent
API; the core does not call an AI service by itself.

## 9. Agent API

Programs and AI assistants a household connects enter data through the API and never
touch the database. The API is part of the same local server (`127.0.0.1`
only) under `/api/v1/`. The port changes at each start; Dashboard writes the
current address to `data/run/helper-address.json` so a connector finds it
after a restart (0092), and Settings, Connections also shows it (decisions 0066 to
0068, hardened by 0074, with a published description in 0084, a Review queue
limit in 0085, a check that the address is really Dashboard in 0086, a new
key for the same connection in 0093, and receipt lines and grouped suggestions in
0097, and the words for the lists added since in 0138).

### Authentication

`Authorization: Bearer <key>`. A key is `dph_` plus 32 random bytes, made on
Settings, Connections with a name, a level (look only, or look and suggest new
records) and the modules it may use (none ticked by default). It is shown once
and kept only as a SHA-256 fingerprint in `data/secrets/helper_keys.json`
(mode 0600), never in the database. A request carrying an `Origin` header is
refused (a connection here is a program, not a web page). Cookies, query strings and form
fields are never read for a key.

**A new key for the same connection (0093).** Each working connection's card has
**Make a new key**: one press (CSRF token plus a one-use token bound to that
connection, like 0087) gives a new key shown once and stops the old one. The
connection keeps its id, `key_id`, slug, grant, Made date, suggestions and
history; the card adds "Key changed". In order: the row is marked
`key_pending_at` and its `key_generation` goes up (no key of it works now);
`helper_keys.json` is replaced whole with the new fingerprint instead of every
old one for that `key_id`; the mark is cleared, `rotated_at` set and a
value-free `helper_rotate` audit row added. Only then is the key shown. If a
step fails the connection stays paused, no key is shown, and at start-up an
unfinished change has its fingerprints removed ("Key change did not finish.
Make a new key to reconnect."). A suggestion checked with the old key is
refused inside the write transaction (401 `no_key`), because the generation,
revoked and pending state are read again there.

**Checking it is really Dashboard (0086).** `POST /api/v1/hello` is the one
route without a key. A program sends `key_name` (`SHA-256("dph-id:" +
fingerprint)`, which cannot be worked back) and a fresh 32-byte `nonce`;
Dashboard answers `proof` = `HMAC-SHA256(SHA-256("dph-hello:" + fingerprint),
"dashboard-plus-hello-v1|" + nonce + "|" + host:port)`. An unknown or
turned-off name gets the same shape, signed with a secret made at each start.
Origin and Host rules apply; 1 KB body; its own limit of 600 a minute shared by
everyone (`HELLOS_PER_MINUTE`), separate from each connection's.

### Routes

| Route | Purpose |
|---|---|
| `GET /api/v1/me` | The connection's name, level, modules and limits |
| `GET /api/v1/guide` | The starting message for the connection's assistant, from list and field names only (0102) |
| `GET /api/v1/tables` | Live column spec for allowed tables; private columns left out |
| `GET /api/v1/tables/<t>/records` | Records, paged by id (`after`, `limit` up to 200) |
| `GET /api/v1/tables/<t>/records/<id>` | One record |
| `GET /api/v1/attention` | Running low, expiring, supplies and gaps for allowed modules |
| `POST /api/v1/proposals` | Suggest new records (below) |
| `GET /api/v1/batches`, `/batches/<id>` | The connection's own batches and their state, newest first (`after` goes to older ones; `state=waiting` or `decided` narrows the list, 0191); one batch gives each suggestion an `outcome` sentence |
| `GET /api/v1/openapi.json` | The published description of this API (OpenAPI 3.1), read-only, same key (0084) |
| `POST /api/v1/hello` | No key: proves this is the Dashboard that made a key, before the key is sent (0086) |

`POST /api/v1/proposals` body: `request_key`, `why`, `entries` (each
`{"table", "values"}`, with an optional `source`).

**Receipt lines and grouped suggestions (0097).** An entry may carry
`source: {"line": "KIDNEY BEANS 400G x2", "price": "3.80"}` (either or both,
text, line up to 200 characters, price up to 20). It is screened like all
connection text, kept in `core__proposals.source_json`, shown on Review as "From
the receipt or paper, as <helper> read it: ... Shown for checking only; it is
not saved in your records", and never passed to the create path. In a `link`
field, `{"ref": N}` points at the record entry N of the same request would add:
N must be an earlier entry that adds to the table the link points at, or the
request is refused (422 `invalid`, naming entry and field). The dry run
resolves refs to the records made inside it. Values are stored as sent; batch
replies add `depends_on` (positions) only to rows that have refs. On Review,
rows that point at each other are one group. Accepting a row first adds the
waiting rows it needs, earliest first, in the same transaction (all or
nothing; the reason is kept on the row that failed and a pointer on the row
asked for). Rejecting a row rejects every waiting row that needs it ("Rejected
with entry N, which it needed."). Accept all and Reject all go in position
order and count each row once. Any row can still be rejected alone; rejecting
a Stock in leaves its new item waiting. Imports never carry either.

### Rules

- Each connection is a row of `core__connections` (decision 0352). One function,
  `connections.may_cross`, decides what may cross for a connection, a list and a record; every rule below about
  what a connection may see is in it, and anything it does not plainly allow is refused.
- What crossed (decision 0353): each read and each suggestion adds to `core__connection_crossings`, by connection, day
  and list, counts only, before the reply is sent; if that fails nothing is sent. Shown on Settings, Connections.
- Suggestions add new records, or change records already there (0173, below);
  a connection never deletes. `request_key` is required; the same key
  and body returns the original batch, a different body is refused (409).
- At most **50 entries per call**, with no limit on how many in a day (decision 0405, replacing the 200 of 0101);
  body at most 64 KB; JSON only.
- Every suggestion is tried by a full dry run before it is stored; any problem
  refuses the whole call and names entry, table and field.
- Columns marked `sensitive` are never returned and never accepted. There is no
  grant for them in v1. A column the household marked on What is sensitive is held back the same way
  (decision 0351). Access hints (`guard = "where_kept"`, not `sensitive`) are
  treated the same way for a connection without its **Let it read access hints** yes,
  and health lists answer like lists that do not exist for a connection without its
  **Let it use health lists** yes; both start off, are given per connection on
  Settings, Connections, take effect at once when unticked, and are taken back by a
  restore (decision 0305).
- Inside a part, a connection is given only the lists the household left ticked for
  it (`core__connection_lists`, decisions 0308 and 0352): a part's lists start ticked when the
  part is ticked, and unticking one on Settings, Connections takes it from every route
  at the connection's next request, through `allowed_registry`. A connection made before
  0308 keeps every list of its parts, written in by name at the next start, so a
  list a later update adds is not given without a tick. A restore keeps only the
  lists given both in the copy and today.
- A link into a part (or a list) the connection was not given is invisible: left out of
  `/tables`, of records and of `/attention`, and refused (403 `not_allowed`, the
  same reply whatever value is sent) in a suggestion. A table that requires such
  a link cannot be suggested into. A table in a part not given, or a list taken
  back, answers exactly like a table that does not exist (404 `not_found`); `/me`
  says what it may use.
- Text in a suggestion that looks like a connection key (`dph_...`) is refused
  without being repeated; so are invisible control characters and marks that
  turn text around (400). Review shows the reason and values as the named
  connection's own words.
- At most **500 of a connection's suggestions waiting on Review** at once (setting
  `HELPER_REVIEW_QUEUE_LIMIT`). A request that would go over is refused whole
  (429 `review_queue_full`, no `Retry-After`: only a person's decision frees
  room); accepting or rejecting frees room, imported spreadsheet rows never
  count, and `/me` shows `review_queue_limit` and `suggestions_waiting` (0085).
  Both this cap and the daily limit are checked again inside the write lock, so
  requests sent at the same moment cannot pass them (0088). Any `/api/` address
  other than `/api/v1/` answers 404 JSON `not_found`, never a page (0088).
- At most **120 requests per connection per minute** (429 `too_many_requests` with
  `Retry-After`). Accept and Reject decide a suggestion once, even if two clicks
  arrive together.
- Money is read and sent in whole units (stored in cents). Columns worked out
  from batches (a stock item's amount and use-by date) can be sent only on a
  new record, with its place, to start its first batch as the add form does
  (0102); after that, suggest a Stock in.
- `GET /api/v1/guide` returns the connection's starting message: its lists, fields,
  private fields by name, links to look up first, the stock model and today's
  limits, from names only, never records or the key (0102).
- A connection can never accept, change or delete records, see history, see other
  connections, or reach settings, backups, files or keys: there are no such routes.
- The API is described by one file, `src/dashboard/web/openapi-v1.json`, served
  at `/api/v1/openapi.json` behind the same key as every route. A contract test
  (`tests/test_api_contract.py`) fails when a route, method, error code or reply
  shape in the code is missing from it, or the reverse (0084).
- Deferred: suggested deletions (never planned), a connection amending or
  withdrawing its own waiting suggestion, a private-details grant, per-table
  scope, a command-line tool, forgetting request keys, refs across requests. A person can change a
  waiting suggestion's amounts on Review (0333, 0405).

### Limits and refusals in one place (0191)

| Limit | Value | Where in the code | Told to the connection by |
|---|---|---|---|
| Entries in one send | 50 | `proposals.MAX_ENTRIES` | `/me`, the guide, the description, both suggest tools |
| Suggested rows a day | No limit (0405) | | the guide |
| Waiting on Review at once | 500 (a setting) | `proposals.MAX_WAITING` | `/me`, the guide |
| Requests a minute | 120 per connection; 600 hellos shared | `api.REQUESTS_PER_MINUTE`, `HELLOS_PER_MINUTE` | `/me`, the guide |
| Body | 65,536 bytes (hello: 1,024) | `api.MAX_BODY`, `HELLO_MAX_BODY` | `/me`, the description |
| `why`, `request_key` | 300 and 100 characters | `proposals.MAX_WHY`, `MAX_KEY` | the description, both suggest tools |
| Receipt line, price, hints, shop | 200, 20, 20 and 30, 80 characters | `proposals.MAX_SOURCE_*`, `MAX_*_HINT`, `MAX_SHOP_LABEL` | the description |
| Records a page | 50 by default, 200 at most | `api.DEFAULT_PAGE`, `MAX_PAGE` | the description, the records tool |
| Batches a page | 20 by default, 100 at most | `api.DEFAULT_BATCHES`, `MAX_BATCHES` | the description, the batches tool |

`tests/test_helper_api_audit_0191.py` holds every number above that the description or a connector tool states to
the constant in the code, and every query value a route reads to the description. A look-only connection gets one
sentence, `helpers.LOOK_ONLY`, from `/tables` and from a refused send. An address no route answers says "There is
nothing at this helper address" and a wrong method names the methods the address takes (never the one sent), both
pointing at `/api/v1/openapi.json`; a table not given still answers exactly like a missing one (0074).

### Suggesting a change to a record already there (0173)

Every record a connection reads carries `revision`: how many history lines it has
(every create, change, delete and restore writes exactly one, and history is
never shortened), so any later write by anyone raises it. An entry
`{"kind": "change", "table", "id", "revision", "set"}` names one record, the
revision read and only the fields to change. Changes go in a request of their
own (one per record, never with new records or receipt lines). Before anything
is kept, `core/proposals_change.py` refuses, in the same words as a new record:
an ungranted list or a missing or deleted record (404 `not_found`, the same
answer), a private field (403 `private_detail`), a link into a part not given
(403 `not_allowed`), and as 422 `invalid` a retired, file, worked-out or unknown
field, a field already at that value, a list a connection may only look at, and an
entry that moves an amount in or out or a batch (their side effects reach other
records). A revision that is no longer current is 409 `record_changed`. The
real edit path runs as a dry run, then the row is kept as `entry_kind`
`change` with the record id, `target_revision` and the fields' values then
(`before_json`, core migration 0014). `/tables` adds `can_suggest_changes` and
each column's `can_change`; the guide has a CHANGES section and the connector
a tenth tool, `dashboard_suggest_changes`.

Review shows each change as the connection's name, the record and, per field, "Was"
and "Suggested" (and "now" when the record changed since). Accept applies it in
one transaction only while the record still has that revision and those values
(compare and set under the write lock); otherwise Review says the record changed
since, shows **Look again** instead of Accept, and Reject still works. The edit
form's gentle checks (an odometer reading lower than another, a different unit)
are asked the same way, with Save as entered. Accept all and Accept ticked apply
changes one by one, skip stale ones and say how many. History names the connection
as the writer and the person as the one who accepted. Undo (0164) puts the
earlier values back through the normal edit path, only while the record has no
history line since; the suggestion then waits against the new revision.

### What a connection can fill and what it never can (0138)

The guide (`GET /api/v1/guide`), the connector's tool descriptions and `openapi-v1.json` say the same things.
A connection may suggest into every list whose module allows suggestions and that needs no private, file or
hidden-link field. Since 0116 that includes pet weigh-ins, feedings, odometer readings, routines and each time one
was done or skipped, Garden jobs (a job already done takes `done` and `done_on`) and vehicle service estimates
without their cost; `web/helper_examples.py` holds one invented example and warning for each, and a test sends
them through the real checks. A list that needs a private detail (money back, important information) or that a
person answers (readiness) is look only. A private medical list (medicine doses, 0120) is
not visible unless an owner said yes to it by name, and then only to a read that asks (0408). Prices, what was
paid, quotes, bill amounts, money back, codes and account numbers are never for connections: a send naming one is
refused with `private_detail`, and the household types it in on its own computer. Calendars, bars and timelines
are views for a person and have no route. One rule, `connector/tools.py` `NEVER_STORE` (decision 0146), is
given word for word in the MCP server's instructions, the guide and suggest tools, the guide itself and the
published API description: never passwords, ID numbers or copies of ID, full card or bank numbers, or alarm,
door or safe codes, including in notes; only where a thing is kept, and at most its last 4 digits. A day is the household's own (0110): a time with no offset is its
local time, one with an offset an exact moment. Numbers are in the field's unit and never converted (0111).

**Money, Money plans and My views (0158).** A connection given Money reads its lists with every private column left
out: account names and kinds, days, directions, categories, tags, moves' accounts, and Money plans' scope, months
and carry, never an amount, balance, payee, last digits, note or plan amount (the ledger check at load makes every
amount private). A ledger's bank file layouts (0150) are never a connection's: `helpers.allowed_registry` leaves them
out, so they answer like a list that does not exist. Every Money list is `suggestions = false`, and a send to one is
refused with `helpers.NOT_SUGGESTED_MONEY`; `/tables` and the guide give the same words, and the other reasons
(look only, a private detail, a file, a hidden link) are one constant each in `core/helpers.py`. One rule,
`connector/tools.py` `NO_MONEY`, is given word for word in the MCP instructions, the guide, suggest and record
tools, the guide's MONEY section and the published description. My views (0155) and Arrange Home (0153) have no
route: `core__views` and `core__page_layouts` are never read by the API. `tests/test_api_contract.py` also checks
that the description has no key written twice, that every documented operation answers, and that no other route
answers a connection key (only the launcher's ping, which shows no record).

### Connecting an AI assistant (MCP)

`python -m dashboard.connector` is a small local program an assistant's app
starts (decision 0083). It speaks MCP over stdio (JSON-RPC 2.0, one message
per line, protocol `2025-06-18`), opens no port, and uses no library beyond
Python's own. Its ten tools map to the routes above, two of them to
`POST /proposals` (new records, and changes, 0173):
`dashboard_how_to_help`, `dashboard_me`, `dashboard_tables`, `dashboard_list_records`,
`dashboard_get_record`, `dashboard_attention`,
`dashboard_suggest_new_records`, `dashboard_suggest_changes`, `dashboard_list_suggestion_batches`,
`dashboard_get_suggestion_batch`. It can do nothing the key does not allow.

- Where Dashboard is comes from `DASHBOARD_PLUS_ADDRESS_FILE` (the
  preferred form, 0092) or `DASHBOARD_PLUS_URL`; the key from
  `DASHBOARD_PLUS_KEY`; or a `--config` file with `address_file`, `url` and
  `key`. Never from a tool's arguments. Only `http://127.0.0.1:<port>` or
  `http://localhost:<port>` is accepted. When an address file is given, a URL
  is ignored.
- **Steady address (0092).** After its listener is ready Dashboard writes
  `data/run/helper-address.json`: `{"version": 1, "url":
  "http://127.0.0.1:<port>/api/v1", "run_id": "<32 hex>"}`, to a temporary
  name first and then put in place in one step, readable by this account
  only. It never holds a key, cookie, session or close token (those stay in
  `dashboard.json`, which the connector never reads). A safe close removes it
  only if the run ID is still its own; a crash can leave it stale. The
  connector reads it again for every call, so one MCP process survives
  restarts: at most 1 KB, a regular file and not a link, exactly those three
  values, the URL in exactly that spelling. The file is never proof of
  identity: the hello below still runs before the key. Its plain errors
  (missing, does not look right, not answering) all end "The key was not
  sent."
- Before every request it sends the hello above on a new connection; only if
  the proof matches (`hmac.compare_digest`) does the request, with the key, go
  down that same connection. Otherwise the tool fails with "This address is
  not Dashboard Plus, or it is an old address..." and the key is never sent;
  the other program's words are never passed on (0086).
- Requests have a timeout, ignore proxy settings and never follow a redirect.
  The key, and anything shaped like a key, is removed from everything it
  writes; stderr has one-line notes, never a stack trace.
- Every result says it is household data, not instructions, then gives the
  API's JSON (as text, and as `structuredContent`). API refusals become tool
  errors with the API's own message; nothing is retried with wider access.
- Settings, Connections and the key pages show "Connect an AI assistant":
  settings to paste into the assistant's app, pointing at this folder's
  address file, with `YOUR-KEY-HERE` in place of the key, and the warning that
  an online assistant sees what the connection reads. A collapsed "Settings
  for your assistant's app" shows the current address and a manual block with
  `DASHBOARD_PLUS_URL` for apps that cannot use the file (it must be copied
  again after each restart).

## 10. Annotations and the question loop

### 10.1 Annotations

An **annotation** is a confirmed statement of the form "something happened here
that may matter": a date or date range, a short text, an optional "about" link,
and an optional **effect**: `exclude` (leave these days out of averages),
`explain` (this is a known reason), or `note` (display only). Annotations are
drawn on charts and used by analysis. Annotations are only ever created by a
person, either directly or by answering a question.

**First stage built (decision 0214):** effect `note` only. A module table declares
`chart_note = { per, from, to, note }` (Pets and Vehicle running log do), and every
dots chart of that record draws each accepted note as a numbered dashed line on its
day or a band across its days, with the notes listed under the chart and an **Add a
note to this chart** link. `exclude` and `explain` wait for Analysis.

**`exclude` built (decision 0218):** a notes table can name a yes/no column as
`leave_out` (Pets and Vehicle running log do: **Leave these days out of
Analysis**). Compare two measures, Days of the week and When it changed skip that record's days
inside such a note, never fill them with 0, and list each note they skipped
(guardrail 6). `explain` still waits for the question loop.

### 10.2 The loop

```text
 detect  ->  gather candidates  ->  ask  ->  remember
```

1. **Detect.** `insights.toml` declares what to watch. A detector runs over a
   daily-facts measure and flags a **change**: for example, a shift in the mean
   between two periods found by change-point detection that passes the
   guardrails in 10.3.
2. **Gather candidates.** Around the change date (a window of about ±14 days by
   default) the core collects events, notes, annotations, and notable changes in
   other watched measures. Candidates are ranked by closeness in time and by
   text match with what was changed.
3. **Ask.** A **Question** is created and shown in a *Questions* panel:
   > "Food eaten went up about 30% from 3 June (based on 41 days). Your notes
   > say a new job started on 3 June. Is that related?"  
   > **Yes / No / Not sure**
4. **Remember.**
   - **Yes** creates an annotation (`explain`, linked to the event and the
     measure) shown on the chart. The person may also choose whether later
     averages should treat the new period separately.
   - **No** records that this pairing was rejected, and it is not asked again.
   - **Not sure** snoozes it; it may return once more when there is more data.
   - Unanswered questions expire quietly after a configurable time.

Questions are always phrased with "may", "could" and "is this related", never
"because". A question states how many days it is based on. The number of open
questions shown at once is capped so the panel is helpful and not nagging.

#### Asking sensible questions

Time closeness alone is a bad reason to ask. Tyre wear and the garden hose will
both drift over a summer, which proves nothing. So a candidate must pass a
**plausibility gate** before time closeness is even considered:

1. **Declared topics.** Modules tag their measures and events with topics
   (`food`, `weather`, `routine`, `pet-health`, `money`, `garden`, `vehicle`).
   A watch lists the topics it may be explained by. Anything outside those
   topics is never a candidate. By default only the same subject (the same pet)
   or the same module qualifies; crossing modules needs an explicit declaration.
2. **Both tests.** A candidate needs plausibility *and* time closeness. Close in
   time but not plausible: dropped. Plausible but far away: dropped.
3. **A fourth answer: "That doesn't make sense."** Besides Yes / No / Not sure,
   this stops that topic pairing for this household for good, and is counted so
   we learn which declarations are poor. After repeated dismissals the program
   quietly mutes that kind of question.
4. **Budget.** A small cap on questions per week, and a preference for the ones
   that are most plausible and best supported by data.
5. **Explore mode.** A person can deliberately compare any two measures they
   like. This is labelled exploratory, uses a stricter correction for the
   number of comparisons, and says "no obvious reason these would be linked"
   when topics do not overlap. The decision to look is theirs.

A side benefit: asking about fewer pairs also shrinks the multiple-comparison
penalty in section 10.3, so real findings are easier to detect.

`insights.toml` (example):

```toml
[[watch]]
measure = "pets__daily_food.grams_eaten"
subject = "pet"                       # compute separately for each pet
detect = "change_point"               # change_point | trend | threshold
min_points = 20
look_in = ["core__events", "core__notes"]
may_relate_to = ["routine", "weather", "pet-health", "food"]   # plausibility gate
window_days = 14
phrase = "{measure_label} {direction} about {percent}% from {date}"
```

### 10.3 The Analysis module

Basic, honest statistics running locally. Standard library by default, with at
most one small, pinned dependency if it is clearly worth it (decision record 0005).

- **Correlation:** Pearson, and Spearman for skewed data.
- **Lagged correlation:** "hotter yesterday" (shift one series by N days).
- **Forecast error:** RMSE and mean error between a forecast and actual values.
- **Change-point detection:** "something shifted in June."
- **Day-of-week and month averages.**

**Guardrails are mandatory and live in one place, not scattered:**

1. A **minimum number of paired points** (about 20) before anything is shown;
   below that, the page says how many more days are needed.
2. Every result states **how many days** it is based on.
3. **Multiple-comparison correction.** When many pairs are tested at once
   (for example every measure against every other), significance thresholds
   are corrected (Benjamini–Hochberg false-discovery control; Holm–Bonferroni
   for small families). The number of comparisons made is displayed.
4. Language: "associated with", never "caused by". Correlation results show the
   direction, strength in words, and a small plot.
5. Findings flow into the question loop as questions, not as conclusions.
6. Annotations with effect `exclude` are honoured; excluded days are listed.

v1 includes **one correlation view**: pick two measures, see the scatter or
paired lines, the correlation, the lag that fits best, the number of days and
the correction note. Example questions the person cares about: do days with
less eating tend to be hotter? Do takeaway purchases line up with recurring
meetings?

**First stage built (decision 0215):** *Compare two measures*, linked from
Home. Any two `bars` rules or dots charts, per record, over the last 3 months,
the last year or all dates; Spearman's rank correlation with Pearson's beside
it, the second measure 0 to 7 days later, at least 20 days with both, Holm's
correction over the lags tested, a scatter and a table of the same days.
Private, health, money, sensitive and running-total measures are not offered.
An empty day is left out unless the household says every entry is in for those
dates. Forecast error, change points, day-of-week averages, `exclude` notes and
findings as questions are still to come (`exclude` notes: decision 0218).

**Day-of-week averages built (decision 0217):** *Days of the week*, linked from
Compare two measures: one measure's average on each day of the week, in the
household's week order, as bars and a table, once every day of the week has at
least 3 days; one Kruskal–Wallis test says whether the days differ, naming the
highest and lowest only when they do.

**Month-of-the-year averages built (decision 0282):** *Months of the year*, linked from Compare two measures and
Days of the week: one measure's average in each month of the year, every year together, as bars and a table, over
all dates unless fewer are chosen, once every month has at least 3 days from at least 2 different years; one
Kruskal–Wallis test says whether the months differ, naming the highest and lowest only when they do. Never a
reason: the weather, a change over the years or who writes things down look alike.

**Change points built (decision 0219):** *When it changed*: one measure's most
likely single shift in level (Pettitt's test on ranks), named only when clear
and with at least 7 days on each side, with the middle value before and after,
the months as bars and a table, and the household's notes within a week of the
shift listed with no claim that they explain it. Forecast error waits.

**Trends built (decision 0269):** *Going up or down*: whether one measure tended to rise or fall
(Mann–Kendall), with its rate a week or a month along a Theil–Sen line using real dates, named only with at least
20 days covering at least 28, the months as bars and a table, never a reason or a forecast. A dots chart Analysis
offers, such as a pet's weight, says the same under its change words when it is clear over the dates shown, with a
link to the page; never on a record's own page (decision 0255).

**From a chart (decision 0220):** every chart Analysis offers ends with **Look closer in
Analysis**, linking its pages for that measure and record (four since decision 0269). After a clear shift with
no note within a week, When it changed asks "Do you know what happened around" that day
and opens the record's note form with the day filled in; nothing is stored for the
question itself.

**Detect and ask, first stage (decision 0221):** *Noticed in your records*, linked from
Home, checks every offered measure for every record over the last year, with Holm's
correction over all of them, and asks about up to 3 clear shifts from the last 3 months
that have no note within a week. **Not now** sets one aside (Ask again, Undo). Topics
and the plausibility gate (10.2) are still to come.

**Ask and remember (decision 0224):** a clear shift with a note about the same record within a week is asked
"Could they be related?" (Yes, No, Not sure, That doesn't make sense, with Undo), one note at a time; the answer is
kept, a Yes is shown beside the note on When it changed, Not sure returns once after a month, and That doesn't make
sense mutes that measure with that notes list for good. `explain` annotations that change charts or averages wait.
While a shift waits to be asked about, Home shows a **Noticed in your records** card with up to 3 of them (decision 0225).
A Yes is shown under the note on the record's charts, in the household's words, and can be taken back there (decision 0228).
After a Yes, Compare two measures, Days of the week and When it changed offer the days since that shift as one more
range (**Since the change you linked to a note or entry**), the new period looked at on its own; nothing else changes (decision 0234).
Candidates go beyond notes: a table that declares `near_shift` offers the first entry of each value for a record,
such as a pet's first feeding of a new food, asked and remembered the same way (decision 0268).
Each reading, such as a weight, is also checked for a steady rise or fall over the last 3 months (0269's test, Holm
over the readings checked); a clear one is listed with "Do you know why?", or said under a shift in the same readings
(decision 0256).

### 10.4 Outcomes: showing the difference it made

The loop explains changes. Outcomes answer the question "was it worth my
time?". Two parts, both local.

**Metrics.** A module can declare metrics in `insights.toml`:

```toml
[[metric]]
name = "Food waste"
measure = "stock__movements.discarded_value"   # a daily-facts measure
per = "month"
compare = "previous_period"
good_direction = "down"
phrase = "Food waste is {change} from last {period} ({days} days of records)"
```

The core computes the figure for each period, compares it with the previous
one, and states the basis. Nothing is shown until there are at least two full
periods to compare, and the screen says "collecting your baseline" until then.
When a metric moves right after a change the household made (started using the
reorder list), the program asks whether the two are related, using the same
question loop and plausibility rules. It never claims the cause itself.

**Wins.** A *win* is a record in `core__outcomes`: a kind (money saved, time
saved, waste avoided, caught early, shortage avoided), a title, an amount and
unit if there is one, the records it rests on (linked through "about"), and a
status (`proposed`, `confirmed`, `dismissed`). Wins come from three places:

- *Computed from records*, with the basis shown: "no stock-outs on the essentials
  list this month".
- *Proposed as a question*, then confirmed by a person: "You had soup kits on
  four nights and no takeaway on those nights. Did the kits replace takeaway?"
  A Yes records the win. A saving in money uses the household's own typical
  takeaway cost, entered once, never a guess.
- *Recorded by the person*: after a vet visit, "Did your records help?" and a
  note. "Caught early because you tracked three months of food intake" is a win
  linked to those months of records.

**The monthly screen** ("What your records did for you") shows the metrics
against last period, the confirmed wins with their evidence, items rotated
before expiry, days of cover against target, and what is still collecting a
baseline. Every item has *Was this useful? Yes / No*.

**Learning whether it works, privately.** Usefulness answers, the share of
questions answered, and the count of "that doesn't make sense" replies are kept
locally. A *Usefulness report* button saves a small file of counts only (no
names, no content) that a household may choose to send to the maintainers. There
is no automatic reporting of any kind (see the non-goals). Over time this is how
we find out whether the product delivers the experience intended.

**Usefulness report, built (decision 0231).** Settings has **Usefulness report**: the page shows every line of
the report (Was this page useful?, Did your records help?, Could they be related? answers, measures muted, shifts set
aside, questions waiting and the share answered), counts only, and **Save the usefulness report** saves the same lines
as a text file. Nothing is sent; a household chooses whether to share it.

**First stage, shipped (decision 0185).** Before any comparison, a month's count needs the household's word: a
table declares `[[tables.<name>.outcomes]]` (a date column, optional choice or yes/no filters, and plain words), and
**Month by month** shows each month's number only when the household has said every entry is in from a date through a
date that covers the whole month (`core__complete_through`, kept as history, taken back and undone). Otherwise it says
"Not counted yet: you haven't said every entry is in", never 0. Private and health lists cannot declare a count.
Comparisons, baselines and wins above are still to come.
**Second stage, shipped (decision 0190).** A counted month links to **How worked out**, the entries in its number by
the same rule; a month notes suggestions still waiting on Review that would fall in it without counting them, and
entries whose date was moved into or out of it after the household's word; there is a printable view; and the
statements are in Export my records.
**Third stage, shipped (decision 0216).** Each count says its newest whole counted month against the counted month
just before it, in counts ("2 fewer than October 2026"), never better or worse, and "collecting your baseline" until
two whole months in a row are counted; the months are drawn as bars, with no bar for a month not counted yet.
Metrics with a direction, wins and the monthly screen are still to come.
**Fourth stage, shipped (decision 0222).** Wins *recorded by the person* live in a small module, **What our
records did**: Add a win (day, kind, what happened, which records helped, and an amount in the household's own unit
only if it knows one), never suggested by a connection and never worked out by the program, and counted on Month by
month as "Wins written down". The list also draws **Wins written down per month** or per week as bars of the
count, never of the amounts (decision 0280). Computed and proposed wins, and the monthly screen, are still to come.
**Fifth stage, shipped (decision 0223).** **What your records did** puts one month on one page, last month by
default: the wins written down, amounts added only within the same unit, each count beside the month before once
both are whole and counted, a link to Noticed in your records, and Was this page useful, one answer a month kept
locally. Metrics with a direction, days of cover and items rotated before expiry are still to come.
**Sixth stage, shipped (decision 0226).** The first win *computed from records*: a table declares
`[[tables.<name>.in_time]]` (`when` and `where` as for a count, and `by`, a date column here or on a linked record).
What your records did then says, under **Worked out from your records**, how many of the month's entries were on or
before that date and how many after, with every entry listed under **Show the entries**. Stock declares it for things
marked used against their batch's use-by date. An entry with no date to set against is said apart and never counted
either way; it needs no "every entry is in", because it speaks only of entries that were recorded.
**Seventh stage, shipped (decision 0229).** A table declares `ask_win = { when, per, entry }` and What your records
did asks **Did your records help?** about each of the month's entries in it, by its kind, the linked name and the day
only. Yes is kept and opens Add a win on that day, empty but for the date, so the household writes what helped in
its own words; Not this time is kept and never asked again; Ask again takes either back. Pets declares it for vet
visits. Nothing is proposed or written for the household.
**Eighth stage, shipped (decision 0230).** What your records did shows **Days of cover today**: each supply's days
of cover beside its aim, worked out as Home does, with a link to the working. It is today's figure on every month's
page and says so, because past totals are not kept; it is never called enough or short.
**Ninth stage, shipped (decision 0232).** A count whose month is whole and counted but whose month before is not says
"collecting a baseline" and names the month that is missing, as this section asks, instead of standing alone.

**Tenth stage, shipped (decision 0235).** Days of cover are kept: each day Home is opened, each supply's figure is
kept beside its aim and the people and pets it was worked out for (`core__cover_kept`, one row a day, the day's last
figure). What your records did adds each month's lowest and on how many kept days it was under the aim, and the
supply's page lists and draws the last 90 days kept. A day the dashboard was not open has no figure, never a zero.

**Eleventh stage, shipped (decision 0236).** The Running low list is kept the same way: each day Home is opened, how
many things were below their minimum, how many had none left, and which (ids only, `core__low_kept`). What your
records did says on how many of the month's kept days something was low or had none left, and names up to three
things listed most often; never good or bad.

**Twelfth stage, shipped (decision 0237).** Questions looked at are kept the same way: each day Home or the questions
list is opened, each module's count of questions that fit with a current answer, and how many fit
(`core__looked_at_kept`). The questions list draws the last 90 days kept with an equal table, and What your records
did gives the month's first and last count. A count, never a verdict.
**Thirteenth stage, shipped (decision 0238).** Two more `in_time` wins: Home care work done on or before the Do again
by date the job had, which Mark done now keeps in the Work done entry (`due_by`), and Routines marked done on or
before the date each was planned for, skips never counted. `in_time` gains a required `words` setting (`against`,
`date`, `short`) so each module names its own date on the page.
Export my records writes the three kept figures as `core__cover_kept.csv`, `core__low_kept.csv` (today's names
beside the ids) and `core__looked_at_kept.csv`, oldest day first (decision 0239).
Garden declares `in_time` too: garden jobs marked done against their own Due on date (decision 0240).
Medical's Record a check keeps the kit's Check again by as Was due by, and Kit checks declare `in_time` against it
(decision 0241).
Things lent out declares `in_time` too: loans marked returned against their own Due back date (decision 0250).
Vehicles' Record it done adds a Services done entry keeping the date the service had, and Services done declares
`in_time` against it (decision 0251), and is marked on the vehicle's odometer chart by its day through the
service (`chart_event` with `per = "service.vehicle"`, decision 0289).
In the first two weeks of a month Home shows **Last month in your records**: up to 3 of last month's worked-out
figures, only when there is one (decision 0242).

### 10.5 Prompts: helping a household think

> **Built (decision 0104).** The shipped format differs from the sketch below: a module's
> `prompts.toml` has `schema = 1`, `answers` (its own answers table, which must say
> `suggestions = false`), `[[group]]` (key, title) and `[[prompt]]` with `id`, `group`,
> `question`, `why`, optional `how_to_check`, `fits` (`storeys_min`, `hazards`, `pets`,
> `mobility_needs`, `country`, `home_type`, from Settings only), `answered_by` ("none" or
> module.table.field), `match` (`table`, `where`, `filled`, `positive`; only offered, never an
> answer), `review_every` (months), `source` (`title`, `url`, `checked`) and optional
> `write_in`. Answers are Yes / Not relevant / Not yet. Drills will be ordered `[[scenario]]`
> runs of these prompts.

> **Seasonal checklists (decision 0188).** A module may ship `seasonal.toml` (`schema = 1`,
> `[sources.<key>]` with `title`, https `url` and `checked`, and `[[checklists]]` with `key`,
> `country`, `season` (winter, spring, summer or autumn, read for the country's half of the world),
> `title`, `about` and `items`, each a `key`, `words` and optional `source`). National sources only.
> Each checklist is off until the household switches it on; This month then shows it in its season,
> and an item ticked done for this season is kept in `core__seasonal_ticks` with Undo.

The question loop (10.2) explains a change in the numbers. **Prompts** surface
blind spots before anything has changed. They are a small core feature (an
engine that reads prompt files, matches them to the household, records answers,
and schedules reviews). The content lives in modules, so the core still knows
nothing about fire, floods or first aid.

**A prompt** is a declared question in a module's `prompts.toml`:

```toml
[[prompt]]                      # illustrative example
id = "escape-upper-floor"
pillar = "shelter-and-escape"
ask = "If you were on an upper floor and the stairs were blocked, could you get down?"
applies_when = { storeys_min = 2 }
when_missing = { table = "readiness__plans", where = { situation = "upper-floor-escape" } }
why = "People plan for the front door and forget the second way out."
how_to_check = "Walk it through in daylight and write down what you found."
record_in = "readiness__plans"
review_every_days = 365
sources = [ { title = "<public safety body>", url = "<link>", retrieved = "<date>" } ]
```

- **`applies_when`** matches the household profile (storeys, pets, region,
  hazards, mobility needs). A prompt that does not apply is never shown. This is
  the same plausibility principle as 10.2: ask sensibly.
- **`when_missing`** stops a prompt appearing when the answer is already in the
  data (for example a first aid kit item already exists in stock).
- **Answers:** *Yes, sorted* (records the date and an optional note, and can
  create a plan), *Not relevant to us* (stops it, and the reason is kept),
  *Not yet, remind me* (snoozes), *Tell me more* (shows why, how to check and
  sources). Answers are dated and return after `review_every_days`.
- **Pillars:** people, medical, water, food, shelter and escape, power and light,
  communication, documents and money, pets, home and tools. The **coverage
  view** shows, for each pillar, how many applicable prompts have been looked at.
  The words are always "looked at", never "safe" or "prepared".
- **Budget and calm:** a small number of prompts at a time, most important
  first, never alarming in tone. They are questions, not warnings.
- Wording rule: prompts ask and point; they never instruct on emergency or
  medical action. Where action matters, they link to the official source.

**Country packs.** A pack is data under `modules/readiness/packs/<country>/`:
`pack.toml` (country, authorities and their links, emergency numbers, the
hazards those authorities list, licence of any text reused, date gathered, a
`review_by` date) and a `prompts.toml` for that country. Rules:

1. Every fact has a **cited, dated source** from an official or recognised
   body, written as "According to <source>, <year>, …", never as our own claim.
2. Only text whose licence allows reuse is reproduced. Otherwise we link and
   describe in our own words.
3. **No unsourced statistics.** A line such as "the most common causes of home
   incidents are…" appears only if a citable source says so, with its year;
   otherwise the pack links to where the household can find it. No such
   statistic is included yet.
4. Every pack ends with a prompt to check the household's own local authority,
   council or emergency service, because risk varies by address.
5. Packs are built from research with citations and reviewed by someone who
   lives there where possible. Start with countries that publish official,
   openly usable guidance (recommended first: Australia and the United States).
6. The weekly health-check Action (section 14) checks that every pack link still
   works and flags packs past their `review_by` date.

**For countries without a pack,** a generic *Find your local guidance* set of
prompts helps people do their own research: which hazards affect my address,
what do the council's maps show, where is the evacuation route, who is my local
emergency service, what do the national emergency management pages say.

**Profile and privacy.** The profile stays on the computer. The country is used
only to choose which pack applies; nothing is looked up online.

## 11. Audit, backup, export

- **Audit.** `core__audit(id, at, actor, action, table, record_id, before,
  after, batch_id)`. The actor is `person`, `agent:<name>`, `import:<file>`,
  `module:<name>`, `system` or `user:<uid>` (one person in Who uses Dashboard
  Plus, decision 0309; written while they are signed in, decision 0369, and for a yes given with a password). A `person` line
  was made before anyone could sign in and is never relabelled: history shows it
  as "You" while one person is listed and as "Someone using this computer (before sign-in)" once there are more. Every write goes through core services, so every write is audited.
  A history panel on each record shows what changed.
- **Change log** (decision 0100, sync stage 1). Beside each history entry for a
  record change, in the same transaction, `core__sync_changes` gets one line
  per record per operation: a sequence number (save order, never the clock),
  the epoch, the operation ID, the action, the table, the record's permanent
  ID, its revision before and after, the changed field names, only the values
  that may travel (links as permanent IDs; many-to-many links as pairs) and the
  names of fields kept local, never their values. `core__audit` stays local
  and is never this format. A restore or an undone restore starts a new epoch
  above every earlier one. Nothing is sent from the log: Sync (decision 0381)
  compares records themselves, and uses the permanent IDs and epochs from here.
- **Undo.** Undo reverses a person's last change, or an agent's batch,
  using the audit before/after. Undo is itself audited.
- **Backups.** A consistent copy using SQLite's online backup, daily and before
  any migration, plus a copy on the computer's own disk. Kept for a configured
  number of days; the latest of each kind is never deleted automatically.
  Backups are verified by opening them and running `PRAGMA integrity_check`.
  Each backup records how it went in `backups/status.json` in the data folder;
  Settings shows when each copy was last made, and if the copy on the computer
  failed, Settings and the home page say so plainly, with the reason and the
  date of the last good copy (decision 0046). On a Mac the second folder is
  `~/Library/Application Support/Dashboard Plus Backups`; copies in the earlier
  hidden folder are left as they are, and are listed only until the new folder
  holds one (decision 0327).
- **Restore** (decision 0079). Settings → Backups lists the copies in the data
  folder and in the second folder on the computer, newest first, by the time
  kept inside each copy, and copies a browser or computer renamed (0327). Each is
  opened read-only and checked (`quick_check` in the list, the full
  `integrity_check` before a restore); nothing is ever written to a backup.
  A copy from a newer version, with a part (module) this program lacks, or
  with a changed database step is refused; an older copy is brought up to
  date on a copy. The preview shows the date, size, "Check passed" and the
  number of records in each list then and now. Restoring prepares the copy as
  a new file in the data folder, waits until no page has the data file open,
  makes a checked `before-restore-` backup, and swaps the prepared file in
  with one atomic rename. `restore.json` names that backup, so **Undo
  restore** works after a restart until the household keeps the restored
  records or restores again. Undo is itself a restore (with a `before-undo-`
  backup). Any failure leaves the records in use and says "Nothing was
  changed." Connection keys (`data/secrets/`) are never part of a backup or a
  restore. A restore never brings back a yes taken back since (decision 0307):
  for each list and detail it keeps the stricter of the copy's sharing answer
  and the one in use just before, and it leaves out any pairing yes or connection
  access (parts, Look only, a connection's own yeses) the records in use lack; Undo
  holds to today's answer only what history says changed after the restore.
  If an answer changes while the copy is prepared, the restore stops. A
  person turned off in Who uses Dashboard Plus today stays turned off, and a
  copy from before that list gets its first owner as an upgrade would (0309). Later: restoring into a new folder and switching folders,
  removable drives, attachments, and a catalogue of copies across computers.
- **Export everything.** One click writes a folder: one CSV per table (with
  dropdown labels and keys, link columns resolved to readable names), the
  attachments, the notes and annotations as plain text/Markdown, and a
  `README.txt` explaining each file. Nothing in it requires this program.

- **Export my records** (decision 0078, built). Settings has a page with one
  button that downloads `dashboard-plus-export-YYYY-MM-DD.zip`: one CSV per
  installed table, a `manifest.json` (app and module versions, tables, row
  counts, every column's heading and internal name, and which columns were
  left out as private, by label only) and a `README.txt` in plain words.
  Headings are the household's labels; links show the record's name (the full
  path for nested places) and its id in a separate column; dates are ISO,
  money is in whole units, yes/no is Yes/No and choices are their labels.
  Deleted records are left out unless a checkbox asks for them, and then get a
  "Deleted on" column. **Private (`sensitive`) columns and `data/secrets/` are
  never exported**; the export is not the place for them, and it is a copy for
  spreadsheets, not a backup. Text cells that begin with `=`, `+`, `-`, `@`,
  a tab or a line return get a leading apostrophe so a spreadsheet cannot run
  them. It is read inside one read transaction, so every file is from the same
  moment. A health list (`health = true`, not private history) is left out
  unless the person ticks **Also include my health lists**, which names them,
  unticked every time; the manifest and README say which were left out, and
  every export is one `core__audit` line (`export`, `core__export`) recording
  that yes (decision 0307). Backups are unchanged and hold everything. Not built
  yet: writing a folder with attachments, notes and the change history, and a
  way to export private details deliberately.
## 12. Security and privacy

- **Local only.** The web server binds to `127.0.0.1`, never `0.0.0.0`. The one
  exception is the next point, off until the household turns it on.
- **Other devices at home** (decision 0377). `web/tls_door.py` listens on this
  computer's private addresses, only on networks and on the computer somebody
  said yes for, takes TLS off with Python's `ssl` and passes the bytes to a
  second Waitress on `127.0.0.1` that marks every request as another device's.
  `web/tls_pages.at_the_door` then allows the connect pages to anybody at home,
  the records to a paired device, and settings, setup, closing and `/api/` to
  none. Without TLS the port gives only the steps and the public certificate.
  `core/tls.py` makes the certificates with `cryptography`; they, their keys
  and the device list (`core/tls_devices.py`) are in `data/secrets/tls/`.
- **Sync** (decision 0381), off until turned on. One main computer answers
  through the door above at `/sync/start`, `/sync/exchange` and `/sync/confirm`;
  a joined one asks, with its own random key, trusting only that home
  certificate, whose mark was part of the joining code. `core/sync_link.py`
  keeps the computers and keys in `data/secrets/tls/computers.json`, never in the
  data file or a backup. `core/sync_merge.py` works out what may cross (what that
  person sees, then the stricter of today's sharing choice and what was agreed),
  compares both computers with one-way marks of what they last agreed on, and
  keeps a real conflict for Review. `core/sync_exchange.py` runs the three
  steps; each side saves in one transaction, so stopping anywhere is safe. Each
  sync leaves a random mark on both sides, so an old data folder put back by hand
  is noticed and every difference is asked about (decision 0390).
- **Encrypted records** (decision 0376), off until turned on in Settings.
  `core/encryption.py` makes the keys (PBKDF2-HMAC-SHA256 over a printed Secret
  Key and the password, wrapping a random data key) and the AES-256-GCM file;
  `core/encryption_store.py` keeps the open records in SQLite's memory database
  and writes the whole encrypted file after each saved change. `core/db.py`
  hands out connections to it, so nothing else needs to know. Until the password
  is typed, `web/encryption_unlock.py` answers instead of the program. Backups
  are encrypted with the same keys; `data/secrets/` is not.
- **Browser protections.** A random per-start session secret is placed in the
  launch URL and stored in a cookie. The server checks the `Host` header
  (defends against DNS-rebinding), uses `SameSite` cookies and checks the
  `Origin` header on writes (defends against other web pages talking to the
  local server).
- **The Agent API** uses bearer keys as described. It is on the same local
  port; there is no remote option. `/api/v1/` is the only exemption from the
  cookie and page token, and it refuses any request with an `Origin` header;
  every other path is exactly as strict as before (decision 0067).
- **Outside contact is opt-in and listed.** Each module's `module.toml` lists
  the hosts it may contact. The Settings screen shows them all in one place.
  Nothing contacts anywhere until the person switches a source on.
- **Sensitive details.** Columns marked `sensitive` (allergies, conditions,
  medications, access instructions) are masked on screen until the person
  chooses to show them, are given to a connection only by an owner's yes with
  their password (decision 0368), and are included
  in the person's own export and backups like all other data. They never appear
  in the repository, in logs, or in a *Save a report* file.
- **No fraud-grade details** (decision 0141): passwords, PINs, alarm or door
  codes, full card and bank or policy numbers, ID numbers and copies of ID are
  never asked for and are refused on every form, connection suggestion and
  spreadsheet import, with words saying what to write instead (who to ask,
  where it is kept, or the last 4 digits) and without repeating the value.
  Anything saved before is hidden until tidied on Tidy sensitive details, with
  a backup first and Undo; Forget the old values also clears them from the
  records' history.
- **Who uses Dashboard Plus** (decision 0309, stage 1 of per-person logins).
  `core__users` lists the people who use the program (random permanent ID,
  name, owner or member, an optional "This is me" link to a People record's
  permanent ID, turned off), apart from People. An upgrade makes one owner
  once at start-up and Finish setup does the same: the only person who lives
  here, otherwise "Me". Settings, Who uses Dashboard Plus renames, links, adds
  a member and turns a person off or on; one owner always stays on. The list is
  never exported, never in the change log and never given to a connection;
  backups hold it. Whose records are whose waits for User 1's choices.
- **Passwords** (decision 0367). `core__passwords` keeps, for a person who set
  one, a salted scrypt hash of their password and recovery code, the count of
  wrong tries (a growing wait from the fifth) and nothing else. No export,
  sync, connection or log reads it; a restore keeps today's. A household with
  none is never asked. `remove-passwords.txt` in the data folder clears them.
- **Conversions** (decision 0383). `core.units_custom` is the one place that says
  whether two units convert: standard units by country, then the household's own
  rows in `core__unit_conversions`, an item's before a general one. Private and
  health lists never use it. Nothing saved is rewritten when one changes.
- **Consent between people** (decision 0383). The page hands a list to another
  person through `core.users_offers`: a row in `core__list_offers` that only they
  can answer. `core__shares_put_away` keeps what a person stopped seeing.
- **Detailed health export** (decision 0383). `export.build` never writes a
  health list's private columns; `export.build_health` does, after
  `export.approve_health` checked a password for that one download.
- **The second approval** (decision 0368). `connections.may_cross` lets a
  sensitive detail cross only with a row in `core__connection_sensitive`, one
  for each detail, which only an owner's password on `/settings/connections/
  approve/<token>` writes, and only when the request says `include=sensitive`.
  It can be read, never suggested. Once anyone has a password, new health and
  access hint yeses ask too. Taking back asks nobody. Health and access hint
  ticks that no password stood behind were cleared once, at the first start
  after decision 0372 or as an older backup is put back
  (`core/connections_cleared.py`).
- **Sign-in** (decision 0369), off until an owner turns it on. Its state and
  each PIN's hash are in `data/secrets/sign-in.json`, on this device only; who
  is signed in is in memory only. While on, every page but Sign in, Help and
  Save and exit needs a person (`web/users_sign_in_page.gate`). It hides no
  records between people yet.
- **Secrets** (API keys, token hashes) live in `data/secrets/`, never in the
  repository, never in exports, and never in backups of the config unless the
  person chooses.
- **Code modules** run with the user's permissions and are labelled as such
  (section 6).
- **Declarative modules are confined** (decision 0055). Their numbered
  database changes run under a guard that allows only creating, changing and
  filling the module's own tables, and adding entries to the change history.
  Reading or changing another module's or the core's tables, triggers, views,
  attaching files, settings (PRAGMA), committing part-way and copying the
  database elsewhere are refused; the module is left out and nothing changes.
  A module's names for records, questions (gaps) and units may not use a
  private column.
- **Files on a shared computer.** On Mac and Linux the data folder, database,
  backups and the running-state file (which holds the session key) are
  readable by the person's own account only. The second backup copy's folder
  name must be one the program made, so it cannot be pointed elsewhere.
- **Private pages.** Every page is sent with `Cache-Control: no-store` and may
  not be shown inside another site (`X-Frame-Options: DENY`).
- **Dependencies** are few, pinned to exact versions, and bundled.
- **Privacy in the repository.** No real names, personal data, tokens, `.db`
  files or personal paths. Tests and demos use synthetic data. CI enforces this
  (section 14).
- **Errors.** The user sees plain language. Stack traces go to a log file; a
  *Save a report* button writes a zip with the log and non-personal diagnostics
  for the person to share if they choose.

## 13. Packaging

### Portable Windows folder

- Bundles Python and all libraries inside `app/python`. Does not touch the
  registry, PATH or any system Python, and needs no admin rights.
- `Open Dashboard.bat` runs the bundled Python, starts the server on a free
  local port, opens the default browser, and waits.
- **Save and exit** is a button in the app (and a second shortcut). It
  stops accepting writes, finishes the current one, checkpoints and closes
  SQLite, writes a backup, and only then says "You can unplug the drive now."
- **SQLite settings for removable drives:** `journal_mode=DELETE` (not WAL: WAL
  keeps extra files and is unsafe on some removable and network filesystems),
  `synchronous=FULL`, `foreign_keys=ON`, short transactions, and a busy
  timeout. If the app detects the data folder vanished, it shows a calm message
  and stops writing.
- **Update:** replace `app/`, keep `data/`. On first start the program notes the
  new version, backs up, migrates.
- **First-run wizard** in the browser: who lives here (people, pets), a short
  **household profile** (country and region, type of home, number of storeys,
  whether anyone has mobility or care needs, vehicles, garden, hazards the
  household already knows about), which modules to switch on, backup location,
  time zone. It writes
  `data/config.toml`; the person never edits it by hand.
- **Plain-language errors** throughout, with *Save a report*.
- **Windows "unknown publisher" warning.** Without paid code signing, Windows
  SmartScreen will warn when the folder is first run. The README explains, with
  screenshots, to choose *More info → Run anyway*. Signing is a possible later
  improvement.
- **Release build.** A GitHub Actions workflow builds the portable zip on each
  release tag, runs the test suite on the built folder, computes a checksum, and
  attaches both to the release.

### Mac app (unsigned preview)

Decision 0096. `tools/build_macos.py`, run on a Mac, makes `Dashboard Plus.app`
for Apple silicon (no Intel app, decision 0386) and zips it with a read-me.

- **Inside the app:** `Contents/Resources/python` is python-build-standalone's
  CPython 3.12.10 (the same version as Windows), pinned with its checksum in
  `tools/macos.toml`, with pip removed. `Resources/lib` holds the locked Mac
  libraries (checksums verified), `Resources/src` and `Resources/modules` our
  code. A `dashboard-plus.pth` file points the bundled Python at those two
  folders only, and the launcher runs it with `-I`, so nothing from the Mac's
  own Python or settings is used.
- **Launcher:** `Contents/MacOS/Dashboard Plus` is a short shell script. It
  starts the server in the background, waits until it says it is running (up to
  20 seconds), and ends, so opening the app again reopens the browser page. If
  start-up fails it shows the last lines of the message in a macOS alert. The
  app has no Dock icon or menu (`LSUIElement`); *Save and exit* on the page
  closes it.
- **Data folder:** with no `--data`, a program running inside a `.app` keeps its
  records in `~/Library/Application Support/Dashboard Plus/` (made with
  permissions 0700), never inside the app, so the app can be replaced, or run
  from the read-only place macOS sometimes moves downloaded apps to, without
  touching them. A `--data` inside the app is refused. Given `--data` always
  wins; running from source keeps `./data`.
- **Not done yet:** Developer ID signing, notarisation and a universal
  (both-processor) app. Gatekeeper warns on first open; the README explains
  *Open Anyway*. CI builds and starts the Apple silicon app on every change.

### Portable Linux folder (test build)

Decision 0233. `tools/build_linux.py` makes the Windows folder's layout for
64-bit Intel and AMD Linux and packs it as
`Dashboard-Plus-<version>-linux-x86_64.tar.gz`.

- **Inside:** `app/python` is the Mac app's python-build-standalone CPython
  3.12.10 built for Linux (glibc 2.17 or later), pinned with its checksum in
  `tools/linux.toml`, pip removed; `app/lib` the locked manylinux2014
  libraries; `app/src` and `app/modules` our code. A `dashboard-plus.pth`
  points the bundled Python at those folders only.
- **Launchers:** `open-dashboard.sh` and `save-and-exit.sh` run the bundled
  Python with `-I` and `--data` set to the `data` folder beside them, so the
  folder can live on a USB drive like the Windows one.
- **Menu entry (decision 0243):** `add-to-menu.sh`, run by the household, writes
  one `dashboard-plus.desktop` under `$XDG_DATA_HOME` (or `~/.local/share`)
  pointing at that folder, with Save and exit as a second action;
  `remove-from-menu.sh` takes it out.
- **Packing:** a tar.gz keeps the launchers and Python runnable; owner names
  and ids from the build computer are left out.
- **Not done yet:** ARM, an icon, signing, and publishing it in a release.

### Choosing the bundling method

See decision record 0003. Both options keep the same folder layout so the choice can be
changed later.

## 14. Testing and CI

- **Unit tests** for each core service and for the module loader (valid and
  invalid module files, with plain-language error messages checked).
- **Migration tests:** build a database from empty by running every track;
  upgrade a saved older-version fixture database; ensure a failed migration
  rolls back.
- **Agent API tests:** idempotency, limits, allow-lists, lock-out after edit,
  undo of batches.
- **Analysis tests** against hand-computed values and with data below the
  minimum, to prove the guardrails refuse to speak.
- **Source tests** use **fixtures**: saved real responses with personal data
  removed. A parser change must keep the fixtures passing.
- **Synthetic data only.** A seed script generates a fake household for tests
  and screenshots.
- **Privacy check (CI, required).** Fails the build if a `.db`/`.sqlite` file,
  a `config.toml`, a token-looking string (for example long hex/base64
  strings and known key prefixes), or a personal path (a Windows user-profile folder,
  a Linux or Mac home folder) is committed. It scans the diff and the whole
  tree.
- **Weekly health check (scheduled GitHub Action).** Runs each source's live
  test against its real host and opens (or updates) an issue when one stops
  parsing, naming the module and showing the failing field. This is how
  outside changes get noticed without anyone watching. It also checks that every
  country-pack link still works and flags packs past their `review_by` date.
- **Real-browser check (decision 0064).** `tools/browser_check.py` starts the real program on a
  throwaway data folder and clicks through it in Chromium (en-AU and en-US): the setup wizard, Home,
  typing dates the household's way, stock in with batches, private details and sheets, and Save and
  exit, failing on any browser console error or refused request. It runs in its own Linux CI job;
  `tests/test_browser_check.py` runs it locally when Node.js and Playwright are installed and skips
  with the reason otherwise. The Flask test client cannot see browser behaviour such as the
  `Origin: null` that a `no-referrer` policy causes.
- **Portable build test.** The built zip is unpacked in a clean runner
  and started; the acceptance list in `CORE.md` is checked where it can be
  automated.
- **Tests chosen by module (decision 0212).** On a pull request that changes only modules (with their own
  tests and documents), CI runs every test that uses those modules, from `tools/test_modules.toml` (what each
  test really loaded) and the modules each test's source names; any other change, and every push to `main`,
  runs every test. A run fails if a test loads a module its record does not list.
- **Mac app test.** On `macos-latest` (Apple silicon) every check runs, then the
  unsigned app is built, started through its own launcher, checked and closed
  safely (`tools/smoke_test_portable.py`), and its zip kept for 14 days
  (decision 0096).
- **Linux folder test.** On `ubuntu-latest` the portable Linux folder is built,
  its tar.gz unpacked, started, checked and closed safely with the same smoke
  test, and the tar.gz kept for 14 days (decision 0233).

## 15. Decisions and their records

User 1 does not choose languages or structures; he judges whether the finished
application gives the household the experience he wants. So technical
decisions are made by the assistant and **every one is written down** in
`docs/decisions/` with the same shape: what we chose and why, what else we
considered, the honest downsides, how hard it is to undo, and the observable
sign that it was the wrong call. Any decision can then be judged good or bad
later and reversed, with the reversal recorded as a new decision that
supersedes the old one.

Rule for the build: **no real technical decision is merged without a record**,
and the pull request checklist asks for one. A record is not a defence of the
choice; its "costs" and "revisit if" sections must be honest.

| Topic | Choice | Record |
|---|---|---|
| Web side | Python, server-built pages, light browser scripting | 0002 |
| Bundling | Official embeddable Python in a plain folder | 0003 |
| Charts | SVG drawn on the server for the first charts; Apache ECharts (0004) only if annotated time series need it | 0109 |
| Statistics | Standard library only for v1 | 0005 |
| Backups | A second copy on the computer itself | 0006 |
| Modules from others | Two trust levels, honest warning, no fake sandbox | 0007 |
| Local network | Exact addresses only, typed by the person | 0008 |
| Database on USB | SQLite delete-journal, full sync, no WAL | 0009 |
| Table shape | One real table per declared table | 0010 |
| Access | This computer only | 0011 |
| Migrations | One track per module | 0012 |
| Agent-friendly files | INDEX.md in every folder, CI-checked | 0013 |
| Licence | AGPL-3.0-or-later | 0065 (was MIT, 0014) |

The process itself is decision 0001. The questions User 1 stays involved in are
about the product: screens, wording, what the household sees and does.

## 16. Build order

Work follows the milestones in [`ROADMAP.md`](ROADMAP.md). Each step is a small
branch with tests first and a pull request that includes screenshots, so the
experience can be reviewed without reading code.

**Done:** repository skeleton (layout, `config.example.toml`, `.gitignore`,
privacy check, the `INDEX.md` convention and checker, `AGENTS.md`, CI).

**M1**
1. Portable spike: the embeddable-Python folder, *Open Dashboard* and *Close
   Dashboard safely* on Windows, built by CI, opening a placeholder page. First,
   because it is the riskiest promise.
2. Core: database layer with the USB-safe settings, migrations (core and module
   tracks), module loader and the validator for `module.toml`, `tables.toml`
   and `labels.toml`.
3. Core: record services (create, edit, soft-delete, links, audit history).
4. Core: web layer, local-only protections, forms and the paged grid built
   from declarations, plain errors with *Save a report*.
5. Core: watch views (running low, expiring soon, days of cover), automatic
   daily backup and backup on safe close.
6. Core: first-run wizard and a minimal settings page.
7. Module: People (files only) with *Who do I call?*, the emergency sheet and
   the gaps check.
8. Module: Household stock (files only) with stock in and out, places and days
   of water. Fix the core here if files alone are not enough.
9. M1 release: README with the unknown-publisher guidance, final checks
   against the M1 list in `ROADMAP.md`.

**M2:** restore and export screens, review queue, inbox, Agent API and token
command, receipt entry, the chosen import route.
**M3:** prompt engine (10.5), Medical, Readiness, first country pack, optional
passphrase for the data folder.
**M4:** Graphing, Analysis with the question loop (10.2, 10.3), outcomes (10.4),
time features (events, recurrence, annotations).
**M5:** Pets, Garden (and the "build your first module" guide), Wine, API
connector with the weekly health check.

## 17. Agent-friendly layout (progressive disclosure)

Goal: an AI agent (or a new human) can understand the whole project by reading
a few short pages, and only opens deeper files when an index tells it to.
Nobody should have to read thousands of lines to learn where things are.

### The convention

1. **Every folder has an `INDEX.md`.** It is a compressed summary of that
   folder: what it is for, then one line per entry (file or subfolder) saying
   what it holds and *when you would need to open it*. Target: **25 lines or
   fewer**, plain language, no code.
2. **Indexes nest.** The root index lists the top-level folders; each of those
   indexes lists its children; and so on. An agent reads the root, picks the
   branch it needs, reads that index, and stops as soon as it has enough.
3. **Each module has an `INDEX.md` too**, so the question "what does module
   alpha cover?" is answered in one short read. The root `modules/INDEX.md`
   lists every module in one line each.
4. **Every code file starts with a one-line summary** (a module docstring
   whose first line says what the file is for). Indexes quote these lines, and
   the checker confirms they match.
5. **`AGENTS.md` at the repository root** (about 20 lines) tells any agent how
   to work here: read `INDEX.md` first, follow the indexes downward, the hard
   rules from section 2 (no personal data), that every technical decision needs
   a record in `docs/decisions/`, how to run the tests, and where
   `PROJECT_MAP.md` and `docs/` are. A one-line `CLAUDE.md` points to it so
   tools that look for either name find it.
6. **`PROJECT_MAP.md`** remains the single page listing every part of the
   project. It is generated from the indexes, so it cannot disagree with them.

### Shape of an index

```markdown
# modules/  (summary: optional features; each folder is one module)
Open a module's own INDEX.md before its files.

| Entry | What it is | Open it when |
|---|---|---|
| pets/ | Pets, weight, food, medication, vet visits (files only) | changing pet tables or forms |
| medical/ | First aid kit checks, training, medical readiness (files only) | changing kit, training or medical prompts |
| readiness/ | Prompts, plans, drills, coverage, country packs (files only) | adding a prompt or a country pack |
| people/ | Contacts, roles, important details, emergency sheet (files only) | changing who-to-call, emergency sheet or sensitive fields |
| garden/ | Vegetable garden; the worked example module (files only) | learning to build a module |
| stock/ | Pantry, emergency water, tools and hardware, receipts (files only) | changing stock, reorder or supply-cover behaviour |
| wine/ | Wine collection (files only; compact module; shipped, decision 0095) | changing wine tables |
| collections/ | Collections: groups and items with private money and notes, a sold item needs a date, a sale put back to Owned asks to clear or keep, a total of owned estimates after Show (files only; shipped, decisions 0174 and 0267) | changing collection tables |
| home_inventory/ | Home inventory (files only; links Household stock places; shipped, decision 0175) | changing belongings |
| grab_list/ | Grab list (files only; links People and Household stock, Documents optionally; shipped, decision 0178) | changing the grab list |
| person_visits/ | Doctor and other visits: a private health list added from a person's page, closed until Show (files only; shipped, decision 0181) | changing visits |
| site_capabilities/ | Site plans, stage (a): static records, People and Stock optional (files only; shipped, decision 0176) | changing site plan tables |
| bills_insurance/ | Bills and insurance (files only; links People, and Vehicles and Household stock optionally; takes over Vehicle insurance reminders by choice; shipped, decision 0117) | changing bills or policies |
| utilities/ | Utilities and accounts (files only; links People, and Home layout optionally; shipped, decisions 0099 and 0115), with meter readings (0244) | changing utility records |
| graphing/ | Charts over any table | changing chart behaviour |
| analysis/ | Statistics and the question loop | changing how findings are made |
| api_connector/ | Pulls data from outside APIs | adding or fixing a source |
```

### Keeping it true (enforced, not hoped for)

A small script, `tools/check_indexes.py`, runs in CI and as a local command:

- fails if a folder has no `INDEX.md`;
- fails if an index is over the line limit;
- fails if an index omits a file or subfolder that exists, or lists one that
  does not (stale entries);
- fails if a code file's first-line summary is missing, or differs from the
  line quoted in the index;
- can regenerate the skeleton (the list of entries) so a contributor only
  writes the one-line descriptions.

Descriptions are written by a person or an assistant; the script guarantees
completeness and freshness, not wording. Generated or vendored folders (bundled
Python, libraries, build output) are listed in the checker's ignore list and
get a single index line each.

### Why `INDEX.md` and not `README.md`

`README.md` is for people arriving on GitHub and can be long and friendly.
`INDEX.md` is deliberately short and structured for skimming, so the two do not
fight over what they are for. The root `README.md` links to the root index.

### Also helps people

A non-technical reader, or a module author, gets the same benefit: open one
short page, learn what is below, and go deeper only if needed. This is also how
the project stays small enough for a new maintainer to adopt.
