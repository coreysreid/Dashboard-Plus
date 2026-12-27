# Roadmap

Version 2.0 is the first release for Windows, Mac and Linux. It was reached through
the five milestones below, each something a household can use rather than a pile of
half-finished parts. This page says first where things stand, then keeps the milestone
history.

## Where we are (25 December 2026)

**Done and in 2.0** (see the [release notes](releases/v2.0.0.md); publishing is User 1's step,
after the [checklist](RELEASE_2_0_CHECKLIST.md)):
- 27 modules, from People and Household stock to Pets, Medical, Vehicles, Money, Garden, Wine and Collections.
- Accounts per person, owners and groups, limited sharing and Shared with me.
- Sync between a household's computers, and other devices at home over a secure connection.
- Encrypted records, backups with restore and Undo, Export my records, Is my data healthy?
- Read and Edit, Text size, three detail levels, sorting, filters and saved views.
- Printing and sheets (private details left out unless asked), Help pages and What's new.
- Graphing, Analysis and the question loop (the M4 row below).

**Built, awaiting User 1's choice of release (2.0 or 2.1):** Comms, a 28th module: who to reach
if phones are down, radios and tests, channels, call signs and a radio log (decision 0403). The
release notes and What's new do not claim it.

**2.1** (changes from User 1's review on 27 December, see
[`DECISIONS_FOR_REVIEW.md`](DECISIONS_FOR_REVIEW.md), and what the hands-on checks on real
computers find): automatic sync, sync for Money, files kept with a record and group lists,
an owner for each record, and the choices taken for User 1 to review.

**3.0, phones:** Android and iOS apps that join the household as sync members (decision 0089),
after sync has been used on real computers. Until then a phone uses its browser at home.

**Later modules (decision 0373), none started:** Mapping (exit routes, safe spaces and trigger
lines, printed), Meal plan (tied to Stock, Medical and the shopping list), Paper copies (digital
items printed as forms) and Fitness (resources and an open training plan). Each gets its own
decision before it is started.

**Waiting on official sources:** state and council layers of the country packs, and Australia's
000 in its national pack. They are added only when an official
page can be checked and linked (decisions 0365 and 0385). Other countries show "No country pack yet".

**Still to come beyond that:** Apple signing and notarisation, an Intel Mac download, a check on
a real Mac, and the connector that pulls data from outside services (DESIGN 6.1).

