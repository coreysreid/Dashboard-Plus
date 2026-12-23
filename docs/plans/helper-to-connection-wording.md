# From "helper" to "connection": every place, old and new

Status: **proposed**, 22 December 2026; stage 3 of
[accounts-devices-connections.md](accounts-devices-connections.md). Counted on main that day.

**Decision (User 1), 22 December 2026:** "Rename helper to connections is fine, just make sure it makes sense in the
context".

## The rule

"Helper" did two jobs, so it needs two words. A plain find and replace would give sentences like "The connection
read the unit as tins".

| Meaning | Word | Example |
|---|---|---|
| The link you make, tick, pause and stop | **connection** | "Stop this connection" |
| What reads and suggests through an API key | **program**, or its own name when known | "Receipt reader suggests adding 6 tins" |
| Another computer or phone | **device** | "User 2's laptop is waiting to sync" |
| Another person | their name, or **person** | "User 1 shares 3 lists with you" |
| You, signed in | **you**, or your name; never a connection | "Your account" |

- When a page means every kind, it says "connection"; when only the API can do it, it says "program".
- "AI assistant" stays where the text is about AI apps. The first mention explains: "a program, such as an AI
  assistant".
- Every new sentence is read aloud in its place before it ships. **Rethink** marks the ones a swap would break.

## 1. Pages a household sees

Files are under `src/dashboard/web/templates/` unless another folder is given.

