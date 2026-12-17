# 0252. Each service's fault line on the emergency sheets

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decided by:** Claude (technical decision delegated by User 1)
- **Builds on:** 0072 (sheet columns from a required module), 0099 (Utilities and accounts), 0141 (no full account
  numbers), 0175 (sheet sections), 0193 (country pack numbers on the emergency sheets)

## In plain words
The emergency sheet on the fridge now has an **Outages and faults** part under Who to call: each household service
(electricity, gas, water, internet, phone), its name, the People contact for its outage or fault line, and that
contact's phone numbers. A power cut or a burst main now has its number on the same page as everything else. It
says to check each number with the provider. Nothing private is printed, and a household with no services, or with
Utilities switched off, gets the sheet exactly as before. The sheet with private medical details gets the same part.
This was the "utility roles in Who to call" left for later in the Utilities backlog row.

## What we chose
1. **A module may add sections to a sheet of a module it requires.** `sheets.toml` takes `[[adds_to_sheet]]` with
   `sheets = ["people.emergency", ...]` and `[[adds_to_sheet.section]]` parts checked exactly like a sheet's own.
   The named module must be under `requires`, and the sheet must exist there; this is checked once every module has
   loaded.
2. **An added section prints nothing private**, from its own tables or through a link, so a sheet that opened
   without Show still does. Its own columns are refused at load time if private.
3. **Added sections come after the sheet's own**, in module name order, and **an empty one is left off**, so an
   unused module never adds a blank heading to the fridge copy.
4. **A section may carry a `note`**, one sentence printed under its title, used here for "Check it with your
   provider before relying on it."
5. **Utilities adds to both People sheets**, ordered by kind of service.

## Why
The Utilities contacts sheet already prints these numbers, but it is a second page a household has to know to print.
In an outage the fridge copy is the one people reach for. Copying fault lines into People's Who to call roles would
keep the same phone in two places, which 0099 avoided on purpose.

## What else we considered
- **A Who to call role for each fault line.** It would ask the household to add each contact twice and keep the two
  in step by hand.
- **People reading Utilities directly.** People does not require Utilities and must load and print without it.
- **Printing the provider too.** The fault line is the number to call; the provider is on the Utility contacts sheet.

## Downsides
- The emergency sheet grows by one short table for a household with services, which may push a full sheet onto a
  second page.
- A section's title is the adding module's words, so People's sheet now carries words it does not declare.

## How hard to undo
Easy. Removing the `[[adds_to_sheet]]` block from Utilities puts the sheets back as they were; the core support can
stay unused.

## Revisit if
- Another module needs to add to a sheet whose module it does not require, or households want to choose which
  added parts their fridge copy prints.