| Milestone | What a household can do | Status |
|---|---|---|
| **M1** | Unzip, run the wizard, record People, Stock, Pets, first aid kits (Medical), where the ways out and shut-offs are (Home layout, decision 0054), their vehicles with the dates to remember (Vehicles, decision 0058) and their odometer readings and service quotes (Vehicle running log, decision 0111), where important papers are kept (Important documents, decision 0062), jobs around the home with the dates they choose (Home care, decision 0063) things lent out with the date each is due back (Things lent out, decision 0073) and a vegetable garden with its jobs (Vegetable garden, decision 0076), their own repeating tasks and one Things to do page for today, this week, this month and this year (Routines, decision 0107), who provides each utility, who to contact about a fault and where its meter is (Utilities, decision 0099), the dates to check each bill and policy, with one reminder per car insurance policy (Bills and insurance, decision 0117), each pet's food put out with honest daily totals by the household's own day (Pet feeding log, decision 0110), each dose of medicine given to a person, private until Show (Medicine doses, decision 0120), see running low, expiring soon and days of water, print the emergency sheet | **Done** (17 December 2026, decision 0254). The three hands-on Windows checks moved to the [2.0 checklist](RELEASE_2_0_CHECKLIST.md) |
| M2 | Restore and export, review queue, inbox, Agent API, receipt entry, spreadsheet import | **Built** (the hands-on checks of M1 are in the [2.0 checklist](RELEASE_2_0_CHECKLIST.md)). Agent API skeleton built (decisions 0066 to 0069): connections look and suggest new records, a person reviews. Export my records built (decision 0078): a zip of spreadsheet files, private details left out. Restore from a backup built, with Undo (decision 0079). Import from a spreadsheet built (decision 0080): a CSV into any list, its rows wait on Review. Bring in a receipt built (decision 0170): a typed or pasted receipt goes through Review as one receipt; photos later |
| M3 | Readiness prompts (Medical moved into M1, decision 0051; built, decision 0104: 49 sourced questions, answers, record matches offered for confirmation, review dates and a coverage count; "Think it through" drills built, decision 0108: eight sourced situations step by step, records offered or missing words, practice runs with private own words), first country pack, optional data-folder passphrase, optional sharing with the household, household sync (decision 0089: one main, members push requests to Review), a macOS build | **Built for 2.0** (readiness, country packs, encryption, sharing and sync; Apple signing and a real Mac check remain). Sync direction chosen (0089); built in stages after a security review; stage 1 (permanent record IDs, revisions and a filtered change log, nothing sent) is built (decision 0100); the record of what a pairing agreed to is built, not used until pairing is (decision 0302). macOS: an unsigned preview app for Apple silicon is built and started by CI on every change, records in Application Support (decision 0096); Apple signing and notarisation, an Intel or universal build and a check on a real Mac are still to come (the README and bundled read-me wording was tightened after a read-through, decision 0106). Linux: a portable folder for 64-bit Intel and AMD, packed as a tar.gz, is built, unpacked and started by CI on every change (decision 0233, a test build), with a menu entry the household can add (decision 0243); ARM is still to come |
| M3a | Sync between a household's computers (0381): one main computer, Sync now, over the home network, conflicts chosen on Review | **In 2.0.** First version built, 24 December 2026, tried between two real programs (decision 0390). Left for 2.1: automatic sync, money, files, group lists |
| M3b | Phone apps for Android and iOS, joining the household as sync members (0089) | **3.0.** Planned, near pipeline (User 1, 20 November 2026); a phone uses its browser at home until then |
| **2.0** | The desktop release for Windows, Mac (Apple silicon) and Linux: the new look, owners and groups, limited sharing, detail levels, encrypted records, other devices at home, sync between computers, units, Read and Edit, Is my data healthy? | Made ready on 24 December 2026 (decision 0386) and checked in decisions 0387, 0393, 0395, 0396 and 0398: downloads, [notes](releases/v2.0.0.md), update tests and a [checklist](RELEASE_2_0_CHECKLIST.md). Text size (0391), filters (0394) and Help pages (0388) are in. Publishing is User 1's step, after the checklist. Changes from the review go into 2.1; phone apps are 3.0 |
| M4 | Graphing, Analysis, the question loop, the monthly outcomes screen | Graphing started (decision 0109): the first two charts, drawn on the server with an equal table: today's drinking water by item (the same sum as Home's days of water) and one pet's recorded weights. Colour-coded month calendars built (decision 0119): a declared `calendar` on any dated table, by the household's own day, every state with a symbol and a colour, a legend and the same days in words, never a missed day; a pet's feedings and a Things to do Calendar tab for Routines; pet weights for the last 3 months, a year or all dates, with the change in words and an optional line. A medication calendar plugs into the same declaration. Bars over time built (decision 0124): a declared `bars` list counts entries or adds one number column in one unit per day, week or month, never converting or calling a period missed; food put out per pet, times done per routine, and doses per week per person with each medicine only after Show. The first narrow slice of the question loop built (decision 0171): Food and weight notices a change in complete weeks, asks "Do you know why?" once and remembers the answer as a dated note on the pet's timeline. Meter readings in Utilities drawn the same way, with the change since the reading before (decision 0244), and shown in every example household (decision 0246), with the average a day between readings as bars (decision 0248). Each pet treatment's page has a Times given calendar and bars (decision 0249). Each garden planting's page draws what was harvested per week or month, one unit at a time (decision 0257), and each Stock item's page how much was used (decision 0258) and how much was thrown away or expired (decision 0262) and bought or added (decision 0264), and A year in Money its months as bars (decision 0259) and one chosen category per month (decision 0261), and the Money plan page one plan over 12 months (decision 0263), and each Money account its balance by day (decision 0260), and each Stock item its amount on hand by day with its Keep at least as a dashed line (decision 0320), and a view pinned on Home draws its first chart or bars on its card (decision 0265), and Home's Days of water card the days as a bar against the aim (decision 0266), and What our records did its wins written down per month or week (decision 0280), and a person's doctor and other visits counted per month or week (decision 0281), and a wine's tasting notes counted per month or week (decision 0283), and a first aid kit's checks counted per month or week (decision 0284), and things lent out per month or week (decision 0285), and a pet's vet visits per month or week (decision 0286), and alarm and safety equipment tests per month or week (decision 0287), and Analysis's Months of the year (decision 0282). Notes on charts built (decision 0214): a pet's or vehicle's own dated notes drawn on its charts as a numbered line or band and listed under them, and a pet's vet visits marked on its charts as a numbered dotted line (decision 0288), and a vehicle's services done on its odometer chart (decision 0289). The first Analysis view built (decision 0215): Compare two measures lines up two day-by-day measures on the same day and up to a week later, with at least 20 days, Holm's correction and never a cause. Month by month compares (decision 0216): a whole counted month against the one before, in counts only, with "collecting your baseline" until two in a row are counted, and the months as bars. Days of the week built (decision 0217): one measure's average on each day of the week, with one Kruskal–Wallis test and nothing said below 3 days on each day. When it changed built (decision 0219): one measure's clearest shift in level, Pettitt's test, notes near it listed and never a reason. Going up or down built (decision 0269): one measure's steady rise or fall and about how fast, never a reason or a forecast, also said under a pet's weight chart when clear (decision 0255). A note can leave its days out of Analysis (decision 0218), and the page lists what it skipped. Every chart Analysis offers links to its pages, and a clear shift with no note near it asks "Do you know what happened around" that day, with a note form ready (decision 0220). Noticed in your records checks everything at once and asks about up to 3 clear recent shifts, allowing for checking them all, with Not now (decision 0221); with a note near a shift it asks "Could they be related?" and keeps the answer (decision 0224), shown under the note on the record's charts (decision 0228), with the days since that shift offered as their own range on the Analysis pages (decision 0234), and a pet's first feeding of a new food asked about the same way (decision 0268), and a weight that tended to go up or down over 3 months noticed too (decision 0256), and Home shows a card while one waits (decision 0225). What our records did lets the household write down times its records helped, counted on Month by month (decision 0222), and What your records did shows one month on one page with those wins and each count beside the month before (decision 0223), and how many things used that month were used by their batch's use-by date (decision 0226), and it asks "Did your records help?" after a vet visit, Yes opening Add a win for the household's own words (decision 0229), and today's days of cover beside the aim (decision 0230), with each day's figure kept from then on so a month shows its lowest and the supply's page draws them (decision 0235), and the Running low list kept each day too, so a month says on how many days something was low or had none left (decision 0236) and a page draws the last 90 days of those counts (decision 0321), and questions looked at kept each day and drawn on the questions list (decision 0237), and jobs and routines done by the date chosen, Home care keeping the date each job had (decision 0238), and garden jobs by their Due on date (decision 0240), and first aid kit checks by the date each kit had (decision 0241), and things lent out back by their Due back date (decision 0250), and vehicle services done by the date each had, with a new Record it done (decision 0251), with last month's figures on a Home card early in each month (decision 0242), a count without the month before said to be collecting a baseline (decision 0232); a Usefulness report of counts only can be saved from Settings (decision 0231). The rest of Analysis, the wider question loop, outcome metrics, other computed wins, and `explain` notes are still to come |
| M5 | API connector (Pets moved into M1, decision 0047; Garden switched on, decision 0076; Wine switched on, decision 0095: wines, bottle counts you type, tasting notes; Collections switched on, decision 0174: items with private money, a total of owned estimates only after Show, decision 0267) | **Partly done.** Pets, Garden, Wine and Collections are in. The connector for AI assistants is done (decision 0083): assistant apps that support MCP can use a connection's key through `python -m dashboard.connector`. The connector that pulls data from outside services (DESIGN 6.1) is still to come |