| Where | Old wording | New wording | Note |
|---|---|---|---|
| `base.html`, top badge | "On this computer only · 2 helpers can look" | "On this computer only · 2 programs can look" | **Rethink** at stage 12: with a device connected, "On this computer only" is no longer true |
| `base.html`, footer | "a helper you connect sees only what you tick" | "a connection sees only what you tick" | Later says "Dashboard Plus sends nothing anywhere except to devices you connected" |
| `setup.html`, Settings part 5 | "5. Helpers", "Helpers: let an assistant look at or suggest records" | "5. Connections", "Connections: what programs, and later devices and people, can see" | Devices and people named only once they exist |
| `helpers.html`, title and lead | "Helpers"; "A helper is a program, such as an AI assistant, that can look at parts of your records and suggest new ones." | "Connections"; "A connection lets something else see parts of your records: a program, such as an AI assistant, for now. It starts with nothing." | **Rethink:** the lead must cover three kinds later |
| `helpers.html`, second lead | "Helpers connect only from this computer… A helper that runs entirely on this computer sends nothing…" | "Programs connect only from this computer… A program that runs entirely on this computer sends nothing…" | |
| `helpers.html`, key advice | "Treat a helper's key like a password… press Make a new key on that helper." | "Treat a program's key like a password… press Make a new key on that connection." | |
| `helpers.html`, lists | "Your helpers"; "No helpers yet." | "Your connections"; "No connections yet." | |
| `helpers.html`, form | "Add a helper"; for example "Pet diary helper" | "Connect a program"; for example "Pet diary app" | **Rethink:** "Add a connection" is vague; the button names the kind |
| `helpers.html`, ticks | "Which lists may {name} use?"; "Untick any list this helper does not need"; "from the helper's next request" | The same; "Untick any list it does not need"; "from its next request" | Starting ticks change too: nothing is ticked |
| `helpers.html`, health and hints ticks | "Ticked, this helper may read the health lists…" | Gone: the sensitive tick replaces both | Dropped, not renamed |
| `helpers.html`, Money note | "a helper sees names, dates and categories only" | "without its sensitive tick, a program sees names, dates and categories only" | **Rethink:** only true until stage 6 |
| `helpers.html`, buttons | "Turn off access" | "Stop this connection" | Same meaning, one word for all kinds |
| `helpers.html`, Make a new key | "Your helper keeps the same name, access and Review history." | "The connection keeps the same name, access and Review history." | |
| `helper_key.html`, `helper_new_key.html` | "that service will see what the helper reads" | "that service will see what the program reads" | Title "Here is the key for {name}" stays |
| `helper_connect.html` | "the key you copied when you made this helper"; "Your helpers"; "turn the helper's access off here"; "Settings → Helpers" | "…when you made this connection"; "Your connections"; "stop the connection here"; "Settings → Connections" | **Rethink:** its heading "Connection details" now has a second meaning; use "Settings for your assistant's app" |
| `helper_start_message.html` | "Starting message for your assistant" | Unchanged | It is about the assistant |
| `home.html`, `web/home.py` | Card heading "Helpers" (suggestions waiting) | "Waiting on Review" | **Rethink:** "Connections" would not say what the card is for |
| `review.html`, lead | "Helpers can suggest new records or changes…" | "Programs you connected can suggest new records or changes…" | Later: "Programs and devices" |
| `review.html`, batches | "{name} suggests…"; "{name} says why:" | Unchanged | Already uses the name |
| `review.html`, access off | "This helper's access is off. Its earlier suggestions still need your decision." | "This connection is stopped. Its earlier suggestions still need your decision." | |
| `review_line.html`, `web/receipt_line.py`, `web/review.py` | "The helper read the unit as…"; "the date the helper read"; "Amount as the helper read it" | "{name} read the unit as…"; "the date {name} read"; "Amount as {name} read it" | **Rethink:** never "the connection read". "The program" if no name is kept |
| `web/review.py` | "the record changed since the helper read it" | "the record changed since {name} read it" | |
| `web/display.py`, history | "Helper 'Receipt reader'"; "accepted a helper's suggestion" | "Receipt reader (a program)"; "accepted a suggestion" | Old lines are not rewritten, only shown in the new words |
| `web/daily_pages.py` | "a helper", when there is no name | "a program" | |
| `sharing.html` | "Helpers (assistants you gave a key) have their own permissions" | "Programs have their own ticks in Settings, Connections." | The page itself goes at stage 10 |
| `setup_who_uses.html` | "never given to a helper" | "never given to a program" | **Rethink** at stage 12: names and roles do go to your connected devices |
| `drill_step.html` | "never exported, sent to your other computers or shown to a helper" | "never exported or given to any connection" | One word covers both. True only while the module fixes it to the device |
| `tidy.html` | "in exports, from helpers and from your other computers" | "in exports and from every connection" | |
| `restore_*.html` | "Helper keys are not part of a backup"; "A helper added after this backup…"; "a helper's access or a pairing" | "Connection keys are not part of a backup"; "A connection made after this backup…"; "a connection's access" | "Pairing" goes as well |
| `core/restore.py`, refusal | "Your sharing choices, a helper or a pairing changed while the backup was being prepared" | "Your connections or sharing choices changed while the backup was being prepared" | |

## 2. Help pages

| Where | Old wording | New wording | Note |
|---|---|---|---|
| `help/helpers-and-review.html` | "Helpers and Review" | "Connections and Review", page `connections-and-review` | Old address forwards |
| Its headings | "Add a helper and its key"; "Checking what a helper sent"; "What helpers never see" | "Connect a program and its key"; "Checking what a program sent"; "What a connection never sees" | Old `#` links in `web/help_page.py` are kept as second anchors |
| Its lead | "A helper is a program, such as an AI assistant, that you let look…" | "A connection lets a program, such as an AI assistant, look…" | **Rethink** as devices and people arrive |
| "What helpers never see" list | "Health lists… unless you tick Let it use health lists" | "Sensitive details, unless you tick them and approve with your password" | **Rethink:** the promise itself changes at stage 6, not just the word |
| Help index (`web/help_page.py`) | Group "Helpers and other computers" | "Connections" | One group: programs, devices, people |
| `help/backups.html` | "gave a helper more than it has now"; "Helper keys…"; "Helpers can never see or use your backups" | "gave a connection more…"; "Connection keys…"; "No connection can see or use your backups" | |
| `help/money.html`, `help/prices.html`, `help/private-and-show.html` | "on a helper's screen"; "a helper may show the price it read" | "given to a program without its sensitive tick"; "a program may show the price it read" | **Rethink** "never": after stage 6 it is "unless you tick and approve" |
| `help/sharing.html` | "Helpers (assistants you gave a key)…" | Folded into Connections | |

