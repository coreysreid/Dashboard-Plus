# 0354. Helpers are called connections

- **Status:** Accepted
- **Date:** 2026-12-23
- **Decided by:** User 1 for the new name; Claude for where each word goes (delegated by User 1)
- **Builds on:** 0066 (keys), 0305 and 0308 (ticks), 0352 and 0353 (connections underneath, what crossed). This is the
  naming part of stage 3 of the accounts, devices and connections plan

## In plain words
The page called Helpers is now called Connections: the programs and AI tools allowed to read your records or suggest
changes, each with its own permissions. Nothing is shared until you tick it. Nothing you already set up changes: keys,
ticks, old bookmarks and the settings in an assistant's app all keep working.

## User 1's words
**Decision (User 1), 22 December 2026:** "Rename helper to connections is fine, just make sure it makes sense in the
context."

## What we chose
- **Two words, not one swap.** The link you make, tick and turn off is a **connection**. What does the reading and
  suggesting is **a program**, **an AI assistant**, or its own name where Review knows it ("Receipt reader read the
  unit as tins"). Where "the program" could be taken for Dashboard Plus, it says "a connected program".
- **The page** is `/settings/connections`. The old address, `/settings/helpers`, and an old What crossed page send you
  on, keeping what follows the "?". The old addresses of the buttons still answer, so a page already open in a browser
  keeps working. The help page moved the same way, to Connections and Review, and still answers to its old headings.
- **Every Connections page says nothing is shared until you tick it:** the list, both key pages, What crossed and Help.
- **Home's card** for waiting suggestions is headed "Waiting on Review", which says what it is for.
- **Settings says "(called Helpers before)"** beside the link, because an assistant may still use the old name (below).
- **What stays the same on purpose:**
  - The API's addresses, headers, error codes and **error sentences**, such as "Ask the household to check Helpers in
    Settings". The published description shows them word for word, and only its descriptions were changed.
  - The key's shape (`dph_`), the address file's name and the settings an assistant's app already holds.
  - Database tables, history's own action names, Python files, `core/helpers.py` and the names of tests. No household
    sees them, and renaming them could break a restore or an update.
  - Names a household gave ("Pet diary helper"), earlier decisions, the backlog and Lane B's folder.
- **The starting message and the connector's tool words** say "this connection". Tool names never held the word.

## Why we chose it
- User 1 asked for it, with the condition that it makes sense where it stands. A plain swap would have given "The
  connection read the unit as tins".
- One name will later cover other computers and people as well, on the same page.
- Existing programs read the API's sentences, so changing them for a new name was not worth the risk.

## What else we considered
- **Rename everything, code and tables too:** tidy, but risky for restores and updates, and nobody would see it.
- **"Program" everywhere:** clear today, wrong once a computer or a person can be a connection.
- **Change the API's error sentences as well:** the published description would have to change outside its
  descriptions. Left for a next version of the API.
- **"Stop this connection" for "Turn off access":** not needed for the rename; the button keeps its words.

## What this costs us (the downsides)
- Two vocabularies: the code says helper where the page says connection. This record is the map between them.
- An assistant whose key stopped working still says "Helpers in Settings" until the API has a next version.
- History shows old lines in the new words ("Connection 'Receipt reader'"), though the stored lines are unchanged.

## How hard it is to undo
Easy. Only words and addresses changed; no data did.

## We should revisit this if
- People ask what a connection is, or take it for an internet connection.
- Another computer or a person becomes a connection: "On this computer only" and the page's first line then need new words.