Why this order: M1 proves the riskiest promises (unzip-and-click on Windows,
modules built from files alone) and gives real value on day one. The question
loop and outcomes need weeks of history before they can say anything, so they
come after people have been recording for a while.

**Order of work from 17 December 2026** (User 1, docs/BACKLOG.md): first graphing, "because
it's important to be able to see the data"; then the consent and access work, which "is
fundamental to the whole project"; then household sync and the phone apps, because "phones
rely on that being done right". Scheduled work sessions take items in this order.

## M1: the first usable release

**The promise:** someone unzips the folder on a Windows computer, answers a few
questions, and within ten minutes knows what is in the pantry, what is running
low or expiring, how many days of water the household has, and has a printed
sheet of who to call.

**In M1**
- Portable folder with *Open Dashboard* and *Save and exit*, built
  automatically by GitHub. Built first, so problems show up early.
- Core: database with the USB-safe settings, migrations, module loader and file
  validator, records with links and history (who changed what), forms and a
  fast grid, watch views (running low, expiring soon, days of cover),
  plain-language errors with *Save a report*, local-only access.
- An automatic daily backup and a backup on safe close. (Restore from a backup,
  with Undo, is built (decision 0079); so are Export my records (0078) and
  Import from a spreadsheet (0080).)
- First-run wizard: who lives here, country and type of home, which modules.
- **People:** contacts, roles, important details (masked on screen), *Who do I
  call?*, the one-page emergency sheet, gaps check.