## 3. Module wording

| Where | Old wording | New wording | Note |
|---|---|---|---|
| `modules/home_inventory/labels.toml` (name, room) | "to helpers you allow to read this module" | "to connections you share this list with" | |
| Same (serial) | "left off… a helper's view" | "left off… and out of a connection unless you share its sensitive details" | **Rethink:** "it stays on this computer" stops being always true |
| `modules/readiness/labels.toml` (own words) | "never exported or shown to a helper" | "never exported or given to a connection" | |
| `modules/routines/labels.toml` (name) | "exports and to helpers you allow" | "exports and to connections you share it with" | |
| `modules/stock/labels.toml` (name) | "the spreadsheet and to helpers" | "the spreadsheet and to connections you share it with" | |
| Comments in `tables.toml` (bills_insurance, medicine_doses, medicine_plan, money, pet_feeding, pets, readiness, stock, vehicle_running, wins) and module `INDEX.md` files | "a helper" | "a program" | Never shown; change when the file is next touched |
| `src/dashboard/core/modules.py` load errors | "never a helper or a spreadsheet" | "never a program or a spreadsheet" | Seen by module writers |

## 4. What programs are told (API and connector)

| Where | Old wording | New wording | Note |
|---|---|---|---|
| `web/helper_guide.py` | "WHAT THIS HELPER MAY DO"; "NEVER FOR HELPERS"; "Private, never for helpers"; "Settings, Helpers" | "WHAT YOU MAY DO"; "NEVER GIVEN TO YOU"; "Private, not given to you"; "Settings, Connections" | **Rethink:** it speaks *to* the assistant, so "you" is clearest. Its example texts in `web/helper_examples.py` too |
| `connector/tools.py`, `client.py`, `config.py`, `core/helper_address.py` | "the tables this helper may use"; "The helper key is missing"; "Settings, Helpers" | "the tables you may use"; "The connection key is missing"; "Settings, Connections" | Tool names have no "helper" in them and do not change |
| Refusals in `web/api.py`, `web/app.py`, `core/helpers.py`, `core/proposals.py`, `core/proposals_change.py` | "This helper may only look"; "This helper's access key is missing or no longer works. Ask the household to check Helpers in Settings." | "This connection may only look"; "This connection's key is missing or no longer works. Ask the household to check Connections in Settings." | Machine codes (`look_only`, `not_found`) do not change |
| Same | "Private details are never shared with helpers." | "Private details are not shared with this connection." | **Rethink:** "never" ends at stage 6 |
| `web/openapi-v1.json` | "Dashboard Plus helper API"; `helperKey` | "Dashboard Plus API"; `helperKey` stays in version 1, `connectionKey` in the next | Version 1 changes descriptions only |

## 5. Addresses

| Old | New | Note |
|---|---|---|
| `/settings/helpers` | `/settings/connections` | GET forwards for good, keeping what follows the `?` |
| `/settings/helpers/<id>/new-key`, `/turn-off`, `/consent`, `/allow-more` | `/settings/connections/<id>/new-key`, `/stop`, `/access`, `/allow-more` | The IDs are carried over. An old form still open is told "This page is out of date"; a save is never forwarded |
| Help page `helpers-and-review` | `connections-and-review` | GET forwards, `#` links kept |
| `/api/v1/…` | Unchanged | Programs already use it |

## 6. Code, files and data

| Old | New | Note |
|---|---|---|
| `core/helpers.py`, class `Helper` | `core/connections.py`, class `Connection`; API-only parts in `core/connection_programs.py` | **Rethink:** do not call it `connection` in functions that already use `conn` for the database. Use `link` for the variable |
| `core/helper_address.py` | `core/program_address.py` | |
| `web/helper_settings.py`, `helper_guide.py`, `helper_examples.py`, `helper*.html` | `web/connection_settings.py`, `program_guide.py`, `program_examples.py`, `connection*.html` | Blueprint names and `url_for` go with them |
| `helper_id`, `helper_name`, `helper_off` in code | `connection_id`, `connection_name`, `connection_stopped` | |
| `HELPER_*` settings (`HELPER_REQUESTS_PER_MINUTE`, `HELPER_REVIEW_QUEUE_LIMIT`, `HELPER_ADDRESS_RUN`, form stores), log lines in `server.py` and `core/startup.py` | `PROGRAM_*`; "program" | Internal only |
| Tables `core__helpers`, `core__helper_batches` | `core__connections`, `core__suggestion_batches` | New migration copies every row with its ID. Released migrations 0003 to 0023 are never edited |
| `data/secrets/helper_keys.json` | `data/secrets/connection_keys.json` | Moved once at start, safely if interrupted |
| `data/run/helper-address.json` | **Stays** | Assistant apps have this path in their own settings; renaming would break them |
| Key prefix `dph_` | **Stays** for old and new keys | Also what the privacy check looks for |
| History actions `helper_add`, `helper_off`, `helper_lists`, `helper_rotate` and others; actor `agent:<name>` | Old lines **stay**; new ones use `connection_…` | History is never rewritten. The page words both the same |
| Home card key `helpers` (Arrange Home, 0153) | `review-waiting` | A saved position is carried over |
| CSS and element names (`helper-row`, `helper-text`, `helper-key`) | `connection-row`, `outside-text`, `connection-key` | `helper-text` marks words that came from outside |
| Tests `test_helper_*.py`; `tools/browser_check.py`, `browser_check.js`, `test_modules.toml`, `test_weights.toml` | Renamed with the code they test | Stage 2 passes them unrenamed first, to prove nothing changed |
| Comments, docstrings and variable names only, in `connector/` (`__init__`, `mcp_server`), `core/` (`__init__`, `confirm`, `csv_bring_in`, `csv_import`, `daily`, `drills`, `hello`, `move_in`, `on_order`, `outcomes`, `proposals_undo`, `receipt_intake`, `receipt_prices`, `receipts`, `records`, `records_ledger_import`, `users`), `web/` (`__init__`, `bar_compare_pages`, `bar_question_pages`, `bring_in`, `chart_analysis`, `compare_month_pages`, `ledger_import`, `ledger_plans`, `ledger_set_aside`, `outcome_pages`, `receipt_pages`, `shopping_pages`), `_no_secrets.html`, `review_batch.html`, `copy-key.js` and `tools/` (`browser_a11y.js`, `check_privacy.py`, `repofiles.py`, `run_tests.py`) | "program" where it means one; otherwise as it is | No household sees these. Read each: some mean shared code (section 8) |
| `tools/build_linux.py`, `build_macos.py`, `build_portable.py` read-me text | "check Settings, Connections first" | Shipped in the download, so part of stage 3 |

## 7. Documents

| Where | What to do |
|---|---|
| `README.md`, `docs/DESIGN.md`, `docs/CORE.md`, `docs/MODULES.md`, `docs/VISION.md`, `docs/JOURNEYS.md` | Reworded in stage 3 by the rule above. MODULES says "ask a helper to draft it", meaning an AI outside the program: use "an AI assistant" |
| Every folder's `INDEX.md`, `PROJECT_MAP.md` | Follow the file names |
| `docs/ROADMAP.md`, `docs/WORKSTREAMS.md` | Open items reworded; finished history left |
| `docs/decisions/`, `docs/BACKLOG.md`, `docs/releases/`, `workbench/` | **Left as written.** They record what was said then |

## 8. Not this meaning of "helper"

`static/form-helpers.js` and "test helper" or "helper function" in comments mean small pieces of shared code. They
stay. The check in stage 3 looks only at household wording, API text and page addresses, with these allowed.

"Which rooms connect" in Home layout is a different use of *connect* and stays; that page always says "rooms".