- **Household stock:** items, places, stock levels with minimums and expiry
  dates, stock in and out with a reason, emergency water days of cover.
- Data entry is typing, made fast (keyboard-friendly forms, add-another,
  sensible defaults). Receipt entry, CSV import and photos come later.
- A plain warning that the data folder is not encrypted (unless the household
  turns that on, decision 0376), so the USB stick should
  be kept safe.

**M1 is done (17 December 2026, decision 0254).** Everything a machine can check
passes. User 1 chose to do the three checks that need a person at a clean Windows
computer (first start, timing 20 items, unplugging) once, in the 2.0 checklist; see
[`releases/M1.md`](releases/M1.md).

**Not in M1:** connections and the Agent API, the review queue and inbox, charts,
analysis, the question loop, prompts, outcomes, other modules, outside sources.

**M1 is done when** (checked on a clean Windows computer with no Python; the hands-on parts in the 2.0 checklist, decision 0254):
- [x] Unzip, click *Open Dashboard*, and the wizard appears. No install or admin. (by machine; hands-on check in the 2.0 checklist)
- [x] The wizard creates the household in People without editing any file.
- [x] Adding 20 stock items takes under ten minutes for someone new to it. (estimated about 7 minutes; hands-on check in the 2.0 checklist)
- [x] Running low, expiring soon and days of water are correct for test data.
- [x] The emergency sheet prints on one page with no internet.
- [x] People and Stock are built from module files only, with no module code.
- [x] *Save and exit*, unplug, plug in again: nothing is lost. (by machine; hands-on check in the 2.0 checklist)
- [x] A backup exists after the first day and after each safe close.
- [x] No screen shows a stack trace; *Save a report* writes a file.
- [x] It listens on 127.0.0.1 only. CI privacy and index checks pass.
- [x] Every journey marked M1 in `JOURNEYS.md` works as written.

## How we will know it is working

Measured only on the household's own computer, shared only if they choose.

| Measure | Target |
|---|---|
| Wizard finished and 10 or more records in the first week | most new households |
| Still updating at least weekly after four weeks | more than half |
| Minutes per week to keep it current | under 15 |
| Prompts and insights marked useful (from M3) | more than half |

M1 is first tested by User 1's household and one or two others, with synthetic
data in every screenshot that is shared.

## Decisions still open

| Question | Working answer | Decide by |
|---|---|---|
| Main way data gets in after M1: CSV import, receipt photos via a connection, or both | Typing only in M1 | Start of M2 |
| Product name | "Dashboard Plus" as a working name | Before any public announcement |

## Later ideas, not planned yet

The four modules User 1 asked for (decision 0373) are planned, not ideas: see *Where we are*.


- **A simple map of the way out** ("lego level accuracy", User 1, 21 November 2026): started.
  **Our way-out sketch** draws Set up my home's rooms as boxes and connections as lines, with a
  text version and a printable sheet (decision 0118). Arranging the boxes by hand is a later idea.

## Workstreams beside the code

- **Content:** prompts, country packs and medical links are research and
  writing. Each needs a source list and a reviewer before it ships (M3).
- **Public project basics:** `SECURITY.md`, `CONTRIBUTING.md`, issue
  templates and milestones on GitHub (during M1).
